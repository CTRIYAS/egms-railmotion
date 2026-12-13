---
title: "RailMotion v1.0 (preliminary research prototype): does neighbour and cross-geometry evidence improve review prioritisation of EGMS trend changes along a rail corridor?"
author: "Muhammed Riyas C.T."
date: "13 December 2026 (v1.0.1 documentation revision)"
---

**Short technical report, v1.0 preliminary research prototype.** Its value is a reproducible workflow, a transparent pre-registered evaluation and an honest negative result; it has not demonstrated effective segment prioritisation. Not a safety assessment. Values are line-of-sight (LOS) displacement rates. v1.0 uses one reviewer; additional reviews will be reported separately. Code (MIT), protocol and results: github.com/CTRIYAS/egms-railmotion (v1.0.1); results page: huggingface.co/spaces/Riyasct/railmotion.

## 1. Question
Public European Ground Motion Service (EGMS) data give millions of InSAR time series, too many to inspect by eye. A screening tool can rank short track sections for human review. RailMotion asks one bounded question: **do neighbouring-point and cross-geometry evidence (Rank B) rank 250 m rail segments for review better than point-level change detection alone (Rank A)?**

## 2. Data and corridor
- Rheintalbahn (DB line 4000), Karlsruhe Hbf – Offenburg, centreline routed through OpenStreetMap tracks: 70.9 km, **284 segments of 250 m**.
- EGMS L2b `2020_2025_1` (Dec 2020 – Nov 2025), two ascending and two descending Sentinel-1 tracks, 100 m analysis buffer: **140,563 measurement points**.

## 3. Method
- **Detector.** Per point, a one-break piecewise-linear model with an annual term, selected by BIC. Candidate: dBIC ≥ 10, |Δv<sub>LOS</sub>| ≥ 3 mm/yr, break ≥ 6 months from either end of the series.
- **Calibration.** 26.75 % of real series are flagged, against ≤ 3.2 % under the tested break-free AR(1) and block-noise nulls. The source of the excess is not identified. On synthetic breaks within ±90 days, the detector finds 14–15 % at 3 mm/yr, 44–52 % at 5 mm/yr and 77–85 % at 10 mm/yr. PELT, as configured, made no detections and was dropped as the baseline.
- **Rankings** (frozen 11 Nov 2026, before any review case was chosen). Rank A: the strongest single point in the segment. Rank B: score B = P(score A) × (0.5 + 0.5 E), where E = [P(candidate share) + P(neighbour agreement, 50 m, ±60 days) + P(cross-geometry agreement, 100 m, ±90 days)] / 3 and P is the percentile across segments. The three evidence terms have equal weights; detector strength enters multiplicatively. The two rankings correlate strongly (Spearman 0.96) and share 14 of their top-25 segments.
- **Side benchmark.** A LightGBM detector trained on synthetic breaks injected into stable real series detected more breaks than the BIC rule at a matched overall false-alarm rate (≈ 2 %) in spatial cross-validation. This holds on synthetic data only, and LightGBM is not used in either ranking.

## 4. Evaluation design
- **Cases.** 100 segments: the union of both top-25 lists (36), the 20 lowest Rank B segments, and 44 random others (seed 20261111). Cases had opaque IDs and were shown in a shuffled order. The reviewer saw no scores or ranks.
- **Pre-registration.** The protocol was committed on 11 Nov 2026, with amendments on 16 and 17 Nov 2026 (merged via PRs), before the packet was sent. The completed label file was hashed and committed before the case key was joined.
- **Reviewer.** One independent InSAR reviewer (7 years' experience, PS/SBAS), with no prior involvement. For each case he gave two judgements, YES / NO / UNSURE:
  - segment-level: several nearby traces change to a new steady slope at about the same time (primary);
  - individual trace: a single trace shows a convincing sustained rate change.
- **Metrics.** Primary: precision@k = segment-level YES / k for k = 10 and 25. "Rank B improves" is stated only if B − A > 0 at both k **and** the 95 % corridor-block bootstrap interval at k = 25 excludes 0. Sensitivity S-IT (segment YES or trace YES, out of k) is descriptive only.

## 5. Results

| | k = 10: A | B | k = 25: A | B |
|---|---|---|---|---|
| Primary (segment-level YES) | 0/10 | 0/10 | 0/25 | 0/25 |
| S-IT (segment or trace YES) | 0/10 | 1/10 | 0/25 | 1/25 |

- Across all 100 cases, the segment-level label was NO 100 times. Ten cases had an individual-trace YES and two were UNSURE.
- B − A is 0 at both k for the primary metric. For S-IT it is +0.10 (95 % block bootstrap [0, 0.375]) at k = 10 and +0.04 ([0, 0.15]) at k = 25. The bootstrap used 34 blocks of about 2 km and 2,000 resamples.
- The single S-IT positive in any top list is in Rank B's top 10 and not in Rank A's top 25. Four of the ten trace-YES cases are among the 20 lowest-ranked comparison segments.
- The primary bootstrap interval [0, 0] is degenerate: every reviewed segment is labelled NO. It does not establish equivalence, and it does not capture uncertainty from reviewer judgement or case selection.

**Conclusion.** Rank B shows **no demonstrated improvement** over Rank A (inconclusive). The reviewer found no segment-level support under the review definition anywhere in the packet, so the primary metric cannot separate the rankings. This does not establish that the rankings are equivalent, and it does not show that no deformation is present. The descriptive S-IT advantage of Rank B is insufficient to demonstrate improved ranking.

## 6. Interpretation
At the thresholds used, the BIC detector flags far more real series (26.75 %) than the tested noise models predict (≤ 3.2 %). This is an unexplained discrepancy, not a measured real-world false-positive rate. Strong detections, whether ranked by single-point strength or with neighbour evidence added, did not look like multi-trace sustained rate changes to an expert. An earlier exploratory (non-blind) AI review suggested that many strong detections resemble steps, temporary excursions or boundary effects rather than sustained rate changes. That remains a hypothesis supported by visual examples. The next step is to establish whether the detector finds the sustained slope changes the review definition asks experts to recognise (steps, temporary excursions, seasonal mismatch, correlated noise), not to tune Rank B or add more ML. Any revised method treats these 100 cases as development data and needs new held-out cases.

## 7. Limitations
- **One reviewer**, who reported about 15 minutes in total (about 9 s per case) against an estimated 2–3 hours. This is disclosed; it does not by itself invalidate the labels. Additional reviews will be reported separately, with agreement; a later reviewer will be asked whether they saw these published results before labelling.
- **What the labels are.** They are visual, segment-level support judged from plots, not physical ground truth. The reviewer could not verify the exact proximity of individual traces.
- **Representativeness.** The case set is enriched, so no population precision is claimed. The labels share a criterion (neighbour agreement) with Rank B, and S-IT does not remove that dependence.
- **Geometry.** Values are LOS only, with no vertical/east decomposition. Cross-geometry agreement is consistency evidence, not proof.
- **Earlier exposure.** The 100 cases were explored before in a non-blind AI review, which was exploratory and is not a label source. Any method revision makes them development cases.

## Acknowledgements and data
Thanks to Dr Yuan-Kai (Kai) Liu (Stanford University) for the independent blind review. The report contains modified Copernicus EGMS data (Copernicus Land Monitoring Service). Railway geometry © OpenStreetMap contributors (ODbL). This is an independent personal project with no affiliation to any rail operator or company. It was developed with AI coding assistance (Claude, Anthropic); study design, decisions and interpretation are the author's.
