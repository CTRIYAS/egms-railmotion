# Phase 4: human review protocol (Rank A vs Rank B)

Date 11 Nov 2026. **Committed before any human reviewer has seen the evaluation cases, and after an exploratory AI review of the same cases.** This is a protocol fixed before human review. It is **not** a preregistration made before all exploration of these cases. See [Disclosure](#disclosure).

## 1. Question and scope
Does Rank B (detector + neighbour, cross-geometry and candidate-share evidence) put segments with a visually convincing sustained rate change higher than Rank A (strongest point only)?

The review target is a **visually convincing sustained change in satellite-measured displacement rate, supported by multiple nearby measurements**. A "yes" label is not confirmation of physical deformation, of its cause or of railway condition. Nothing in this phase is a safety assessment.

## 2. Frozen baseline
- Baseline commit: `7060ca5da54c14b71bfc5b34797cb01636a223ea` (rank rule v2, [PHASE2_DECISIONS.md](PHASE2_DECISIONS.md)). Detector, thresholds, evidence calculations and ranking code are unchanged at this protocol's parent commit (`git diff 7060ca5 HEAD -- src/` adds only `lgbm.py`, which is not used by Rank A or Rank B).
- Rankings: `results/phase2_frozen_ranking.json` (284 segments; Rank B top 10: 150, 149, 148, 15, 271, 281, 1, 213, 105, 274).
- No detector, threshold, evidence or ranking change, and no ML tuning, is allowed until the human labels are frozen and the comparison in §6 is reported.

## 3. Review inputs (SHA-256)
Inputs are kept outside the repository (raw data never committed).

| File | SHA-256 |
|---|---|
| `segments_ranked_frozen.csv` | `2b3e959aff0ff48817b50d81fb125b0bbcc405eb065a75b0ff789a09654d171e` |
| `points.parquet` (v3) | `18964bcc3eebb8743d7af1f56d256952cecf7329c472e466159e7fef160f762e` |
| `centerline_segments.geojson` | `4346f01749c9b8afc3d6db7f65bb571300d21d48de3af8448fa819e0af049947` |
| 18 clipped EGMS L2b `2020_2025_1` tables | listed in `input_checksums.json` of the review bundle (hash below) |
| `build_packet.py` (plot generator) | `3d0f0dbc8450e04a939928a26dc7c6ba548f19b3a3361300475ae62e1b0c1785` |
| Case-to-segment key `key.csv` (organiser only) | `6b3fd1aa123aa9d07198e97ba810f8227c8187171f4f4bfaf7528b947d267ea3` |
| Display manifest `display_manifest.csv` (organiser only) | `96bf6075109478df1de19c43d634e385d54e6596352e950da0029be376f668f8` |
| Original evaluation packet `human_review_packet.zip` (plots, as built) | `37f3fb5cdae2ea4fe319edfcbaefdabccc3f6954cd00659cce34da5cf936d926` |
| **Reviewer packet v2 `human_review_packet_v2.zip` (the one sent)** | `eaf2c6b7c3f45c2c55fbf1fac2ae65d0312a2b703ebc8f958870a4ca2d5e791b` |
| Full review bundle `RailMotion_AI_Review_100.zip` (organiser only) | `abbdc5fa87b2eec6a9c54a3d9d43c5eb94ea6e30533d275a6cc9f3e3d315f50f` |

Packet v2 contains the same 100 evaluation plots and `index.html` order as the original packet, plus reviewer-facing scoring instructions, five synthetic practice plots and a reviewer information form. It contains no scores, ranks, original segment IDs, case key, detector dates, fit lines or AI labels.

## 4. Case set
100 segments of 284, selected with seed `20261111`:
- the union of Rank A top 25 and Rank B top 25 (36 segments; 14 shared);
- the 20 lowest Rank B segments outside that union (**comparison cases, not known negatives**);
- 44 segments sampled uniformly without replacement from the rest.

Cases carry opaque IDs (R001–R100) assigned at random and are shown in a shuffled order. Every case uses the same plot design and the same scoring rule whichever ranking selected it. The set is deliberately enriched and is not representative of all 284 segments.

## 5. Labelling
Reviewer-facing rules are in `SCORING_INSTRUCTIONS.md` inside packet v2. In summary:
- **yes:** several nearby traces change to a new, steady slope at roughly the same time, with enough data before and after.
- **no:** adequate data, no convincing sustained rate change.
- **unsure:** ambiguous, a single convincing trace, conflicting traces, gaps, change only near the start or end, or an unreadable plot.
- Isolated steps (level shifts), temporary excursions, ordinary seasonal variation, boundary effects and single outliers are not sustained rate changes.
- Cross-geometry agreement may support a judgement but is not required. Disagreement between geometries is not automatically an artefact.
- Each label has a short reason.

**Pilot and rubric freeze.** The reviewer first looks at five synthetic practice plots (not evaluation cases). Questions are answered before evaluation scoring starts. Any wording change to the rubric is made then, recorded in a dated note appended to this file, and the rubric is frozen before the first evaluation case is scored. No rubric change after that.

**Reviewer information.** `reviewer_info.csv` records InSAR experience, prior involvement in RailMotion, and any prior exposure to rankings, the Space, reports or AI judgements. It is reported with the results. Exposure does not exclude a reviewer automatically; it is disclosed.

## 6. Analysis (fixed now)
Primary reviewer = the first independent human reviewer. A second reviewer, if obtained, is reported separately with agreement (counts and Cohen's κ); an adjudicated label set, if made, is secondary.

1. **Freeze first.** On receipt, validate the form (100 rows, allowed labels only, case IDs match). Record missing or invalid entries. Hash the completed form (SHA-256) and commit the hash **before** the case key is joined.
2. **Primary metrics.** For each ranking R ∈ {A, B} and k ∈ {10, 25}: precision@k = yes / k, with unsure retained in the denominator. A metric is computed only if all k top-ranked cases have a valid label; otherwise it is reported as *not computed* with the number missing.
3. **Also reported:** yes / no / unsure counts per top-k list; ambiguity bounds [yes/k, (yes+unsure)/k] (these are **not** confidence intervals); label counts for all 100 cases and for the 20 low comparison cases; missing responses.
4. **A vs B.** Both rankings are scored with the same frozen labels. The difference B − A at each k depends only on the cases in one top-k list and not the other; these discordant cases are listed (k = 25: 11 per side). Uncertainty: block bootstrap over contiguous corridor blocks (block = `seg_id // 8`, i.e. 8 consecutive 250 m segments, ~2 km; seed `20261111`; 2 000 resamples). In each resample, blocks containing reviewed cases are drawn with replacement; for each ranking, precision@k is recomputed as yes / n over the resampled cases whose frozen rank is ≤ k (top-k membership is fixed by the frozen ranks and never recomputed), and B − A is taken within the same resample, so shared cases and spatial dependence are carried through. Intervals are labelled with the resampling unit and number of blocks. With k ≤ 25 these intervals are wide and descriptive.
5. **Interpretation rule.** "Rank B improves prioritisation" is stated only if B − A > 0 at both k = 10 and k = 25 **and** the block-bootstrap 95 % interval at k = 25 excludes 0. Otherwise the result is reported as *no demonstrated improvement* (inconclusive, or negative if B − A < 0 at both k). No population precision or real-world reliability is claimed.
6. **Sensitivities (labelled as such):** unsure counted as yes; unsure excluded; same-track neighbour agreement (D2) if computed.

## 7. Disclosure
- These 100 cases were **previously explored** by an AI visual review on 11 Nov 2026 (bundle hash in §3; AI label file SHA-256 `45d27b485e2b64b7c58e2aafeb0fb2e29d5dd2cc03787352a66bafe44ee7c857`). That review was **not fully blind**: before plotting, the AI had seen the ten Rank B top segment IDs in PHASE2_DECISIONS.md. Its protocol was frozen locally and was not committed to this repository before it ran.
- The AI review is exploratory. Its labels are not combined with, or used to adjudicate, human labels. Rank B has not demonstrated an improvement in it, and its uncertain labels do not show that B is worse.
- The baseline has remained unchanged since 7060ca5; nothing was tuned on these cases. If the detector or ranking is later revised using what was learned here, these 100 cases become development cases and the revised method must be evaluated on new held-out cases or another corridor.
- The AI review report, AI labels, case key and real-data rankings are kept from the reviewer. The project's Hugging Face Space and report stay private until the human labels are frozen.

## 8. After review
Report results in `reports/PHASE4_RESULTS.md` with the label-file hash, reviewer information, all §6 outputs and the disclosures above. Any deviation from this protocol is listed and labelled.
