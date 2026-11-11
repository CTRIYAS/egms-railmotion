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


# ---------------------------------------------------------------- Phase 2 step 3
def edge_months(real_det: pd.DataFrame, track: pd.Series) -> dict:
    """First and last allowed break month per track, from the real best-break range."""
    m = _month(real_det.break_date).groupby(track.reindex(real_det.index).values)
    return {str(t): (str(g.min()), str(g.max())) for t, g in m}


def timing_vs_nulls(dets: dict, track: pd.Series, min_flags: int = 50) -> dict:
    """3b: per source (real + nulls) and track, share of best breaks in the edge months,
    over all series and over flagged series. Flagged shares with < min_flags flags are
    reported as None (count kept). Real data also gets the non-candidate share."""
    edges = edge_months(dets["real"], track)
    out = {"edge_months": edges}
    for src, det in dets.items():
        d = det.assign(track=track.reindex(det.index).astype(str).values,
                       month=_month(det.break_date).astype(str))
        res = {}
        for t, g in d.groupby("track"):
            e = g.month.isin(edges[t])
            f = g.candidate.astype(bool)
            r = {"n_series": int(len(g)), "edge_share_all": round(float(e.mean()), 4),
                 "n_flagged": int(f.sum()), "n_flagged_edge": int((e & f).sum()),
                 "edge_share_flagged": round(float(e[f].mean()), 4) if f.sum() >= min_flags else None}
            if src == "real":
                r["edge_share_non_candidates"] = round(float(e[~f].mean()), 4)
            res[t] = r
        out[src] = res
    return out


def break_year_counts(dets: dict, track: pd.Series) -> dict:
    """3c: flagged series per track and best-break year, as counts and as a share of ALL
    eligible series of the track (the detector chooses the year, so the share of series
    breaking in that year would be misleading)."""
    out = {}
    for src, det in dets.items():
        d = det.assign(track=track.reindex(det.index).astype(str).values,
                       year=pd.to_datetime(det.break_date).dt.year)
        res = {}
        for t, g in d.groupby("track"):
            f = g[g.candidate.astype(bool)]
            cnt = f.year.value_counts().sort_index()
            res[t] = {"n_series": int(len(g)),
                      "flagged_by_year": {str(y): int(c) for y, c in cnt.items()},
                      "share_of_all_series_by_year": {str(y): round(c / len(g), 5) for y, c in cnt.items()}}
        out[src] = res
    out["note"] = "Allowed break window Jun 2021 - May 2025: 2021 and 2025 are partial years."
    return out


def station_vs_open_blocks(pe: pd.DataFrame, seg_station: pd.Series, block_segments=(8, 20),
                           n_boot=2000, seed=0) -> dict:
    """3d: station - open-line difference in pooled candidate share with a moving-block
    bootstrap over the corridor's segment sequence (contiguous blocks of segments)."""
    g = pe.groupby("seg_id").candidate.agg(["sum", "size"]).sort_index()
    st = seg_station.reindex(g.index).notna().values
    S, N = g["sum"].values.astype(float), g["size"].values.astype(float)
    n = len(g)
    est = S[st].sum() / N[st].sum() - S[~st].sum() / N[~st].sum()
    out = {"estimate": round(float(est), 4), "unit": "contiguous blocks of 250 m segments along the corridor"}
    for L in block_segments:
        if L >= n:                                   # too few segments for this block length
            out[f"block_{L}_segments"] = None
            continue
        rng = np.random.default_rng(seed)
        k = int(np.ceil(n / L))
        starts = rng.integers(0, n - L + 1, (n_boot, k))
        idx = (starts[:, :, None] + np.arange(L)[None, None, :]).reshape(n_boot, -1)[:, :n]
        ss, nn, sm = S[idx], N[idx], st[idx]
        with np.errstate(invalid="ignore", divide="ignore"):
            a = (ss * sm).sum(1) / (nn * sm).sum(1)
            b = (ss * ~sm).sum(1) / (nn * ~sm).sum(1)
        diff = (a - b)[np.isfinite(a - b)]
        out[f"block_{L}_segments"] = {"block_km": L * 0.25, "n_valid_resamples": int(len(diff)),
                                      "ci95": [round(float(x), 4) for x in np.quantile(diff, [0.025, 0.975])]}
    return out
