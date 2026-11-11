# Phase 3 — LightGBM detector benchmark: results

**Current result = the spatial cross-validation below** (pre-registered in [`PHASE3_CV_PLAN.md`](PHASE3_CV_PLAN.md)). The first single-split run follows for the record; its intervals rested on 3 test blocks.

## Spatial cross-validation (main result)
Run at ef4b635 ([`results/phase3_cv.json`](../results/phase3_cv.json), checksum-verified).
- **Data:** the same 40,000 synthetic series as the first run (generator and seed 3 unchanged).
- **Folds:** 5 folds of 3 corridor blocks each (15 blocks of 5 km). In each fold, series within 500 m of the test blocks were excluded from training and validation (752–1,996 series per fold).
- **Fixed settings:** LightGBM parameters as before; 143–260 rounds with early stopping.
- **Thresholds:** chosen within each fold on validation break-free series.
- **Comparators:** the frozen BIC rule (dBIC ≥ 10, |Δv| ≥ 3), and `bic_raw_thr` — raw dBIC with its threshold matched to the rule's false-alarm rate, with no |Δv| condition (τ = 10.7–11.7 across folds).
- **Pooled:** every series is tested exactly once. Intervals come from a bootstrap over all 15 blocks.

| \|Δv\| (mm/yr), n | LightGBM | Frozen BIC rule | Raw dBIC, matched FAR | LightGBM − raw dBIC, 95 % CI (pp) | Date ±90 d: LightGBM / rule / raw dBIC |
|---|---|---|---|---|---|
| Break-free, 20,015 | 397 (2.0 %) | 408 (2.0 %) | 405 (2.0 %) | −0.3 to 0.2 | – |
| 2–3, 2,026 | 41.1 % | 18.8 % | 27.6 % | **11.5 to 15.4** | 17.0 / 6.2 / 12.5 % |
| 3–4, 2,122 | 63.5 % | 45.1 % | 47.9 % | **12.9 to 17.5** | 33.3 / 25.0 / 26.2 % |
| 4–6, 4,003 | 82.8 % | 71.1 % | 70.3 % | **11.0 to 14.2** | 51.3 / 45.2 / 44.8 % |
| 6–8, 3,873 | 92.2 % | 85.6 % | 85.1 % | **6.0 to 8.0** | 68.7 / 63.9 / 63.6 % |
| 8–12, 7,961 | 97.2 % | 94.8 % | 94.1 % | **2.5 to 3.7** | 82.5 / 80.9 / 80.5 % |

AUC (pooled):

| | ROC | PR |
|---|---:|---:|
| LightGBM | 0.971 | 0.977 |
| Raw dBIC (as specified in the plan) | 0.950 | 0.961 |
| Rule-ordered dBIC (the score used in the first run) | 0.921 | 0.936 |

Per fold, LightGBM detected 83–85 % of breaks against 75–77 % for both comparators, and its ROC-AUC was higher in all 5 folds.

**Reading under the pre-registered rules:**
- At the matched overall false-alarm rate, LightGBM detects more injected breaks than **both** comparators in every |Δv| bin. Every 15-block interval excludes zero, including for correctly dated detections.
- In the 2–3 mm/yr bin, part of the gain over the frozen rule comes from its 3 mm/yr cutoff:
  - against the rule the gain is +22 pp;
  - against raw dBIC with no cutoff it is +13 pp;
  - the gain beyond relaxing the cutoff holds.
- **The false-alarm match is overall, not per noise base.** On `block` noise LightGBM flags fewer break-free series (2.7 % vs 3.2 %, interval −0.9 to −0.1 pp). On `block_tv_dm` it flags more (1.3 % vs 0.9 %, interval +0.1 to +0.7 pp). Part of its gain on `block_tv_dm` is therefore bought with extra false alarms. Detection gains hold in both bases (JSON).
- **Scope:** these are synthetic series built from real residuals. The year-scale residual structure behind the real excess flags is not represented. This is a credible synthetic result, **not evidence of better detection of real deformation**; that needs the blind review.

# First run (single split, superseded)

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
| ROC-AUC / PR-AUC | 0.974 / 0.979 | 0.920 / 0.936 (rule-ordered dBIC, not the raw dBIC specified in the plan; see CV) |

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

## Not done
- A LightGBM break date of its own.
