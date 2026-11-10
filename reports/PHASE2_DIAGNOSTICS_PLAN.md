# Phase 2, step 2 — where do the excess candidate flags come from? (pre-registered)

Written and committed **before** running on real data. Code: `src/railmotion/diagnose.py`. Input: Phase 1 v3 point table (current candidate rule, dBIC ≥ 10, |Δv_LOS| ≥ 3 mm/yr). **No threshold or rule is changed in this step.**

Context: the tested AR(1) and 10-epoch block nulls flag ≤ 3.2 % of series at dBIC ≥ 10, against 26.75 % on real data ([`PHASE2_CALIBRATION_RESULTS.md`](PHASE2_CALIBRATION_RESULTS.md)). These diagnostics describe the flagged series; they do not identify causes.

## Diagnostics
**D1 — Break timing per track.** Candidate break dates binned by calendar month (YYYY-MM). Per track: number of candidates, top-3 months with count and share, and the share expected if breaks were spread uniformly over the months the detector can choose for that track (allowed window = months spanned by the best-break dates of all points of the track). Concentration ratio = top-month share / uniform share. The same statistics are computed for the best-break dates of **non-candidate** points as a comparison (a pile-up there too would point at the fitting procedure rather than at the flagged series).

**D2 — Coincidence across tracks.** For each track's top-3 months: share of every other track's candidates falling in the same month (labelled same orbit / other orbit).

**D3 — Spatial extent of the top months.** For each track's top month: number of segments with ≥ 1 of that track's candidates breaking in that month, as a share of the segments where the track has points, and the chainage range covered.

**D4 — Calendar month (seasonality).** Share of candidate breaks per calendar month (Jan–Dec) per track, next to the same share for non-candidate best breaks.

**D5 — Station areas vs open line.** Stations = OSM nodes tagged `railway=station` or `railway=halt` within 300 m of the centreline, read from the same Geofabrik extracts as the route. A segment is a station segment if its midpoint is within 500 m of a station node. Per class: segments, points, candidates, pooled candidate share and median per-segment candidate share. Difference (station − open line) of the pooled share with a 95 % segment-bootstrap interval (2,000 resamples of segments within each class, seed 0).

## Interpretation rules (fixed now)
- All outputs are descriptive. A month that concentrates candidates, or coincides across tracks, **warrants investigation** (time series, location, EGMS processing notes); it does **not** establish a processing artefact, nor ground motion. Coincidence across independent tracks and orbits is consistency evidence only.
- A station/open-line difference is an association; it does not attribute flags to buildings or yards.
- No threshold, candidate rule or ranking rule is changed on the basis of these results. Any later change is a separate, documented decision taken before review cases are selected.

## Outputs
`results/phase2_diagnostics.json` (D1–D5 summaries) and `results/phase2_break_months.csv` (monthly counts per track, candidates and non-candidates).
