# RailMotion – frozen plan (v1, 10 Nov 2026)

| # | Phase | Days | Gate / output |
|---|---|---|---|
| 1 | Feasibility: download, clip, coverage, candidate count | 2 | GO: ≥2 asc + ≥2 desc tracks, ≥60 % segments ≥5 pts, ≥30 candidate segments · GO-LIMITED: ≥1+1 tracks, ≥40 %, ≥20 · else NO-GO |
| 2 | Detector + evidence on real data, PELT comparison | 3 | Candidate + segment tables |
| 3a | LightGBM detector: synthetic breaks injected into stable real points, vs BIC/PELT | 3 | Detector benchmark |
| 3 | Blind review protocol + ~100 segments (incl. 20 without candidates) | 3 | Labels (reviewer never sees evidence scores) |
| 4 | Rank A vs Rank B: precision@10/25, bootstrap CI, error analysis | 2 | Main result (negative result is published too) |
| 5 | HF dataset + static Space (precomputed, clearly labelled) | 3 | `Riyasct/egms-railmotion` |
| 6 | Short technical report + outreach (TRE, GAF) | 1 | Report PDF |

ML (LightGBM ranker) only after ≥200 real review labels – v2.

Fixed parameters: candidate = dBIC ≥ 10 and |Δv| ≥ 3 mm/yr, break ≥ 6 months from series ends;
analysis buffer 100 m everywhere (200 m reported as sensitivity only); segment length 250 m.
All parameters live in `src/railmotion/config.py`.
Centreline: shortest path through OSM line-4000 tracks between Karlsruhe Hbf and Offenburg; must be 60–85 km and visually checked before results are used.
