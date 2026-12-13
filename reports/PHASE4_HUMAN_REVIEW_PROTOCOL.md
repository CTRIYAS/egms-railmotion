# Phase 4: human review protocol (Rank A vs Rank B)

Date 11 Nov 2026. **Committed before any human reviewer has seen the evaluation cases, and after an exploratory AI review of the same cases.** This is a protocol fixed before human review. It is **not** a preregistration made before all exploration of these cases. See [Disclosure](#disclosure).

**Amended 16 Nov 2026 by [Amendment 1](#amendment-1-16-nov-2026), before any packet was distributed and before any human label was collected. Where they differ, Amendment 1 supersedes §3 (packet sent), §5 (form fields) and §6 (validation, sensitivities).**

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

## Amendment 1 (16 Nov 2026)
Recorded before any reviewer packet was distributed and before any human label was collected. Reviewer invitations were sent on 16 Nov 2026; no packet version has been sent to anyone as of this amendment. Packet v2 is superseded and is not to be sent.

### A1. Reviewer packet v3 (the one to send)
| File | SHA-256 |
|---|---|
| **`human_review_packet_v3.zip`** | `acbdec2d59c3be3b63d2468abd65284c4239230519c54834818dd0bd872aec85` |
| 100 evaluation plots `plots/R001.jpg`–`R100.jpg` (manifest: SHA-256 of the sorted lines `<sha256>  <path>`) | `c5e7e59075dd871e301f997d689b5319115f248dc40b9546b9af5911127598a2` (identical in v2 and v3) |
| `SCORING_INSTRUCTIONS.md` | `d8dac73134a437ffbf75ce7e45a7700e6ba27e7b929bee8cb27ce0db81d332f2` |
| `README.txt` | `47b2818aa3704de1b012c99fa45c522d21af12af53ce1851a624d777b9e1300c` |
| `index.html` | `0d41268f3a958a35cb0928f594afa2e6d631b3b53d6c4351c02f98b1e51fe38c` |
| `review_form.csv` | `b56b643d1c823b57fb86b0a471683f1a417605520f9cbc24438feca3876930d2` |
| `practice/P1.jpg` | `dfe4d196dd997e22dd5fb3e6d6100fb57483999bd5ae1df17f9b02d29bd1a131` |
| `practice/P2.jpg` | `e20b8bbe0a977470efb7225befcaf7efb14999aac8cf917a0103d182515a4f35` |
| `practice/P3.jpg` | `ec97f755e6ccb8c7f926eecf0273238604ceef5af5f615b5c59fee79b754e738` |
| Unchanged from v2: `practice.html`, `reviewer_info.csv`, `practice/P4.jpg`, `practice/P5.jpg` | `fc71fdcd…`, `d14616ee…`, `15d909a4…`, `77e95ff2…` |
| Case-to-segment key `key.csv` (organiser only, unchanged) | `6b3fd1aa123aa9d07198e97ba810f8227c8187171f4f4bfaf7528b947d267ea3` |

Verified when v3 was built: all 100 evaluation plots are byte-identical to v2; the case set, the opaque case IDs, the `index.html` display order and the `review_form.csv` row order are unchanged. No real-data plot was regenerated. v3 contains no scores, ranks, segment IDs, case key, detector dates, fit lines or AI labels.

### A2. What changed in the packet
1. **New form field** `individual_trace_yes_no_unsure` in `review_form.csv`: *"Convincing sustained rate change in an individual trace: YES / NO / UNSURE"*. It is assessed independently of neighbouring-point support and is not exclusive of the segment-level label.
2. **Practice wording.** The printed explanation on P1 no longer says "in more than one track". P2 and P3 now read "Expected: NO" instead of "NO/UNSURE". Only the printed text block of these three images was edited (the images were re-encoded; the plotted synthetic data were not regenerated).
3. **Instruction clarifications.** An empty panel ("0 points") means no measurements for that track, not no movement. With one point, the black line is that single trace and not a median. The effort estimate is now "about 2–3 hours in total", stated as an estimate pending pilot timing (the 16 Nov invitations said 1–2 hours; this is corrected when the packet is sent). The instructions also note that the practice examples are deliberately clean and that noise or missing observations in real cases can justify "unsure".
4. `README.txt` and the header line of `index.html` now mention both judgements.

The segment-level rubric of §5 (yes / no / unsure and the list of patterns that are not sustained rate changes) is unchanged.

### A3. Analysis definitions (fixed now)
- **Primary (unchanged, §6.2):** a case is positive if the **segment-level** label is yes. precision@k = (segment-level yes) / k for R ∈ {A, B}, k ∈ {10, 25}, with unsure kept in the denominator. The interpretation rule of §6.5 applies to this definition only.
- **Alternative positive definition (sensitivity S-IT, new):** a case is positive if the segment-level label is yes **OR** the individual-trace label is yes. precision@k = positives / k, with the denominator fixed at k. Unsure, no or missing in both fields is not positive. B − A and its block-bootstrap interval are computed exactly as in §6.4 and reported as descriptive. S-IT cannot by itself support the statement "Rank B improves prioritisation".
- **Also reported:** the 3 × 3 cross-table of segment-level by individual-trace labels (all 100 cases and each top-k list); ambiguity bounds for S-IT [positives/k, (positives + cases unsure in either field and yes in neither)/k], which are not confidence intervals.
- **Validation (replaces §6.1 wording):** 100 rows, case IDs match, and each of the two label fields contains only yes / no / unsure or blank-with-reason. The completed form is hashed and the hash committed before the key is joined. If the individual-trace field is missing for any of the k top-ranked cases, S-IT at that k is reported as *not computed* with the number missing; the primary metric is unaffected.

### A4. Why, and what this does not fix
The primary positive definition requires support from multiple nearby measurements. Rank B rewards neighbour agreement. The reference label therefore shares a criterion with Rank B, which can favour B by construction. S-IT tests how sensitive the comparison is to that neighbour-agreement requirement. It **does not eliminate dependence** between the reference labels and the ranking features: the reviewer still sees neighbouring traces while judging an individual trace, the two highlighted traces per track are selected by the detector (as disclosed in the instructions), and the case set is enriched from both rankings. Both definitions are reported side by side with this limitation stated.

### A5. Pilot timing
The time the first reviewer reports in `reviewer_info.csv` (`approx_total_time_minutes`) is reported with the results. The §5 pilot and rubric-freeze rule is unchanged: questions are answered after the practice plots and before the first evaluation case is scored; any further wording change is a new dated note.

### A6. Additional disclosure
- On 16 Nov 2026 the organiser obtained an informal external commentary on the five practice plots and on evaluation cases R001–R020 as displayed (without the scoring instructions, key, ranks or scores). It prompted the form field in A2.1, the wording corrections in A2.2 and the clarifications in A2.3. It is exploratory, like the AI review in §7.
- That commentary is not a label source. It is not included in any reviewer material, is not combined with or used to adjudicate human labels, and did not change the case set, the plots of real cases, the detector, the evidence or the rankings.
- A plot redesign (trace-to-map identifiers, analysis boundary on the map) and additional practice cases were considered and deliberately not made in this revision.


## Amendment 2 (17 Nov 2026)
Recorded before any packet was distributed and before any human label was collected. It supersedes packet v3 of Amendment 1 with **packet v3.1**. Packet v3 and v2 are not to be sent. Only `SCORING_INSTRUCTIONS.md` changed.

### B1. Reviewer packet v3.1 (the one to send)
| File | SHA-256 |
|---|---|
| **`human_review_packet_v3_1.zip`** | `6995dcf39baae7e7fd7c3d283d3b7b92e089472012713de3e516ba1e46b53207` |
| `SCORING_INSTRUCTIONS.md` | `d6aa17df40bc63ccaf38bb7e2c3893b686541243da4f9dca7f2509e7642cc41e` (v3: `d8dac731…`) |
| All other files, the 100 evaluation plots and the five practice images | byte-identical to v3 (hashes in A1); verified by a file-by-file comparison of the unpacked archives |

The case set, case IDs, display order, form columns and key `6b3fd1aa…` are unchanged.

### B2. Wording changes (instructions only)
1. **Segment-level "unsure".** "Traces that conflict" is replaced by: conflicting evidence within the candidate group of nearby measurements that prevents a convincing interpretation. Disagreement between viewing geometries alone does not require "unsure". This removes an apparent contradiction with the paragraph that allows cross-geometry disagreement.
2. **Limit of proximity judgements.** The map shows overall measurement coverage but does not link individual time-series traces to map points. The reviewer judges apparent agreement among measurements within the displayed segment neighbourhood; exact proximity between particular traces cannot be verified from the packet.
3. **Individual-trace "no".** Now requires adequate evidence: the displayed traces are sufficiently readable and temporally supported, and none shows a convincing sustained rate change. Otherwise "unsure".

### B3. Analysis and reporting (additions)
- The primary and S-IT definitions of A3 are unchanged, including the fixed denominator k, the block bootstrap, the ambiguity bounds, and the "primary reviewer = first independent reviewer; any second reviewer reported separately" rule of §6. If a second reviewer is added, the segment-level and individual-trace fields are compared separately (counts and Cohen's κ for each) and S-IT is reported per reviewer; labels are not merged for the primary result.
- Labels are described in the report as **visual segment-level support** from a reviewer who could not verify exact proximity of individual traces. They are not described as independent confirmation of neighbour agreement, and not as physical ground truth.
- The reviewer instructions do not describe the ranking comparison.
- Limitation, kept explicit: the individual-trace judgement tests sensitivity to the neighbour-based rubric. It does not make visual review a physical ground truth, and it does not remove dependence between the labels and the ranking features (A4).
- Pilot timing and the rubric-freeze rule (A5) are unchanged. No further wording changes before scoring starts.


## Note (13 Dec 2026): later reviewers after publication of reviewer 1's results
Recorded after reviewer 1's results were published. Reviewer 2 had already received the packet; their scoring status at publication was not confirmed.
- v1.0 results (aggregate metrics, and per-case labels in this repository once it is public) are public from 13 Dec 2026. A later reviewer can therefore not be assumed blind to them.
- Any later reviewer is asked, in the invitation and again in `reviewer_info.csv` (field `seen_any_RailMotion_report_or_results_before_submitting`), whether they saw the published RailMotion results, Space, report or repository before labelling, and what they saw.
- The answer is reported with that reviewer's labels. As in §5, exposure is disclosed and does not exclude a reviewer automatically.
- Each later reviewer is reported separately from reviewer 1, with agreement per field (counts and Cohen's κ). If both reviewers give only NO in a field, agreement counts are reported and κ is stated as undefined. Labels are not merged for the primary result.
- No other part of the protocol, the packet or the frozen method changes.
