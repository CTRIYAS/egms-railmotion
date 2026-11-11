# Phase 2, step 4 — BIC detector vs PELT on synthetic series: results

Plan: [`PHASE2_STEPS3-5_PLAN.md`](PHASE2_STEPS3-5_PLAN.md). Final run at 7060ca5, seed 2, 1,000 random series per track (4,000), 726 s. Machine-readable: [`results/phase2_pelt_benchmark.json`](../results/phase2_pelt_benchmark.json). Synthetic series only; no real-data claim.

**Corrections relative to the first run (225eb8c):**
- Date errors are now measured in fractional days. The first run truncated them to whole days, which counted a 90.9-day error as 90 and slightly inflated detections at the ±90-day boundary (e.g. 579 → 575 at Δv = 3 mm/yr).
- The second base is `block_tv_dm`, replacing the pre-registered `block_tv`, which is not break-free (step 3). The first-run JSON is kept on Drive (`out/run_phase2_225eb8c/`).

## Results (counts of 4,000 per condition)

| Base | Condition | BIC dBIC ≥ 10: flagged / detected ±90 d (rate) / median date error | BIC dBIC ≥ 30: flagged / detected (rate) | PELT |
|---|---|---|---|---|
| `block` | No break | 138 (3.45 %) | 16 (0.40 %) | 0 |
| `block` | Δv = 3 mm/yr | 1,366 / 575 (14.4 %) / 116 d | 580 / 283 (7.1 %) | 0 |
| `block` | Δv = 5 mm/yr | 2,901 / 1,748 (43.7 %) / 68 d | 1,895 / 1,244 (31.1 %) | 0 |
| `block` | Δv = 10 mm/yr | 3,809 / 3,067 (76.7 %) / 36 d | 3,436 / 2,800 (70.0 %) | 0 |
| `block_tv_dm` (post-hoc) | No break | 29 (0.73 %) | 4 (0.10 %) | 0 |
| `block_tv_dm` | Δv = 3 mm/yr | 1,172 / 600 (15.0 %) / 87 d | 455 / 285 (7.1 %) | 0 |
| `block_tv_dm` | Δv = 5 mm/yr | 2,986 / 2,092 (52.3 %) / 53 d | 1,934 / 1,451 (36.3 %) | 0 |
| `block_tv_dm` | Δv = 10 mm/yr | 3,815 / 3,401 (85.0 %) / 27 d | 3,475 / 3,135 (78.4 %) | 0 |

"Flagged" counts any flag; "detected" requires the break date within ±90 days of the injected one.

## Reading
- **PELT**, configured as in the code (interval velocities, l2 cost, penalty 3·ln n·var, min_size 15), made **no detections in any condition**. This matches the documented limitation that differencing makes interval-velocity noise large relative to slope changes of a few mm/yr. Following decision D5 ([`PHASE2_DECISIONS.md`](PHASE2_DECISIONS.md)), PELT is dropped as the comparison baseline and kept as this documented negative result.
- **BIC** at the current rule detects a 10 mm/yr slope change within ±90 days in 77–85 % of series, 5 mm/yr in 44–52 % and 3 mm/yr in 14–15 %. It flags 0.7–3.5 % of break-free series. At 3 mm/yr many flags carry a date more than 90 days off.
- These rates depend on the injected design (single hinge, uniform date, block-bootstrap noise) and are not detection rates for real deformation.
