# Phase 3 — LightGBM detector benchmark: results

Plan: [`PHASE3_LIGHTGBM_PLAN.md`](PHASE3_LIGHTGBM_PLAN.md) (pre-registered at 2452dc4). Run: `scripts/run_phase3_lgbm.py` at 2728bb3, seed 3, Colab CPU, 763 s. Input check passed (v3 detector output reproduced). Machine-readable: [`results/phase3_lgbm_benchmark.json`](../results/phase3_lgbm_benchmark.json), [`results/phase3_feature_importance.csv`](../results/phase3_feature_importance.csv) (checksum-verified). Model file on Drive only.

## Setup as run
- **Data:** 40,000 synthetic series (10,000 per track), half `block` and half `block_tv_dm` noise, 49.96 % with an injected slope change.
- **Splits:** by contiguous 5 km corridor blocks — train 19,916, val 10,374, test 9,710 series.
- **Training:** LightGBM stopped at 172 rounds.
- **Matched operating point:** the threshold that gives a 2.18 % false-alarm rate on validation break-free series, equal to BIC's.

## Test set (all bases)

| | LightGBM | BIC (dBIC ≥ 10, \|Δv\| ≥ 3) |
|---|---|---|
| Break-free series flagged (n = 4,872) | 93 (1.91 %) | 97 (1.99 %) |
| \|Δv\| 2–4 mm/yr (n = 1,012): flagged / date ±90 d | 552 (54.5 %) / 274 (27.1 %) | 330 (32.6 %) / 167 (16.5 %) |
| \|Δv\| 4–6 (n = 963) | 805 (83.6 %) / 514 (53.4 %) | 694 (72.1 %) / 454 (47.1 %) |
| \|Δv\| 6–8 (n = 886) | 823 (92.9 %) / 609 (68.7 %) | 760 (85.8 %) / 561 (63.3 %) |
| \|Δv\| 8–12 (n = 1,977) | 1,927 (97.5 %) / 1,675 (84.7 %) | 1,881 (95.1 %) / 1,641 (83.0 %) |
| ROC-AUC / PR-AUC | 0.974 / 0.979 | 0.920 / 0.936 |

- **Break date:** both methods use the BIC break date. "Date ±90 d" therefore measures how many flags land on a correctly dated break, not LightGBM's own dating, which it does not have.
- **By noise base:**
  - `block`: LightGBM flags 63 break-free series (2.5 %) against BIC's 76 (3.1 %).
  - `block_tv_dm`: LightGBM flags 30 (1.3 %) against BIC's 21 (0.9 %).
  - The match is overall, not per base. Detection gains have the same direction in both bases (JSON).

## Reading under the pre-registered rules
- At the matched false-alarm rate, LightGBM detected more injected slope changes than BIC in every |Δv| bin. The gain is largest for small changes: +22 points at 2–4 mm/yr (+11 with a correct date) and +2 points at 8–12 mm/yr.
- All block-bootstrap intervals for the detection differences exclude zero (JSON), so the pre-registered criterion is formally met. **However, the test split contains only 3 corridor blocks.** A bootstrap over 3 blocks has 10 distinct resamples, and its intervals are not a dependable uncertainty statement. The result should therefore be read as **indicative**, not established.
- **Features:** dBIC dominates feature importance. Trend, break position, residual autocorrelation, CUSUM and the first/last-year residual means follow. The model is largely a re-calibration of the BIC statistic plus residual-shape information.
- **Scope:** these are synthetic series built from real residuals. They do not contain the year-scale residual structure that drives the excess real flags (step 3), which is a known domain gap. Nothing here shows that LightGBM detects real deformation better.

## Real data (descriptive only)

| | Count of 140,563 |
|---|---|
| LightGBM flags (matched threshold) | 38,098 (27.1 %) |
| BIC flags | 37,600 (26.75 %) |
| Flagged by both | 31,346 |
| LightGBM only / BIC only | 6,752 / 6,254 |

Both methods flag about a quarter of real series. LightGBM does not reduce the excess flag rate seen with BIC. No accuracy claim is made without the blind review.

## Not done (would need a new pre-registered step)
- Grouped cross-validation over all 15 corridor blocks, for a more dependable uncertainty estimate than 3 test blocks.
- A LightGBM break date of its own.
