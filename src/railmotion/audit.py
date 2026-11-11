"""Phase 2 step 5: audit of the Rank A/B rule (diagnostic only; nothing here changes the rule)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .evidence import _agree, segment_table


def _q(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"q10": round(float(s.quantile(.1)), 4), "q50": round(float(s.quantile(.5)), 4),
            "q90": round(float(s.quantile(.9)), 4), "sd": round(float(s.std()), 4), "n": int(len(s))} if len(s) else None


def _terms(r: pd.DataFrame) -> pd.DataFrame:
    pct = lambda x: x.rank(pct=True).fillna(0)
    return pd.DataFrame({"pct_cand_share": pct(r.cand_share), "nb_agree": r.nb_agree.fillna(0),
                         "geo_agree": r.geo_agree.fillna(0)}, index=r.index)


def _score_b(r, terms):
    pct = lambda x: x.rank(pct=True).fillna(0)
    return pct(r.max_strength.fillna(0)) * (0.5 + 0.5 * terms.mean(1))


def score_scaling(ranked: pd.DataFrame) -> dict:
    """1: distributions of the Rank-B evidence terms, each term's share of the variance of
    their average (covariance decomposition), and Spearman of Rank B vs Rank B without a term."""
    T = _terms(ranked)
    evid = T.mean(1)
    v = evid.var()
    share = {c: round(float(np.cov(T[c] / 3, evid)[0, 1] / v), 4) if v > 0 else None for c in T}
    full = _score_b(ranked, T)
    drop = {c: round(float(full.corr(_score_b(ranked, T.drop(columns=c)), method="spearman")), 4) for c in T}
    return {"terms": {c: _q(T[c]) for c in T}, "share_of_evidence_variance": share,
            "spearman_rankB_vs_without_term": drop,
            "check_recomputed_score_B_matches": bool(np.allclose(full, ranked.score_B))}


def neighbour_counts(pe: pd.DataFrame) -> dict:
    """2: neighbour counts for candidates and how missing agreement propagates."""
    c = pe[pe.candidate]
    seg = segment_table(pe)
    return {"candidates": int(len(c)),
            "nb_n": _q(c.nb_n), "geo_n": _q(c.geo_n),
            "candidates_nb_n_zero": int((c.nb_n == 0).sum()), "candidates_geo_n_zero": int((c.geo_n == 0).sum()),
            "segments_nb_agree_nan": int(seg.nb_agree.isna().sum()),
            "segments_geo_agree_nan": int(seg.geo_agree.isna().sum()),
            "nan_handling": "point NaN (no neighbours) is skipped in the segment mean; a segment whose "
                            "candidates all lack neighbours gets NaN, filled with 0 in rank()"}


def pooling(pe: pd.DataFrame, r_nb=50, d_nb=60) -> dict:
    """3: share of each candidate's 50 m neighbours from the other track of the same orbit,
    and neighbour agreement computed same-track-only next to the pooled (current) value."""
    from scipy.spatial import cKDTree
    out = {}
    same_track_agree = pd.Series(np.nan, index=pe.index)
    for orb, a in pe.groupby("orbit"):
        xy = a[["easting", "northing"]].values
        tr = a.track.values
        cand = a.candidate.values
        nb = cKDTree(xy).query_ball_point(xy, r=r_nb)
        other = [np.mean(tr[[j for j in idx if j != i]] != tr[i]) if len(idx) > 1 else np.nan
                 for i, idx in enumerate(nb) if cand[i]]
        out[str(orb)] = {"other_track_share_of_neighbours": _q(other)}
        for t, b in a.groupby("track"):
            bxy = b[["easting", "northing"]].values
            bd = b.break_date.values.astype("datetime64[D]")
            s, _ = _agree(bxy, bd, bxy, bd, b.candidate.values, r_nb, d_nb, exclude_self=True)
            same_track_agree.loc[b.index] = s
    c = pe.candidate
    out["candidates_nb_agree_pooled"] = _q(pe.loc[c, "nb_agree"])
    out["candidates_nb_agree_same_track"] = _q(same_track_agree[c])
    seg_p = pe[c].groupby("seg_id").nb_agree.mean()
    seg_s = same_track_agree[c].groupby(pe.loc[c, "seg_id"]).mean()
    out["segment_nb_agree_spearman_pooled_vs_same_track"] = round(float(seg_p.corr(seg_s, method="spearman")), 4)
    return out


def ties(ranked: pd.DataFrame) -> dict:
    """4: tied scores and segments without candidates."""
    return {"segments": int(len(ranked)),
            "tied_score_A": int(ranked.score_A.duplicated(keep=False).sum()),
            "tied_score_B": int(ranked.score_B.duplicated(keep=False).sum()),
            "segments_without_candidates": int((ranked.n_cand == 0).sum()) if "n_cand" in ranked else None,
            "tie_break": "rank(method='first'): ties broken by table order (segment order)"}


def audit(pe: pd.DataFrame, ranked: pd.DataFrame) -> dict:
    return {"score_scaling": score_scaling(ranked), "neighbour_counts": neighbour_counts(pe),
            "pooling": pooling(pe), "ties": ties(ranked)}
