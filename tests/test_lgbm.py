import numpy as np
import pandas as pd
import pytest

lgb = pytest.importorskip("lightgbm")
from railmotion.lgbm import (FEATURES, block_split, build_dataset, evaluate, features,
                             matched_threshold, train)


def _real(n=600, seed=0):
    rng = np.random.default_rng(seed)
    out, meta = [], []
    for k, tr in enumerate((15, 66)):
        d = pd.date_range("2020-12-0%d" % (k + 1), "2025-11-28", freq="12D")
        t = (d - d[0]).days.values / 365.25
        idx = [f"{tr}_{i}" for i in range(n // 2)]
        Y = -2 * t + 2 * np.sin(2 * np.pi * t) + rng.normal(0, 1.5, (len(idx), len(t)))
        out.append(pd.DataFrame(Y, index=idx, columns=d))
        meta.append(pd.DataFrame({"track": tr, "seg_id": rng.integers(0, 200, len(idx))}, index=idx))
    return pd.concat(out), pd.concat(meta)


def test_dataset_labels_breaks_and_bases():
    ts, meta = _real()
    ser, info = build_dataset(ts, meta, n_per_track=200, seed=3)
    assert len(ser) == 400 and set(info.base) <= {"block", "block_tv_dm"}
    assert 0.35 < info.label.mean() < 0.65
    lab = info[info.label == 1]
    assert lab.dv.abs().between(2, 12).all() and lab.t_break.notna().all()
    assert (info.loc[info.label == 0, "dv"] == 0).all() and info.loc[info.label == 0, "t_break"].isna().all()


def test_features_complete_and_split_by_block():
    ts, meta = _real()
    ser, info = build_dataset(ts, meta, n_per_track=200, seed=3)
    F = features(ser)
    assert list(F.index) == list(ser.index)
    assert F[FEATURES].notna().mean().min() > 0.95
    split, block = block_split(info.seg_id)
    assert set(split) == {"train", "val", "test"}
    assert (pd.crosstab(block, split) > 0).sum(1).max() == 1        # each block in one split


def test_train_threshold_and_evaluate():
    ts, meta = _real(n=1600)
    ser, info = build_dataset(ts, meta, n_per_track=800, seed=3)
    F = features(ser)
    split, block = block_split(info.seg_id)
    model = train(F, info.label, split)
    prob = pd.Series(model.predict(F[FEATURES]), index=F.index)
    thr, far_bic = matched_threshold(prob, F, info, split)
    v0 = (split == "val") & (info.label == 0)
    assert abs((prob[v0] >= thr).mean() - far_bic) <= 1 / v0.sum() + 1e-9
    res = evaluate(prob, F, info, split, block, thr, n_boot=50)
    assert res["auc"]["lgbm_roc"] > 0.6
    allb = res["by_base"]["all"]
    n_test_breaks = int(((split == "test") & (info.label == 1)).sum())
    assert sum(v["n"] for k, v in allb.items() if k.startswith("dv_")) == n_test_breaks


def test_cv_folds_roles_and_buffer():
    from railmotion.lgbm import cv_folds, fold_roles
    seg = pd.Series(np.repeat(np.arange(284), 3))
    block, fold = cv_folds(seg)
    assert block.nunique() == 15 and fold.nunique() == 5
    assert (pd.crosstab(block, fold) > 0).sum(1).max() == 1
    for k in range(5):
        role = fold_roles(seg, block, fold, k)
        test_segs = set(seg[role == "test"])
        trval = seg[role.isin(["train", "val"])]
        assert min(abs(s - t) for s in set(trval) for t in test_segs) >= 3   # 2-segment buffer
        assert (role == "val").sum() > 0 and (role == "train").sum() > 0
    # every series is test exactly once
    tested = sum((fold_roles(seg, block, fold, k) == "test").astype(int) for k in range(5))
    assert (tested == 1).all()


def test_far_threshold_matches_rate():
    from railmotion.lgbm import far_threshold
    s = pd.Series(np.random.default_rng(0).normal(size=1000))
    t = far_threshold(s, 0.05)
    assert abs((s >= t).mean() - 0.05) <= 0.002


def test_run_cv_end_to_end():
    from railmotion.lgbm import evaluate_cv, run_cv
    ts, meta = _real(n=2400)
    meta["seg_id"] = np.random.default_rng(1).integers(0, 284, len(meta))
    ser, info = build_dataset(ts, meta, n_per_track=1200, seed=3)
    F = features(ser)
    P, per_fold = run_cv(F, info)
    assert len(P) == len(info) and P.index.is_unique
    res = evaluate_cv(P, F, info, n_boot=100)
    assert res["n_blocks"] == 15
    allb = res["by_base"]["all"]
    assert sum(v["n"] for k, v in allb.items() if k.startswith("dv_")) == int(info.label.sum())
    assert set(res["auc_pooled"]["roc"]) == {"lgbm", "bic_raw", "bic_rule_ordered"}
    for f in per_fold.values():
        assert f["n_buffer"] > 0
