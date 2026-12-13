# RailMotion

Trend-change screening of public EGMS ground-motion data along railway corridors, with
segment-level review prioritisation.

**Question:** Do neighbouring-point and cross-geometry evidence rank 250 m rail segments for
review better than point-level change detection alone?

| Item | v1 choice |
|---|---|
| Corridor | Rheintalbahn (DB 4000), Karlsruhe Hbf – Offenburg, centreline routed station-to-station through OSM tracks |
| Buffer | 100 m analysis buffer (200 m reported as sensitivity only) |
| Data | Copernicus EGMS L2b `2020_2025_1` (acquisitions Dec 2020 – Nov 2025), ascending + descending |
| Detector | One-break piecewise-linear + annual term, BIC selection; PELT for comparison |
| Evidence | Neighbour agreement (50 m, ±60 d), other-geometry agreement (100 m, ±90 d, sign-free), candidate share |
| ML (Phase 3) | LightGBM detector trained on synthetic breaks injected into stable real EGMS points; benchmarked vs BIC on synthetic data (not part of Rank A/B) |
| Ranking | Rank A = detector only; Rank B = detector + evidence (fixed rule, no training) |
| Evaluation | Pre-registered blind review of 100 segments by an independent InSAR reviewer; precision@10/25 with corridor-block bootstrap |

## Status: v1.0, preliminary research prototype (13 Dec 2026)
RailMotion has **not demonstrated effective segment prioritisation**. Its value is the reproducible workflow, the transparent pre-registered evaluation and an honest negative result.

**Result:** v1.0 uses one reviewer; additional reviews will be reported separately. In a pre-registered blind review of 100 segments by one independent InSAR reviewer, no segment received segment-level support for a sustained rate change. Precision@10/25 is 0 for both rankings, so **Rank B shows no demonstrated improvement over Rank A** (inconclusive; this does not show the rankings are equivalent, nor that no deformation is present). Details: [`reports/PHASE4_RESULTS.md`](reports/PHASE4_RESULTS.md). Short report: [`reports/RailMotion_v1_report.pdf`](reports/RailMotion_v1_report.pdf) ([Markdown](reports/RailMotion_v1_report.md)). Results page: [Hugging Face Space](https://huggingface.co/spaces/Riyasct/railmotion).

- [x] Phase 1 feasibility on real EGMS data: GO ([`PHASE1_SUMMARY.md`](reports/PHASE1_SUMMARY.md))
- [x] Phase 2 detector calibration, diagnostics, PELT benchmark; baseline frozen at 7060ca5 ([`PHASE2_DECISIONS.md`](reports/PHASE2_DECISIONS.md))
- [x] Phase 3 LightGBM detector benchmark on synthetic breaks, spatial CV ([`PHASE3_LIGHTGBM_RESULTS.md`](reports/PHASE3_LIGHTGBM_RESULTS.md)); not used by Rank A/B
- [x] Phase 4 blind human review protocol + amendments, label freeze, Rank A vs B ([`PHASE4_HUMAN_REVIEW_PROTOCOL.md`](reports/PHASE4_HUMAN_REVIEW_PROTOCOL.md), [`PHASE4_RESULTS.md`](reports/PHASE4_RESULTS.md))
- [x] Phase 5 Hugging Face Space: a **static results page**, [huggingface.co/spaces/Riyasct/railmotion](https://huggingface.co/spaces/Riyasct/railmotion); the interactive version (corridor selection, uploads, plots, exports) is not implemented
- [x] Phase 6 short technical report
- [ ] v1.1: second independent reviewer, reported separately with agreement

## Roadmap
1. **Freeze the method** (detector, evidence, Rank A/B, protocol) while further reviews are collected. v1.0 uses one reviewer; additional reviews will be reported separately. Raw reviewer forms and correspondence are not published.
2. **v1.1:** ask reviewer 2 whether they saw the published v1.0 results before labelling (recorded and reported, not an automatic exclusion); report their labels separately, with agreement counts and Cohen's κ per field. If both reviewers give only NO in a field, report the agreement counts and state that κ is undefined.
3. **Then investigate the detector's excess triggers** (26.75 % of real series flagged vs ≤ 3.2 % under the tested nulls; an unexplained discrepancy, not a measured false-positive rate): steps, temporary excursions, seasonal mismatch, correlated noise. The question is whether the detector finds the sustained slope changes the review definition asks experts to recognise.
4. Any revised detector or ranking treats these 100 cases as development data and is evaluated on new held-out cases. No tuning of Rank B and no further ML before step 3.

## Quick start
```bash
pip install -e .[dev,ml]
pytest            # 76 tests incl. Phase 3 LightGBM and Phase 4 form validation
```
Real data: open `notebooks/01_feasibility.ipynb` in Google Colab. OSM geometry comes from Geofabrik extracts; EGMS ZIPs are downloaded from the EGMS Explorer (not stored in this repo).

## Scope and limits
- Not a safety assessment. Scores rank segments for human review only.
- Reproduces established detectors (e.g. Lattari et al. 2022; MATTCH); no novelty claim on detection.
- Cross-geometry agreement is *consistency evidence*, not proof of deformation: ascending and
  descending see different LOS projections and scatterers.
- Independent personal project; no affiliation with BBD-V, TRE ALTAMIRA, GAF or any rail operator.

## Acknowledgement
Thanks to Dr Yuan-Kai (Kai) Liu (Stanford University) for the independent blind review.

## Authorship
Developed by Muhammed Riyas C.T. with AI coding assistance (Claude, Anthropic); commits
authored by the assistant are marked as such in the history. Study design, decisions and
interpretation are the author's.

## Licence
Code: MIT ([`LICENSE`](LICENSE)). Data: see below.

## Data licence
Contains modified Copernicus EGMS data (Copernicus Land Monitoring Service, free and open data policy).
Railway geometry © OpenStreetMap contributors (ODbL).
