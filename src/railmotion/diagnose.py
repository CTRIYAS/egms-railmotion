"""Phase 2 diagnostics of candidate flags (descriptive; see reports/PHASE2_DIAGNOSTICS_PLAN.md)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _month(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.to_period("M")


def break_months(pe: pd.DataFrame) -> pd.DataFrame:
    """Monthly counts of best-break dates per track, split by candidate flag.
    Columns: track, month (YYYY-MM), candidates, non_candidates."""
    d = pe.assign(month=_month(pe.break_date))
    t = (d.groupby(["track", "month", "candidate"]).size().unstack("candidate", fill_value=0)
         .reindex(columns=[True, False], fill_value=0)
         .rename(columns={True: "candidates", False: "non_candidates"}).reset_index())
    t["month"] = t.month.astype(str)
    return t


def _top(counts: pd.Series, n_months: int, k: int) -> dict:
    tot = int(counts.sum())
    if tot == 0:
        return {"n": 0, "top": [], "uniform_share": round(1 / n_months, 4), "concentration_ratio": None}
    top = counts.sort_values(ascending=False).head(k)
    uni = 1 / n_months
    return {"n": tot,
            "top": [{"month": str(m), "count": int(c), "share": round(c / tot, 4)} for m, c in top.items()],
            "uniform_share": round(uni, 4),
            "concentration_ratio": round(float(top.iloc[0] / tot / uni), 2)}


def timing(pe: pd.DataFrame, k: int = 3) -> dict:
    """D1: top months per track for candidates and non-candidates vs a uniform spread
    over the months the detector could choose for that track."""
    d = pe.assign(month=_month(pe.break_date))
    out = {}
    for tr, g in d.groupby("track"):
        months = pd.period_range(g.month.min(), g.month.max(), freq="M")
        c = g[g.candidate].month.value_counts().reindex(months, fill_value=0)
        nc = g[~g.candidate].month.value_counts().reindex(months, fill_value=0)
        out[str(tr)] = {"orbit": str(g.orbit.iloc[0]), "allowed_months": len(months),
                        "candidates": _top(c, len(months), k),
                        "non_candidates": _top(nc, len(months), k)}
    return out


def coincidence(pe: pd.DataFrame, tim: dict) -> dict:
    """D2: share of each other track's candidates falling in each track's top months."""
    c = pe[pe.candidate].assign(month=_month(pe.loc[pe.candidate, "break_date"]).astype(str))
    orbit = pe.groupby("track").orbit.first().astype(str)
    out = {}
    for tr, info in tim.items():
        rows = []
        for t in info["candidates"]["top"]:
            other = {}
            for tr2, g in c.groupby("track"):
                if str(tr2) == tr:
                    continue
                other[str(tr2)] = {"same_orbit": bool(orbit[tr2] == info["orbit"]),
                                   "share": round(float((g.month == t["month"]).mean()), 4) if len(g) else None}
            rows.append({"month": t["month"], "share_own": t["share"], "other_tracks": other})
        out[tr] = rows
    return out


def spatial_extent(pe: pd.DataFrame, tim: dict, segments: pd.DataFrame) -> dict:
    """D3: segments reached by each track's top candidate month."""
    ch = segments.set_index("seg_id").chainage_m
    c = pe[pe.candidate].assign(month=_month(pe.loc[pe.candidate, "break_date"]).astype(str))
    out = {}
    for tr, info in tim.items():
        if not info["candidates"]["top"]:
            out[tr] = None
            continue
        m = info["candidates"]["top"][0]["month"]
        segs_track = pe[pe.track.astype(str) == tr].seg_id.unique()
        hit = c[(c.track.astype(str) == tr) & (c.month == m)].seg_id.unique()
        km = ch.reindex(hit) / 1000
        out[tr] = {"month": m, "segments_hit": int(len(hit)), "segments_with_track": int(len(segs_track)),
                   "share_of_segments": round(len(hit) / len(segs_track), 3) if len(segs_track) else None,
                   "chainage_km_min_max": [round(float(km.min()), 2), round(float(km.max()), 2)] if len(hit) else None}
    return out


def calendar_months(pe: pd.DataFrame) -> dict:
    """D4: share of best breaks per calendar month (1-12), candidates vs non-candidates."""
    d = pe.assign(cm=pd.to_datetime(pe.break_date).dt.month)
    out = {}
    for tr, g in d.groupby("track"):
        f = lambda s: [round(float(x), 4) for x in s.value_counts(normalize=True).reindex(range(1, 13), fill_value=0)]
        out[str(tr)] = {"candidates": f(g[g.candidate].cm), "non_candidates": f(g[~g.candidate].cm)}
    return out


def station_segments(segments, stations, max_offset_m=300.0, radius_m=500.0) -> pd.Series:
    """D5 classes: seg_id -> nearest station name if the segment midpoint is within radius_m
    of a station node that lies within max_offset_m of the centreline, else None."""
    line = segments.geometry.union_all() if hasattr(segments.geometry, "union_all") else segments.geometry.unary_union
    st = stations[stations.geometry.distance(line) <= max_offset_m]
    mids = segments.geometry.interpolate(0.5, normalized=True)
    out = {}
    for sid, p in zip(segments.seg_id, mids):
        if len(st):
            d = st.geometry.distance(p)
            i = d.idxmin()
            out[sid] = st.loc[i, "name"] if d[i] <= radius_m else None
        else:
            out[sid] = None
    return pd.Series(out, name="station")


def station_vs_open(pe: pd.DataFrame, seg_station: pd.Series, n_boot=2000, seed=0) -> dict:
    """D5: candidate share in station vs open-line segments with a segment bootstrap CI."""
    g = pe.groupby("seg_id").candidate.agg(["sum", "size"])
    g["station"] = seg_station.reindex(g.index).notna()
    res = {}
    for name, cls in (("station", True), ("open_line", False)):
        s = g[g.station == cls]
        res[name] = {"segments": int(len(s)), "points": int(s["size"].sum()), "candidates": int(s["sum"].sum()),
                     "pooled_share": round(float(s["sum"].sum() / s["size"].sum()), 4) if len(s) else None,
                     "median_segment_share": round(float((s["sum"] / s["size"]).median()), 4) if len(s) else None}
    a, b = g[g.station], g[~g.station]
    if len(a) and len(b):
        rng = np.random.default_rng(seed)
        A, B = a[["sum", "size"]].values, b[["sum", "size"]].values
        ia = rng.integers(0, len(A), (n_boot, len(A)))
        ib = rng.integers(0, len(B), (n_boot, len(B)))
        da = A[ia, 0].sum(1) / A[ia, 1].sum(1)
        db = B[ib, 0].sum(1) / B[ib, 1].sum(1)
        diff = da - db
        res["difference_station_minus_open"] = {
            "estimate": round(res["station"]["pooled_share"] - res["open_line"]["pooled_share"], 4),
            "ci95": [round(float(x), 4) for x in np.quantile(diff, [0.025, 0.975])]}
    res["stations_used"] = sorted(set(seg_station.dropna()))
    return res


def run_all(pe, segments, stations) -> tuple[dict, pd.DataFrame]:
    tim = timing(pe)
    ss = station_segments(segments, stations)
    rep = {"D1_timing": tim, "D2_coincidence": coincidence(pe, tim),
           "D3_spatial_extent": spatial_extent(pe, tim, segments),
           "D4_calendar_month": calendar_months(pe),
           "D5_station_vs_open": station_vs_open(pe, ss)}
    return rep, break_months(pe)
