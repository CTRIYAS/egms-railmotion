# Phase 2, step 1 — false-alarm calibration: results

Design fixed beforehand in [`PHASE2_CALIBRATION_PLAN.md`](PHASE2_CALIBRATION_PLAN.md). Machine-readable: [`results/phase2_calibration.json`](../results/phase2_calibration.json). Code commit 5f33456 (counts added with 1be366f, identical rates), seed 0, all 140,563 points within 100 m (7 epoch groups), ~40 s on Colab CPU.

## Results
Series flagged (|Δv_LOS| ≥ 3 mm/yr and dBIC ≥ threshold), count of 140,563 (rate):

| | dBIC ≥ 10 (current rule) | ≥ 30 | ≥ 50 | ≥ 100 | dBIC for 5 % FAR | dBIC for 1 % FAR |
|---|---:|---:|---:|---:|---:|---:|
| **Real series** | **37,600 (26.75 %)** | 18,716 (13.32 %) | 10,076 (7.17 %) | 2,625 (1.87 %) | — | — |
| Null `iid` | 5 (0.004 %) | 0 | 0 | 0 | −5.3 | −1.6 |
| Null `ar1` | 1,605 (1.14 %) | 215 (0.15 %) | 55 (0.04 %) | 5 (0.004 %) | 0.5 | 11.0 |
| Null `block` | 4,506 (3.21 %) | 591 (0.42 %) | 114 (0.08 %) | 3 (0.002 %) | 6.2 | 20.7 |

Counts were added after the first report (commit 1be366f): the JSON rounds rates to four decimals, so a rate of 0.0 there can hide a few flags. Re-running with 1be366f reproduced every earlier rate and threshold exactly; only the counts are new.

Residual lag-1 autocorrelation of the real series (no-break fit): 10 / 50 / 90 % quantiles 0.02 / 0.20 / 0.45.

## Interpretation (pre-registered rules)
- Every null FAR is far below the real flag rate (≤ 4,506 of 140,563 = 3.2 % vs 37,600 = 26.75 % at dBIC ≥ 10). Under the second rule: **the tested AR(1) and 10-epoch block nulls do not explain the observed flag rate.**
- This does **not** make them deformation. Remaining candidates include unmodelled non-linear or seasonal signal, processing artefacts (e.g. reference or unwrapping effects shared by many points), and station/building effects. Spatially correlated noise was not modelled.
- At dBIC ≥ 10 the AR(1) and block nulls flag 1.1 % and 3.2 % (iid: 5 series, 0.004 %), so the current threshold is not a 1 % test under these noise models. This does not quantify how much autocorrelation contributes to the real flag rate; other noise structures (longer-range or spatially correlated) were not tested.

## What is not decided here
- **No threshold has been changed.** Whether to adopt a calibrated threshold (e.g. the `block`-null 1 % value, dBIC ≈ 21) is a separate decision, to be documented before any review case is selected; the original rule (dBIC ≥ 10) will be reported alongside.
- A calibrated FAR threshold alone (dBIC ≈ 21) would still flag between 13 % and 27 % of real points (the real rates at dBIC ≥ 30 and ≥ 10), so it controls false alarms from noise but does not by itself make the rule selective. The source of the excess has to be investigated (next steps), not tuned away.

## Next steps (Phase 2)
1. Describe the flagged series — done, see [`PHASE2_DIAGNOSTICS_RESULTS.md`](PHASE2_DIAGNOSTICS_RESULTS.md) (pre-registered in [`PHASE2_DIAGNOSTICS_PLAN.md`](PHASE2_DIAGNOSTICS_PLAN.md)): break-date distribution per track, coincidence across tracks, calendar-month pattern, station vs open line. A break date shared by many points warrants investigation; it does not by itself establish a processing artefact or ground motion.
2. PELT comparison benchmark.
3. Audit and freeze the Rank A/B rule (denominators, pooling of the two tracks per orbit, score scaling) and commit it before the blind review.
4. Check overlapping bursts for duplicate physical measurements under different `pid`s.
