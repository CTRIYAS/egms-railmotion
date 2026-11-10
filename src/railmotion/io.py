"""Load EGMS L2b CSV files into one tidy table (EPSG:3035)."""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from .detect import chronological

DATE_RE = re.compile(r"^\d{8}$")
FNAME_RE = re.compile(r"EGMS_L2[ab]_(\d{3})_(\d{4})_(IW\d)_VV_(\d{4})_(\d{4})_(\d+)")


class NoPointsInBBox(ValueError):
    """Raised when none of the given files has points inside the bbox (expected for edge bursts).
    Any other exception during loading is a real error and must not be treated as 'no coverage'."""


def _sep(path: Path) -> str:
    with open(path, "r") as f:
        head = f.readline()
    return ";" if head.count(";") > head.count(",") else ","


def parse_name(path: Path) -> dict:
    m = FNAME_RE.search(path.name)
    if not m:
        return {"track": None, "burst": None, "swath": None}
    return {"track": int(m.group(1)), "burst": int(m.group(2)), "swath": m.group(3)}


def orbit_from_los(los_east: pd.Series) -> pd.Series:
    """Sentinel-1 is right-looking: ascending looks east, so the ground-to-satellite
    LOS unit vector points west (los_east < 0); descending is the opposite."""
    return np.where(los_east < 0, "ASC", "DSC")


def load_l2b(paths, bbox_3035=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return (meta, ts).

    meta: one row per measurement point (pid unique across files)
    ts:   displacement matrix, index = uid, columns = acquisition dates (datetime)
    """
    metas, series = [], []
    for p in map(Path, paths):
        # Chunked read: full burst CSVs are large; keep only rows inside the bbox.
        parts = []
        for ch in pd.read_csv(p, sep=_sep(p), chunksize=200_000):
            ch.columns = [c.strip() for c in ch.columns]
            if bbox_3035 is not None:
                xmin, ymin, xmax, ymax = bbox_3035
                ch = ch[ch.easting.between(xmin, xmax) & ch.northing.between(ymin, ymax)]
            parts.append(ch)
        df = pd.concat(parts, ignore_index=True)
        date_cols = [c for c in df.columns if DATE_RE.match(c)]
        if df.empty:
            continue
        info = parse_name(p)
        uid = (df["pid"].astype(str) + "_" + str(info["track"])).values
        m = df[[c for c in df.columns if c not in date_cols]].copy()
        m.insert(0, "uid", uid)
        for k, v in info.items():
            m[k] = v
        m["source_file"] = p.name
        if "los_east" in m:
            m["orbit"] = orbit_from_los(m["los_east"])
        t = df[date_cols].copy()
        t.index = uid
        t.columns = pd.to_datetime(date_cols, format="%Y%m%d")
        metas.append(m)
        series.append(t)
    if not metas:
        raise NoPointsInBBox("No points inside bbox in: " + ", ".join(Path(p).name for p in paths))
    meta = pd.concat(metas, ignore_index=True).drop_duplicates("uid").set_index("uid")
    ts = pd.concat(series)
    ts = ts[~ts.index.duplicated()].loc[meta.index]
    return meta, chronological(ts)
