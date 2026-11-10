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
