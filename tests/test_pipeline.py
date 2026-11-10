"""End-to-end smoke test on synthetic EGMS-format files (no real data needed)."""
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import LineString, Point

from railmotion.io import load_l2b
from railmotion.detect import detect_points, fit_one_break
from railmotion.corridor import make_segments, assign_points, route_centerline, validate_centerline, CRS
from railmotion.config import KARLSRUHE_OFFENBURG as KO
from railmotion.feasibility import buffer_sensitivity
from railmotion.evidence import point_evidence, segment_table, rank
from railmotion.feasibility import coverage_report

rng = np.random.default_rng(0)
DATES = pd.date_range("2020-01-05", "2024-12-28", freq="6D")
X0, Y0 = 4_200_000.0, 2_850_000.0  # roughly Upper Rhine in EPSG:3035


def fake_file(tmp, track, los_east, n=600, break_zone=(2000, 3000)):
    t = (DATES - DATES[0]).days.values / 365.25
    x = X0 + rng.uniform(0, 10_000, n)
    y = Y0 + rng.normal(0, 80, n)
    rows = []
    for i in range(n):
        d = -1.0 * t + 1.5 * np.sin(2 * np.pi * t) + rng.normal(0, 1.5, len(t))
        if break_zone[0] < x[i] - X0 < break_zone[1]:
            tb = 2.5
            d += -8.0 * np.clip(t - tb, 0, None)
        rows.append(d)
    df = pd.DataFrame(np.array(rows), columns=[d.strftime("%Y%m%d") for d in DATES])
    meta = pd.DataFrame({"pid": [f"p{track}_{i}" for i in range(n)], "easting": x, "northing": y,
                         "los_east": los_east, "rmse": 1.5})
    out = pd.concat([meta, df], axis=1)
    p = tmp / f"EGMS_L2b_{track:03d}_0300_IW2_VV_2020_2024_1.csv"
    out.to_csv(p, index=False)
    return p


def test_single_break_recovered():
    t = (DATES - DATES[0]).days.values / 365.25
    y = -1 * t + -6 * np.clip(t - 3.0, 0, None) + rng.normal(0, 1.0, len(t))
    r = fit_one_break(DATES, y)
    assert r["dBIC"] > 10
    assert abs(r["delta_v"] + 6) < 1.0
    assert abs((r["break_date"] - (DATES[0] + pd.Timedelta(days=3 * 365.25))).days) < 60


def test_pipeline(tmp_path):
    files = [fake_file(tmp_path, 15, -0.6), fake_file(tmp_path, 117, -0.6),
             fake_file(tmp_path, 66, 0.6), fake_file(tmp_path, 139, 0.6)]
    meta, ts = load_l2b(files)
    assert set(meta.orbit) == {"ASC", "DSC"}
    line = LineString([(X0, Y0), (X0 + 10_000, Y0)])
    segs = make_segments(line)
    pts = assign_points(meta, segs, buffer_m=200)
    sens = buffer_sensitivity(pts, len(segs), (100, 200))
    assert sens.points.iloc[0] < sens.points.iloc[1]
    pts = pts[pts.dist_m <= 100]
    det = detect_points(ts.loc[pts.index])
    pe = point_evidence(pts, det)
    seg = segment_table(pe)
    ranked = rank(seg)
    rep = coverage_report(pe, len(segs), seg)
    # break zone 2000-3000 m = segments 8..11 should rank on top
    top = ranked.head(4).index.tolist()
    assert all(8 <= s <= 11 for s in top), top
    assert rep["asc_tracks"] == 2 and rep["dsc_tracks"] == 2


def test_route_picks_station_to_station_track():
    """Two parallel tracks + a long branch: route must run station to station only."""
    st = gpd.GeoSeries([Point(KO.start_lonlat), Point(KO.end_lonlat)], crs="EPSG:4326").to_crs(CRS)
    a, b = (st[0].x, st[0].y), (st[1].x, st[1].y)
    main = LineString([a, ((a[0]+b[0])/2, (a[1]+b[1])/2), b])
    parallel = LineString([a, ((a[0]+b[0])/2 + 15, (a[1]+b[1])/2), b])
    branch = LineString([((a[0]+b[0])/2, (a[1]+b[1])/2), (a[0] + 40_000, a[1])])
    rail = gpd.GeoDataFrame(geometry=[main, parallel, branch], crs=CRS)
    line = route_centerline(rail, KO.start_lonlat, KO.end_lonlat)
    v = validate_centerline(line, KO.expected_km)
    assert abs(line.length - main.length) < 50
    assert v["length_ok"], v
