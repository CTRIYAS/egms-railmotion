# Phase 2 — decision record and frozen statistical baseline

Date 11 Nov 2026. Taken after steps 1–5 ([calibration](PHASE2_CALIBRATION_RESULTS.md), [diagnostics](PHASE2_DIAGNOSTICS_RESULTS.md), [step 3](PHASE2_STEP3_RESULTS.md), [PELT benchmark](PHASE2_PELT_BENCHMARK.md), [rank audit](PHASE2_RANK_AUDIT.md)). It is committed **before** the frozen ranking is computed, and before any review case is selected. The scope is deliberately bounded: no new detector models are added in Phase 2.

Each decision is made on the stated intent of the rule and on the null/benchmark results. None is made on how much Rank B ends up differing from Rank A.

| # | Question | Decision | Reason |
|---|---|---|---|
| D1 | Rank B evidence scale | **Change to v2**: candidate share, neighbour agreement and cross-geometry agreement each enter as a percentile across segments, with equal weights. Rank A unchanged. | The rule was meant to average three evidence terms. In v1 the agreement terms entered as raw shares (SD ≈ 0.03) against a 0–1 percentile, so they had almost no effect (Spearman 0.9985 with either removed). That is a scaling error relative to the rule's intent, and v1 could not test the project question. |
| D2 | Neighbour pooling | **Keep** pooling of both tracks of an orbit (as specified). | Same-track and pooled agreement agree closely at segment level (Spearman 0.948). No error was found, only a design alternative, and changing a specified rule without an error is avoided. Same-track agreement is reported as a sensitivity in Phase 4. |
| D3 | Edge-month candidates | **Keep** in the candidate set; report the edge share alongside results. | Break-free nulls reproduce the edge concentration of best breaks, but real flags are less edge-concentrated than null flags (10–12 % vs 22–42 %). Exclusion would discard real flags on evidence that does not identify them as spurious. |
| D4 | Candidate threshold | **Unchanged**: dBIC ≥ 10, \|Δv_LOS\| ≥ 3 mm/yr, break ≥ 6 months from either end. dBIC ≥ 21 (1 % false-alarm rate under the `block` null) is reported as a sensitivity. | Candidates feed a ranking, not a final decision. The tested break-free nulls flag ≤ 3.2 % at dBIC ≥ 10. A stricter threshold would still flag 13–27 % of real series without resolving the excess. |
| D5 | PELT | **Dropped as the comparison baseline.** Kept in the code and in the benchmark report as a documented negative result. Phase 3 compares against the BIC detector. | As configured, it made no detections in any synthetic condition. A fair reconfiguration (different input or cost) would be a new method, which is outside this bounded scope. |
| D6 | Year-scale residual structure | **Not modelled** in Phase 2; documented limitation. | The `block_tv` result shows it can trigger flags, but adding a smoother baseline would substantially expand the work. It is a candidate for later work, not a blocker for Phase 3. |

## Frozen baseline (config.py)
- Detector: one-break piecewise-linear + annual term, BIC; candidate rule as in D4.
- Evidence: neighbour agreement (50 m, ±60 d, pooled per orbit), cross-geometry agreement (100 m, ±90 d), candidate share.
- Ranking: Rank A = max segment strength (|Δv|/σ); Rank B = `rank(..., rule="v2")` (`FROZEN_RANK_RULE`).
- Phase 1 v1 rankings stay reproducible with `rule="v1"`.

Any later change to this baseline needs a new dated entry here, made before review cases are selected.

## Known limitations carried forward
Source of the excess flags unidentified (26.75 % real vs ≤ 1.4 % under break-free nulls); 2024 flag peak unexplained; possible duplicate measurements across overlapping bursts unchecked; LOS only, no decomposition.

## Outcome (computed after this record was committed, 7060ca5)
Frozen ranking v2 on the v3 data (`results/phase2_frozen_ranking.json`): Rank A vs Rank B Spearman 0.962, top-25 overlap 14 of 25; Rank B v1 vs v2 Spearman 0.990. Rank B top 10: 150, 149, 148, 15, 271, 281, 1, 213, 105, 274. The same run reproduced the v3 detector output exactly (identical flags and break dates, maximum dBIC and Δv difference 0.0) and reproduced the step-3 and step-5 results unchanged.
