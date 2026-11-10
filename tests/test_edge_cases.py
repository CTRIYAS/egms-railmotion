"""Edge cases: stale inventory entries, segmentation-aware cache key, all-missing PELT input,
zero-candidate reporting."""
import json

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString

from railmotion.clip import cache_key, clip_zip, inventory, track_summary
from railmotion.corridor import make_segments
from railmotion.detect import detect_points_fast, interval_velocity, pelt_breaks
from railmotion.evidence import CAND_COLS, point_evidence, rank, segment_table
from railmotion.feasibility import buffer_sensitivity, phase1_report

from test_detect_fast_and_clip import _write_zip

LINE = LineString([(4_200_000, 2_850_000), (4_201_000, 2_850_000)])


# ---------- 1. stale inventory entries ----------

def test_inventory_ignores_cache_files_of_removed_zips(tmp_path):
    segs = make_segments(LINE, 250.0)
    cache = tmp_path / "cache"
    keep = _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050, 2_850_000)
    gone = _write_zip(tmp_path, "EGMS_L2b_015_0288_IW1_VV_2020_2025_1", 4_200_100, 2_850_000)
    clip_zip(keep, segs, 100.0, cache)
    clip_zip(gone, segs, 100.0, cache)
    gone.unlink()                                   # ZIP removed from the input set
    inv = inventory(cache, segs, 100.0, [keep])
    assert list(inv.file) == [keep.stem]


def test_inventory_rejects_replaced_zip(tmp_path):
    segs = make_segments(LINE, 250.0)
    cache = tmp_path / "cache"
    z = _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050, 2_850_000)
    clip_zip(z, segs, 100.0, cache)
    _write_zip(tmp_path, z.stem, 4_200_050, 2_850_000, n=80)   # same name, new content/size
    with pytest.raises(RuntimeError, match="stale"):
        inventory(cache, segs, 100.0, [z])


def test_inventory_rejects_unclipped_zip(tmp_path):
    segs = make_segments(LINE, 250.0)
    z = _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050, 2_850_000)
    with pytest.raises(FileNotFoundError):
        inventory(tmp_path / "cache", segs, 100.0, [z])


def test_track_summary_empty_inventory():
    assert track_summary(pd.DataFrame()).empty


# ---------- 2. cache key follows segmentation, not just the line ----------

def test_cache_key_changes_with_segment_length_and_ids():
    a = make_segments(LINE, 250.0)
    b = make_segments(LINE, 200.0)                      # same line, different segmentation
    c = a.copy(); c["seg_id"] = c["seg_id"] + 100       # same geometry, renumbered
    assert a.geometry.union_all().equals(b.geometry.union_all())
    keys = {cache_key(a, 100.0), cache_key(b, 100.0), cache_key(c, 100.0)}
    assert len(keys) == 3
    assert cache_key(a, 100.0) == cache_key(make_segments(LINE, 250.0), 100.0)  # deterministic


def test_resegmentation_reclips_with_new_seg_ids(tmp_path):
    cache = tmp_path / "cache"
    z = _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_000, 2_850_000)
    s250, s200 = make_segments(LINE, 250.0), make_segments(LINE, 200.0)
    _, d250 = clip_zip(z, s250, 100.0, cache)
    status, d200 = clip_zip(z, s200, 100.0, cache)
    assert status == "clipped"
    assert d250.seg_id.max() <= 3 and d200.seg_id.max() == 4   # 4 vs 5 segments
    assert set(d200.seg_id) <= set(s200.seg_id)


# ---------- 3. PELT with all-missing / degenerate input ----------

def test_interval_velocity_all_missing_and_single():
    d = pd.date_range("2021-01-01", periods=10, freq="12D")
    mid, v = interval_velocity(d, np.full(10, np.nan))
    assert len(mid) == 0 and len(v) == 0
    y = np.full(10, np.nan); y[3] = 1.0
    assert len(interval_velocity(d, y)[1]) == 0


def test_pelt_all_missing_returns_empty():
    d = pd.date_range("2021-01-01", periods=100, freq="12D")
    assert pelt_breaks(d, np.full(100, np.nan)) == []
    y = np.full(100, np.nan); y[:20] = np.arange(20.0)
    assert pelt_breaks(d, y) == []                       # too few intervals for min_size


# ---------- 4. zero-candidate reporting ----------

def _no_candidate_case():
    rng = np.random.default_rng(11)
    segs = make_segments(LINE, 250.0)
    dates = pd.date_range("2020-12-03", periods=150, freq="12D")
    n = 40
    x = 4_200_000 + rng.uniform(0, 1000, n)
    meta = pd.DataFrame({"easting": x, "northing": 2_850_000 + rng.normal(0, 20, n),
                         "orbit": np.where(np.arange(n) % 2, "ASC", "DSC"),
                         "track": np.where(np.arange(n) % 2, 15, 66),
                         "seg_id": np.minimum((x - 4_200_000) // 250, 3).astype(int),
                         "dist_m": 10.0}, index=[f"u{i}" for i in range(n)])
    ts = pd.DataFrame(rng.normal(0, 0.5, (n, len(dates))), index=meta.index, columns=dates)
    det = detect_points_fast(ts, min_dv=1e6)              # impossible threshold -> 0 candidates
    pe = point_evidence(meta, det)
    seg = segment_table(pe).reindex(segs.seg_id).fillna({"n_points": 0, "n_cand": 0})
    return pe, seg, meta, ts, segs


def test_segment_table_and_rank_with_zero_candidates():
    pe, seg, *_ = _no_candidate_case()
    assert pe.candidate.sum() == 0
    for col in CAND_COLS:
        assert col in seg.columns and seg[col].isna().all()
    r = rank(seg.dropna(subset=["max_strength"]))
    assert r.empty and {"rank_A", "rank_B", "score_A", "score_B"} <= set(r.columns)


def test_phase1_report_with_zero_candidates():
    pe, seg, pts, ts, segs = _no_candidate_case()
    inv = pd.DataFrame({"file": ["EGMS_L2b_015_0287_IW1_VV_2020_2025_1"], "track": [15],
                        "burst": [287], "swath": ["IW1"], "orbit": ["ASC"], "points": [40],
                        "first": ["20201203"], "last": ["20251125"], "epochs": [150]})
    pts_s = pts.assign(dist_m=10.0)
    sens = buffer_sensitivity(pts_s, len(segs), (100.0, 200.0))
    rep, ranked = phase1_report(pe, seg, pts, ts, segs, inv, track_summary(inv), sens,
                                {"length_km": 1.0, "expected_km": (60, 85), "length_ok": False},
                                "test")
    dd = rep["detector_diagnostics"]
    assert dd["candidates_total"] == 0 and dd["segments_with_candidates"] == 0
    assert dd["rank_A_vs_B_spearman"] is None and dd["rank_A_B_top25_overlap"] is None
    assert dd["nb_agree_median_candidates"] is None and dd["cand_break_at_start_edge_share"] is None
    assert rep["decision"] == "NO-GO" and ranked.empty
    json.dumps(rep, allow_nan=False)                    # strictly valid JSON (no NaN)
