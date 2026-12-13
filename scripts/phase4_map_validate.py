import csv, hashlib, json, sys, io
raw, out_dir = sys.argv[1], sys.argv[2]
b = open(raw,'rb').read()
sha = hashlib.sha256(b).hexdigest()
text = b.decode('ascii').replace('\r','')
rows = list(csv.reader(io.StringIO(text)))
hdr, body = rows[0], rows[1:]
MAP = {'y':'YES','n':'NO','u':'UNSURE'}
expected = [f"R{i:03d}" for i in range(1,101)]
log, mapped, seen = [], [], []
for r in body:
    if len(r)!=4: log.append({'row':r,'issue':'column count %d'%len(r)}); continue
    cid, seg, it, reason = [x.strip() for x in r]
    seen.append(cid)
    rec = {'case_id':cid,'segment_label':None,'individual_trace_label':None,
           'raw_segment':r[1],'raw_individual_trace':r[2],'reviewer_comment':r[3]}
    if cid not in expected: log.append({'case_id':cid,'issue':'case_id not in R001-R100'})
    for k,v in (('segment_label',seg),('individual_trace_label',it)):
        if v.lower() in MAP: rec[k]=MAP[v.lower()]
        elif v=='': log.append({'case_id':cid,'field':k,'issue':'blank'+(' with reason' if reason else ' without reason')})
        else: log.append({'case_id':cid,'field':k,'issue':'unrecognised value %r'%v})
    mapped.append(rec)
dups = sorted({c for c in seen if seen.count(c)>1})
missing = [c for c in expected if c not in seen]
from collections import Counter
summ = {'raw_sha256':sha,'header':hdr,'header_matches_v3_1':hdr==['case_id','label_yes_no_unsure','individual_trace_yes_no_unsure','reason'],
 'n_rows':len(body),'missing_case_ids':missing,'duplicate_case_ids':dups,'issues':log,
 'segment_counts':Counter(m['segment_label'] for m in mapped),'individual_trace_counts':Counter(m['individual_trace_label'] for m in mapped),
 'rows_with_comment':sum(1 for m in mapped if m['reviewer_comment'].strip()),
 'line_endings_note':'raw file uses CR CR LF line endings and no final newline; CRs stripped when parsing only',
 'mapping_source':'reviewer email 2026-12-09 (msg 1a259372df18c403): n=no, y=yes, u=unsure'}
json.dump(summ, open(out_dir+'/validation_reviewer1.json','w'), indent=1, default=dict)
with open(out_dir+'/labels_reviewer1_mapped.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(mapped[0])); w.writeheader(); w.writerows(mapped)
print(json.dumps(summ, indent=1, default=dict))
