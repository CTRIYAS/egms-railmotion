import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point

from railmotion.corridor import make_segments
from railmotion.diagnose import (break_months, calendar_months, coincidence, run_all,
                                 spatial_extent, station_segments, station_vs_open, timing)


def _pe(seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    days = pd.date_range("2021-06-01", "2025-05-31", freq="D")
    for tr, orb in ((15, "ASC"), (66, "DSC")):
        for i in range(400):
            seg = i % 20
            cand = i % 4 == 0
            if tr == 15 and cand and i % 8 == 0:          # spike: track 15 candidates in 2023-03
                bd = pd.Timestamp("2023-03-10")
            else:
                bd = days[rng.integers(len(days))]
            rows.append(dict(uid=f"{tr}_{i}", track=tr, orbit=orb, seg_id=seg, candidate=cand, break_date=bd))
    return pd.DataFrame(rows).set_index("uid")


def _segs():
    return make_segments(LineString([(0, 0), (5000, 0)]), 250.0)


def test_timing_finds_spike_and_counts():
    pe = _pe()
    t = timing(pe)
    top = t["15"]["candidates"]["top"][0]
    assert top["month"] == "2023-03" and top["count"] >= 50
    assert t["15"]["candidates"]["n"] == int(pe[(pe.track == 15) & pe.candidate].shape[0])
    assert t["15"]["candidates"]["concentration_ratio"] > 10
    assert t["66"]["candidates"]["concentration_ratio"] < 5            # no spike in track 66
    bm = break_months(pe)
    assert bm.candidates.sum() == pe.candidate.sum() and bm.non_candidates.sum() == (~pe.candidate).sum()


def test_coincidence_and_extent():
    pe = _pe()
    t = timing(pe)
    co = coincidence(pe, t)
    first = co["15"][0]
    assert first["month"] == "2023-03" and first["other_tracks"]["66"]["same_orbit"] is False
    assert first["other_tracks"]["66"]["share"] < 0.1
    ext = spatial_extent(pe, t, _segs())
    assert ext["15"]["segments_with_track"] == 20 and 0 < ext["15"]["share_of_segments"] <= 1


def test_calendar_months_sum_to_one():
    cm = calendar_months(_pe())
    for v in cm.values():
        assert abs(sum(v["candidates"]) - 1) < 1e-3 and abs(sum(v["non_candidates"]) - 1) < 1e-3


def test_station_classes_and_bootstrap():
    segs = _segs()
    st = gpd.GeoDataFrame({"name": ["Near", "Far"], "kind": ["station", "halt"]},
                          geometry=[Point(1000, 50), Point(3000, 900)], crs=segs.crs)
    cls = station_segments(segs, st)
    near = cls[cls.notna()]
    assert set(near) == {"Near"}                     # the far node (900 m off the line) is ignored
    assert set(near.index) == {s for s in segs.seg_id if abs(segs.chainage_m[s] + 125 - 1000) <= 500}
    pe = _pe()
    r = station_vs_open(pe, cls)
    assert r["station"]["segments"] + r["open_line"]["segments"] == 20
    assert r["station"]["points"] + r["open_line"]["points"] == len(pe)
    lo, hi = r["difference_station_minus_open"]["ci95"]
    assert lo <= r["difference_station_minus_open"]["estimate"] <= hi


def test_run_all_no_stations_and_no_candidates():
    segs = _segs()
    empty = gpd.GeoDataFrame({"name": [], "kind": []}, geometry=[], crs=segs.crs)
    pe = _pe().assign(candidate=False)
    rep, bm = run_all(pe, segs, empty)
    assert rep["D1_timing"]["15"]["candidates"]["n"] == 0
    assert rep["D3_spatial_extent"]["15"] is None
    assert rep["D5_station_vs_open"]["station"]["segments"] == 0
