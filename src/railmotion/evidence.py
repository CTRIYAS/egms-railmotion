"""Supporting evidence for candidates and segment-level ranking.

No learned weights: the score is a fixed, documented rule (v1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree


def _agree(src_xy, src_dates, tgt_xy, tgt_dates, tgt_cand, radius, days, exclude_self=False):
    """For each source point: share of target candidates within radius whose break date
    is within +-days (denominator: all target points within radius)."""
    tree = cKDTree(tgt_xy)
    nb = tree.query_ball_point(src_xy, r=radius)
    share, count = np.full(len(src_xy), np.nan), np.zeros(len(src_xy), int)
    for i, idx in enumerate(nb):
        if exclude_self:
            idx = [j for j in idx if j != i]
        count[i] = len(idx)
        if not idx:
            continue
        idx = np.array(idx)
        dt = np.abs((tgt_dates[idx] - src_dates[i]) / np.timedelta64(1, "D"))
        share[i] = np.mean(tgt_cand[idx] & (dt <= days))
    return share, count


def point_evidence(meta: pd.DataFrame, det: pd.DataFrame, r_nb=50, d_nb=60, r_geo=100, d_geo=90):
    df = meta.join(det, how="inner")
    df["nb_agree"] = np.nan
    df["nb_n"] = 0
    df["geo_agree"] = np.nan
    df["geo_n"] = 0
    for orb, other in (("ASC", "DSC"), ("DSC", "ASC")):
        a = df[df.orbit == orb]
        b = df[df.orbit == other]
        if a.empty:
            continue
        axy = a[["easting", "northing"]].values
        ad = a.break_date.values.astype("datetime64[D]")
        s, n = _agree(axy, ad, axy, ad, a.candidate.values, r_nb, d_nb, exclude_self=True)
        df.loc[a.index, "nb_agree"], df.loc[a.index, "nb_n"] = s, n
        if not b.empty:
            bxy = b[["easting", "northing"]].values
            bd = b.break_date.values.astype("datetime64[D]")
            s, n = _agree(axy, ad, bxy, bd, b.candidate.values, r_geo, d_geo)
            df.loc[a.index, "geo_agree"], df.loc[a.index, "geo_n"] = s, n
    return df


CAND_COLS = ("max_strength", "median_dv", "date_spread_d", "nb_agree", "geo_agree")


def segment_table(pe: pd.DataFrame) -> pd.DataFrame:
    g = pe.groupby("seg_id")
    seg = pd.DataFrame({
        "n_points": g.size(),
        "n_asc": g.apply(lambda x: (x.orbit == "ASC").sum()),
        "n_dsc": g.apply(lambda x: (x.orbit == "DSC").sum()),
        "n_cand": g.candidate.sum(),
    })
    seg["cand_share"] = seg.n_cand / seg.n_points
    c = pe[pe.candidate]
    for col in CAND_COLS:            # always present, NaN where a segment has no candidates
        seg[col] = np.nan
    if not c.empty:
        gc = c.groupby("seg_id")
        seg["max_strength"] = gc.strength.max()          # Rank A input
        seg["median_dv"] = gc.delta_v.median()
        seg["date_spread_d"] = gc.break_date.apply(
            lambda s: (s.max() - s.min()).days if len(s) > 1 else np.nan)
        seg["nb_agree"] = gc.nb_agree.mean()
        seg["geo_agree"] = gc.geo_agree.mean()
    return seg


def rank(seg: pd.DataFrame, rule: str = "v1") -> pd.DataFrame:
    """Rank A = detector only. Rank B = detector + evidence.

    rule="v1": evidence = mean(percentile of candidate share, raw neighbour agreement,
               raw cross-geometry agreement). Phase 1 outputs; kept so they regenerate.
               The audit (PHASE2_RANK_AUDIT.md) showed the raw agreement shares barely
               influence Rank B.
    rule="v2": FROZEN rule (reports/PHASE2_DECISIONS.md): all three evidence terms as
               percentiles across segments, equal weights.
    Returns an empty frame (with score/rank columns) when there is nothing to rank."""
    if rule not in ("v1", "v2"):
        raise ValueError(rule)
    s = seg.copy()
    for col in CAND_COLS + ("cand_share",):
        if col not in s:
            s[col] = np.nan
    if s.empty:
        for col in ("score_A", "score_B", "rank_A", "rank_B"):
            s[col] = pd.Series(dtype=float)
        return s
    s["score_A"] = s.max_strength.fillna(0)
    pct = lambda x: x.rank(pct=True).fillna(0)
    if rule == "v1":
        evid = (pct(s.cand_share) + s.nb_agree.fillna(0) + s.geo_agree.fillna(0)) / 3
    else:
        evid = (pct(s.cand_share) + pct(s.nb_agree) + pct(s.geo_agree)) / 3
    s["score_B"] = pct(s.score_A) * (0.5 + 0.5 * evid)
    s["rank_A"] = s.score_A.rank(ascending=False, method="first")
    s["rank_B"] = s.score_B.rank(ascending=False, method="first")
    return s.sort_values("rank_B")
