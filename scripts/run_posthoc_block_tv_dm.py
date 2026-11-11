"""POST-HOC (not pre-registered): block_tv null with window means removed (block_tv_dm).

Added after the step-3 run showed that block_tv keeps each acquisition-year window's mean
residual. Reports flag counts/thresholds (same format as step 1), edge-month timing and
break-year counts for block_tv_dm, with the step-3 seed. Usage:
    python scripts/run_posthoc_block_tv_dm.py /content/drive/MyDrive/egms-railmotion
"""
import glob
import json
import os
import sys

import pandas as pd

from railmotion.calibrate import calibrate, null_detections
from railmotion.detect import chronological
from railmotion.diagnose import break_year_counts, timing_vs_nulls

ROOT = sys.argv[1]
O = f"{ROOT}/out"
pe = pd.read_parquet(f"{O}/points.parquet")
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
cal = calibrate(ts, seed=1, kinds=("block_tv_dm",))
dets = null_detections(ts, kinds=("block_tv_dm",), seed=1)
out = {"status": "POST-HOC, not pre-registered",
       "reason": "block_tv keeps each acquisition-year window's mean residual (year-scale departures "
                 "from the no-break model), so it is not break-free by construction",
       "code_commit": os.environ.get("RM_COMMIT", "unknown"), "seed": 1,
       "calibration": cal,
       "timing_vs_real": timing_vs_nulls(dets, pe.track),
       "break_year_counts": break_year_counts(dets, pe.track)}
json.dump(out, open(f"{O}/phase2_posthoc_block_tv_dm.json", "w"), indent=1)
print("POSTHOC", json.dumps(out, separators=(",", ":")))
print("POSTHOC DONE")
