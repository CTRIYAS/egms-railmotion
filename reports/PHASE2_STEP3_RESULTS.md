# Phase 2, step 3 — time-varying noise, timing vs nulls, break years, spatial blocks: results

Plan: [`PHASE2_STEPS3-5_PLAN.md`](PHASE2_STEPS3-5_PLAN.md) (committed 4c99cef before the run). Run: `scripts/run_phase2_steps3_5.py` at 225eb8c, seed 1, Colab CPU (step 3–5 total 18 min). Data: Phase 1 v3, 140,563 series; the rebuilt series reproduce v3 exactly (37,600 candidates, identical flags and break dates). Machine-readable: [`results/phase2_step3.json`](../results/phase2_step3.json); post-hoc null: [`results/phase2_posthoc_block_tv_dm.json`](../results/phase2_posthoc_block_tv_dm.json). **No threshold or rule changed.**

## 3a. Time-varying-noise nulls
Series flagged at dBIC ≥ 10 (|Δv_LOS| ≥ 3 mm/yr), count of 140,563:

| Source | dBIC ≥ 10 | ≥ 30 | ≥ 50 | ≥ 100 | dBIC for 5 % / 1 % FAR |
|---|---:|---:|---:|---:|---|
| Real | 37,600 (26.75 %) | 18,716 | 10,076 | 2,625 | — |
| `ar1_tv` (pre-registered) | 1,918 (1.36 %) | 283 | 88 | 5 | 0.7 / 12.8 |
| `block_tv` (pre-registered) | 25,984 (18.49 %) | 12,018 | 5,961 | 1,128 | 45.1 / 93.0 |
| `block_tv_dm` (**post-hoc**) | 1,250 (0.89 %) | 120 | 13 | 2 | −0.5 / 9.2 |

**Design problem in the pre-registered `block_tv` null (found after the run).** It resamples residuals within each acquisition-year window *without removing the window's mean residual*. Each window therefore keeps its year-scale departure from the no-break model (offset + trend + annual term), and the resampled series carry level/trend changes at the window boundaries. It is not break-free by construction, so its 18.5 % is not a false-alarm rate. Its flagged breaks sit mostly inside the window (edge share of flagged 1.4–2.0 %) and in 2022–2024, consistent with steps at the window boundaries.

`block_tv_dm` — added afterwards, labelled post-hoc, commit 4a69e0d — removes each window's mean before resampling and keeps the window's variance and short-range correlation. It flags 0.89 %.

Reading, within these limits:
- The tested nulls with time-varying noise variance (`ar1_tv`, and post-hoc `block_tv_dm`) do not explain the observed flag rate.
- The `block_tv` result shows that the year-scale residual structure of the real series, resampled within its year, is enough to trigger flags at 18.5 %. This describes the residuals; it does not identify their origin (non-linear motion, processing or reference effects, model misfit are all possible).

## 3b. Timing: real vs nulls (share of best breaks in the first/last allowed month, 2021-06 and 2025-05)

| Source | Edge share, all series (per track) | Flagged series: count / edge share |
|---|---|---|
| Real | 19.8–22.4 % (non-candidates 23.4–26.3 %) | 37,600 / 10.4–12.4 % |
| `iid` | 29.9–31.6 % | 2 flags (not interpreted) |
| `ar1` | 28.9–30.9 % | 1,565 / 21.9–27.9 % |
| `block` | 28.7–31.4 % | 4,378 / 24.8–29.1 % |
| `ar1_tv` | 28.8–30.7 % | 1,943 / 26.7–33.5 % ¹ |
| `block_tv_dm` (post-hoc) | 31.2–33.4 % | 1,250 / 34.8–42.2 % |

¹ 3a and 3b draw their nulls in separate runs with the same seed but different random-number sequences (3a generates two null types, 3b five), so `ar1_tv` flags 1,918 in 3a and 1,943 in 3b. `block_tv_dm` (post-hoc) uses one null type in both and matches (1,250).

- Under the pre-registered rule: break-free nulls put **more** best breaks into the two edge months (29–33 %) than the real data (20–22 %). The edge concentration is reproduced by the break search on no-break data, which is consistent with a boundary effect of the search. It does not establish that every edge-month candidate is spurious.
- Real flagged series are **less** edge-concentrated (10–12 %) than null flags (22–42 %). Excluding edge-month candidates would remove a fifth to two-fifths of null flags but only about a ninth of real flags. That remains a separate, documented candidate-rule decision; nothing is excluded here.

## 3c. Break-year counts (flags ÷ all eligible series of the track; 2021 and 2025 are partial years)

| Source | 2021 | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|---|
| Real (4 tracks) | 4.2–5.0 % | 4.8–5.3 % | 4.9–6.0 % | **7.8–8.8 %** | 3.5–3.7 % |
| `ar1` | 0.24–0.36 % | 0.18–0.22 % | 0.10–0.16 % | 0.21–0.26 % | 0.17–0.32 % |
| `block` | 0.86–1.08 % | 0.54–0.56 % | 0.30–0.40 % | 0.49–0.58 % | 0.53–0.84 % |
| `ar1_tv` | 0.25–0.38 % | 0.15–0.16 % | 0.09–0.17 % | 0.24–0.35 % | 0.45–0.50 % |
| `block_tv_dm` (post-hoc) | 0.27–0.29 % | 0.05–0.09 % | 0.04–0.09 % | 0.11–0.16 % | 0.30–0.39 % |

- The break-free nulls are roughly U-shaped (highest in the partial edge years, lowest in 2022–2023) and stay ≤ 1.1 % in every year.
- The real data are highest in 2024 in all four tracks (both orbits); the nulls do not reproduce this. Descriptive only: no cause is attributed. (The non-break-free `block_tv` also peaks in 2024 at 7.6–7.9 %; given its design problem this is noted, not interpreted.)

## 3d. Station vs open line — contiguous spatial blocks
Difference in pooled candidate share (station − open line) = −7.9 pp.

| Resampling unit | 95 % interval |
|---|---|
| 250 m segments, independent (step 2) | −10.3 to −5.4 pp |
| contiguous 2 km blocks (8 segments) | −11.5 to −5.2 pp |
| contiguous 5 km blocks (20 segments) | −10.9 to −5.0 pp |

The intervals widen slightly with contiguous blocks and still exclude zero. It remains an association; no attribution to surface type.

## Not decided here
- Treatment of edge-month candidates (exclude, re-test, keep) and any threshold change: separate documented decision before review selection.
- Whether the year-scale residual structure should be modelled (e.g. a smoother baseline than linear + annual) is a detector-design question for the documented rule decision, not something tuned here.
