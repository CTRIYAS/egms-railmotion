import numpy as np
import pandas as pd

from railmotion.calibrate import calibrate, lag1_autocorr, make_null, no_break_fit

YEAR = 365.25


def _ts(n=200, phi=0.0, sd=1.5, seed=0, brk=0.0):
    rng = np.random.default_rng(seed)
    d = pd.date_range("2020-12-03", periods=150, freq="12D")
    t = (d - d[0]).days.values / YEAR
    e = np.zeros((n, len(t)))
    e[:, 0] = rng.normal(0, sd, n)
    for k in range(1, len(t)):
        e[:, k] = phi * e[:, k - 1] + rng.normal(0, sd * np.sqrt(1 - phi ** 2), n)
    Y = 2.0 - 1.0 * t + 1.5 * np.sin(2 * np.pi * t) + e + brk * np.clip(t - 2.5, 0, None)
    return pd.DataFrame(Y, index=[f"u{i}" for i in range(n)], columns=d)


def test_no_break_fit_recovers_noise_free_model():
    ts = _ts(n=5, sd=1e-9)
    fitted, res = no_break_fit(ts)
    assert np.nanmax(np.abs(res.values)) < 1e-6


def test_lag1_autocorr_estimates_phi():
    _, res = no_break_fit(_ts(n=300, phi=0.7))
    assert abs(lag1_autocorr(res).median() - 0.7) < 0.08


def test_null_preserves_shape_and_missing_pattern():
    ts = _ts(n=20)
    ts.iloc[3, 10:20] = np.nan
    for kind in ("iid", "ar1", "block"):
        nl = make_null(ts, kind, np.random.default_rng(1))
        assert nl.shape == ts.shape
        assert (nl.isna().values == ts.isna().values).all()


def test_null_removes_injected_break():
    """A strong real break must not survive into the null series."""
    ts = _ts(n=300, brk=-15.0)
    res = calibrate(ts, seed=0)
    assert res["real_flag_rate"]["10"] > 0.9
    assert res["nulls"]["iid"]["far"]["10"] < 0.10


def test_iid_far_low_and_autocorrelation_raises_far():
    white = calibrate(_ts(n=400, phi=0.0, seed=2), seed=0)
    red = calibrate(_ts(n=400, phi=0.8, seed=3), seed=0)
    assert white["nulls"]["iid"]["far"]["10"] < 0.05
    assert red["nulls"]["ar1"]["far"]["10"] > white["nulls"]["ar1"]["far"]["10"]
    assert red["residual_lag1_q10_q50_q90"][1] > 0.6


def test_calibrate_deterministic():
    ts = _ts(n=50, phi=0.5)
    assert calibrate(ts, seed=7) == calibrate(ts, seed=7)


def test_grouped_equals_pooled_detection():
    """Per-track processing gives the same detector output as the pooled NaN-padded frame."""
    from railmotion.calibrate import epoch_groups
    from railmotion.detect import detect_points_fast
    a = _ts(n=30, seed=4)
    b = _ts(n=30, seed=5)
    b.columns = b.columns + pd.Timedelta(days=5)          # second track, shifted epochs
    b.index = [f"v{i}" for i in range(30)]
    pooled = pd.concat([a, b], sort=True)
    whole = detect_points_fast(pooled)
    parts = pd.concat([detect_points_fast(g) for g in epoch_groups(pooled)]).loc[whole.index]
    assert len(list(epoch_groups(pooled))) == 2
    assert (whole.break_date - parts.break_date).abs().max() < pd.Timedelta(seconds=1)
    for c in ["delta_v", "dBIC", "sigma", "v_linear"]:
        np.testing.assert_allclose(whole[c].astype(float), parts[c].astype(float), rtol=1e-7, atol=1e-7)


def test_calibrate_on_pooled_input():
    a = _ts(n=40, seed=6)
    b = _ts(n=40, seed=7)
    b.columns = b.columns + pd.Timedelta(days=5)
    b.index = [f"v{i}" for i in range(40)]
    res = calibrate(pd.concat([a, b], sort=True), seed=0)
    assert res["n_series"] == 80 and res["n_epoch_groups"] == 2
