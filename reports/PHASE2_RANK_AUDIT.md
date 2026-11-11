# Phase 2, step 5 — audit of the Rank A/B rule: results

Plan: [`PHASE2_STEPS3-5_PLAN.md`](PHASE2_STEPS3-5_PLAN.md). Run at 225eb8c on the v3 point table and ranking. Machine-readable: [`results/phase2_rank_audit.json`](../results/phase2_rank_audit.json); denominator unit tests in `tests/test_audit.py`. **No rule was changed.** Findings below feed the decision taken before the rule is frozen; Rank B is not to be tuned to differ from Rank A.

## 1. Score scaling — main finding
Rank B evidence = mean of (percentile of candidate share, mean neighbour agreement, mean cross-geometry agreement), across 284 segments:

| Term | q10 / q50 / q90 | SD | Share of evidence variance | Spearman(Rank B, Rank B without term) |
|---|---|---:|---:|---:|
| Percentile of candidate share | 0.10 / 0.50 / 0.90 | 0.289 | 88 % | 0.991 |
| Neighbour agreement | 0.025 / 0.046 / 0.079 | 0.034 | 6 % | 0.9985 |
| Cross-geometry agreement | 0.019 / 0.038 / 0.073 | 0.024 | 6 % | 0.9987 |

The percentile term spans 0–1 while the two agreement terms are raw shares of a few percent. As implemented, **neighbour and cross-geometry agreement have almost no influence on Rank B** (removing either changes the ranking by Spearman 0.9985). Rank B is effectively detector strength × candidate share. Recomputing score_B from these terms reproduces the stored values exactly.

## 2. Neighbour counts
Candidates (37,600): neighbours within 50 m median 70 (q10 33, q90 121); other-geometry points within 100 m median 197 (q10 75). 16 candidates have no 50 m neighbour and 2 have no other-geometry point (agreement NaN, skipped in the segment mean). No segment has NaN agreement.

## 3. Denominators and pooling
- Unit tests confirm: denominator = all target points within the radius (candidates and non-candidates); self excluded from neighbour agreement; date window inclusive (±60 d / ±90 d).
- Pooling of same-orbit tracks: a median 46 % (ASC) / 49 % (DSC) of a candidate's 50 m neighbours come from the **other track of the same orbit**, which has different acquisition dates. Same-track-only agreement is slightly higher (candidate median 0.040 vs pooled 0.035). Segment-level Spearman between pooled and same-track agreement is 0.948.

## 4. Ties and missing values
No tied scores (A or B); all 284 segments have candidates. Ties would be broken by table order (`method='first'`).

## Decisions needed before freezing (not taken)
1. Whether the agreement terms should be put on the same scale as the candidate-share term (e.g. percentiles). As implemented they barely contribute, so Rank B does not test the project question about neighbour and cross-geometry evidence. This is a correction of scaling, decided on grounds of the rule's stated intent, not on how much Rank B then differs from Rank A.
2. Pooled vs same-track neighbour agreement.
3. Both must be fixed and committed before review cases are selected.
