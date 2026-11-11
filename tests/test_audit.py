import numpy as np
import pandas as pd

from railmotion.audit import audit
from railmotion.evidence import _agree, point_evidence, rank, segment_table


def test_agree_denominator_self_and_window():
    xy = np.array([[0, 0], [10, 0], [20, 0], [500, 0]], float)
    d = np.array(["2022-01-01", "2022-03-02", "2022-03-03", "2022-01-01"], dtype="datetime64[D]")
    cand = np.array([True, True, False, True])
    s, n = _agree(xy, d, xy, d, cand, radius=50, days=60, exclude_self=True)
    # point 0: neighbours 1 (cand, 60 d -> inclusive) and 2 (not cand) -> 1/2; self excluded
    assert n[0] == 2 and s[0] == 0.5
    # point 3: no neighbours -> NaN, count 0
    assert n[3] == 0 and np.isnan(s[3])
    # without self-exclusion point 0 counts itself (cand, 0 d)
    s2, n2 = _agree(xy, d, xy, d, cand, radius=50, days=60)
    assert n2[0] == 3 and np.isclose(s2[0], 2 / 3)


def _pe(seed=0):
    rng = np.random.default_rng(seed)
    n = 400
    meta = pd.DataFrame({"easting": rng.uniform(0, 2000, n), "northing": rng.uniform(0, 50, n),
                         "orbit": np.where(np.arange(n) % 2, "ASC", "DSC"),
                         "track": np.select([np.arange(n) % 4 == 0, np.arange(n) % 4 == 1, np.arange(n) % 4 == 2],
                                            [66, 15, 139], 88),
                         "seg_id": (rng.uniform(0, 2000, n) // 250).astype(int)},
                        index=[f"u{i}" for i in range(n)])
    det = pd.DataFrame({"candidate": rng.random(n) < 0.3, "strength": rng.uniform(1, 10, n),
                        "delta_v": rng.normal(0, 5, n),
                        "break_date": pd.Timestamp("2022-01-01") + pd.to_timedelta(rng.integers(0, 900, n), "D")},
                       index=meta.index)
    return point_evidence(meta, det)


def test_audit_runs_and_recomputes_score_b():
    pe = _pe()
    ranked = rank(segment_table(pe))
    a = audit(pe, ranked)
    assert a["score_scaling"]["check_recomputed_score_B_matches"]
    sh = a["score_scaling"]["share_of_evidence_variance"]
    assert abs(sum(sh.values()) - 1) < 1e-3
    o = a["pooling"]["ASC"]["other_track_share_of_neighbours"]
    assert 0 <= o["q50"] <= 1
    assert a["ties"]["segments"] == len(ranked)


def test_rank_v2_uses_percentiles_for_all_evidence_terms():
    pe = _pe()
    seg = segment_table(pe)
    r1, r2 = rank(seg, "v1"), rank(seg, "v2")
    pct = lambda x: x.rank(pct=True).fillna(0)
    s = seg.copy()
    evid = (pct(s.cand_share) + pct(s.nb_agree) + pct(s.geo_agree)) / 3
    exp = pct(s.max_strength.fillna(0)) * (0.5 + 0.5 * evid)
    assert np.allclose(r2.score_B.loc[exp.index], exp)
    assert np.allclose(r1.score_A, r2.score_A.loc[r1.index])       # Rank A unchanged
    import pytest
    with pytest.raises(ValueError):
        rank(seg, "v3")
