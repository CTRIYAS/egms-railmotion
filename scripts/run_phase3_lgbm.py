"""Phase 3 LightGBM benchmark (reports/PHASE3_LIGHTGBM_PLAN.md, pre-registered at 2452dc4).

Usage: python scripts/run_phase3_lgbm.py /content/drive/MyDrive/egms-railmotion
"""
import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd

from railmotion.detect import chronological, detect_points_fast
from railmotion.lgbm import (FEATURES, block_split, build_dataset, evaluate, features,
                             matched_threshold, train)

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
split, block = block_split(info.seg_id)
print("DATA", len(ser), info.label.mean().round(4), split.value_counts().to_dict(), round(time.time() - T0), "s")

model = train(F, info.label, split)
prob = pd.Series(model.predict(F[FEATURES], num_iteration=model.best_iteration), index=F.index)
thr, far_bic = matched_threshold(prob, F, info, split)
res = evaluate(prob, F, info, split, block, thr)
res.update(code_commit=COMMIT, plan_commit="2452dc4", seed=3, best_iteration=int(model.best_iteration),
           n_series=int(len(ser)), split_counts=split.value_counts().to_dict(),
           val_far_bic=round(far_bic, 4),
           val_far_lgbm=round(float((prob[(split == "val") & (info.label == 0)] >= thr).mean()), 4))

# real data (descriptive only)
Fr = features(ts)
pr = pd.Series(model.predict(Fr[FEATURES], num_iteration=model.best_iteration), index=Fr.index)
lgf, bicf = pr >= thr, Fr.bic_candidate.astype(bool)
res["real_data"] = {"n_series": int(len(Fr)), "lgbm_flagged": int(lgf.sum()), "bic_flagged": int(bicf.sum()),
                    "both": int((lgf & bicf).sum()), "lgbm_only": int((lgf & ~bicf).sum()),
                    "bic_only": int((~lgf & bicf).sum()),
                    "note": "descriptive only; no accuracy claim without the blind review"}
res["seconds"] = round(time.time() - T0)
json.dump(res, open(f"{O}/phase3_lgbm_benchmark.json", "w"), indent=1)
imp = pd.DataFrame({"feature": FEATURES, "gain": model.feature_importance("gain"),
                    "split": model.feature_importance("split")}).sort_values("gain", ascending=False)
imp.to_csv(f"{O}/phase3_feature_importance.csv", index=False)
model.save_model(f"{O}/phase3_lgbm_model.txt")
print("P3", json.dumps(res, separators=(",", ":"), default=str))
print("IMP", imp.to_csv(index=False).replace("\n", "|"))
print("P3 DONE", res["seconds"], "s")
