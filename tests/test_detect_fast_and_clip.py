"""Fast detector equivalence, PELT interval handling, clip cache and error separation."""
import json
import zipfile

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import LineString

from railmotion.clip import cache_key, clip_zip, inventory, track_summary
from railmotion.corridor import make_segments
from railmotion.detect import detect_points, detect_points_fast, interval_velocity, pelt_breaks
from railmotion.io import NoPointsInBBox, load_l2b

YEAR = 365.25


def _mixed_dates():
    """EGMS-like sampling: 6-day until end-2021, then 12-day, with a 60-day gap."""
    a = pd.date_range("2020-12-03", "2021-12-23", freq="6D")
    b = pd.date_range(a[-1] + pd.Timedelta(days=12), "2025-11-25", freq="12D")
    d = a.append(b)
    gap = (d > "2023-03-01") & (d < "2023-05-01")
    return d[~gap]


def _series(dates, n, rng, brk_frac=0.0, dv=-8.0, sd=1.5):
    t = (dates - dates[0]).days.values / YEAR
    Y = -1.0 * t + 1.5 * np.sin(2 * np.pi * t) + rng.normal(0, sd, (n, len(t)))
    nb = int(n * brk_frac)
    Y[:nb] += dv * np.clip(t - 2.5, 0, None)
    return pd.DataFrame(Y, index=[f"u{i}" for i in range(n)], columns=dates)


def _assert_same(a, b):
    b = b.loc[a.index]
    assert (a.break_date - b.break_date).abs().max() < pd.Timedelta(seconds=1)
    for c in ["delta_v", "dBIC", "sigma", "v_linear", "v_before", "v_after"]:
        np.testing.assert_allclose(a[c].astype(float), b[c].astype(float), rtol=1e-8, atol=1e-8)
    assert (a.candidate == b.candidate).all()
    assert (a.n_obs == b.n_obs).all()


def test_fast_equals_original_with_breaks():
    rng = np.random.default_rng(1)
    ts = _series(_mixed_dates(), 60, rng, brk_frac=0.5)
    _assert_same(detect_points(ts), detect_points_fast(ts))


def test_fast_equals_original_with_missing_observations():
    rng = np.random.default_rng(2)
    ts = _series(_mixed_dates(), 40, rng, brk_frac=0.3)
    ts.iloc[3, 10:20] = np.nan          # one irregular series
    ts.iloc[7, ::5] = np.nan            # another pattern
    ts.iloc[11, :] = np.nan             # all missing -> skipped by both
    ts.iloc[12, 40:] = np.nan           # < 30 obs -> skipped by both
    a, b = detect_points(ts), detect_points_fast(ts)
    assert set(a.index) == set(b.index)
    assert "u11" not in b.index and "u12" not in b.index
    _assert_same(a, b)


def test_fast_equals_original_on_pooled_tracks():
    """Pooled date union across tracks (NaN for the other track's dates), as in the notebook."""
    rng = np.random.default_rng(3)
    d1 = _mixed_dates()
    d2 = d1 + pd.Timedelta(days=2)
    t1, t2 = _series(d1, 20, rng), _series(d2, 20, rng)
    t2.index = [f"v{i}" for i in range(20)]
    pooled = pd.concat([t1, t2], sort=True)
    _assert_same(detect_points(pooled), detect_points_fast(pooled))


def test_no_change_series_rarely_flagged():
    """White-noise no-change series: both detectors agree and flag few points."""
    rng = np.random.default_rng(4)
    ts = _series(_mixed_dates(), 300, rng, brk_frac=0.0)
    a, b = detect_points(ts), detect_points_fast(ts)
    _assert_same(a, b)
    assert b.candidate.mean() < 0.05


def test_fast_empty_input():
    ts = _series(_mixed_dates(), 3, np.random.default_rng(5)).iloc[:0]
    assert detect_points_fast(ts).empty


def test_interval_velocity_uses_actual_intervals():
    d = pd.DatetimeIndex(["2021-01-01", "2021-01-07", "2021-01-19", "2021-03-20"])
    y = 10.0 * (d - d[0]).days.values / YEAR      # constant 10 mm/yr
    _, v = interval_velocity(d, y)
    np.testing.assert_allclose(v, 10.0)            # equal despite 6 / 12 / 60-day steps


def test_interval_velocity_skips_missing():
    d = pd.date_range("2021-01-01", periods=6, freq="12D")
    y = 5.0 * (d - d[0]).days.values / YEAR
    y[2] = np.nan
    mid, v = interval_velocity(d, y)
    assert len(v) == 4
    np.testing.assert_allclose(v, 5.0)


def test_pelt_finds_velocity_change_on_mixed_sampling():
    """Mechanism test: a clear velocity change on 6/12-day + gap sampling is located."""
    rng = np.random.default_rng(6)
    d = _mixed_dates()
    t = (d - d[0]).days.values / YEAR
    y = -1.0 * t - 60.0 * np.clip(t - 2.5, 0, None) + rng.normal(0, 0.1, len(t))
    br = pelt_breaks(d, y)
    tb = d[0] + pd.Timedelta(days=2.5 * YEAR)
    assert any(abs((b - tb).days) < 60 for b in br)


def test_pelt_no_spurious_break_from_sampling_change():
    """Constant velocity with a 6->12-day switch and a 60-day gap: interval velocities have a
    constant mean (raw differences do not: the mean step doubles at the switch and jumps at
    the gap), so PELT should find no break."""
    rng = np.random.default_rng(8)
    d = _mixed_dates()
    y = -3.0 * (d - d[0]).days.values / YEAR + rng.normal(0, 0.5, len(d))
    assert pelt_breaks(d, y) == []


# ---------- clip cache + error separation ----------

def _write_zip(tmp, name, x0, y0, n=50, dates=None):
    dates = dates if dates is not None else pd.date_range("2020-12-03", periods=60, freq="12D")
    rng = np.random.default_rng(7)
    df = pd.DataFrame({"pid": [f"p{i}" for i in range(n)],
                       "easting": x0 + rng.uniform(0, 900, n), "northing": y0 + rng.normal(0, 30, n),
                       "los_east": -0.56})
    vals = pd.DataFrame(rng.normal(0, 1, (n, len(dates))), columns=dates.strftime("%Y%m%d"))
    csv = tmp / f"{name}.csv"
    pd.concat([df, vals], axis=1).to_csv(csv, index=False)
    z = tmp / f"{name}.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.write(csv, csv.name)
    csv.unlink()
    return z


@pytest.fixture
def segs():
    return make_segments(LineString([(4_200_000, 2_850_000), (4_201_000, 2_850_000)]), 250.0)


def test_clip_cache_reuse_and_invalidation(tmp_path, segs):
    z = _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050, 2_850_000)
    cache = tmp_path / "cache"
    s1, d1 = clip_zip(z, segs, 100.0, cache)
    s2, d2 = clip_zip(z, segs, 100.0, cache)
    assert (s1, s2) == ("clipped", "cached") and len(d1) == len(d2) > 0
    # different buffer or different route -> different key -> recomputed, never reused
    s3, _ = clip_zip(z, segs, 200.0, cache)
    assert s3 == "clipped"
    other = make_segments(LineString([(4_200_000, 2_850_100), (4_201_000, 2_850_100)]), 250.0)
    assert cache_key(other, 100.0) != cache_key(segs, 100.0)
    s4, _ = clip_zip(z, other, 100.0, cache)
    assert s4 == "clipped"
    # a replaced ZIP with the same name (different size) is not served from cache
    _write_zip(tmp_path, "EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050, 2_850_000, n=80)
    s5, d5 = clip_zip(z, segs, 100.0, cache)
    assert s5 == "clipped" and len(d5) == 80


def test_edge_burst_is_empty_not_error(tmp_path, segs):
    z = _write_zip(tmp_path, "EGMS_L2b_015_0290_IW1_VV_2020_2025_1", 4_250_000, 2_900_000)
    status, df = clip_zip(z, segs, 100.0, tmp_path / "cache")
    assert status == "empty" and df.empty


def test_real_errors_are_not_swallowed(tmp_path, segs):
    bad = tmp_path / "EGMS_L2b_015_0300_IW1_VV_2020_2025_1.zip"
    with zipfile.ZipFile(bad, "w") as zf:
        zf.writestr("EGMS_L2b_015_0300_IW1_VV_2020_2025_1.csv", "pid,foo\n1,2\n")  # no easting column
    with pytest.raises(Exception) as e:
        clip_zip(bad, segs, 100.0, tmp_path / "cache")
    assert not isinstance(e.value, NoPointsInBBox)


def test_load_raises_specific_exception(tmp_path):
    z = _write_zip(tmp_path, "EGMS_L2b_015_0291_IW1_VV_2020_2025_1", 4_250_000, 2_900_000)
    zipfile.ZipFile(z).extractall(tmp_path)
    with pytest.raises(NoPointsInBBox):
        load_l2b([tmp_path / f"{z.stem}.csv"], bbox_3035=(0, 0, 1, 1))


def test_inventory_and_track_summary(tmp_path, segs):
    cache = tmp_path / "cache"
    for name, x in [("EGMS_L2b_015_0287_IW1_VV_2020_2025_1", 4_200_050),
                    ("EGMS_L2b_015_0288_IW1_VV_2020_2025_1", 4_200_100),
                    ("EGMS_L2b_015_0290_IW1_VV_2020_2025_1", 4_260_000)]:
        clip_zip(_write_zip(tmp_path, name, x, 2_850_000), segs, 100.0, cache)
    zips = sorted(tmp_path.glob("*.zip"))
    inv = inventory(cache, segs, 100.0, zips)
    assert len(inv) == 3 and (inv.points > 0).sum() == 2
    clip_zip(_write_zip(tmp_path, "EGMS_L2b_088_0289_IW3_VV_2020_2025_1", 4_270_000, 2_850_000),
             segs, 100.0, cache)                      # a track whose only ZIP misses the corridor
    inv = inventory(cache, segs, 100.0, sorted(tmp_path.glob("*.zip")))
    ts = track_summary(inv).set_index("track")
    assert ts.loc[15, "files_in_corridor"] == 2 and ts.loc[15, "files_empty"] == 1
    assert ts.loc[15, "points"] == inv.points.sum()
    assert ts.loc[88, "files_in_corridor"] == 0 and ts.loc[88, "files_empty"] == 1
