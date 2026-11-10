"""Point-level trend-change detection.

Baseline 1 (primary): continuous one-break piecewise-linear model vs linear model,
both with an annual seasonal term, selected by BIC.
Baseline 2: PELT (ruptures) on the first differences, for comparison.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

YEAR = 365.25


def _design(t, tb=None):
    cols = [np.ones_like(t), t, np.sin(2 * np.pi * t), np.cos(2 * np.pi * t)]
    if tb is not None:
        cols.append(np.clip(t - tb, 0, None))  # hinge: velocity change after tb
    return np.column_stack(cols)


def chronological(ts: pd.DataFrame) -> pd.DataFrame:
    """Return `ts` with date columns in ascending order.

    The detectors measure time from the first column and place breaks by column position,
    so they require chronological columns. Concatenating clips from several bursts/tracks
    (pd.concat) appends each file's new dates at the end, which breaks that order; this
    silently corrupted break dates in the first Phase 1 runs. Every detector entry point
    calls this. Duplicate dates are rejected rather than guessed."""
    cols = pd.DatetimeIndex(ts.columns)
    if cols.has_duplicates:
        raise ValueError("duplicate acquisition dates in time-series columns")
    if cols.is_monotonic_increasing:
        return ts
    return ts.iloc[:, np.argsort(cols.values, kind="stable")]


def _order(dates, y):
    """Sort one series by date (for the single-series functions)."""
    dates = pd.DatetimeIndex(dates)
    if dates.has_duplicates:
        raise ValueError("duplicate acquisition dates")
    o = np.argsort(dates.values, kind="stable")
    return dates[o], np.asarray(y, dtype=float)[o]


def _rss(X, y):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    r = y - X @ beta
    return float(r @ r), beta


def fit_one_break(dates: pd.DatetimeIndex, y: np.ndarray, edge_years=0.5, step_days=12):
    """Return dict with break date, velocities before/after, delta_v, dBIC, sigma."""
    dates, y = _order(dates, y)
    ok = np.isfinite(y)
    t_all = (dates - dates[0]).days.values / YEAR
    t, y = t_all[ok], y[ok]
    n = len(y)
    if n < 30:
        return None
    rss0, b0 = _rss(_design(t), y)
    k0 = 4
    bic0 = n * np.log(rss0 / n) + k0 * np.log(n)

    cands = np.arange(t[0] + edge_years, t[-1] - edge_years, step_days / YEAR)
    best = (np.inf, None, None)
    for tb in cands:
        rss, b = _rss(_design(t, tb), y)
        if rss < best[0]:
            best = (rss, tb, b)
    rss1, tb, b1 = best
    if tb is None:
        return None
    k1 = 6  # 5 coefficients + break location
    bic1 = n * np.log(rss1 / n) + k1 * np.log(n)
    sigma = np.sqrt(rss1 / (n - 5))
    return {
        "break_date": dates[0] + pd.Timedelta(days=tb * YEAR),
        "v_before": b1[1],
        "v_after": b1[1] + b1[4],
        "delta_v": b1[4],
        "dBIC": bic0 - bic1,  # >0 favours a break
        "sigma": sigma,
        "v_linear": b0[1],
        "n_obs": n,
    }


def detect_points(ts: pd.DataFrame, min_dv=3.0, min_dbic=10.0, **kw) -> pd.DataFrame:
    """Run the BIC detector on every point. Units: mm, mm/yr."""
    rows = []
    ts = chronological(ts)
    dates = ts.columns
    for uid, y in zip(ts.index, ts.values):
        r = fit_one_break(dates, y.astype(float), **kw)
        if r is None:
            continue
        r["uid"] = uid
        rows.append(r)
    if not rows:  # e.g. a burst with no points inside the corridor buffer
        return pd.DataFrame(columns=["break_date", "v_before", "v_after", "delta_v", "dBIC",
                                     "sigma", "v_linear", "n_obs", "candidate", "strength"]
                            ).rename_axis("uid")
    out = pd.DataFrame(rows).set_index("uid")
    out["candidate"] = (out.dBIC >= min_dbic) & (out.delta_v.abs() >= min_dv)
    out["strength"] = out.delta_v.abs() / out.sigma  # detector-only ranking score
    return out


def detect_points_fast(ts: pd.DataFrame, min_dv=3.0, min_dbic=10.0, edge_years=0.5,
                       step_days=12) -> pd.DataFrame:
    """Vectorised version of `detect_points` (same model, same outputs).

    Points are grouped by their pattern of valid epochs (in EGMS: one pattern per
    track); within a group all series share the design matrix, so every candidate
    break is solved for all points at once via QR (~100x faster; verified identical
    to `detect_points` to 1e-12 on real EGMS data).
    """
    ts = chronological(ts)
    dates = ts.columns
    t_all = (dates - dates[0]).days.values / YEAR
    Y_all = ts.values.astype(float)
    valid = np.isfinite(Y_all)
    keys = pd.Series([v.tobytes() for v in valid], index=ts.index)
    out = []
    for _, idx in keys.groupby(keys).groups.items():
        rows = ts.index.get_indexer(idx)
        ok = valid[rows[0]]
        t = t_all[ok]
        n = len(t)
        if n < 30:
            continue
        Y = Y_all[np.ix_(rows, np.where(ok)[0])].T  # n x m
        ssy = (Y ** 2).sum(0)
        q0, _ = np.linalg.qr(_design(t))
        rss0 = ssy - ((q0.T @ Y) ** 2).sum(0)
        b0 = np.linalg.lstsq(_design(t), Y, rcond=None)[0]
        cands = np.arange(t[0] + edge_years, t[-1] - edge_years, step_days / YEAR)
        if len(cands) == 0:
            continue
        best_rss = np.full(Y.shape[1], np.inf)
        best_k = np.zeros(Y.shape[1], int)
        for k, tb in enumerate(cands):
            q, _ = np.linalg.qr(_design(t, tb))
            rss = ssy - ((q.T @ Y) ** 2).sum(0)
            better = rss < best_rss
            best_rss[better], best_k[better] = rss[better], k
        best_rss = np.maximum(best_rss, 1e-12)
        b1 = np.empty((5, Y.shape[1]))
        for k in np.unique(best_k):
            m = best_k == k
            b1[:, m] = np.linalg.lstsq(_design(t, cands[k]), Y[:, m], rcond=None)[0]
        tb = cands[best_k]
        df = pd.DataFrame({
            "break_date": dates[0] + pd.to_timedelta(tb * YEAR, unit="D"),
            "v_before": b1[1], "v_after": b1[1] + b1[4], "delta_v": b1[4],
            "dBIC": (n * np.log(np.maximum(rss0, 1e-12) / n) + 4 * np.log(n))
                    - (n * np.log(best_rss / n) + 6 * np.log(n)),
            "sigma": np.sqrt(best_rss / (n - 5)), "v_linear": b0[1], "n_obs": n,
        }, index=pd.Index(idx, name="uid"))
        out.append(df)
    if not out:
        return detect_points(ts.iloc[:0], min_dv, min_dbic)
    res = pd.concat(out)
    res = res.loc[ts.index[ts.index.isin(res.index)]]  # original row order
    res["candidate"] = (res.dBIC >= min_dbic) & (res.delta_v.abs() >= min_dv)
    res["strength"] = res.delta_v.abs() / res.sigma
    return res


def interval_velocity(dates, y):
    """Displacement differences divided by the time between acquisitions (mm/yr).

    Raw differences are not comparable across 6-day, 12-day and gap intervals; dividing by
    the interval length puts every step on the same velocity scale. Short intervals are
    noisier in mm/yr, so the series is heteroscedastic; PELT uses an l2 cost and therefore
    treats it as homoscedastic (a documented limitation of this comparison baseline).
    Differencing also amplifies noise: 1 mm per-epoch noise gives ~85 mm/yr noise on a
    6-day interval. Sensitivity therefore also depends on how long a change persists, the
    sampling and the penalty; it is to be benchmarked, and PELT stays a comparison baseline.
    Returns (mid-interval dates, velocities) for finite observations only.
    """
    dates, y = _order(dates, y)
    ok = np.isfinite(y)
    d, v = dates[ok], y[ok]
    if len(v) < 2:                       # all-missing or single observation
        return pd.DatetimeIndex([]), np.array([], dtype=float)
    dt = np.diff((d - d[0]).days.values) / YEAR
    vel = np.diff(v) / dt
    mid = d[:-1] + (d[1:] - d[:-1]) / 2
    return mid, vel


def pelt_breaks(dates, y, pen=None, min_size=15):
    """PELT on interval velocities (velocity regime changes). Returns list of break dates.

    min_size is in intervals (observations), not days."""
    import ruptures as rpt

    mid, vel = interval_velocity(dates, y)
    if len(vel) < 2 * min_size or not np.isfinite(vel).all():
        return []
    if pen is None:
        pen = 3 * np.log(len(vel)) * np.var(vel)
    algo = rpt.Pelt(model="l2", min_size=min_size).fit(vel.reshape(-1, 1))
    idx = algo.predict(pen=pen)[:-1]
    return [mid[i] for i in idx]
