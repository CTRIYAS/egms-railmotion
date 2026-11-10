# Phase 1 — feasibility summary (preliminary)

**Date:** 10 Nov 2026 · **Decision:** GO (meets preferred coverage gates) · Machine-readable: [`results/phase1_feasibility.json`](../results/phase1_feasibility.json)

This phase answers one question: is there enough public EGMS data along the corridor to run the experiment? It does **not** validate the detector. Coverage passes; detector reliability is still open (see "Open issues").

## Corridor
- Rheintalbahn (DB line 4000), Karlsruhe Hbf – Offenburg, routed station-to-station through OpenStreetMap relation 4234481 (`route=tracks`, "4000 Mannheim - Konstanz").
- OSM geometry from Geofabrik extracts (RB Karlsruhe + RB Freiburg) read with pyosmium; the public Overpass API was saturated on the day of the run, so the Overpass loader is kept only as a fallback.
- Routed length **70.89 km** (gate 60–85 km) → **284 segments of 250 m**.
- Station check: Ettlingen West, Malsch, Rastatt, Baden-Baden, Bühl (Baden), Achern, Appenweier and Offenburg all lie within 19 m of the centreline. Durmersheim is 5.4 km away (line 4020), confirming the route did not follow the parallel line.

## Data
- Copernicus EGMS **L2b**, file tag `2020_2025_1` (all files). The production date in the sample file's metadata is 17 May 2026.
- Acquisition dates checked per track from the files themselves:

| Track | Orbit | Files reaching corridor | Points ≤ 200 m | First | Last | Epochs |
|---:|---|---:|---:|---|---|---|
| 015 | ASC | 5 | 58,254 | 2020-12-03 | 2025-11-25 | 198–201 |
| 066 | DSC | 5 | 74,191 | 2020-12-01 | 2025-11-29 | 191–192 |
| 088 | ASC | 3 | 61,370 | 2020-12-02 | 2025-11-30 | 202 |
| 139 | DSC | 5 | 60,285 | 2020-12-06 | 2025-11-28 | 199–200 |

- The "2020–2025" label therefore means roughly **Dec 2020 – Nov 2025 (~5 years)**. Sampling is 6-day until the loss of Sentinel-1B (Dec 2021), then 12-day.
- 27 ZIPs were downloaded for a buffered search box; 15 reach the 200 m corridor, 12 are edge bursts with no points in the buffer.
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
1. **Candidate rule is not selective on real data.** 26.5 % of points meet dBIC ≥ 10 and |Δv| ≥ 3 mm/yr, so every segment has candidates and the candidate-segment gate is met trivially. Share by threshold: dBIC ≥ 30 → 13.2 %, ≥ 50 → 7.1 %, ≥ 100 → 1.9 %. Temporally correlated residuals (which a BIC with an iid assumption does not account for) are **one plausible cause, not an established one**; others include unmodelled non-linear or seasonal signal. Phase 2 will measure the false-alarm rate (e.g. on stable or synthetic-null series) before any threshold is used to select review cases.
2. **Rank A vs Rank B are nearly identical** under the frozen v1 rule (Spearman 0.988; 18 of top-25 shared). Evidence shares are small (median neighbour agreement 0.036, cross-geometry 0.034 among candidates) while denominators are large (median 70 neighbours within 50 m, 197 other-geometry points within 100 m). Before the blind review, the ranking rule will be **frozen** after checking score scaling, neighbour counts and agreement denominators for errors. Rank B will not be tuned simply to make it differ from Rank A.
3. **Edge pile-up:** 6.7 % of candidate breaks fall within 30 days of the earliest allowed break date (start + 6 months).

## Preliminary ranking (for orientation only, not reviewed)
Values are **line-of-sight (LOS) velocity changes**, not vertical displacement.
- Segments 149–150 (chainage 37.25–37.75 km, between Baden-Baden and Bühl): ~half of points are candidates; median Δv_LOS −5.0 / −3.5 mm/yr.
- Segments 281–282 and 274 (Offenburg station area, 68.5–70.5 km) and segment 1 (Karlsruhe Hbf): station areas at the corridor ends rank high and need checking for buildings/yard effects.

## Scope
Not a safety assessment. Cross-geometry agreement is consistency evidence, not proof of deformation. Independent personal project; no affiliation with DB or any EGMS/InSAR provider.

## Reproduce
`notebooks/01_feasibility.ipynb` in Google Colab (CPU). EGMS ZIPs (~6.9 GB) are not in this repository; download the 2020–2025 L2b files for the corridor from the EGMS Explorer.
