"""Phase 2 steps 3-5 on the Phase 1 v3 outputs (see reports/PHASE2_STEPS3-5_PLAN.md).

Rebuilds the series from the cached clips (no re-clipping), checks that they reproduce the
v3 detector output, then runs steps 3 (time-varying nulls, timing, break years, spatial
blocks), 4 (PELT vs BIC benchmark) and 5 (rank audit). Usage:
    python scripts/run_phase2_steps3_5.py /content/drive/MyDrive/egms-railmotion
"""
import glob
import json
import os
import sys
import time

import geopandas as gpd
import pandas as pd

from railmotion.audit import audit
from railmotion.config import FROZEN_RANK_RULE
from railmotion.evidence import rank, segment_table
from railmotion.benchmark import run_benchmark
from railmotion.calibrate import ALL_NULL_TYPES, TV_NULL_TYPES, calibrate, null_detections
from railmotion.corridor import fetch_osm_stations_pbf
from railmotion.detect import chronological, detect_points_fast
from railmotion.diagnose import (break_year_counts, station_segments, station_vs_open,
                                 station_vs_open_blocks, timing_vs_nulls)

ROOT = sys.argv[1]
O = f"{ROOT}/out"
COMMIT = os.environ.get("RM_COMMIT", "unknown")
T0 = time.time()

# --- inputs (v3) ------------------------------------------------------------------
pe = pd.read_parquet(f"{O}/points.parquet")
ranked = pd.read_csv(f"{O}/segments_ranked.csv", index_col=0)
inv = pd.read_csv(f"{O}/phase1_inventory.csv")
need = list(inv.file[inv.points > 0])
dirs = [d for d in glob.glob(f"{O}/clipped/*") if all(os.path.exists(f"{d}/{f}.parquet") for f in need)]
CL = max(dirs, key=os.path.getmtime)
allp = pd.concat([pd.read_parquet(f"{CL}/{f}.parquet") for f in need])
allp = allp[~allp.index.duplicated()]
dcols = [c for c in allp.columns if c.isdigit() and len(c) == 8]
ts = allp[dcols].astype("float32")
ts.columns = pd.to_datetime(dcols, format="%Y%m%d")
ts = chronological(ts).loc[pe.index].astype(float)
del allp
track = pe.track

# reproduction check against the saved v3 detector output
chk = detect_points_fast(ts)
repro = {"clip_dir": os.path.basename(CL), "candidates": int(chk.candidate.sum()),
         "candidates_v3": int(pe.candidate.sum()),
         "candidate_flags_identical": bool((chk.candidate == pe.candidate.loc[chk.index]).all()),
         "break_dates_identical_to_day": bool((pd.to_datetime(chk.break_date).dt.floor("D")
                                              == pd.to_datetime(pe.break_date.loc[chk.index]).dt.floor("D")).all())}
v3 = pe.loc[chk.index]
repro["max_abs_diff_dBIC"] = float((chk.dBIC - v3.dBIC).abs().max())
repro["max_abs_diff_delta_v"] = float((chk.delta_v - v3.delta_v).abs().max())
print("REPRO", json.dumps(repro))
assert len(chk) == len(pe), "detector output does not cover every v3 point"
assert repro["candidate_flags_identical"], "series do not reproduce v3 candidate flags"
assert repro["break_dates_identical_to_day"], "series do not reproduce v3 break dates"
assert repro["max_abs_diff_dBIC"] < 1e-6 and repro["max_abs_diff_delta_v"] < 1e-6, \
    "series do not reproduce v3 detector values"

# --- step 3 -------------------------------------------------------------------------
cal_tv = calibrate(ts, seed=1, kinds=TV_NULL_TYPES)
dets = null_detections(ts, kinds=ALL_NULL_TYPES, seed=1)
segs = gpd.read_file(f"{O}/centerline_segments.geojson").to_crs("EPSG:3035")
st = fetch_osm_stations_pbf(cache_dir=f"{ROOT}/raw")
ss = station_segments(segs, st)
step3 = {"input": {"points": int(len(pe)), "candidates": int(pe.candidate.sum()), "phase1_run": "v3",
                   "code_commit": COMMIT, "seed": 1},
         "reproduction_check": repro,
         "3a_time_varying_nulls": cal_tv,
         "3b_timing_vs_nulls": timing_vs_nulls(dets, track),
         "3c_break_year_counts": break_year_counts(dets, track),
         "3d_station_vs_open": {"independent_segments": station_vs_open(pe, ss)["difference_station_minus_open"],
                                "contiguous_blocks": station_vs_open_blocks(pe, ss)}}
json.dump(step3, open(f"{O}/phase2_step3.json", "w"), indent=1)
print("STEP3", json.dumps(step3, separators=(",", ":")))
del dets

# --- step 4 -------------------------------------------------------------------------
t4 = time.time()
step4 = run_benchmark(ts, track, n_per_track=1000, seed=2)
step4.update(code_commit=COMMIT, seconds=round(time.time() - t4))
json.dump(step4, open(f"{O}/phase2_pelt_benchmark.json", "w"), indent=1)
print("STEP4", json.dumps(step4, separators=(",", ":")))

# --- step 5 -------------------------------------------------------------------------
step5 = audit(pe, ranked)
step5["code_commit"] = COMMIT
json.dump(step5, open(f"{O}/phase2_rank_audit.json", "w"), indent=1)
print("STEP5", json.dumps(step5, separators=(",", ":")))
# --- frozen ranking (PHASE2_DECISIONS.md, committed before this is computed) ---------
fr = rank(segment_table(pe), FROZEN_RANK_RULE)
fr.to_csv(f"{O}/segments_ranked_frozen.csv")
top = lambda c: set(fr.sort_values(c).index[:25])
frozen = {"rule": FROZEN_RANK_RULE, "code_commit": COMMIT, "segments": int(len(fr)),
          "rank_A_vs_B_spearman": round(float(fr.rank_A.corr(fr.rank_B, method="spearman")), 4),
          "rank_A_B_top25_overlap": len(top("rank_A") & top("rank_B")),
          "rank_B_v1_vs_v2_spearman": round(float(ranked.rank_B.reindex(fr.index).corr(fr.rank_B, method="spearman")), 4),
          "top10_rank_B": [int(i) for i in fr.sort_values("rank_B").index[:10]]}
json.dump(frozen, open(f"{O}/phase2_frozen_ranking.json", "w"), indent=1)
print("FROZEN", json.dumps(frozen))
print("ALL3 DONE", round(time.time() - T0), "s")
