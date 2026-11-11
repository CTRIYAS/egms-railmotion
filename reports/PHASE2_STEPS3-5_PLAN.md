# Phase 2, steps 3–5 — pre-registered plan

Written and committed **before** any of these analyses is run on real data. Input for all: the Phase 1 v3 series and point table (140,563 points within 100 m; current candidate rule dBIC ≥ 10, |Δv_LOS| ≥ 3 mm/yr). **No threshold, candidate rule or ranking rule is changed in steps 3–5.** No new clipping is needed.

## Step 3 — time-varying noise, timing vs nulls, break years, spatial-block interval
Code: `calibrate.make_null` (new kinds), `calibrate.null_detections`, `diagnose.timing_vs_nulls`, `diagnose.break_year_counts`, `diagnose.station_vs_open_blocks`. Seed 1 (step 1 used seed 0; its results are not re-generated).

**3a. Time-varying-noise nulls.** Each series is split into acquisition years: consecutive 365.25-day windows starting at the series' first acquisition (5 windows; a final window with fewer than 20 epochs is merged into the previous one).
- `ar1_tv`: AR(1) noise with the series' lag-1 coefficient (whole series) and innovation scale set per window from that window's residual standard deviation.
- `block_tv`: circular block bootstrap (10-epoch blocks) of the residuals, drawn **within each window** for positions in that window (keeps local variance and local correlation).
Reported per null: flag counts and rates at dBIC ≥ 10/30/50/100, and the dBIC giving 5 % / 1 % FAR — same format as step 1, next to the step-1 nulls.

**3b. Timing of nulls vs real.** For real data and for each null (`iid`, `ar1`, `block`, `ar1_tv`, `block_tv`; step-1 kinds regenerated with seed 1 for this comparison only), per track:
- share of **best-break dates** (all series) in the first and last allowed month (the edge months of D1);
- the same share among **flagged** series (reported with the count; not interpreted when fewer than 50 flags).
Interpretation rule: if no-break nulls reproduce an edge share among best breaks similar to the real non-candidates, the edge concentration is reproduced by the search on no-break data. Whether edge-month candidates are excluded or re-tested stays a separate, documented candidate-rule decision; nothing is excluded in this step.

**3c. Break-year counts.** Per track and best-break calendar year: real candidate count and that count divided by **all eligible series of the track** (not by the series breaking in that year, because the detector chooses the year). The same for each null's flags. 2021 (Jun–Dec) and 2025 (Jan–May) are partial years and are labelled as such. Descriptive only; a real-vs-null difference by year is not attributed to a cause.

**3d. Station vs open line, contiguous blocks.** Moving-block bootstrap over the corridor's segment sequence with blocks of 8 segments (2 km) and 20 segments (5 km), 2,000 resamples, seed 0: each resample draws block start positions uniformly and concatenates blocks to ≈ 284 segments; station and open-line shares are computed within the resample. Reported next to the independent-segment interval from step 2. Labels say which resampling unit each interval assumes.

## Step 4 — PELT vs BIC benchmark (synthetic)
Code: `benchmark.py`. Seed 2.
- Sample: 1,000 series per track (4,000), drawn at random from the 100 m points.
- Base series: `block` null and `block_tv` null of each sampled series (no break by construction).
- Conditions: no break; injected slope change Δv ∈ {3, 5, 10} mm/yr (sign random) at a date uniform within the detector's allowed window (first + 0.5 yr, last − 0.5 yr), added as Δv·max(t − t_b, 0).
- Methods: BIC detector at the current rule (dBIC ≥ 10, |Δv| ≥ 3) and at dBIC ≥ 30 (reported, not adopted); PELT on interval velocities with the default penalty (3·ln n·var) and min_size 15 intervals.
- Metrics (counts and rates): any-flag rate on no-break series; detection rate = at least one detected break within ±90 days of the injected date; median absolute date error of the closest detected break; for PELT also the mean number of breaks per series.
- Interpretation: describes behaviour on these synthetic series only; a real-data comparison needs the blind review. No method is declared "better" from this step alone.

## Step 5 — ranking audit (no tuning)
Code: `audit.py`. Checks of the existing Rank A/B rule; findings are reported, and any change is a separate decision taken **before** the rule is frozen and before review cases are selected. Rank B is not changed to make it differ from Rank A.
1. **Score scaling.** Distributions (q10/q50/q90, SD) of the three Rank-B evidence terms: percentile of candidate share, mean neighbour agreement, mean cross-geometry agreement; each term's share of the variance of the evidence average; Spearman of Rank B against Rank B with each term removed in turn (diagnostic only).
2. **Neighbour counts.** For candidates: nb_n and geo_n quantiles; counts with zero neighbours (agreement NaN); how NaNs propagate to the segment score.
3. **Denominators and pooling.** Unit tests on hand-built cases confirming: denominator = all target points within the radius (candidates and non-candidates); self excluded from neighbour agreement; date window inclusive. On real data: share of each candidate's 50 m neighbours that come from the **other track of the same orbit** (pooling 015+088 and 066+139), and agreement computed same-track-only vs pooled (reported side by side, not substituted).
4. **Ties and missing values.** Count of tied scores; segments without candidates (score 0 / NaN evidence) and how they rank.

## Outputs
`results/phase2_step3.json`, `results/phase2_pelt_benchmark.json`, `results/phase2_rank_audit.json`; reports `PHASE2_STEP3_RESULTS.md`, `PHASE2_PELT_BENCHMARK.md`, `PHASE2_RANK_AUDIT.md`.
