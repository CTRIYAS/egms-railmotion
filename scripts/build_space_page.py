import json, csv, sys, html
res = json.load(open(sys.argv[1])); segs = list(csv.DictReader(open(sys.argv[2]))); out = sys.argv[3]
m = res['metrics']; b = res['bootstrap']
def row(k):
    A, B = m[f'A@{k}'], m[f'B@{k}']
    return (f"<tr><td>{k}</td><td>{A['primary_yes']}/{k}</td><td>{B['primary_yes']}/{k}</td><td>{m[f'B-A@{k}']['primary']:+.2f}</td><td>[{b[f'primary@{k}']['ci95'][0]:.2f}, {b[f'primary@{k}']['ci95'][1]:.2f}]</td>"
            f"<td>{A['SIT_positives']}/{k}</td><td>{B['SIT_positives']}/{k}</td><td>{m[f'B-A@{k}']['SIT']:+.2f}</td><td>[{b[f'SIT@{k}']['ci95'][0]:.2f}, {b[f'SIT@{k}']['ci95'][1]:.2f}]</td></tr>")
it = ''.join(f"<tr><td>{c['case_id']}</td><td>{c['seg_id']}</td><td>{int(c['rank_A'])}</td><td>{int(c['rank_B'])}</td><td>{c['it']}</td><td>{'yes' if c['low'] else ''}</td></tr>" for c in res['individual_trace_yes_or_unsure_cases'])
segs = [r for r in segs if float(r['rank_A'])<=25 or float(r['rank_B'])<=25]; segs.sort(key=lambda r: float(r['rank_B']))
seg_rows = ''.join(f"<tr><td>{r['seg_id']}</td><td>{int(float(r['rank_A']))}</td><td>{int(float(r['rank_B']))}</td><td>{r['n_points']}</td><td>{float(r['cand_share']):.2f}</td><td>{float(r['max_strength']):.1f}</td><td>{float(r['median_dv']):+.1f}</td><td>{float(r['nb_agree']):.3f}</td><td>{float(r['geo_agree']):.3f}</td></tr>" for r in segs)
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RailMotion v1.0 – EGMS trend-change screening along a rail corridor</title>
<style>body{{font-family:system-ui,-apple-system,Segoe UI,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#1f2328;line-height:1.5}}
h1{{font-size:1.6rem;margin-bottom:.2rem}}h2{{margin-top:2rem;border-bottom:1px solid #d0d7de;padding-bottom:.2rem}}
table{{border-collapse:collapse;font-size:.9rem;margin:.6rem 0}}td,th{{border:1px solid #d0d7de;padding:.25rem .5rem;text-align:right}}th{{background:#f6f8fa}}td:first-child,th:first-child{{text-align:left}}
.note{{background:#fff8c5;border:1px solid #d4a72c;padding:.6rem .9rem;border-radius:6px}}.small{{color:#57606a;font-size:.85rem}}details{{margin:.8rem 0}}</style></head><body>
<h1>RailMotion v1.0</h1>
<p class="small">Trend-change screening of public Copernicus EGMS ground-motion data (L2b 2020–2025, LOS) along the Rheintalbahn, Karlsruhe Hbf – Offenburg, ranking 284 segments of 250 m for human review. Research prototype by Muhammed Riyas C.T. Not a safety assessment.</p>
<div class="note"><b>Main result.</b> In a pre-registered blind review of 100 segments by one independent InSAR reviewer, no segment received segment-level support for a sustained rate change. Precision@10 and @25 were 0 for both rankings, so the evidence-based ranking (Rank B) showed <b>no demonstrated improvement</b> over the detector-only ranking (Rank A). This does not establish that the rankings are equivalent, and it does not show that no deformation is present.</div>
<h2>Question</h2>
<p>Do neighbouring-point and cross-geometry evidence (Rank B) rank 250 m rail segments for review better than point-level change detection alone (Rank A)?</p>
<h2>Method in brief</h2>
<ul><li>Detector: one-break piecewise-linear + annual term per EGMS point, BIC selection; candidate = dBIC ≥ 10, |Δv<sub>LOS</sub>| ≥ 3 mm/yr, break ≥ 6 months from either end.</li>
<li>Rank A = strongest point in the segment. Rank B = detector strength plus candidate share, neighbour agreement and cross-geometry agreement (equal-weight percentiles). Frozen 11 Nov 2026 before any review case was chosen.</li>
<li>Review set: 100 segments (union of both top-25 lists = 36, the 20 lowest Rank B segments, 44 random). Opaque IDs, shuffled, no scores or ranks shown.</li>
<li>Protocol and two amendments committed 11–17 Nov 2026, before the packet was sent; label file hashed and committed before the case key was joined.</li>
<li>Reviewer: Dr Yuan-Kai (Kai) Liu, Stanford University (7 years InSAR, PS/SBAS). Two judgements per case: segment-level (several nearby traces) and individual-trace, each YES / NO / UNSURE.</li></ul>
<h2>Results (reviewer 1)</h2>
<p>All 100 cases: segment-level NO 100. Individual-trace YES 10, UNSURE 2, NO 88.</p>
<table><tr><th rowspan=2>k</th><th colspan=4>Primary: segment-level YES / k</th><th colspan=4>Sensitivity S-IT: segment YES or trace YES / k (descriptive)</th></tr>
<tr><th>A</th><th>B</th><th>B − A</th><th>95 % block bootstrap</th><th>A</th><th>B</th><th>B − A</th><th>95 % block bootstrap</th></tr>{row(10)}{row(25)}</table>
<p class="small">Bootstrap: 2,000 resamples of {b['n_blocks']} corridor blocks (8 segments ≈ 2 km), seed 20261111. Intervals are descriptive and wide at k ≤ 25.</p>
<h3>Cases with an individual-trace YES or UNSURE</h3>
<table><tr><th>Case</th><th>Segment</th><th>Rank A</th><th>Rank B</th><th>Trace label</th><th>Low comparison case</th></tr>{it}</table>
<p>Only one of the ten individual-trace YES cases (R003, segment 213) is in any top-25 list; four are among the 20 lowest-ranked comparison cases.</p>
<h2>Limitations</h2>
<ul><li>One reviewer. A second independent reviewer is being recruited (planned v1.1, reported separately with agreement).</li>
<li>The reviewer reported about 15 minutes in total (about 9 s per case), against an estimate of 2–3 hours. Disclosed; it does not by itself invalidate the labels.</li>
<li>Labels are visual segment-level support from plots, not physical ground truth. The reviewer could not verify exact proximity of individual traces.</li>
<li>The case set is enriched and not representative of all 284 segments; no population precision is claimed.</li>
<li>Values are LOS displacement rates; no vertical/east decomposition. Cross-geometry agreement is consistency evidence, not proof.</li>
<li>The 100 cases were explored earlier in a non-blind AI review (exploratory, not a label source).</li></ul>
<details><summary>Frozen ranking: the 36 segments in either top-25 list (sorted by Rank B)</summary>
<table><tr><th>Segment</th><th>Rank A</th><th>Rank B</th><th>Points</th><th>Candidate share</th><th>Max strength</th><th>Median Δv<sub>LOS</sub> (mm/yr)</th><th>Neighbour agr.</th><th>Cross-geom. agr.</th></tr>{seg_rows}</table></details>
<h2>Data and credits</h2>
<p class="small">Contains modified Copernicus EGMS data (Copernicus Land Monitoring Service). Railway geometry © OpenStreetMap contributors (ODbL). Independent personal project; no affiliation with any rail operator or company. Developed with AI coding assistance (Claude, Anthropic). Thanks to Dr Yuan-Kai Liu for the independent review.</p>
</body></html>"""
open(out, 'w').write(page)
