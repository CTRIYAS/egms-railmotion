# Phase 2, step 4 — BIC detector vs PELT on synthetic series: results

Plan: [`PHASE2_STEPS3-5_PLAN.md`](PHASE2_STEPS3-5_PLAN.md). Run at 225eb8c, seed 2, 1,000 random series per track (4,000), 727 s. Machine-readable: [`results/phase2_pelt_benchmark.json`](../results/phase2_pelt_benchmark.json). Synthetic series only; no real-data claim.

**Base series.** `block` null (break-free). The pre-registered `block_tv` base is reported in the JSON but **not interpreted**: it is not break-free (see step 3 — it flags 18.4 % with no injected break).

## Results on the `block` base (counts of 4,000)

| Condition | BIC dBIC ≥ 10: flagged / detected ±90 d (rate) / median date error | BIC dBIC ≥ 30: flagged / detected (rate) / error | PELT (default penalty): flagged / detected |
|---|---|---|---|
| No break | 138 (3.45 %) | 16 (0.40 %) | 0 / – |
| Δv = 3 mm/yr | 1,366 / 579 (14.5 %) / 115 d | 580 / 285 (7.1 %) / 93 d | 0 / 0 |
| Δv = 5 mm/yr | 2,901 / 1,755 (43.9 %) / 68 d | 1,895 / 1,250 (31.3 %) / 60 d | 0 / 0 |
| Δv = 10 mm/yr | 3,809 / 3,075 (76.9 %) / 36 d | 3,436 / 2,807 (70.2 %) / 35 d | 0 / 0 |

"Flagged" counts any flag; "detected" requires the break date within ±90 days of the injected one.

## Reading
- **PELT**, configured as in the code (interval velocities, l2 cost, penalty 3·ln n·var, min_size 15), made **no detections in any condition** on these series (also on the `block_tv` base). This matches the documented limitation that differencing makes interval-velocity noise large relative to slope changes of a few mm/yr. As configured, it is not an informative comparison baseline. Changing its input representation or penalty is a method decision, to be documented before use; it is not tuned here.
- **BIC** at the current rule detects a 10 mm/yr slope change within ±90 days in 77 % of series, 5 mm/yr in 44 % and 3 mm/yr in 15 %, with 3.45 % flags on break-free series. Many flags at 3 mm/yr carry a break date more than 90 days off (1,366 flagged vs 579 detected).
- These rates depend on the injected design (single hinge, uniform date, block-bootstrap noise) and are not detection rates for real deformation.
