"""Phase 1 go/no-go check (thresholds fixed in the project plan)."""
from __future__ import annotations

import pandas as pd

# Minimum = enough to run the experiment; preferred = project coverage target.
GATES_MIN = {
    "asc_tracks": 1,
    "dsc_tracks": 1,
    "share_segments_ge5pts": 0.40,
    "segments_with_candidates": 20,
}
GATES = {  # preferred
    "asc_tracks": 2,
    "dsc_tracks": 2,
    "share_segments_ge5pts": 0.60,
    "segments_with_candidates": 30,
}


def buffer_sensitivity(points: pd.DataFrame, n_segments: int, buffers) -> pd.DataFrame:
    """Coverage per buffer distance (points must carry dist_m from the widest buffer)."""
    rows = []
    for b in buffers:
        p = points[points.dist_m <= b]
        per_seg = p.groupby("seg_id").size()
        rows.append({
            "buffer_m": b, "points": len(p),
            "asc_tracks": p.loc[p.orbit == "ASC", "track"].nunique(),
            "dsc_tracks": p.loc[p.orbit == "DSC", "track"].nunique(),
            "share_segments_ge5pts": round(float((per_seg >= 5).sum() / n_segments), 3),
        })
    return pd.DataFrame(rows)


def coverage_report(points: pd.DataFrame, n_segments: int, seg: pd.DataFrame) -> dict:
    asc = points.loc[points.orbit == "ASC", "track"].nunique()
    dsc = points.loc[points.orbit == "DSC", "track"].nunique()
    ge5 = (seg.n_points >= 5).sum() / n_segments
    with_c = int((seg.n_cand > 0).sum())
    res = {
        "points_in_buffer": int(len(points)),
        "asc_tracks": int(asc),
        "dsc_tracks": int(dsc),
        "segments_total": int(n_segments),
        "share_segments_ge5pts": round(float(ge5), 3),
        "segments_with_candidates": with_c,
        "candidates_total": int(points.candidate.sum()) if "candidate" in points else None,
    }
    res["checks_preferred"] = {k: res[k] >= v for k, v in GATES.items()}
    res["checks_minimum"] = {k: res[k] >= v for k, v in GATES_MIN.items()}
    if all(res["checks_preferred"].values()):
        res["decision"] = "GO (meets preferred coverage)"
    elif all(res["checks_minimum"].values()):
        res["decision"] = "GO-LIMITED (usable for initial experiment; report coverage limits)"
    else:
        res["decision"] = "NO-GO"
    return res


def _clean(x):
    """JSON-safe: NaN/inf -> None, numpy scalars -> Python."""
    import math

    import numpy as np

    if isinstance(x, dict):
        return {str(k): _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def phase1_report(pe, seg, pts, ts, segments, inv, tracks, sens, centerline,
                  corridor_name, edge_years=0.5):
    """Build the Phase 1 report dict (written to results/phase1_feasibility.json).

    Safe with zero candidates: candidate statistics become null, rankings empty.
    Returns (report, ranked_segments)."""
    import numpy as np
    from scipy.stats import spearmanr

    from .evidence import rank

    rep = coverage_report(pe, len(segments), seg)
    per = pts.groupby(["seg_id", "orbit"]).size().unstack(fill_value=0).reindex(
        segments.seg_id, fill_value=0)
    zero = pd.Series(0, index=per.index)
    asc = per["ASC"] if "ASC" in per.columns else zero
    dsc = per["DSC"] if "DSC" in per.columns else zero
    both = int(((asc >= 5) & (dsc >= 5)).sum())
    c = pe[pe.candidate.astype(bool)] if len(pe) else pe
    ranked = rank(seg.dropna(subset=["max_strength"]))
    if len(ranked):
        ranked = ranked.join(segments.set_index("seg_id")[["chainage_m"]])
    first = ts.columns.min()
    edge = first + pd.Timedelta(days=edge_years * 365.25)

    def q(col):
        return c[col].quantile([.1, .5, .9]).tolist() if len(c) else [None, None, None]

    def med(col):
        return round(float(c[col].median()), 3) if len(c) and c[col].notna().any() else None

    if len(ranked) >= 2:
        rho = round(float(spearmanr(ranked.rank_A, ranked.rank_B).correlation), 3)
        top = len(set(ranked.nsmallest(25, "rank_A").index) & set(ranked.nsmallest(25, "rank_B").index))
    else:
        rho, top = None, None
    report = {
        "phase": 1, "status": "PRELIMINARY", "decision": rep["decision"],
        "corridor": {"name": corridor_name, "length_km": centerline["length_km"],
                     "segments_250m": len(segments)},
        "release": {"egms_product": "L2b", "file_tag": sorted({f.split("_VV_")[1] for f in inv.file})},
        "tracks": tracks.to_dict("records"),
        "zips_downloaded": len(inv), "zips_reaching_corridor": int((inv.points > 0).sum()),
        "zips_empty": int((inv.points == 0).sum()),
        "points_in_buffer": rep["points_in_buffer"], "asc_tracks": rep["asc_tracks"],
        "dsc_tracks": rep["dsc_tracks"], "share_segments_ge5pts": rep["share_segments_ge5pts"],
        "segments_both_geometries_ge5": both,
        "buffer_sensitivity": sens.to_dict("records"),
        "detector_diagnostics": {
            "candidates_total": rep["candidates_total"],
            "cand_share_points": round(float(pe.candidate.mean()), 3) if len(pe) else None,
            "segments_with_candidates": rep["segments_with_candidates"],
            "share_at_dBIC_ge": {str(th): round(float(((pe.dBIC >= th) & (pe.delta_v.abs() >= 3)).mean()), 3)
                                 if len(pe) else None for th in (10, 30, 50, 100)},
            "cand_break_at_start_edge_share": round(float(((c.break_date - edge).abs()
                                                           <= pd.Timedelta(days=30)).mean()), 3) if len(c) else None,
            "nb_agree_median_candidates": med("nb_agree"), "geo_agree_median_candidates": med("geo_agree"),
            "nb_n_candidates_q10_q50_q90": q("nb_n"), "geo_n_candidates_q10_q50_q90": q("geo_n"),
            "rank_A_vs_B_spearman": rho, "rank_A_B_top25_overlap": top},
        "checks_preferred": rep["checks_preferred"], "checks_minimum": rep["checks_minimum"],
        "centerline": centerline,
    }
    return _clean(report), ranked
