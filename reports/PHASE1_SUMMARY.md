# Phase 1 — feasibility summary (preliminary)

**Date:** 10 Nov 2026 (v3, commit 5f33456) · **Decision:** GO (meets preferred coverage gates) · Machine-readable: [`results/phase1_feasibility.json`](../results/phase1_feasibility.json)

This phase answers one question: is there enough public EGMS data along the corridor to run the experiment? It does **not** validate the detector. Coverage passes; detector reliability is still open (see "Open issues").

## Corridor
- Rheintalbahn (DB line 4000), Karlsruhe Hbf – Offenburg, routed station-to-station through OpenStreetMap relation 4234481 (`route=tracks`, "4000 Mannheim - Konstanz").
- OSM geometry from Geofabrik extracts (RB Karlsruhe + RB Freiburg) read with pyosmium; the public Overpass API was saturated on the day of the run, so the Overpass loader is kept only as a fallback.
- Routed length **70.89 km** (gate 60–85 km) → **284 segments of 250 m**.
- Station check: Ettlingen West, Malsch, Rastatt, Baden-Baden, Bühl (Baden), Achern, Appenweier and Offenburg all lie within 19 m of the centreline. Durmersheim is 5.4 km away (line 4020), confirming the route did not follow the parallel line.

## Data
- Copernicus EGMS **L2b**, file tag `2020_2025_1` (all files). The production date in the sample file's metadata is 17 May 2026.
- Acquisition dates checked per track from the files themselves:

| Track | Orbit | Files reaching corridor | Files empty | Points ≤ 200 m | First | Last | Epochs |
|---:|---|---:|---:|---:|---|---|---|
| 015 | ASC | 5 | 4 | 58,254 | 2020-12-03 | 2025-11-25 | 198–201 |
| 066 | DSC | 5 | 3 | 74,191 | 2020-12-01 | 2025-11-29 | 191–192 |
| 088 | ASC | 3 | 2 | 61,370 | 2020-12-02 | 2025-11-30 | 202 |
| 139 | DSC | 5 | 0 | 60,285 | 2020-12-06 | 2025-11-28 | 199–200 |

- The "2020–2025" label therefore means roughly **Dec 2020 – Nov 2025 (~5 years)**. Sampling is 6-day until the loss of Sentinel-1B (Dec 2021), then 12-day.
- 27 ZIPs were downloaded for a buffered search box; **18 reach the 200 m corridor, 9 are edge bursts** with no points in the buffer (per-file counts: [`results/phase1_inventory.csv`](../results/phase1_inventory.csv)). Per-file point counts sum exactly to the per-track totals, i.e. the current de-duplication rule (same `pid` within a track) removed no points. This does **not** show that overlapping bursts contain no duplicate physical measurements (e.g. the same scatterer under different `pid`s); that remains unchecked.
- Orbit direction is derived from the sign of `los_east`; each track maps to exactly one orbit (015/088 ascending, 066/139 descending).

## Coverage (100 m analysis buffer)

| Check | Result | Preferred gate |
|---|---|---|
| Ascending / descending tracks | 2 / 2 | ≥ 2 / ≥ 2 |
| Segments with ≥ 5 points | 284 / 284 (100 %) | ≥ 60 % |
| Segments with ≥ 5 points in **both** geometries | 281 / 284 | — |
| Points in buffer | 140,563 (200 m: 254,100) | — |
| Segments with ≥ 1 candidate | 284 | ≥ 30 |

## Open issues for Phase 2 (not resolved here)
1. **Candidate rule is not selective on real data.** 26.7 % of points meet dBIC ≥ 10 and |Δv| ≥ 3 mm/yr, so every segment has candidates and the candidate-segment gate is met trivially. Share by threshold: dBIC ≥ 30 → 13.3 %, ≥ 50 → 7.2 %, ≥ 100 → 1.9 %. Temporally correlated residuals (which a BIC with an iid assumption does not account for) are **one plausible cause, not an established one**; others include unmodelled non-linear or seasonal signal. Phase 2 step 1 has measured this (see [`PHASE2_CALIBRATION_RESULTS.md`](PHASE2_CALIBRATION_RESULTS.md)): the tested AR(1) and 10-epoch block nulls flag ≤ 3.2 % of series and do not explain the observed flag rate.
2. **Rank A vs Rank B are nearly identical** under the frozen v1 rule (Spearman 0.987; 18 of top-25 shared). Evidence shares are small (median neighbour agreement 0.035, cross-geometry 0.034 among candidates) while denominators are large (median 70 neighbours within 50 m, 197 other-geometry points within 100 m). Before the blind review, the ranking rule will be **frozen** after checking score scaling, neighbour counts and agreement denominators for errors. Rank B will not be tuned simply to make it differ from Rank A.
3. **Edge pile-up:** 6.6 % of candidate breaks fall within 30 days of the earliest allowed break date (start + 6 months).

## Preliminary ranking (for orientation only, not reviewed)
Values are **line-of-sight (LOS) velocity changes**, not vertical displacement.
- Segments 149–150 (chainage 37.25–37.75 km, between Baden-Baden and Bühl): ~half of points are candidates; median Δv_LOS −5.0 / −3.5 mm/yr.
- Segments 281–282 and 274 (Offenburg station area, 68.5–70.5 km) and segment 1 (Karlsruhe Hbf): station areas at the corridor ends rank high and need checking for buildings/yard effects.

## Scope
Not a safety assessment. Cross-geometry agreement is consistency evidence, not proof of deformation. Independent personal project; no affiliation with DB or any EGMS/InSAR provider.

## Corrections since first commit (38b0bc8)
- File counts: the first version said 15 reaching / 12 empty; the per-file inventory shows **18 / 9**.
- Clip cache is now keyed by route geometry + buffer + code hash + ZIP name/size; only "no points in bbox" is treated as an empty burst, any other loading error stops processing.
- PELT comparison now runs on interval velocities (Δdisplacement / Δt) instead of raw differences, so 6-day, 12-day and gap intervals are on one scale. Differencing amplifies noise (1 mm per-epoch noise ≈ 85 mm/yr on a 6-day interval), which limits PELT's sensitivity; how much depends also on how long the change persists, the sampling and the penalty. This is a limitation to benchmark (Phase 2/3), not a fixed detection floor. PELT remains a comparison baseline.
- `detect_points_fast` now has committed equivalence tests against `detect_points` (breaks, missing observations, pooled tracks, no-change series).
- Edge cases (commit after a9e4c43): `inventory()` only lists the current ZIP set and raises on missing/stale clips; the cache key covers every segment's ID and geometry (re-segmenting the same line invalidates it); PELT returns no breaks for all-missing/too-short input; reporting with zero candidates yields nulls instead of failing (`feasibility.phase1_report`). Tested on synthetic data; the real-data results are unaffected (report logic verified equal to the previous notebook cell).
- **Rerun (10 Nov 2026, commit 2125c12):** the committed notebook was executed in Colab with a fresh cache (all 27 ZIPs re-clipped) and compared with the archived first run. Route, per-file counts, the 140,563 points, the 37,198 candidates, every detector/evidence value (max abs diff 0.0) and both rankings (Spearman 1.0, identical top-10 order) are identical: [`results/phase1_rerun_comparison.json`](../results/phase1_rerun_comparison.json). `results/phase1_feasibility.json` is now the file written by the notebook itself. This confirms reproducibility of the pipeline, not the validity of the detector.
- **Date-order bug (found 10 Nov 2026, fixed in 5f33456).** The notebook concatenated clips whose date columns are `YYYYMMDD` strings; `pd.concat` keeps each file's new dates at the end instead of sorting them, and the detector measured time from the first column and placed breaks by column position. On the Phase 1 frame this misplaced break dates for 10,918 points (tracks 139 and 015; 6,330 by > 30 days, 3,614 by > 6 months) and suppressed 402 candidates. All detector, PELT and calibration entry points and `load_l2b` now sort columns (`detect.chronological`, duplicates raise), with regression tests for the notebook's concat pattern and arbitrary column permutations. The notebook was rerun end to end (v3): points, coverage and inventory are unchanged; candidates 37,198 → **37,600** (none lost); ranking Spearman v2→v3 0.955 (A) / 0.953 (B), top-25 overlap 21 / 22. Numbers in this summary are v3: [`results/phase1_rerun_comparison_v2_v3.json`](../results/phase1_rerun_comparison_v2_v3.json). The earlier v1/v2 equality check confirmed reproducibility only; it could not catch this, because both runs had the same bug. `results/phase1_inventory.csv` is now the file written by the current notebook (per-file track, orbit, first/last date, epochs).

## Reproduce
`notebooks/01_feasibility.ipynb` in Google Colab (CPU); step 3 writes the per-file inventory, step 5 writes `phase1_feasibility.json`, step 6 writes `segments_ranked.csv`. EGMS ZIPs (~6.9 GB) are not in this repository; download the 2020–2025 L2b files for the corridor from the EGMS Explorer.
