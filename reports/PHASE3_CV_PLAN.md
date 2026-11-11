# Phase 3 — added comparisons and spatial cross-validation (pre-registered)

Committed before any of this is run. It extends [`PHASE3_LIGHTGBM_PLAN.md`](PHASE3_LIGHTGBM_PLAN.md) after review of the first run ([`PHASE3_LIGHTGBM_RESULTS.md`](PHASE3_LIGHTGBM_RESULTS.md)). **Fixed:** detector, frozen baseline, LightGBM settings and feature list, and the synthetic dataset (same generator, seed 3, 40,000 series). No redesign.

## Corrections to the comparison
1. **Raw-dBIC AUC.** The first run scored BIC as dBIC, set below the minimum where |Δv| < 3 mm/yr. The plan specified raw dBIC. Both are now reported:
   - `bic_raw`: dBIC as is;
   - `bic_rule_ordered`: the constrained score used in the first run.
2. **Raw-dBIC detector at a matched false-alarm rate.** A second statistical comparator, `bic_raw_thr`, flags dBIC ≥ τ with no |Δv| condition. τ is chosen on validation break-free series so that its false-alarm rate equals that of the frozen rule. This shows how much LightGBM adds beyond simply dropping the 3 mm/yr restriction. The frozen rule stays the baseline.

## Spatial cross-validation
- **Blocks:** contiguous corridor blocks of 20 segments (5 km); 284 segments give 15 blocks (the last one partial). Blocks are shuffled (seed 3) into **5 folds of 3 blocks**.
- **Fold k:**
  - test = fold k;
  - validation = fold (k + 1) mod 5;
  - training = the other 3 folds.
- **Buffer:** series in segments within **2 segments (500 m)** of a test-block segment are excluded from training and validation for that fold, because points near a block boundary can be correlated with test points. Buffer series are not tested in that fold either; each series is still tested exactly once, in its own block's fold.
- **Within each fold:**
  - LightGBM is trained with the fixed parameters, with early stopping on the fold's validation set.
  - Thresholds are chosen on that fold's validation break-free series: the LightGBM threshold and τ for `bic_raw_thr` both match the frozen rule's false-alarm rate there.
- **Pooled test predictions** (every series tested once) are compared for LightGBM, the frozen BIC rule and `bic_raw_thr`:
  - false-alarm rate;
  - detection, and detection with the BIC date within ±90 days (fractional days), by |Δv| bin (2–3, 3–4, 4–6, 6–8, 8–12 mm/yr — 2–4 is split at the 3 mm/yr cutoff) and by noise base;
  - ROC-AUC and PR-AUC for LightGBM, `bic_raw` and `bic_rule_ordered`.
- **Uncertainty:** 95 % intervals for the differences (LightGBM − frozen rule, LightGBM − `bic_raw_thr`) from a bootstrap over the **15 blocks** (2,000 resamples, seed 3). Per-fold results are reported too.

## Interpretation rules (fixed now)
- A detection gain counts only if the 15-block interval excludes zero at the matched false-alarm rate. Gains against the frozen rule in the 2–3 mm/yr bin are attributed to the cutoff unless they also hold against `bic_raw_thr`.
- Synthetic series only. The year-scale residual structure of real data is not represented. No real-world improvement is claimed; that needs the blind review.
- This run replaces the 3-block estimate as the Phase 3 result. The first run stays documented.

## Outputs
`results/phase3_cv.json`; section added to `PHASE3_LIGHTGBM_RESULTS.md`.
