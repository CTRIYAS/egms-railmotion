"""Railway corridor: fetch tracks from OSM, route a single centreline between two stations,
cut it into segments, and assign EGMS points."""
from __future__ import annotations

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point
from shapely.ops import substring

CRS = "EPSG:3035"  # EGMS projection

# German OSM tags DB Streckennummern as route=tracks (current) or route=railway (legacy)
# relations, and often also as railway:ref on the ways themselves - take the union.
OVERPASS_REF = """
[out:json][timeout:180];
(
  relation["route"~"^(tracks|railway)$"]["ref"="{ref}"]({s},{w},{n},{e});
  way(r)["railway"="rail"]({s},{w},{n},{e});
  way["railway"="rail"]["railway:ref"="{ref}"]({s},{w},{n},{e});
);
way._;
out geom;
"""
OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
)
OVERPASS_MAIN = """
[out:json][timeout:180];
way["railway"="rail"]["usage"="main"]({s},{w},{n},{e});
out geom;
"""


def fetch_osm_rail(bbox_wgs84, ref: str | None = "4000") -> gpd.GeoDataFrame:
    """bbox_wgs84 = (west, south, east, north). ref=None -> all main-line tracks."""
    import requests

    w, s, e, n = bbox_wgs84
    q = (OVERPASS_REF.format(ref=ref, s=s, w=w, n=n, e=e) if ref
         else OVERPASS_MAIN.format(s=s, w=w, n=n, e=e))
    headers = {"User-Agent": "egms-railmotion/0.1 (github.com/CTRIYAS/egms-railmotion)"}
    last = None
    for url in OVERPASS_URLS:  # public instances throttle; fall through to mirrors
        try:
            r = requests.post(url, data={"data": q}, headers=headers, timeout=240)
            r.raise_for_status()
            elements = r.json()["elements"]
            break
        except Exception as exc:  # noqa: BLE001
            last = exc
    else:
        raise RuntimeError(f"All Overpass endpoints failed: {last}")
    rows = {el["id"]: LineString([(p["lon"], p["lat"]) for p in el["geometry"]])
            for el in elements if el["type"] == "way" and len(el.get("geometry", [])) > 1}
    rows = list(rows.items())
    if not rows:
        raise ValueError("No rail ways returned - check ref / bbox")
    ids, geoms = zip(*rows)
    return gpd.GeoDataFrame({"osm_id": ids}, geometry=list(geoms), crs="EPSG:4326").to_crs(CRS)


GEOFABRIK_BW = "https://download.geofabrik.de/europe/germany/baden-wuerttemberg/"


def fetch_osm_rail_pbf(regions=("karlsruhe-regbez", "freiburg-regbez"), ref="4000",
                       cache_dir="/content") -> gpd.GeoDataFrame:
    """Offline alternative to Overpass (public instances are often saturated):
    download Geofabrik extracts and keep railway=rail ways that are members of a
    route=tracks|railway relation with this ref, or carry railway:ref=ref."""
    import os
    import subprocess

    import osmium

    files = []
    for r in regions:
        f = os.path.join(cache_dir, f"{r}.osm.pbf")
        if not os.path.exists(f):
            subprocess.run(["wget", "-q", "-O", f, f"{GEOFABRIK_BW}{r}-latest.osm.pbf"], check=True)
        files.append(f)

    class _Rel(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.ids = set()

        def relation(self, rel):
            if rel.tags.get("ref") == ref and rel.tags.get("route") in ("tracks", "railway"):
                self.ids |= {m.ref for m in rel.members if m.type == "w"}

    class _Ways(osmium.SimpleHandler):
        def __init__(self, ids):
            super().__init__()
            self.ids, self.rows = ids, {}

        def way(self, w):
            if w.tags.get("railway") != "rail":
                return
            if w.id in self.ids or w.tags.get("railway:ref") == ref:
                try:
                    self.rows[w.id] = LineString([(n.lon, n.lat) for n in w.nodes])
                except Exception:  # noqa: BLE001  (way with missing node locations)
                    pass

    ids = set()
    for f in files:
        h = _Rel()
        h.apply_file(f)
        ids |= h.ids
    rows = {}
    for f in files:
        h = _Ways(ids)
        h.apply_file(f, locations=True)
        rows.update(h.rows)
    if not rows:
        raise ValueError("No rail ways found - check ref / regions")
    return gpd.GeoDataFrame({"osm_id": list(rows)}, geometry=list(rows.values()),
                            crs="EPSG:4326").to_crs(CRS)


def fetch_osm_stations_pbf(regions=("karlsruhe-regbez", "freiburg-regbez"),
                           cache_dir="/content") -> gpd.GeoDataFrame:
    """Railway station/halt nodes (railway=station|halt) from the cached Geofabrik extracts
    used for the route (call fetch_osm_rail_pbf first to download them)."""
    import os

    import osmium

    class _St(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.rows = {}

        def node(self, n):
            if n.tags.get("railway") in ("station", "halt") and n.location.valid():
                self.rows[n.id] = (n.tags.get("name", ""), n.tags.get("railway"), n.location.lon, n.location.lat)

    h = _St()
    for r in regions:
        h.apply_file(os.path.join(cache_dir, f"{r}.osm.pbf"))
    if not h.rows:
        return gpd.GeoDataFrame({"osm_id": [], "name": [], "kind": []}, geometry=[], crs=CRS)
    ids, vals = zip(*h.rows.items())
    names, kinds, lon, lat = zip(*vals)
    return gpd.GeoDataFrame({"osm_id": ids, "name": names, "kind": kinds},
                            geometry=gpd.points_from_xy(lon, lat), crs="EPSG:4326").to_crs(CRS)


def _graph(rail: gpd.GeoDataFrame, snap=1.0) -> nx.Graph:
    """Node = vertex coordinates rounded to `snap` m; edges = consecutive vertices."""
    G = nx.Graph()
    for geom in rail.geometry:
        c = np.round(np.asarray(geom.coords) / snap) * snap
        for a, b in zip(map(tuple, c[:-1]), map(tuple, c[1:])):
            if a != b:
                G.add_edge(a, b, w=float(np.hypot(b[0] - a[0], b[1] - a[1])))
    return G


def route_centerline(rail: gpd.GeoDataFrame, start_lonlat, end_lonlat, snap=1.0) -> LineString:
    """Shortest path through the track network between the nodes nearest to two stations.
    Picks one continuous track even where several parallel tracks exist."""
    G = _graph(rail, snap)
    nodes = np.array(list(G.nodes))
    pts = gpd.GeoSeries([Point(start_lonlat), Point(end_lonlat)], crs="EPSG:4326").to_crs(CRS)
    ends = []
    for p in pts:
        d = np.hypot(nodes[:, 0] - p.x, nodes[:, 1] - p.y)
        i = int(d.argmin())
        if d[i] > 2000:
            raise ValueError(f"No track within 2 km of station {p} (nearest {d[i]:.0f} m)")
        ends.append(tuple(nodes[i]))
    # largest connected component must contain both ends
    if not nx.has_path(G, *ends):
        raise ValueError("Stations are not connected in the fetched network - "
                         "try fetch_osm_rail(..., ref=None) for all main lines")
    path = nx.shortest_path(G, ends[0], ends[1], weight="w")
    return LineString(path)


def validate_centerline(line: LineString, expected_km) -> dict:
    km = line.length / 1000
    ok = expected_km[0] <= km <= expected_km[1]
    return {"length_km": round(km, 2), "expected_km": expected_km, "length_ok": ok}


def make_segments(line: LineString, seg_len=250.0) -> gpd.GeoDataFrame:
    starts = np.arange(0, line.length, seg_len)
    geoms = [substring(line, a, min(a + seg_len, line.length)) for a in starts]
    return gpd.GeoDataFrame(
        {"seg_id": range(len(geoms)), "chainage_m": starts}, geometry=geoms, crs=CRS
    )


def assign_points(meta: pd.DataFrame, segments: gpd.GeoDataFrame, buffer_m: float) -> pd.DataFrame:
    """Attach the nearest segment (within buffer_m) to each point."""
    pts = gpd.GeoDataFrame(
        meta[[]].copy(), geometry=gpd.points_from_xy(meta.easting, meta.northing), crs=CRS
    )
    j = gpd.sjoin_nearest(pts, segments[["seg_id", "geometry"]], max_distance=buffer_m,
                          distance_col="dist_m")
    j = j[~j.index.duplicated()]
    return meta.join(j[["seg_id", "dist_m"]], how="inner")
