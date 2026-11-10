# Phase 2, step 1 — detector false-alarm calibration (pre-registered)

Written and committed **before** running on real data. Code: `src/railmotion/calibrate.py`.

## Question
How often does the frozen candidate rule (dBIC ≥ 10, |Δv_LOS| ≥ 3 mm/yr, break ≥ 6 months from the series ends) flag series that contain **no** break? On real data it flags 26.5 % of points.

## Null series (no break by construction)
For each sampled real EGMS point, fit the no-break model (offset + trend + annual term) and add new noise to the fitted signal:

| Null | Noise | Tests |
|---|---|---|
| `iid` | Gaussian, residual σ | BIC under its own assumption |
| `ar1` | AR(1) with the point's lag-1 residual autocorrelation | effect of short-range temporal correlation |
| `block` | circular block bootstrap of the point's own residuals (block = 10 epochs) | correlation + non-Gaussian residual shape |

Residual lag-1 autocorrelation of the real series is reported alongside, to test (not assume) the autocorrelation hypothesis.

## Sample
All 100 m corridor points of the Phase 1 run (140,563), each track on its own epochs; fixed seed 0. The detector is the committed `detect_points_fast`.

## Outputs (written to `results/phase2_calibration.json`)
- Flag rate on real series and false-alarm rate (FAR) on each null at dBIC ≥ 10 / 30 / 50 / 100.
- dBIC threshold giving 5 % and 1 % FAR under each null.
- Residual lag-1 autocorrelation (10/50/90 % quantiles).

## Interpretation rules (fixed now)
- If FAR under `iid` is far below the real flag rate but FAR under `ar1`/`block` is close to it, temporally correlated noise is a sufficient explanation **for this sample**; it is still not proof that real breaks are absent.
- If all null FARs are well below the real flag rate, the excess flags are not explained by these noise models; that does not make them deformation (unmodelled signal, processing artefacts and station/building effects remain possible).
- **No threshold is changed in this step.** Whether to adopt a calibrated threshold (e.g. the `block`-null 1 % value) is a separate, documented decision taken before any review case is selected; the original rule is reported alongside.

## Limitations
- The nulls inherit each point's fitted trend/seasonal signal; a real break leaks into the fitted trend and residuals, which slightly inflates residual variance and autocorrelation (conservative for FAR).
- Block bootstrap with fixed block length preserves only dependence shorter than the block (10 epochs ≈ 60–120 days).
- Spatially correlated noise (atmosphere, reference effects) is not modelled; it matters for the evidence scores, not for single-point FAR.

## Implementation note (added after the first attempt, before any result was seen)
The first run on the pooled 140,563 × 795-epoch frame (four tracks, NaN-padded) exhausted Colab RAM and crashed without output. `calibrate` now processes each epoch group (≈ one track) separately on its own epochs. The method, nulls, thresholds and seed are unchanged; the detector output is identical to pooled processing (`tests/test_calibrate.py::test_grouped_equals_pooled_detection`). Random draws differ from a hypothetical pooled run only through the order in which groups consume the seeded generator.

## Note added after the run (10 Nov 2026)
The "26.5 %" above came from the Phase 1 v2 run, which had the date-order bug (see PHASE1_SUMMARY.md, corrections). The calibration itself was run with chronologically ordered series and reports a real flag rate of 26.75 %; re-running it with the fixed code (5f33456) reproduces every value exactly. Nothing in the design above was changed.
