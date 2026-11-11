"""Phase 3 spatial CV (reports/PHASE3_CV_PLAN.md, pre-registered at a263682).

Usage: python scripts/run_phase3_cv.py /content/drive/MyDrive/egms-railmotion
"""
import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd

from railmotion.detect import chronological, detect_points_fast
from railmotion.lgbm import build_dataset, evaluate_cv, features, run_cv

ROOT = sys.argv[1]
O = f"{ROOT}/out"
COMMIT = os.environ.get("RM_COMMIT", "unknown")
T0 = time.time()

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

# input check: series reproduce the v3 detector output
chk = detect_points_fast(ts)
assert len(chk) == len(pe)
assert (chk.candidate == pe.candidate.loc[chk.index]).all()
assert (pd.to_datetime(chk.break_date).dt.floor("D") == pd.to_datetime(pe.break_date.loc[chk.index]).dt.floor("D")).all()
assert (chk.dBIC - pe.dBIC.loc[chk.index]).abs().max() < 1e-6
del chk
print("INPUT OK", round(time.time() - T0), "s")

meta = pe[["track", "seg_id"]]
ser, info = build_dataset(ts, meta, n_per_track=10_000, seed=3)
F = features(ser)
print("DATA", len(ser), round(float(info.label.mean()), 4), round(time.time() - T0), "s")
P, per_fold = run_cv(F, info)
res = evaluate_cv(P, F, info)
res.update(per_fold=per_fold, code_commit=COMMIT, plan_commit="a263682", seed=3,
           dataset={"n_series": int(len(ser)), "label_share": round(float(info.label.mean()), 4)},
           seconds=round(time.time() - T0))
json.dump(res, open(f"{O}/phase3_cv.json", "w"), indent=1, default=str)
print("CV", json.dumps(res, separators=(",", ":"), default=str))
print("CV DONE", res["seconds"], "s")
