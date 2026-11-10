"""Detectors must not depend on the column order of the time-series frame.

Regression test for the Phase 1 bug: pd.concat of clips from several bursts appended
dates out of order, which shifted break dates and changed candidate flags."""
import numpy as np
import pandas as pd
import pytest

from railmotion.calibrate import calibrate, no_break_fit
from railmotion.detect import (chronological, detect_points, detect_points_fast,
                               fit_one_break, interval_velocity)


def _two_track_frame(seed=0):
    rng = np.random.default_rng(seed)
    d1 = pd.date_range("2020-12-01", periods=150, freq="12D")
    d2 = d1 + pd.Timedelta(days=5)              # second track: disjoint dates
    rows = {}
    for i in range(40):
        dates = d1 if i < 20 else d2
        t = (dates - dates[0]).days.values / 365.25
        tb = 2.5
        y = -2 * t - 8 * np.clip(t - tb, 0, None) * (i % 2) + rng.normal(0, 1.5, len(t))
        rows[f"p{i}"] = pd.Series(y, index=dates)
    return pd.DataFrame(rows).T.sort_index(axis=1)


def _shuffle_cols(ts, seed=1):
    return ts.iloc[:, np.random.default_rng(seed).permutation(ts.shape[1])]


def test_chronological_sorts_and_rejects_duplicates():
    ts = _two_track_frame()
    sh = _shuffle_cols(ts)
    assert not sh.columns.is_monotonic_increasing
    assert chronological(sh).columns.equals(ts.columns)
    dup = pd.concat([ts.iloc[:, :3], ts.iloc[:, :1]], axis=1)
    with pytest.raises(ValueError):
        chronological(dup)


@pytest.mark.parametrize("fn", [detect_points, detect_points_fast])
def test_detectors_invariant_to_column_order(fn):
    ts = _two_track_frame()
    a, b = fn(ts), fn(_shuffle_cols(ts))
    pd.testing.assert_frame_equal(a, b.loc[a.index])


def test_concat_order_like_phase1_is_handled():
    ts = _two_track_frame()
    # exactly what the notebook did: track-2 file first, then track-1 file
    t2 = ts.loc[[f"p{i}" for i in range(20, 40)]].dropna(axis=1, how="all")
    t1 = ts.loc[[f"p{i}" for i in range(20)]].dropna(axis=1, how="all")
    # clips store dates as 'YYYYMMDD' strings; concat does not sort string columns
    t2.columns, t1.columns = t2.columns.strftime("%Y%m%d"), t1.columns.strftime("%Y%m%d")
    cat = pd.concat([t2, t1])
    cat.columns = pd.to_datetime(cat.columns, format="%Y%m%d")
    assert not cat.columns.is_monotonic_increasing
    pd.testing.assert_frame_equal(detect_points_fast(ts), detect_points_fast(cat).loc[ts.index])


def test_single_series_functions_invariant():
    ts = _two_track_frame().iloc[0].dropna()
    o = np.random.default_rng(2).permutation(len(ts))
    r1 = fit_one_break(ts.index, ts.values)
    r2 = fit_one_break(ts.index[o], ts.values[o])
    assert r1.pop("break_date") == r2.pop("break_date")
    assert r1 == pytest.approx(r2)
    m1, v1 = interval_velocity(ts.index, ts.values)
    m2, v2 = interval_velocity(ts.index[o], ts.values[o])
    assert m1.equals(m2) and np.allclose(v1, v2)


def test_calibration_invariant_to_column_order():
    ts = _two_track_frame()
    a, b = calibrate(ts, seed=3), calibrate(_shuffle_cols(ts), seed=3)
    assert a == b
    f1, _ = no_break_fit(ts)
    f2, _ = no_break_fit(_shuffle_cols(ts))
    pd.testing.assert_frame_equal(f1, f2.loc[:, f1.columns])


def test_make_null_labels_follow_dates_with_shuffled_columns():
    from railmotion.calibrate import make_null
    ts = _two_track_frame().iloc[:20].dropna(axis=1, how="all")   # one track
    sh = _shuffle_cols(ts)
    a = make_null(ts, "block", np.random.default_rng(5))
    b = make_null(sh, "block", np.random.default_rng(5))
    assert list(b.columns) == list(sh.columns)                    # caller's order kept
    pd.testing.assert_frame_equal(a, b.loc[:, a.columns])         # same value at each date


def test_calibrate_reports_counts_consistent_with_rates():
    ts = _two_track_frame()
    out = calibrate(ts, seed=1)
    n = out["n_series"]
    for th, c in out["real_flag_count"].items():
        assert round(c / n, 4) == out["real_flag_rate"][th]
    for kind, d in out["nulls"].items():
        for th, c in d["flag_count"].items():
            assert round(c / d["n_series"], 4) == d["far"][th]
