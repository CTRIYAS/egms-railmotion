# Phase 4 results: Rank A vs Rank B, reviewer 1 (v1.0)

Date 13 Dec 2026. Analysis run 9 Dec 2026 exactly as fixed in [PHASE4_HUMAN_REVIEW_PROTOCOL.md](PHASE4_HUMAN_REVIEW_PROTOCOL.md) §6 and Amendments 1–2. Machine-readable output: [`results/phase4_results.json`](../results/phase4_results.json), written directly by [`scripts/run_phase4_analysis.py`](../scripts/run_phase4_analysis.py) from the raw form and the key. The script checks both input hashes, validates the form strictly with [`scripts/phase4_map_validate.py`](../scripts/phase4_map_validate.py) (it stops on a wrong header, a duplicate, missing or unknown case ID, or an invalid label) and writes no reviewer comments.

**Labels are one reviewer's visual segment-level support, judged from plots. They are not physical ground truth and not independent confirmation of exact neighbour agreement. Values are LOS. Nothing here is a safety assessment.**

## Summary
- The reviewer gave **no segment-level YES in any of the 100 cases**. Primary precision@10 and @25 are 0 for both rankings.
- By the interpretation rule (§6.5) the result is **no demonstrated improvement (inconclusive)**. With zero positives the primary metric cannot separate the rankings; this does not establish that the rankings are equivalent.
- The reviewer found no segment-level support under the review definition in this packet. This does not prove that no deformation is present.
- Sensitivity S-IT (segment YES or individual-trace YES, denominator k) is descriptive only: B 1/10 and 1/25, A 0/10 and 0/25. The single positive is R003 (segment 213). Bootstrap intervals include 0, and the descriptive advantage is insufficient to demonstrate improved ranking.
- 10 cases received an individual-trace YES; only one of them is in any top-25 list, and four are among the 20 lowest Rank B comparison cases.

## Reviewer and inputs
- Reviewer 1 (primary reviewer = first independent reviewer): **Dr Yuan-Kai (Kai) Liu**, Stanford University; named with his permission (email, 9 Dec 2026).
- `reviewer_info.csv`: 7 years InSAR (PS/SBAS deformation studies); no prior involvement in RailMotion; had not seen rankings, scores, the Space, any report or earlier labels; did not look up locations; reviewed the practice cases; asked no questions before scoring; started 1 Dec, completed 8 Dec 2026; **reported total time ≈ 15 minutes** (≈ 9 s per case), against the 2–3 h estimate in the instructions (A5).
- Packet sent: v3.1 (`6995dcf3…`), 17 Nov 2026.
- Completed form `review_form.csv` SHA-256 `09f3b226ffab3803083f82aa4515309f50ff4d49b40f4cb30ca2e3e4fd2f3762`, committed in [PHASE4_LABEL_FREEZE.md](PHASE4_LABEL_FREEZE.md) (6e53c7f, 9 Dec 2026 16:00 UTC) **before** the key was joined. Raw forms are kept outside the repository.
- Case key `key.csv` SHA-256 `6b3fd1aa…` and frozen ranking `segments_ranked_frozen.csv` `2b3e959a…`, both matching §3.

## Validation (A3)
100 rows; R001–R100 each once; both label fields filled with `y` / `n` / `u` only; no blanks; no invalid values. The reviewer's notation (`y`/`n`/`u` = YES/NO/UNSURE; `LL`, `UL`, `Dsc` = panel or track notes) was stated in his covering email and he confirmed our reading on 9 Dec. Reason text is present for 14 rows; the 86 rows without a reason are all NO / NO. Case-set check after the join: top-25 union 36, shared 14, 20 low comparison cases; every top-10 and top-25 case of both rankings has a valid label.

## Label counts
| | Segment-level YES / NO / UNSURE | Individual-trace YES / NO / UNSURE |
|---|---|---|
| All 100 | 0 / 100 / 0 | 10 / 88 / 2 |
| 20 low comparison cases | 0 / 20 / 0 | 4 / 15 / 1 |
| A top 10 / B top 10 | 0/10/0 · 0/10/0 | 0/10/0 · 1/9/0 |
| A top 25 / B top 25 | 0/25/0 · 0/25/0 | 0/25/0 · 1/24/0 |

The 3 × 3 cross-table of segment-level by individual-trace labels has non-zero cells only in the segment-NO row (all 100: 10 / 88 / 2).

## Primary metric (§6.2, §6.4)
| k | A | B | B − A | 95 % block bootstrap of B − A |
|---|---|---|---|---|
| 10 | 0/10 | 0/10 | 0 | [0, 0] |
| 25 | 0/25 | 0/25 | 0 | [0, 0] |

**The [0, 0] intervals are degenerate:** every reviewed segment is labelled NO, so every resample gives 0 for both rankings. They do not show that the rankings are equivalent, and they do not capture uncertainty from reviewer judgement or case selection; the block bootstrap resamples corridor blocks only.

Ambiguity bounds [yes/k, (yes+unsure)/k] are [0, 0] for every list. Sensitivities (unsure as yes; unsure excluded) are identical. Same-track neighbour agreement (D2) was not computed.

Discordant cases (in one top-k list only) are all segment-level NO: k = 10, 7 per side; k = 25, 11 per side (listed in the JSON).

## Sensitivity S-IT (A3), descriptive
| k | A | B | B − A | 95 % block bootstrap |
|---|---|---|---|---|
| 10 | 0/10 | 1/10 | +0.10 | [0, 0.375] |
| 25 | 0/25 | 1/25 | +0.04 | [0, 0.15] |

S-IT cannot by itself support "Rank B improves prioritisation"; the descriptive advantage is insufficient to demonstrate improved ranking. Ambiguity bounds equal the point values (no UNSURE in any top-k list). Bootstrap: corridor blocks `seg_id // 8` (≈ 2 km), 34 blocks containing reviewed cases, 2,000 resamples, seed 20261111 (`numpy.random.default_rng`); no resample had an empty top-k list.

## Where the individual-trace YES / UNSURE cases sit
| Case | Segment | Rank A | Rank B | Trace label | Low comparison |
|---|---|---|---|---|---|
| R003 | 213 | 44 | 8 | YES | |
| R006 | 109 | 141 | 97 | YES | |
| R068 | 92 | 80 | 134 | YES | |
| R048 | 222 | 119 | 135 | YES | |
| R022 | 98 | 177 | 169 | YES | |
| R023 | 215 | 196 | 180 | YES | |
| R007 | 113 | 214 | 215 | UNSURE | |
| R005 | 40 | 259 | 265 | YES | yes |
| R019 | 46 | 272 | 267 | YES | yes |
| R069 | 79 | 268 | 268 | YES | yes |
| R065 | 49 | 280 | 279 | YES | yes |
| R018 | 81 | 279 | 280 | UNSURE | yes |

These are 10 cases with an individual-trace YES, not necessarily 10 distinct traces. The reviewer stated that none of the traces he flagged were on ascending tracks; his notes give the panel (LL, UL) or "Dsc".

## Error analysis (descriptive)
- Both rankings' top lists were dominated by strong detections without segment-level visual support. This is consistent with the hypothesis from the exploratory AI review that many strong detections resemble steps, temporary excursions or boundary effects rather than sustained rate changes; that hypothesis remains supported by visual examples only and is not tested here.
- Individual-trace YES cases occur at least as often in the low comparison group (4 of 20) as in the top-25 union (1 of 36). With these counts this is descriptive, not evidence that the rankings are inverted.

## Limitations and disclosures
- One reviewer. A second independent reviewer is being recruited; any second rater will be added by a dated protocol note and reported separately with agreement (counts and Cohen's κ per field), as v1.1.
- Short reported review time, disclosed above. It does not by itself invalidate the labels.
- The case set is enriched (§4) and not representative of the 284 segments; no population precision or real-world reliability is claimed.
- Dependence between labels and ranking features (A4) is not removed by S-IT.
- The 100 cases were explored in a non-blind AI review on 11 Nov 2026 and in an informal external commentary on R001–R020 on 16 Nov (§7, A6). Neither is a label source.
- The baseline is unchanged since 7060ca5. Any detector or ranking revision makes these 100 cases development cases; a revised method needs new held-out cases or another corridor.

## Deviations from the protocol
None in the analysis. Choices not spelled out in the protocol: the RNG implementation, and that resamples with an empty top-k list would be dropped (none were).

## Reproduction and tests
```bash
pip install -e ".[dev,ml]"
python scripts/run_phase4_analysis.py review_form.csv key.csv results/phase4_results.json
pytest -q
```
The raw form and key are kept outside the repository; the script refuses inputs whose SHA-256 differs from the committed values. Test record is in the section below.

### Test record
- Commit `404c2223bdde821bccd2ed86a5e17d58b6e2a184`, fresh clone, Python 3.13.18 (numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, lightgbm 4.7.0, scikit-learn 1.10.0, pytest 9.2.0), 13 Dec 2026.
- `pip install -e .[dev,ml]` then `pytest -q`: **76 passed**, 0 failed, 0 skipped (16 deprecation warnings).
- `python scripts/run_phase4_analysis.py review_form.csv key.csv out.json` reproduces `results/phase4_results.json` byte for byte (`cmp`).
- No CI (GitHub Actions) is configured for this repository; this record is the test evidence for v1.0.
