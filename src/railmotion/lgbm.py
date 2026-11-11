"""Phase 3: LightGBM detector benchmark (see reports/PHASE3_LIGHTGBM_PLAN.md).

Synthetic series = no-break fit of real EGMS series + resampled residual noise
(`block` or `block_tv_dm`), half with an injected slope change. The BIC detector at the
frozen rule is the comparison, evaluated at a matched false-alarm rate.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .calibrate import epoch_groups, make_null, year_windows
from .detect import YEAR, _design, chronological, detect_points_fast

BASES = ("block", "block_tv_dm")
DV_BINS = (2, 4, 6, 8, 12)
N_WINDOWS = 5
PARAMS = dict(objective="binary", num_leaves=31, learning_rate=0.05, feature_fraction=0.9,
              bagging_fraction=0.8, bagging_freq=1, min_data_in_leaf=50, seed=3, verbose=-1)


# ------------------------------------------------------------------------------ data
def build_dataset(ts: pd.DataFrame, meta: pd.DataFrame, n_per_track=10_000, seed=3,
                  edge_years=0.5, dv_range=(2.0, 12.0)):
    """Returns (series, info). info: track, seg_id, base, label, dv, t_break."""
    ts = chronological(ts)
    rng = np.random.default_rng(seed)
    idx = []
    for t in sorted(meta.track.unique()):
        ids = meta.index[meta.track == t]
        idx += list(rng.choice(ids, size=min(n_per_track, len(ids)), replace=False))
    src = ts.loc[idx]
    base_kind = pd.Series(rng.choice(BASES, size=len(idx)), index=idx)
    parts = []
    for kind in BASES:
        sub = src.loc[base_kind.index[base_kind == kind]]
        parts += [make_null(g, kind, rng) for g in epoch_groups(sub)]
    ser = pd.concat(parts).reindex(columns=src.columns).loc[idx]
    label = rng.random(len(idx)) < 0.5
    dv = np.where(label, rng.uniform(*dv_range, len(idx)) * rng.choice([-1, 1], len(idx)), 0.0)
    tb = pd.Series(pd.NaT, index=idx, dtype="datetime64[ns]")
    vals = ser.to_numpy(copy=True)
    for i, uid in enumerate(idx):
        if not label[i]:
            continue
        ok = np.isfinite(vals[i])
        d = ser.columns[ok]
        t = (d - d[0]).days.values / YEAR
        b = rng.uniform(t[0] + edge_years, t[-1] - edge_years)
        vals[i, ok] += dv[i] * np.clip(t - b, 0, None)
        tb[uid] = d[0] + pd.Timedelta(days=b * YEAR)
    ser = pd.DataFrame(vals, index=idx, columns=src.columns)
    info = pd.DataFrame({"track": meta.track.loc[idx].values, "seg_id": meta.seg_id.loc[idx].values,
                         "base": base_kind.values, "label": label.astype(int), "dv": dv,
                         "t_break": tb.values}, index=idx)
    return ser, info


# -------------------------------------------------------------------------- features
FEATURES = (["dBIC", "abs_dv", "sigma", "strength", "break_pos", "v_linear",
             "res_lag1", "res_sd", "res_cusum_max", "annual_amp"]
            + [f"win{k}_mean" for k in range(N_WINDOWS)] + [f"win{k}_sd" for k in range(N_WINDOWS)]
            + ["ivel_med_abs", "ivel_sd", "n_epochs", "share_6day"])


def features(ts: pd.DataFrame, edge_years=0.5) -> pd.DataFrame:
    """Fixed feature list (PHASE3_LIGHTGBM_PLAN.md), computed per epoch group."""
    ts = chronological(ts)
    out = []
    for g in epoch_groups(ts):
        d = g.columns
        t = (d - d[0]).days.values / YEAR
        Y = g.values                                     # m x n
        X = _design(t)
        B = np.linalg.lstsq(X, Y.T, rcond=None)[0]       # 4 x m
        R = Y - (X @ B).T
        Rc = R - R.mean(1, keepdims=True)
        den = (Rc * Rc).sum(1)
        sd = R.std(1)
        f = pd.DataFrame(index=g.index)
        f["res_lag1"] = np.where(den > 0, (Rc[:, 1:] * Rc[:, :-1]).sum(1) / np.where(den > 0, den, 1), np.nan)
        f["res_sd"] = sd
        cus = np.abs(np.cumsum(Rc, 1)).max(1)
        f["res_cusum_max"] = cus / np.where(sd > 0, sd * np.sqrt(len(t)), np.nan)
        f["annual_amp"] = np.hypot(B[2], B[3])
        w = year_windows(d)
        for k in range(N_WINDOWS):
            m = w == k
            f[f"win{k}_mean"] = R[:, m].mean(1) if m.any() else np.nan
            f[f"win{k}_sd"] = R[:, m].std(1) if m.any() else np.nan
        dt = np.diff(t)
        iv = np.diff(Y, axis=1) / dt
        f["ivel_med_abs"] = np.median(np.abs(iv), 1)
        f["ivel_sd"] = iv.std(1)
        f["n_epochs"] = len(t)
        f["share_6day"] = float(np.mean(np.diff((d - d[0]).days.values) <= 7))
        det = detect_points_fast(g, edge_years=edge_years)
        lo = d[0] + pd.Timedelta(days=edge_years * YEAR)
        hi = d[-1] - pd.Timedelta(days=edge_years * YEAR)
        f["dBIC"] = det.dBIC
        f["abs_dv"] = det.delta_v.abs()
        f["sigma"] = det.sigma
        f["strength"] = det.strength
        f["break_pos"] = (pd.to_datetime(det.break_date) - lo) / (hi - lo)
        f["v_linear"] = det.v_linear
        f["bic_candidate"] = det.candidate.astype(int)
        f["bic_break_date"] = det.break_date
        out.append(f)
    return pd.concat(out).loc[ts.index]


# ---------------------------------------------------------------------------- splits
def block_split(seg_id: pd.Series, block_segments=20, frac=(0.6, 0.2, 0.2), seed=3) -> pd.Series:
    """train/val/test by contiguous corridor blocks of `block_segments` segments."""
    blk = (seg_id // block_segments).astype(int)
    ub = np.array(sorted(blk.unique()))
    if len(ub) < 3:
        raise ValueError(f"need >= 3 corridor blocks for train/val/test, got {len(ub)}")
    rng = np.random.default_rng(seed)
    rng.shuffle(ub)
    n_tr = int(round(frac[0] * len(ub)))
    n_va = int(round(frac[1] * len(ub)))
    lab = {b: "train" for b in ub[:n_tr]} | {b: "val" for b in ub[n_tr:n_tr + n_va]} | \
          {b: "test" for b in ub[n_tr + n_va:]}
    return blk.map(lab).rename("split"), blk.rename("block")


# ---------------------------------------------------------------------- train / eval
def train(F: pd.DataFrame, y: pd.Series, split: pd.Series):
    import lightgbm as lgb
    tr, va = split == "train", split == "val"
    dtr = lgb.Dataset(F.loc[tr, FEATURES], y[tr])
    dva = lgb.Dataset(F.loc[va, FEATURES], y[va], reference=dtr)
    model = lgb.train(PARAMS, dtr, num_boost_round=2000, valid_sets=[dva],
                      callbacks=[lgb.early_stopping(100, verbose=False)])
    return model


def matched_threshold(prob: pd.Series, F: pd.DataFrame, info: pd.DataFrame, split: pd.Series):
    """Threshold giving LightGBM the same false-alarm rate as BIC on break-free val series."""
    v0 = (split == "val") & (info.label == 0)
    far_bic = float(F.loc[v0, "bic_candidate"].mean())
    p0 = np.sort(prob[v0].values)
    k = int(np.ceil((1 - far_bic) * len(p0)))
    thr = p0[min(k, len(p0) - 1)] if far_bic > 0 else np.nextafter(p0.max(), np.inf)
    return float(thr), far_bic


def _date_ok(F, info, tol_days):
    err = (pd.to_datetime(F.bic_break_date) - pd.to_datetime(info.t_break)).abs().dt.total_seconds() / 86400
    return err <= tol_days


def evaluate(prob, F, info, split, block, thr, tol_days=90, n_boot=2000, seed=3):
    """Test-set comparison at the matched threshold, by |dv| bin and base; block bootstrap
    intervals for detection-rate differences (LightGBM - BIC)."""
    from sklearn.metrics import average_precision_score, roc_auc_score
    te = split == "test"
    lg = (prob >= thr) & te
    bic = F.bic_candidate.astype(bool) & te
    dok = _date_ok(F, info, tol_days)
    absdv = info.dv.abs()
    bins = pd.cut(absdv, DV_BINS, include_lowest=True, right=False)
    rng = np.random.default_rng(seed)
    tb = block[te].unique()

    def rates(mask):
        n = int(mask.sum())
        r = {"n": n}
        for name, fl in (("lgbm", lg), ("bic", bic)):
            r[f"{name}_flagged"] = int((fl & mask).sum())
            r[f"{name}_flagged_date_ok"] = int((fl & mask & dok).sum())
        return r

    def boot_diff(mask, use_date):
        diffs = []
        bl = block[mask]
        for _ in range(n_boot):
            pick = rng.choice(tb, size=len(tb), replace=True)
            w = pd.Series(pick).value_counts()
            wt = bl.map(w).fillna(0)
            if wt.sum() == 0:
                continue
            a = lg[mask] & (dok[mask] if use_date else True)
            b = bic[mask] & (dok[mask] if use_date else True)
            diffs.append(float(((a.astype(float) - b.astype(float)) * wt).sum() / wt.sum()))
        return [round(float(x), 4) for x in np.quantile(diffs, [0.025, 0.975])] if diffs else None

    res = {"threshold": thr, "test_blocks": int(len(tb)), "by_base": {}}
    for base in BASES + ("all",):
        bm = te & ((info.base == base) if base != "all" else True)
        out = {"break_free": rates(bm & (info.label == 0))}
        out["break_free"]["far_diff_ci95"] = boot_diff(bm & (info.label == 0), False)
        for b in bins.cat.categories:
            m = bm & (info.label == 1) & (bins == b)
            r = rates(m)
            r["detect_diff_ci95"] = boot_diff(m, False)
            r["detect_date_ok_diff_ci95"] = boot_diff(m, True)
            out[f"dv_{b.left:g}-{b.right:g}"] = r
        res["by_base"][base] = out
    yt = info.label[te]
    s_bic = F.loc[te, "dBIC"].where(F.loc[te, "abs_dv"] >= 3, F.loc[te, "dBIC"].min() - 1)
    res["auc"] = {"lgbm_roc": round(float(roc_auc_score(yt, prob[te])), 4),
                  "bic_roc": round(float(roc_auc_score(yt, s_bic)), 4),
                  "lgbm_pr": round(float(average_precision_score(yt, prob[te])), 4),
                  "bic_pr": round(float(average_precision_score(yt, s_bic)), 4),
                  "bic_score": "dBIC, set below the minimum where |dv| < 3 (candidate rule order)"}
    return res


# ------------------------------------------------- spatial CV (PHASE3_CV_PLAN.md)
CV_DV_BINS = (2, 3, 4, 6, 8, 12)


def cv_folds(seg_id: pd.Series, block_segments=20, n_folds=5, seed=3) -> tuple[pd.Series, pd.Series]:
    """Block id and fold id per series; blocks shuffled into n_folds groups."""
    blk = (seg_id // block_segments).astype(int)
    ub = np.array(sorted(blk.unique()))
    rng = np.random.default_rng(seed)
    rng.shuffle(ub)
    fmap = {b: k for k, grp in enumerate(np.array_split(ub, n_folds)) for b in grp}
    return blk.rename("block"), blk.map(fmap).rename("fold")


def fold_roles(seg_id: pd.Series, block: pd.Series, fold: pd.Series, k: int, n_folds=5,
               block_segments=20, buffer_segments=2) -> pd.Series:
    """train / val / test / buffer for fold k. Buffer = series within buffer_segments of a
    test-block segment (excluded from train and val; not tested in this fold)."""
    test_blocks = set(block[fold == k])
    test_segs = np.concatenate([np.arange(b * block_segments, (b + 1) * block_segments) for b in test_blocks])
    near = np.unique(np.concatenate([test_segs + o for o in range(-buffer_segments, buffer_segments + 1)]))
    buf = seg_id.isin(near) & (fold != k)
    role = pd.Series("train", index=seg_id.index)
    role[fold == (k + 1) % n_folds] = "val"
    role[fold == k] = "test"
    role[buf] = "buffer"
    return role


def far_threshold(score: pd.Series, far: float) -> float:
    """Threshold t with mean(score >= t) ~= far on the given (break-free) scores."""
    p0 = np.sort(score.values)
    if far <= 0:
        return float(np.nextafter(p0.max(), np.inf))
    k = int(np.ceil((1 - far) * len(p0)))
    return float(p0[min(k, len(p0) - 1)])


def run_cv(F: pd.DataFrame, info: pd.DataFrame, n_folds=5, buffer_segments=2, seed=3):
    """Returns (pooled frame, per-fold dict). Pooled: one test prediction per series."""
    from sklearn.metrics import average_precision_score, roc_auc_score
    block, fold = cv_folds(info.seg_id, n_folds=n_folds, seed=seed)
    rows, per_fold = [], {}
    for k in range(n_folds):
        role = fold_roles(info.seg_id, block, fold, k, n_folds, buffer_segments=buffer_segments)
        model = train(F, info.label, role)
        prob = pd.Series(model.predict(F[FEATURES], num_iteration=model.best_iteration), index=F.index)
        v0 = (role == "val") & (info.label == 0)
        far = float(F.loc[v0, "bic_candidate"].mean())
        thr = far_threshold(prob[v0], far)
        tau = far_threshold(F.loc[v0, "dBIC"], far)
        te = role == "test"
        d = pd.DataFrame({"fold": k, "block": block[te], "prob": prob[te],
                          "lgbm": prob[te] >= thr, "bic_rule": F.loc[te, "bic_candidate"].astype(bool),
                          "bic_raw_thr": F.loc[te, "dBIC"] >= tau}, index=F.index[te])
        rows.append(d)
        y = info.label[te]
        per_fold[str(k)] = {
            "blocks": sorted(int(b) for b in set(block[te])), "n_train": int((role == "train").sum()),
            "n_val": int((role == "val").sum()), "n_test": int(te.sum()), "n_buffer": int((role == "buffer").sum()),
            "best_iteration": int(model.best_iteration), "val_far_rule": round(far, 4),
            "lgbm_threshold": thr, "dbic_tau": round(tau, 3),
            "test_far": {m: round(float(d.loc[y == 0, m].mean()), 4) for m in ("lgbm", "bic_rule", "bic_raw_thr")},
            "test_detect": {m: round(float(d.loc[y == 1, m].mean()), 4) for m in ("lgbm", "bic_rule", "bic_raw_thr")},
            "roc_auc": {"lgbm": round(float(roc_auc_score(y, d.prob)), 4),
                        "bic_raw": round(float(roc_auc_score(y, F.loc[te, "dBIC"])), 4)}}
    return pd.concat(rows).loc[lambda x: ~x.index.duplicated()], per_fold


def evaluate_cv(P: pd.DataFrame, F: pd.DataFrame, info: pd.DataFrame, tol_days=90, n_boot=2000, seed=3):
    """Pooled CV comparison with a bootstrap over corridor blocks."""
    from sklearn.metrics import average_precision_score, roc_auc_score
    info = info.loc[P.index]
    Fp = F.loc[P.index]
    dok = _date_ok(Fp, info, tol_days)
    bins = pd.cut(info.dv.abs(), CV_DV_BINS, include_lowest=True, right=False)
    blocks = np.array(sorted(P.block.unique()))
    bidx = pd.Series(np.searchsorted(blocks, P.block.values), index=P.index)
    rng = np.random.default_rng(seed)
    W = np.stack([np.bincount(rng.integers(0, len(blocks), len(blocks)), minlength=len(blocks))
                  for _ in range(n_boot)])                                     # n_boot x n_blocks
    methods = ("lgbm", "bic_rule", "bic_raw_thr")

    def summary(mask):
        cnt = lambda s: np.bincount(bidx[mask & s].values, minlength=len(blocks)).astype(float)
        n = cnt(pd.Series(True, index=P.index))
        r = {"n": int(n.sum())}
        rate = {}
        for m in methods:
            for tag, s in ((m, P[m]), (m + "_date_ok", P[m] & dok)):
                c = cnt(s)
                r[tag] = int(c.sum())
                with np.errstate(invalid="ignore", divide="ignore"):
                    rate[tag] = (W @ c) / (W @ n)
        for a, b in (("lgbm", "bic_rule"), ("lgbm", "bic_raw_thr")):
            for suf in ("", "_date_ok"):
                dd = rate[a + suf] - rate[b + suf]
                dd = dd[np.isfinite(dd)]
                r[f"diff_{a}_minus_{b}{suf}_ci95"] = [round(float(x), 4) for x in np.quantile(dd, [0.025, 0.975])] if len(dd) else None
        return r

    out = {"n_blocks": int(len(blocks)), "n_series": int(len(P)), "by_base": {}}
    for base in BASES + ("all",):
        bm = pd.Series(True, index=P.index) if base == "all" else (info.base == base)
        o = {"break_free": summary(bm & (info.label == 0))}
        for b in bins.cat.categories:
            o[f"dv_{b.left:g}-{b.right:g}"] = summary(bm & (info.label == 1) & (bins == b))
        out["by_base"][base] = o
    y = info.label
    rule_ordered = Fp.dBIC.where(Fp.abs_dv >= 3, Fp.dBIC.min() - 1)
    out["auc_pooled"] = {
        "roc": {"lgbm": round(float(roc_auc_score(y, P.prob)), 4), "bic_raw": round(float(roc_auc_score(y, Fp.dBIC)), 4),
                "bic_rule_ordered": round(float(roc_auc_score(y, rule_ordered)), 4)},
        "pr": {"lgbm": round(float(average_precision_score(y, P.prob)), 4),
               "bic_raw": round(float(average_precision_score(y, Fp.dBIC)), 4),
               "bic_rule_ordered": round(float(average_precision_score(y, rule_ordered)), 4)},
        "note": "LightGBM probabilities pooled across 5 fold models; per-fold AUCs in per_fold"}
    return out
