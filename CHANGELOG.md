# Changelog

## Unreleased (Space presentation only)
- Space pages: external links open in a new tab (GitHub refuses to load inside the Hugging Face frame); result tables scroll horizontally on narrow screens; "Documentation revision v1.0.1 — 13 December 2026" shown under the title.
- New `scripts/build_space_report.py` builds the Space's `report.html` from the report Markdown, so both Space pages are reproducible.

## v1.0.1 (13 Dec 2026), documentation patch
No change to code behaviour, data, labels, rankings or results. The `v1.0` tag is unchanged.
- Protocol note (13 Dec 2026): corrected chronology. Reviewer 2 had already received the packet before reviewer 1's results were published.
- Report and Space: state the actual Rank B formula. Score B = P(Score A) × (0.5 + 0.5 E), E = mean of the percentiles of candidate share, neighbour agreement and cross-geometry agreement. The three evidence terms have equal weights; detector strength enters multiplicatively.
- `notebooks/01_feasibility.ipynb` labelled as the historical Phase 1 notebook (v1 rule); README documents the command that generates the frozen v2 ranking.
- `scripts/build_space_page.py` regenerates the current public page (report, PDF and code links; no outdated "kept private" wording).
- Reproduction instructions use `pip install -e ".[dev,ml]"` throughout.
- MIT licence and the report revision from PR #5 (merged after the `v1.0` tag) are included in this release.
- Report PDF regenerated.

## v1.0 (13 Dec 2026)
Preliminary research prototype; reviewer 1 results. See `reports/PHASE4_RESULTS.md`.
