"""Phase 2 step 1: false-alarm calibration of the BIC one-break detector.

Null series contain no break by construction. They are built from real EGMS points:
the no-break model (offset + trend + annual term) is fitted to each real series and new
noise is added to the fitted signal. Three null types differ only in the noise:

  iid      Gaussian, sigma = residual std             (BIC's own assumption)
  ar1      AR(1) with the point's lag-1 residual autocorrelation and residual variance
  block    circular block bootstrap of the point's own residuals (keeps short-range
           dependence and non-Gaussian shape; longer structure is destroyed)

The false-alarm rate (FAR) is the share of null series flagged by the candidate rule.
Nothing here changes the detector; it measures it.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .detect import YEAR, _design, chronological, detect_points_fast

NULL_TYPES = ("iid", "ar1", "block")
TV_NULL_TYPES = ("ar1_tv", "block_tv")       # time-varying noise (Phase 2 step 3)
ALL_NULL_TYPES = NULL_TYPES + TV_NULL_TYPES
# Post-hoc (added after the step-3 run, not pre-registered): block_tv keeps each window's
# mean residual, i.e. year-scale departures from the no-break model, so it is not
# break-free by construction. block_tv_dm removes the window mean before resampling.
POSTHOC_NULL_TYPES = ("block_tv_dm",)


def year_windows(dates, min_epochs=20) -> np.ndarray:
    """Window id per epoch: consecutive 365.25-day windows from the first acquisition;
    a final window with fewer than `min_epochs` epochs is merged into the previous one."""
    d = pd.DatetimeIndex(dates)
    w = np.floor((d - d[0]).days.values / YEAR).astype(int)
    last = w.max()
    if last > 0 and (w == last).sum() < min_epochs:
        w[w == last] = last - 1
    return w


def no_break_fit(ts: pd.DataFrame):
    """Fit the no-break model per series. Returns (fitted, residuals) frames.
    Assumes rows are fully observed on their own epochs (true for EGMS within a track)."""
    ts = chronological(ts)
    dates = ts.columns
    t_all = (dates - dates[0]).days.values / YEAR
    Y = ts.values.astype(float)
    fit = np.full_like(Y, np.nan)
    valid = np.isfinite(Y)
    keys = pd.Series([v.tobytes() for v in valid], index=range(len(Y)))
    for _, rows in keys.groupby(keys).groups.items():
        rows = np.asarray(rows)
        ok = valid[rows[0]]
        X = _design(t_all[ok])
        B = np.linalg.lstsq(X, Y[np.ix_(rows, np.where(ok)[0])].T, rcond=None)[0]
        fit[np.ix_(rows, np.where(ok)[0])] = (X @ B).T
    fitted = pd.DataFrame(fit, index=ts.index, columns=dates)
    return fitted, ts - fitted


def lag1_autocorr(res: pd.DataFrame) -> pd.Series:
    """Lag-1 autocorrelation of each residual series over its observed epochs (date order)."""
    res = chronological(res)
    out = []
    for r in res.values:
        r = r[np.isfinite(r)]
        r = r - r.mean()
        den = (r * r).sum()
        out.append(float((r[1:] * r[:-1]).sum() / den) if den > 0 and len(r) > 2 else np.nan)
    return pd.Series(out, index=res.index, name="lag1")


def make_null(ts: pd.DataFrame, kind: str, rng: np.random.Generator, block: int = 10):
    """Null (no-break) version of each real series: fitted signal + new noise of `kind`.
    Vectorised over series that share the same observed epochs (one group per track)."""
    if kind not in ALL_NULL_TYPES + POSTHOC_NULL_TYPES:
        raise ValueError(kind)
    cols_in = ts.columns
    ts = chronological(ts)               # noise is generated in date order
    fitted, res = no_break_fit(ts)
    F, R = fitted.values, res.values
    out = np.full_like(F, np.nan)
    valid = np.isfinite(R)
    keys = pd.Series([v.tobytes() for v in valid], index=range(len(R)))
    for _, rows in keys.groupby(keys).groups.items():
        rows = np.asarray(rows)
        cols = np.where(valid[rows[0]])[0]
        n = len(cols)
        if n < 3:
            continue
        r = R[np.ix_(rows, cols)]                      # m x n residuals
        m = len(rows)
        rc = r - r.mean(1, keepdims=True)
        if kind == "iid":
            sd = r.std(1, ddof=5 if n > 5 else 0, keepdims=True)
            e = rng.normal(0, 1, (m, n)) * sd
        elif kind == "ar1":
            phi = np.clip((rc[:, 1:] * rc[:, :-1]).sum(1) / (rc * rc).sum(1), -0.99, 0.99)[:, None]
            sd_all = rc.std(1, keepdims=True)
            z = rng.normal(0, 1, (m, n))
            e = np.empty((m, n))
            e[:, :1] = z[:, :1] * sd_all
            innov = z * sd_all * np.sqrt(1 - phi ** 2)
            for k in range(1, n):
                e[:, k] = phi[:, 0] * e[:, k - 1] + innov[:, k]
        elif kind == "ar1_tv":
            phi = np.clip((rc[:, 1:] * rc[:, :-1]).sum(1) / (rc * rc).sum(1), -0.99, 0.99)[:, None]
            win = year_windows(ts.columns[cols])
            sd_k = np.empty((m, n))
            for w in np.unique(win):
                sd_k[:, win == w] = rc[:, win == w].std(1, keepdims=True)
            z = rng.normal(0, 1, (m, n))
            e = np.empty((m, n))
            e[:, 0] = z[:, 0] * sd_k[:, 0]
            scale = np.sqrt(1 - phi[:, 0] ** 2)
            for k in range(1, n):
                e[:, k] = phi[:, 0] * e[:, k - 1] + z[:, k] * sd_k[:, k] * scale
        elif kind in ("block_tv", "block_tv_dm"):  # block bootstrap within each acquisition-year window
            win = year_windows(ts.columns[cols])
            e = np.empty((m, n))
            for w in np.unique(win):
                pos = np.where(win == w)[0]
                nw = len(pos)
                src = rc[:, pos]
                if kind == "block_tv_dm":
                    src = src - src.mean(1, keepdims=True)   # drop the window's mean residual
                nb = int(np.ceil(nw / block))
                starts = rng.integers(0, nw, (m, nb))
                idx = ((starts[:, :, None] + np.arange(block)[None, None, :]).reshape(m, -1)[:, :nw]) % nw
                e[:, pos] = np.take_along_axis(src, idx, axis=1)
        else:  # circular block bootstrap, independent per series
            nb = int(np.ceil(n / block))
            starts = rng.integers(0, n, (m, nb))
            idx = ((starts[:, :, None] + np.arange(block)[None, None, :]).reshape(m, -1)[:, :n]) % n
            e = np.take_along_axis(rc, idx, axis=1)
        out[np.ix_(rows, cols)] = F[np.ix_(rows, cols)] + e
    # labels follow the sorted frame; return in the caller's column order
    return pd.DataFrame(out, index=ts.index, columns=ts.columns).reindex(columns=cols_in)


def flag_counts(det: pd.DataFrame, thresholds=(10, 30, 50, 100), min_dv=3.0) -> dict:
    """Number of series flagged at each dBIC threshold (with |dv| >= min_dv)."""
    big = det.delta_v.abs() >= min_dv
    return {str(th): int(((det.dBIC >= th) & big).sum()) for th in thresholds}


def far_table(det: pd.DataFrame, thresholds=(10, 30, 50, 100), min_dv=3.0) -> dict:
    """Share of series flagged at each dBIC threshold (with |dv| >= min_dv)."""
    big = det.delta_v.abs() >= min_dv
    return {str(th): round(float(((det.dBIC >= th) & big).mean()), 4) for th in thresholds}


def epoch_groups(ts: pd.DataFrame):
    """Yield sub-frames of series sharing the same observed epochs, restricted to those
    epochs (no NaN padding). In EGMS this is one group per track. Memory-safe: a pooled
    multi-track frame is mostly NaN, and copying it several times exhausts RAM."""
    valid = ts.notna().to_numpy()
    keys = pd.Series([v.tobytes() for v in valid], index=range(len(ts)))
    for _, rows in keys.groupby(keys).groups.items():
        rows = np.asarray(rows)
        cols = np.where(valid[rows[0]])[0]
        yield ts.iloc[rows, cols].astype(float)


def calibrate(ts: pd.DataFrame, seed: int = 0, thresholds=(10, 30, 50, 100),
              quantiles=(0.95, 0.99), min_dv=3.0, kinds=NULL_TYPES) -> dict:
    """Run the detector on the real series and on each null type.

    Returns FAR per threshold (rates rounded to 4 decimals, so 0.0 can mean a rounded
    small rate; exact flag counts are returned alongside), the dBIC quantiles under each null among series with
    |dv| >= min_dv (the dBIC threshold that would give 5 % / 1 % FAR), and residual
    lag-1 autocorrelation of the real series. Processed per epoch group (track); results
    are identical to processing the pooled frame (see tests)."""
    ts = chronological(ts)
    rng = np.random.default_rng(seed)
    real, lag1, nulls = [], [], {k: [] for k in kinds}
    for g in epoch_groups(ts):
        real.append(detect_points_fast(g))
        lag1.append(lag1_autocorr(no_break_fit(g)[1]))
        for kind in kinds:
            nulls[kind].append(detect_points_fast(make_null(g, kind, rng)))
    real = pd.concat(real).loc[lambda d: ~d.index.duplicated()]
    lag1 = pd.concat(lag1)
    out = {"n_series": int(len(real)),
           "n_epoch_groups": len(nulls[kinds[0]]),
           "real_flag_rate": far_table(real, thresholds, min_dv),
           "real_flag_count": flag_counts(real, thresholds, min_dv),
           "residual_lag1_q10_q50_q90": [round(float(x), 3) for x in lag1.quantile([.1, .5, .9])],
           "nulls": {}}
    for kind in kinds:
        det = pd.concat(nulls[kind])
        big = det.delta_v.abs() >= min_dv
        score = det.dBIC.where(big, -np.inf)
        out["nulls"][kind] = {
            "n_series": int(len(det)),
            "far": far_table(det, thresholds, min_dv),
            "flag_count": flag_counts(det, thresholds, min_dv),
            "dBIC_threshold_for_far": {f"{1 - q:.2f}": round(float(np.quantile(score, q, method="higher")), 2)
                                       for q in quantiles},
        }
    return out


def null_detections(ts: pd.DataFrame, kinds=ALL_NULL_TYPES, seed: int = 1, block: int = 10) -> dict:
    """Detector output (incl. best-break dates) on the real series and on each null,
    processed per epoch group. Returns {"real": det, kind: det, ...}."""
    ts = chronological(ts)
    rng = np.random.default_rng(seed)
    out = {"real": []} | {k: [] for k in kinds}
    for g in epoch_groups(ts):
        out["real"].append(detect_points_fast(g))
        for kind in kinds:
            out[kind].append(detect_points_fast(make_null(g, kind, rng, block)))
    return {k: pd.concat(v).loc[lambda d: ~d.index.duplicated()] for k, v in out.items()}
