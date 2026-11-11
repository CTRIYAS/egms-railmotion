import numpy as np
import pandas as pd
import pytest

from railmotion.calibrate import (ALL_NULL_TYPES, calibrate, make_null, null_detections,
                                  year_windows)
from railmotion.diagnose import (break_year_counts, station_vs_open, station_vs_open_blocks,
                                 timing_vs_nulls)


def _frame(n=60, seed=0, hetero=True):
    rng = np.random.default_rng(seed)
    d = pd.date_range("2020-12-01", "2025-11-30", freq="12D")
    t = (d - d[0]).days.values / 365.25
    sd = np.where(t > 2.5, 3.0, 1.0) if hetero else np.ones_like(t)
    Y = -2 * t + rng.normal(0, 1, (n, len(t))) * sd
    return pd.DataFrame(Y, index=[f"p{i}" for i in range(n)], columns=d)


def test_year_windows_merge_short_tail():
    d = pd.date_range("2020-12-01", "2025-11-30", freq="12D")
    w = year_windows(d)
    assert w[0] == 0 and w.max() == 4 and (w == 4).sum() >= 20
    short = pd.date_range("2020-12-01", "2022-01-10", freq="12D")   # 2nd window tiny
    assert year_windows(short).max() == 0


@pytest.mark.parametrize("kind", ["ar1_tv", "block_tv"])
def test_tv_nulls_keep_local_variance(kind):
    ts = _frame()
    nl = make_null(ts, kind, np.random.default_rng(1))
    from railmotion.calibrate import no_break_fit
    _, r = no_break_fit(nl)
    t = (ts.columns - ts.columns[0]).days / 365.25
    early, late = r.loc[:, t < 2].values.std(), r.loc[:, t > 3].values.std()
    assert late / early > 2                      # stationary nulls would give ~1.7 (pooled sd) or 1
    assert nl.shape == ts.shape and nl.notna().all().all()


def test_block_tv_draws_only_within_window():
    ts = _frame(n=5)
    from railmotion.calibrate import no_break_fit
    fitted, res = no_break_fit(ts)
    nl = make_null(ts, "block_tv", np.random.default_rng(3))
    e = (nl - fitted)
    rc = res.sub(res.mean(1), axis=0)
    w = year_windows(ts.columns)
    for i in range(5):
        for k in np.where(w == 1)[0]:
            assert np.isclose(rc.iloc[i, w == 1].values, e.iloc[i, k]).any()


def test_old_null_results_unchanged_by_new_kinds():
    ts = _frame(hetero=False)
    a = calibrate(ts, seed=0)
    b = calibrate(ts, seed=0, kinds=("iid", "ar1", "block"))
    assert a == b
    c = calibrate(ts, seed=0, kinds=("ar1_tv", "block_tv"))
    assert set(c["nulls"]) == {"ar1_tv", "block_tv"}


def test_null_detections_timing_and_years():
    ts = _frame(n=40)
    dets = null_detections(ts, kinds=ALL_NULL_TYPES, seed=1)
    assert set(dets) == {"real", *ALL_NULL_TYPES}
    track = pd.Series(np.where(np.arange(40) < 20, 15, 66), index=ts.index)
    tv = timing_vs_nulls(dets, track, min_flags=5)
    assert set(tv["edge_months"]) == {"15", "66"}
    for src in dets:
        for t in ("15", "66"):
            r = tv[src][t]
            assert r["n_series"] == 20 and 0 <= r["edge_share_all"] <= 1
    by = break_year_counts(dets, track)
    for src, det in dets.items():
        tot = sum(sum(by[src][t]["flagged_by_year"].values()) for t in ("15", "66"))
        assert tot == int(det.candidate.sum())


def test_station_blocks_contain_estimate_and_match_point_estimate():
    rng = np.random.default_rng(0)
    rows = []
    for s in range(100):
        p = 0.2 if 40 <= s < 50 else 0.3
        for i in range(50):
            rows.append(dict(seg_id=s, candidate=rng.random() < p))
    pe = pd.DataFrame(rows)
    st = pd.Series([("X" if 40 <= s < 50 else None) for s in range(100)], index=range(100))
    r = station_vs_open_blocks(pe, st, block_segments=(4, 10), n_boot=500)
    ind = station_vs_open(pe, st)
    assert r["estimate"] == ind["difference_station_minus_open"]["estimate"]
    for L in (4, 10):
        lo, hi = r[f"block_{L}_segments"]["ci95"]
        assert lo < r["estimate"] < hi
    # one contiguous station cluster: block intervals are wider than independent ones
    w_ind = np.diff(ind["difference_station_minus_open"]["ci95"])[0]
    assert np.diff(r["block_10_segments"]["ci95"])[0] > w_ind


def test_block_tv_dm_removes_window_means_but_keeps_variance():
    from railmotion.calibrate import no_break_fit
    rng = np.random.default_rng(0)
    d = pd.date_range("2020-12-01", "2025-11-30", freq="12D")
    t = (d - d[0]).days.values / 365.25
    step = np.where(t > 2, 6.0, 0.0)                        # year-scale level change
    ts = pd.DataFrame(-2 * t + step + rng.normal(0, 1, (30, len(t))), columns=d,
                      index=[f"p{i}" for i in range(30)])
    fitted, _ = no_break_fit(ts)
    w = year_windows(d)
    keep = make_null(ts, "block_tv", np.random.default_rng(1)) - fitted
    dm = make_null(ts, "block_tv_dm", np.random.default_rng(1)) - fitted
    m_keep = np.array([keep.loc[:, w == k].values.mean() for k in np.unique(w)])
    m_dm = np.array([dm.loc[:, w == k].values.mean() for k in np.unique(w)])
    assert np.abs(m_keep).max() > 1.0 and np.abs(m_dm).max() < 0.2   # zero in expectation
