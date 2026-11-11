# Phase 3 — LightGBM detector benchmark (pre-registered)

Committed before any Phase 3 code is run. The statistical baseline is frozen ([`PHASE2_DECISIONS.md`](PHASE2_DECISIONS.md)); the BIC detector at the current rule is the comparison. **Scope is bounded:** one learned detector, synthetic training and test data, no learned ranker (that needs ≥ 200 real labels).

## Question
On synthetic series built from real EGMS residuals, at a **matched false-alarm rate**, does a LightGBM classifier detect injected slope changes more often than the BIC detector?

## Data
- **Source series.** 10,000 per track (40,000) drawn at random from the 100 m Phase 1 v3 points, seed 3.
- **Break-free base.** For each source series: no-break fit (offset + trend + annual) plus noise from `block` (10-epoch block bootstrap) **or** `block_tv_dm` (within-year block bootstrap, window mean removed). Half the series get each, assigned at random.
- **Breaks.** 50 % of base series receive a slope change Δv·max(t − t_b, 0):
  - |Δv| uniform 2–12 mm/yr, random sign;
  - t_b uniform within the detector's allowed window (first + 0.5 yr, last − 0.5 yr).
- **Label.** 1 if a break was injected, else 0.
- **Splits.** Contiguous corridor blocks of 20 segments (5 km) are assigned to train / validation / test (60 / 20 / 20 %, seed 3), so nearby points never cross splits. All tracks of a block go to the same split.

## Features (fixed list, computed per series; no future label information)
- **BIC detector outputs:** dBIC, |Δv|, σ, strength, break position within window (0–1), v_linear.
- **Residuals of the no-break fit:** lag-1 autocorrelation; SD; per acquisition-year mean and SD (5 windows); max |CUSUM| of residuals; annual amplitude.
- **Interval velocity:** median absolute value; SD.
- **Sampling:** number of epochs; share of 6-day intervals.

## Model
- LightGBM binary classifier: num_leaves 31, learning_rate 0.05, feature_fraction 0.9, bagging_fraction 0.8 / freq 1, min_data_in_leaf 50, seed 3.
- Up to 2,000 rounds, with early stopping (100 rounds) on validation log-loss.
- No hyperparameter search. The test set is used **once**.

## Comparison (test set only)
1. **Operating point.** On validation **break-free** series, choose the LightGBM probability threshold that gives the same false-alarm rate as BIC at dBIC ≥ 10 (|Δv| ≥ 3) on those same series.
2. **Report, by |Δv| bin (2–4, 4–6, 6–8, 8–12 mm/yr) and by base noise type:**
   - false-alarm rate on break-free test series;
   - detection rate (flagged);
   - detection with the BIC break date within ±90 days, using fractional-day errors (the date comes from the BIC search for both methods; LightGBM adds no date of its own);
   - counts and rates, with 95 % intervals from a bootstrap over corridor blocks.
3. **Threshold-free comparison:** ROC-AUC and PR-AUC for LightGBM probability vs BIC dBIC.

## Real data (descriptive only)
Apply the trained model, at the matched threshold, to all 140,563 real series. Report the flag rate and its overlap with BIC candidates. **No accuracy claim** on real data: that requires the blind review (Phase 3b).

## Interpretation rules (fixed now)
- A difference counts only if it holds at the matched false-alarm rate and its block-bootstrap interval excludes zero.
- Results describe synthetic series built from real residuals. They do not cover the year-scale residual structure that drives `block_tv` flags, which is a known domain gap. They therefore do not show that LightGBM will perform better or worse on real deformation.
- A null or negative result is reported as such.

## Outputs
`results/phase3_lgbm_benchmark.json`, `results/phase3_feature_importance.csv`, `reports/PHASE3_LIGHTGBM_RESULTS.md`; model file saved to Drive only.
