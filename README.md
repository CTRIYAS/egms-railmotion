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
| ML (Phase 3) | LightGBM detector trained on synthetic breaks injected into stable real EGMS points; benchmarked vs BIC/PELT and on blind-reviewed real cases |
| Ranking | Rank A = detector only; Rank B = detector + evidence (fixed rule, no training) |
| Evaluation | Blind review of ~100 segments; precision@10/25 with bootstrap CI |

## Status
Current version is a **statistical screening prototype** (BIC/PELT + rule-based evidence). The LightGBM detector is Phase 3 and not yet included.

- [x] Phase 1 code: loading, routed centreline + validation, segmentation, detection, evidence, go/no-go report
- [x] Phase 1 run on real EGMS data — **GO (preliminary)**, see [`reports/PHASE1_SUMMARY.md`](reports/PHASE1_SUMMARY.md)
- [ ] Phase 2: detector calibration on real data (current candidate rule flags 26.7 % of points; noise-only nulls flag ≤ 3.2 %), PELT comparison
- [ ] Phase 3–6 (see `PLAN.md`)

## Quick start
```bash
pip install -e .[dev]
pytest            # synthetic end-to-end test
```
Real data: open `notebooks/01_feasibility.ipynb` in Google Colab. OSM geometry comes from Geofabrik extracts; EGMS ZIPs are downloaded from the EGMS Explorer (not stored in this repo).

## Scope and limits
- Not a safety assessment. Scores rank segments for human review only.
- Reproduces established detectors (e.g. Lattari et al. 2022; MATTCH); no novelty claim on detection.
- Cross-geometry agreement is *consistency evidence*, not proof of deformation: ascending and
  descending see different LOS projections and scatterers.
- Independent personal project; no affiliation with BBD-V, TRE ALTAMIRA, GAF or any rail operator.

## Authorship
Developed by Muhammed Riyas C.T. with AI coding assistance (Claude, Anthropic); commits
authored by the assistant are marked as such in the history. Study design, decisions and
interpretation are the author's.

## Data licence
Contains modified Copernicus EGMS data (Copernicus Land Monitoring Service, free and open data policy).
Railway geometry © OpenStreetMap contributors (ODbL).
