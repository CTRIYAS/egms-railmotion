# Phase 2, step 2 — diagnostics of the candidate flags: results

Design fixed beforehand in [`PHASE2_DIAGNOSTICS_PLAN.md`](PHASE2_DIAGNOSTICS_PLAN.md) (commit 1be366f, before any real-data run). Input: Phase 1 v3 point table, 140,563 points, 37,600 candidates (current rule, unchanged). Machine-readable: [`results/phase2_diagnostics.json`](../results/phase2_diagnostics.json), monthly counts [`results/phase2_break_months.csv`](../results/phase2_break_months.csv). All results are descriptive; **no threshold, candidate rule or ranking rule was changed.**

## D1 — Break timing per track
The detector may place a break in 48 calendar months per track (Jun 2021 – May 2025; uniform share 2.1 %).

| Track | Orbit | Candidates | Top candidate months (share) | Non-candidates: top months (share) |
|---:|---|---:|---|---|
| 015 | ASC | 8,117 | 2021-06 (5.7 %), 2025-05 (5.0 %), 2024-07 (3.9 %) | 2021-06 (13.0 %), 2025-05 (11.0 %) |
| 066 | DSC | 10,857 | 2021-06 (7.4 %), 2025-05 (5.0 %), 2025-02 (3.1 %) | 2021-06 (12.8 %), 2025-05 (10.9 %) |
| 088 | ASC | 9,624 | 2021-06 (6.4 %), 2025-05 (4.0 %), 2024-09 (3.4 %) | 2021-06 (13.6 %), 2025-05 (9.8 %) |
| 139 | DSC | 9,002 | 2021-06 (6.6 %), 2025-05 (5.1 %), 2024-09 (3.5 %) | 2021-06 (14.1 %), 2025-05 (12.3 %) |

- The two most frequent months in every track are the **first and last allowed months** of the break search window (first acquisition + 6 months, last acquisition − 6 months). Together they hold 10–12 % of candidate breaks and **23–26 % of non-candidate best breaks**.
- Under the pre-registered comparison, a pile-up that is stronger among non-candidates is **consistent with** a boundary effect of the break search rather than a property of the flagged series; it does not establish the cause. It is the same effect as the "edge pile-up" noted in Phase 1 and appears at both ends of the window. Before any decision on edge-month candidates, the timing distribution is compared with the simulated nulls (step 3).

## D2 — Coincidence across tracks
- The two edge months coincide across all four tracks and both orbits by construction of the window (all tracks start in early Dec 2020 and end in late Nov 2025), so this coincidence carries no information about a shared event.
- The third-ranked (interior) months differ by track: 2024-07 (015), 2025-02 (066), 2024-09 (088 and 139). In the other tracks these months hold 1.6–3.6 % of candidates, close to the 2.1 % uniform share. Track 088 (ASC) and 139 (DSC) share 2024-09 at 3.4–3.5 %; this is a weak coincidence that warrants a look at the time series, not evidence of a common cause.

## D3 — Spatial extent of the top month (2021-06, the window's first month)
Every track's top month reaches 60–70 % of the segments where the track has points, along the whole corridor (chainage 0–70.75 km; track 088 from 15.5 km). This spread is what a boundary effect of the break search would produce; a localised event would not. It is consistent with, not proof of, that explanation.

## D4 — Calendar month
Candidate breaks are spread over all calendar months (5.5–13 % per month per track). May and June are elevated (10–13 %) and are elevated more among non-candidates (15–19 %); these are the calendar months of the two edge months, so D4 shows the same window effect as D1 and gives no separate indication of residual seasonal misfit.

## D5 — Station areas vs open line
Stations: 19 OSM `railway=station|halt` nodes within 300 m of the centreline; 67 of 284 segments have their midpoint within 500 m of one.

| Class | Segments | Points | Candidates | Pooled share | Median segment share |
|---|---:|---:|---:|---:|---:|
| Station | 67 | 50,991 | 11,065 | 21.7 % | 22.5 % |
| Open line | 217 | 89,572 | 26,535 | 29.6 % | 31.0 % |

Difference (station − open line): **−7.9 percentage points**; 95 % interval −10.3 to −5.4 from a bootstrap that resamples 250 m segments **independently**. Neighbouring segments are likely correlated, so this interval is probably too narrow; a contiguous-block bootstrap is run in step 3 before any stronger uncertainty claim. Station segments carry more points per segment (≈ 760 vs ≈ 410) and a **lower** candidate share. This is an association; it does not attribute flags to any surface type. It does not support the idea that station/building areas drive the excess flag rate.

## Summary (within the pre-registered rules)
- The most visible structure in break timing is a pile-up at both ends of the allowed window, stronger among non-candidates than candidates: consistent with a boundary property of the break search (to be compared with the nulls), not evidence of a shared event or of a processing artefact.
- Away from the window edges no month stands out sharply in any track (interior maximum 3.5–4.4 % vs 2.2 % uniform); the interior months that coincide between tracks do so weakly.
- Station segments have a lower candidate share than open-line segments (independent-segment interval; spatial-block interval pending).
- None of this identifies why 26.75 % of real series are flagged against ≤ 3.2 % under the tested nulls.

## Exploratory observations (not pre-registered; to be tested separately)
- Interior candidate counts rise over time (by best-break date, which the detector itself chooses — see step 3 for counts against all eligible series and against the nulls): in every track 56–57 % of candidate breaks fall in the second half of the window (Jun 2023 – May 2025), and the full-year candidate count in 2024 is about 1.6× that of 2022 in each track. Possible contributors include the change in sampling and noise over the archive, non-linear motion late in the series, and the shorter post-break segment for late breaks; none has been tested.
- Edge-month breaks (10–12 % of candidates) may correspond to curvature at the series ends rather than a break; whether to exclude or re-test them is a candidate-rule question and is deferred to the documented threshold/rule decision.

## Next
1. Test the exploratory observations above with a pre-registered check (e.g. flag rate by break year within each track; nulls with time-varying noise).
2. PELT benchmark.
3. Audit and freeze Rank A/B before the blind review.
4. Duplicate physical measurements across overlapping bursts.
