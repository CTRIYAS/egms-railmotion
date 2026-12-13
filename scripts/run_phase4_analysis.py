"""Phase 4 pre-registered Rank A vs Rank B analysis (protocol §6 + Amendments 1-2).

Writes the published results JSON directly. Verifies input hashes, validates the form
strictly (scripts/phase4_map_validate.py) and the key, and never writes reviewer comments.

Usage (reviewer 1, defaults are the hashes committed in reports/PHASE4_LABEL_FREEZE.md
and the protocol):
    python scripts/run_phase4_analysis.py review_form.csv key.csv results/phase4_results.json
For another reviewer pass --form-sha256 <hash committed before the key join>.
"""
import argparse, csv, json, os, sys
from collections import Counter
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from phase4_map_validate import CASE_IDS, ValidationError, check_hash, load_form

ap = argparse.ArgumentParser()
ap.add_argument("form"); ap.add_argument("key"); ap.add_argument("out")
ap.add_argument("--form-sha256", default="09f3b226ffab3803083f82aa4515309f50ff4d49b40f4cb30ca2e3e4fd2f3762")
ap.add_argument("--key-sha256", default="6b3fd1aa123aa9d07198e97ba810f8227c8187171f4f4bfaf7528b947d267ea3")
ap.add_argument("--reviewer", default="reviewer 1 (primary)")
a = ap.parse_args()
key_sha = check_hash(a.key, a.key_sha256, "case key")
recs, form_summary = load_form(a.form, a.form_sha256)
krows = list(csv.DictReader(open(a.key)))
kids = [r["case_id"] for r in krows]
if sorted(kids) != CASE_IDS or len(set(r["seg_id"] for r in krows)) != len(krows):
    raise ValidationError("case key: case IDs must be R001-R100 exactly once, segment IDs unique")
key = {r["case_id"]: r for r in krows}
lab = {r["case_id"]: r for r in recs}
cases = []
for cid, k in key.items():
    l = lab[cid]
    cases.append(dict(case_id=cid, seg_id=int(k['seg_id']), rank_A=float(k['rank_A']), rank_B=float(k['rank_B']),
        low=k['low_comparison'] == 'True', seg=l['segment_label'], it=l['individual_trace_label']))
def pos_primary(c): return c['seg'] == 'YES'
def pos_sit(c): return c['seg'] == 'YES' or c['it'] == 'YES'
def unsure_sit(c): return (not pos_sit(c)) and ('UNSURE' in (c['seg'], c['it']))
def top(R, k): return [c for c in cases if c['rank_' + R] <= k]
out = {'n_cases': len(cases)}
out['inputs'] = {'review_form_sha256': form_summary['review_form_sha256'], 'key_sha256': key_sha, 'reviewer': a.reviewer}
out['validation'] = {k: v for k, v in form_summary.items() if k != 'review_form_sha256'}
# sanity on the case set
tA, tB = {c['case_id'] for c in top('A', 25)}, {c['case_id'] for c in top('B', 25)}
out['case_set_check'] = dict(topA25=len(tA), topB25=len(tB), union=len(tA | tB), shared=len(tA & tB),
                             low_comparison=sum(c['low'] for c in cases),
                             topA10=len(top('A', 10)), topB10=len(top('B', 10)))
res = {}
for k in (10, 25):
    for R in 'AB':
        T = top(R, k)
        if len(T) != k:
            raise ValidationError(f'{R} top-{k} has {len(T)} reviewed cases, expected {k}')
        miss = sum(c['seg'] is None for c in T), sum(c['it'] is None for c in T)
        if any(miss):
            # §6.2 / A3: the metric is 'not computed' when a top-k label is missing; this
            # script does not implement partial reporting, so stop rather than guess.
            raise SystemExit(f'{R}@{k}: missing labels (segment, trace) = {miss}; report as not computed')
        seg_c = Counter(c['seg'] for c in T); it_c = Counter(c['it'] for c in T)
        p = sum(map(pos_primary, T)); ps = sum(map(pos_sit, T)); us = sum(map(unsure_sit, T))
        res[f'{R}@{k}'] = dict(
            primary_precision=p / k, primary_yes=p, segment_counts=dict(seg_c),
            primary_ambiguity_bounds=[p / k, (p + seg_c.get('UNSURE', 0)) / k],
            sens_unsure_as_yes=(p + seg_c.get('UNSURE', 0)) / k,
            sens_unsure_excluded=(p / (k - seg_c.get('UNSURE', 0))) if k - seg_c.get('UNSURE', 0) else None,
            individual_trace_counts=dict(it_c),
            SIT_precision=ps / k, SIT_positives=ps, SIT_ambiguity_bounds=[ps / k, (ps + us) / k],
            SIT_positive_cases=sorted(c['case_id'] for c in T if pos_sit(c)))
    res[f'B-A@{k}'] = dict(primary=res[f'B@{k}']['primary_precision'] - res[f'A@{k}']['primary_precision'],
                           SIT=res[f'B@{k}']['SIT_precision'] - res[f'A@{k}']['SIT_precision'])
    onlyA = [c for c in top('A', k) if c['rank_B'] > k]; onlyB = [c for c in top('B', k) if c['rank_A'] > k]
    res[f'discordant@{k}'] = dict(
        only_A=[(c['case_id'], c['seg_id'], c['seg'], c['it']) for c in sorted(onlyA, key=lambda c: c['rank_A'])],
        only_B=[(c['case_id'], c['seg_id'], c['seg'], c['it']) for c in sorted(onlyB, key=lambda c: c['rank_B'])])
out['metrics'] = res
# block bootstrap (§6.4)
rng = np.random.default_rng(20261111)
blocks = {}
for c in cases: blocks.setdefault(c['seg_id'] // 8, []).append(c)
bids = sorted(blocks); NB = 2000
out['bootstrap'] = {'unit': 'corridor block seg_id//8 (~2 km)', 'n_blocks': len(bids), 'resamples': NB, 'seed': 20261111,
                    'rng': 'numpy.random.default_rng', 'note': 'resamples where a top-k list is empty are dropped and counted'}
for k in (10, 25):
    for name, f in (('primary', pos_primary), ('SIT', pos_sit)):
        d = []; dropped = 0
        for _ in range(NB):
            samp = [c for b in rng.choice(bids, size=len(bids), replace=True) for c in blocks[b]]
            pr = {}
            for R in 'AB':
                T = [c for c in samp if c['rank_' + R] <= k]
                pr[R] = (sum(map(f, T)) / len(T)) if T else None
            if None in pr.values(): dropped += 1; continue
            d.append(pr['B'] - pr['A'])
        d = np.array(d)
        out['bootstrap'][f'{name}@{k}'] = dict(point=res[f'B-A@{k}'][name], ci95=[float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))],
                                               used=len(d), dropped=dropped)
# cross table
def xt(cs):
    t = Counter((c['seg'], c['it']) for c in cs)
    return {f'seg={a}|it={b}': t.get((a, b), 0) for a in ('YES', 'NO', 'UNSURE') for b in ('YES', 'NO', 'UNSURE')}
out['cross_table'] = {'all_100': xt(cases), 'A@10': xt(top('A', 10)), 'B@10': xt(top('B', 10)), 'A@25': xt(top('A', 25)), 'B@25': xt(top('B', 25)),
                      'low_comparison_20': xt([c for c in cases if c['low']])}
out['label_counts'] = {'all_100': {'segment': dict(Counter(c['seg'] for c in cases)), 'individual_trace': dict(Counter(c['it'] for c in cases))},
                       'low_comparison_20': {'segment': dict(Counter(c['seg'] for c in cases if c['low'])), 'individual_trace': dict(Counter(c['it'] for c in cases if c['low']))}}
out['individual_trace_yes_or_unsure_cases'] = [dict(case_id=c['case_id'], seg_id=c['seg_id'], rank_A=c['rank_A'], rank_B=c['rank_B'], low=c['low'], it=c['it'])
                                                for c in sorted(cases, key=lambda c: c['rank_B']) if c['it'] != 'NO']
pr = (out['metrics']['B-A@10']['primary'] > 0 and out['metrics']['B-A@25']['primary'] > 0 and out['bootstrap']['primary@25']['ci95'][0] > 0)
neg = out['metrics']['B-A@10']['primary'] < 0 and out['metrics']['B-A@25']['primary'] < 0
out['interpretation_rule_6_5'] = 'Rank B improves prioritisation' if pr else ('no demonstrated improvement (negative)' if neg else 'no demonstrated improvement (inconclusive)')
json.dump(out, open(a.out, 'w'), indent=1)
print(json.dumps({k: out[k] for k in ('inputs', 'validation', 'interpretation_rule_6_5')}, indent=1))
