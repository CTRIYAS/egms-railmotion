"""Clip EGMS ZIPs to the corridor buffer with a cache that cannot silently go stale.

A cached clip is only reused if it was produced from the same ZIP (name + size), the same
centreline geometry, the same buffer and the same code (hash of io.py, corridor.py, clip.py).
Edge bursts with no points in the buffer are cached as empty; any other error stops.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

import pandas as pd

from .corridor import assign_points
from .io import NoPointsInBBox, load_l2b

_CODE_FILES = ("io.py", "corridor.py", "clip.py")


def code_hash() -> str:
    h = hashlib.sha256()
    here = Path(__file__).parent
    for f in _CODE_FILES:
        h.update((here / f).read_bytes())
    return h.hexdigest()[:12]


def cache_key(segments, buffer_m: float) -> str:
    """Key of everything except the ZIP itself: segmentation (seg_id + geometry of every
    segment, in order), buffer, code version. Re-segmenting the same line (e.g. 250 m ->
    200 m, or renumbering) changes the key, so cached seg_id assignments are never reused."""
    h = hashlib.sha256()
    for sid, geom in zip(segments["seg_id"].to_numpy(), segments.geometry):
        h.update(str(int(sid)).encode())
        h.update(geom.wkb)
    h.update(f"{float(buffer_m):.3f}".encode())
    h.update(code_hash().encode())
    return h.hexdigest()[:12]


def clip_zip(zip_path, segments, buffer_m: float, cache_dir, tmp_dir="/tmp/egms_clip"):
    """Return (status, dataframe). status: 'cached' | 'clipped' | 'empty'.

    The dataframe holds point metadata + seg_id + dist_m + one column per date (YYYYMMDD).
    """
    zip_path = Path(zip_path)
    key = cache_key(segments, buffer_m)
    out_dir = Path(cache_dir) / key
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{zip_path.stem}.parquet"
    man = out_dir / f"{zip_path.stem}.json"
    src = {"zip": zip_path.name, "zip_bytes": zip_path.stat().st_size}
    if out.exists() and man.exists():
        m = json.loads(man.read_text())
        if m.get("source") == src and m.get("key") == key:
            return "cached", pd.read_parquet(out)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    os.makedirs(tmp_dir)
    try:
        with zipfile.ZipFile(zip_path) as zf:
            csvs = [n for n in zf.namelist() if n.endswith(".csv")]
            if len(csvs) != 1:
                raise RuntimeError(f"{zip_path.name}: expected 1 CSV, found {len(csvs)}")
            zf.extract(csvs[0], tmp_dir)
        bbox = tuple(segments.buffer(buffer_m).total_bounds)
        try:
            meta, ts = load_l2b([Path(tmp_dir) / csvs[0]], bbox_3035=bbox)
            p = assign_points(meta, segments, buffer_m=buffer_m)
        except NoPointsInBBox:
            p = None
        if p is None or p.empty:
            df, status = pd.DataFrame(), "empty"
        else:
            df = p.join(ts.loc[p.index].set_axis(ts.columns.strftime("%Y%m%d"), axis=1))
            status = "clipped"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    df.to_parquet(out)
    man.write_text(json.dumps({"source": src, "key": key, "buffer_m": buffer_m,
                               "code_hash": code_hash(), "status": status, "n_points": len(df)}))
    return status, df


def inventory(cache_dir, segments, buffer_m: float, zips) -> pd.DataFrame:
    """One row per ZIP in `zips` (the current input set) for the current key.

    Cache files for ZIPs that are no longer in the input set are ignored, and every ZIP
    must have a valid cache entry (same name, size and key) - otherwise this raises, so a
    stale or missing clip can never enter the report."""
    from .io import parse_name

    rows = []
    key = cache_key(segments, buffer_m)
    d = Path(cache_dir) / key
    for z in sorted(map(Path, zips)):
        f, man = d / f"{z.stem}.parquet", d / f"{z.stem}.json"
        if not (f.exists() and man.exists()):
            raise FileNotFoundError(f"No cached clip for {z.name} under key {key}; run clip_zip first")
        m = json.loads(man.read_text())
        src = {"zip": z.name, "zip_bytes": z.stat().st_size}
        if m.get("source") != src or m.get("key") != key:
            raise RuntimeError(f"Cached clip for {z.name} is stale (ZIP or key changed); re-run clip_zip")
        df = pd.read_parquet(f)
        info = parse_name(f)
        dc = [c for c in df.columns if c.isdigit() and len(c) == 8]
        nonempty = [c for c in dc if df[c].notna().any()] if len(df) else []
        rows.append({"file": f.stem, **info,
                     "orbit": df["orbit"].iloc[0] if len(df) else None,
                     "points": len(df),
                     "first": min(nonempty) if nonempty else None,
                     "last": max(nonempty) if nonempty else None,
                     "epochs": len(nonempty)})
    return pd.DataFrame(rows)


def track_summary(inv: pd.DataFrame) -> pd.DataFrame:
    if inv.empty:
        return pd.DataFrame(columns=["track", "orbit", "files_in_corridor", "points", "first",
                                     "last", "epochs_min", "epochs_max", "files_empty"])
    hit = inv[inv.points > 0]
    g = hit.groupby(["track", "orbit"])
    out = g.agg(files_in_corridor=("file", "count"), points=("points", "sum"),
                first=("first", "min"), last=("last", "max"),
                epochs_min=("epochs", "min"), epochs_max=("epochs", "max"))
    empty = inv[inv.points == 0].groupby("track").size().rename("files_empty").reset_index()
    res = out.reset_index().merge(empty, on="track", how="outer")  # keep tracks with no hits
    res = res.fillna({"files_in_corridor": 0, "points": 0, "epochs_min": 0, "epochs_max": 0,
                      "files_empty": 0})
    for c in ("files_in_corridor", "points", "epochs_min", "epochs_max", "files_empty"):
        res[c] = res[c].astype(int)
    return res.sort_values("track").reset_index(drop=True)
