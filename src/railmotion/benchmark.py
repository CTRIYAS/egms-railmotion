"""Phase 2 step 4: BIC detector vs PELT on synthetic series (see PHASE2_STEPS3-5_PLAN.md).

Base series are no-break nulls built from real EGMS residuals; breaks are injected as a
slope change dv * max(t - t_b, 0). Results describe these synthetic series only.

Bases: `block` (pre-registered) and `block_tv_dm` (replaces the pre-registered `block_tv`,
which is not break-free; see PHASE2_STEP3_RESULTS.md)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .calibrate import epoch_groups, make_null
from .detect import YEAR, chronological, detect_points_fast, pelt_breaks


def sample_series(ts: pd.DataFrame, track: pd.Series, n_per_track: int, seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = []
    tr = track.reindex(ts.index)
    for t in sorted(tr.dropna().unique()):
        ids = tr.index[tr == t]
        idx += list(rng.choice(ids, size=min(n_per_track, len(ids)), replace=False))
    return ts.loc[idx]


def inject(base: pd.DataFrame, dv_abs: float, rng, edge_years=0.5):
    """Add a slope change of |dv| = dv_abs (random sign) at a date uniform within the
    detector's allowed window of each series. Returns (series, true break dates)."""
    out, tb_dates = base.copy(), {}
    for uid, y in base.iterrows():
        ok = y.notna()
        d = y.index[ok]
        t = (d - d[0]).days.values / YEAR
        tb = rng.uniform(t[0] + edge_years, t[-1] - edge_years)
        dv = dv_abs * rng.choice([-1, 1])
        out.loc[uid, d] = y[ok].values + dv * np.clip(t - tb, 0, None)
        tb_dates[uid] = d[0] + pd.Timedelta(days=tb * YEAR)
    return out, pd.Series(tb_dates)


def _pelt_all(ts: pd.DataFrame) -> dict:
    res = {}
    for uid, y in ts.iterrows():
        ok = y.notna()
        res[uid] = pelt_breaks(y.index[ok], y[ok].values)
    return res


def _days(td: pd.Series) -> pd.Series:
    """Timedelta -> fractional days (Series.dt.days truncates, which would count a
    90.9-day error as 90 and inflate detections at the +-tol boundary)."""
    return td.dt.total_seconds() / 86400


def _score(det, pelt, true_dates, tol_days, dbic_hi):
    """Counts/rates for BIC (current rule and dBIC >= dbic_hi) and PELT."""
    n = len(det)
    big = det.delta_v.abs() >= 3.0
    out = {"n_series": n}
    for name, flag in (("bic_dbic10", det.candidate.astype(bool)),
                       (f"bic_dbic{dbic_hi}", (det.dBIC >= dbic_hi) & big)):
        r = {"flagged": int(flag.sum()), "flag_rate": round(float(flag.mean()), 4)}
        if true_dates is not None:
            err = _days(pd.to_datetime(det.break_date) - true_dates.reindex(det.index)).abs()
            hit = flag & (err <= tol_days)
            r.update(detected=int(hit.sum()), detection_rate=round(float(hit.mean()), 4),
                     median_abs_date_error_d=float(err[flag].median()) if flag.any() else None)
        out[name] = r
    nb = pd.Series({k: len(v) for k, v in pelt.items()}).reindex(det.index)
    pf = nb > 0
    r = {"flagged": int(pf.sum()), "flag_rate": round(float(pf.mean()), 4),
         "mean_breaks_per_series": round(float(nb.mean()), 3)}
    if true_dates is not None:
        errs = {}
        for uid, br in pelt.items():
            if br:
                errs[uid] = min(abs((pd.Timestamp(b) - true_dates[uid]).total_seconds()) / 86400 for b in br)
        e = pd.Series(errs, dtype=float).reindex(det.index)
        hit = e <= tol_days
        r.update(detected=int(hit.sum()), detection_rate=round(float(hit.mean()), 4),
                 median_abs_date_error_d=float(e.dropna().median()) if e.notna().any() else None)
    out["pelt"] = r
    return out


def run_benchmark(ts: pd.DataFrame, track: pd.Series, n_per_track=1000, dvs=(3.0, 5.0, 10.0),
                  bases=("block", "block_tv_dm"), seed=2, tol_days=90, dbic_hi=30) -> dict:
    ts = chronological(ts)
    sample = sample_series(ts, track, n_per_track, seed)
    rng = np.random.default_rng(seed)
    out = {"n_per_track": n_per_track, "seed": seed, "tol_days": tol_days, "results": {}}
    for base_kind in bases:
        base = pd.concat([make_null(g, base_kind, rng) for g in epoch_groups(sample)])
        base = base.reindex(columns=sample.columns)
        res = {}
        for dv in (0.0,) + tuple(dvs):
            if dv == 0:
                ser, true = base, None
            else:
                ser, true = inject(base, dv, rng)
            det = pd.concat([detect_points_fast(g) for g in epoch_groups(ser)])
            res["no_break" if dv == 0 else f"dv_{dv:g}"] = _score(det, _pelt_all(ser), true, tol_days, dbic_hi)
        out["results"][base_kind] = res
    return out
