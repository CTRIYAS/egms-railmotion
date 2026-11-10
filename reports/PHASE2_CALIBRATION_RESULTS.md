# Phase 2, step 1 — false-alarm calibration: results

Design fixed beforehand in [`PHASE2_CALIBRATION_PLAN.md`](PHASE2_CALIBRATION_PLAN.md). Machine-readable: [`results/phase2_calibration.json`](../results/phase2_calibration.json). Code commit 5f33456, seed 0, all 140,563 points within 100 m (7 epoch groups), 41 s on Colab CPU.

## Results
Share of series flagged (|Δv_LOS| ≥ 3 mm/yr and dBIC ≥ threshold):

| | dBIC ≥ 10 (current rule) | ≥ 30 | ≥ 50 | ≥ 100 | dBIC for 5 % FAR | dBIC for 1 % FAR |
|---|---:|---:|---:|---:|---:|---:|
| **Real series** | **26.75 %** | 13.32 % | 7.17 % | 1.87 % | — | — |
| Null `iid` | 0 % | 0 % | 0 % | 0 % | −5.3 | −1.6 |
| Null `ar1` | 1.14 % | 0.15 % | 0.04 % | 0 % | 0.5 | 11.0 |
| Null `block` | 3.21 % | 0.42 % | 0.08 % | 0 % | 6.2 | 20.7 |

Residual lag-1 autocorrelation of the real series (no-break fit): 10 / 50 / 90 % quantiles 0.02 / 0.20 / 0.45.

## Interpretation (pre-registered rules)
- Every null FAR is far below the real flag rate (≤ 3.2 % vs 26.75 % at dBIC ≥ 10). Under the second rule: **the excess flags are not explained by these noise models.**
- This does **not** make them deformation. Remaining candidates include unmodelled non-linear or seasonal signal, processing artefacts (e.g. reference or unwrapping effects shared by many points), and station/building effects. Spatially correlated noise was not modelled.
- Temporal correlation does matter at the margin: at dBIC ≥ 10 the AR(1) and block nulls flag 1.1 % and 3.2 % instead of 0 % under iid, so the current threshold is not a 1 % test once realistic residual structure is included. Autocorrelation is therefore a real but minor contributor, not the main cause of the 26.75 %.

## What is not decided here
- **No threshold has been changed.** Whether to adopt a calibrated threshold (e.g. the `block`-null 1 % value, dBIC ≈ 21) is a separate decision, to be documented before any review case is selected; the original rule (dBIC ≥ 10) will be reported alongside.
- A calibrated FAR threshold alone (dBIC ≈ 21) would still flag between 13 % and 27 % of real points (the real rates at dBIC ≥ 30 and ≥ 10), so it controls false alarms from noise but does not by itself make the rule selective. The source of the excess has to be investigated (next steps), not tuned away.

## Next steps (Phase 2)
1. Inspect what the excess flags look like: break-date distribution over time per track (a shared date across many points would point to processing/reference effects rather than ground motion), and the share by segment type (station vs open line).
2. PELT comparison benchmark.
3. Audit and freeze the Rank A/B rule (denominators, pooling of the two tracks per orbit, score scaling) and commit it before the blind review.
4. Check overlapping bursts for duplicate physical measurements under different `pid`s.
