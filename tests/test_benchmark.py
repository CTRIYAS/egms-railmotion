import numpy as np
import pandas as pd

from railmotion.benchmark import inject, run_benchmark, sample_series


def _frame(n=30, seed=0):
    rng = np.random.default_rng(seed)
    d = pd.date_range("2020-12-01", "2025-11-30", freq="12D")
    t = (d - d[0]).days.values / 365.25
    return pd.DataFrame(-2 * t + rng.normal(0, 1.0, (n, len(t))), index=[f"p{i}" for i in range(n)], columns=d)


def test_inject_adds_hinge_at_reported_date():
    base = _frame(n=3)
    out, tb = inject(base, 10.0, np.random.default_rng(0))
    d = base.columns
    for uid in base.index:
        diff = (out.loc[uid] - base.loc[uid]).values
        t = (d - d[0]).days.values / 365.25
        tbt = (tb[uid] - d[0]).total_seconds() / 86400 / 365.25
        assert 0.5 <= tbt <= t[-1] - 0.5
        assert np.allclose(np.abs(diff), 10.0 * np.clip(t - tbt, 0, None), atol=1e-6)


def test_sample_series_per_track():
    ts = _frame(n=30)
    track = pd.Series([15] * 10 + [66] * 20, index=ts.index)
    s = sample_series(ts, track, 5, seed=1)
    assert len(s) == 10 and track[s.index].value_counts().to_dict() == {15: 5, 66: 5}


def test_run_benchmark_detects_large_breaks_and_counts_are_consistent():
    ts = _frame(n=40)
    track = pd.Series([15] * 20 + [66] * 20, index=ts.index)
    r = run_benchmark(ts, track, n_per_track=20, dvs=(10.0,), bases=("block",), seed=2)
    nb, big = r["results"]["block"]["no_break"], r["results"]["block"]["dv_10"]
    assert nb["n_series"] == 40 and big["n_series"] == 40
    assert big["bic_dbic10"]["detection_rate"] > 0.8 > nb["bic_dbic10"]["flag_rate"]
    for k in ("bic_dbic10", "bic_dbic30", "pelt"):
        assert big[k]["detected"] <= big[k]["flagged"] or k == "pelt"
        assert round(big[k]["flagged"] / 40, 4) == big[k]["flag_rate"]


def test_date_error_is_not_truncated_at_tolerance_boundary():
    from railmotion.benchmark import _score
    idx = ["a", "b"]
    true = pd.Series([pd.Timestamp("2022-01-01")] * 2, index=idx)
    det = pd.DataFrame({"break_date": [pd.Timestamp("2022-01-01") + pd.Timedelta(days=90.9),
                                       pd.Timestamp("2022-01-01") + pd.Timedelta(days=89.9)],
                        "candidate": [True, True], "dBIC": [50.0, 50.0], "delta_v": [5.0, 5.0]}, index=idx)
    pelt = {"a": [true["a"] + pd.Timedelta(days=90.9)], "b": [true["b"] - pd.Timedelta(days=89.9)]}
    r = _score(det, pelt, true, tol_days=90, dbic_hi=30)
    assert r["bic_dbic10"]["detected"] == 1 and r["pelt"]["detected"] == 1
