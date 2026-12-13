"""Phase 4: strict validation and mapping of a returned review form (protocol A3).

Fails (raises ValidationError) on: a wrong header, a row with the wrong number of
columns, a case ID outside R001-R100, a duplicate or missing case ID, or a label value
that is not y / n / u (case-insensitive) or a full YES / NO / UNSURE word.
A blank label is accepted only when the row has a reason (A3 "blank-with-reason");
it is kept as None and counted. The raw file is never modified.

Usage (stand-alone check):
    python scripts/phase4_map_validate.py review_form.csv [expected_sha256]
"""
import csv
import hashlib
import io
import json
import sys
from collections import Counter

HEADER = ["case_id", "label_yes_no_unsure", "individual_trace_yes_no_unsure", "reason"]
CASE_IDS = [f"R{i:03d}" for i in range(1, 101)]
LABEL_MAP = {"y": "YES", "n": "NO", "u": "UNSURE", "yes": "YES", "no": "NO", "unsure": "UNSURE"}


class ValidationError(ValueError):
    pass


def sha256_of(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def check_hash(path, expected, what):
    got = sha256_of(path)
    if expected and got != expected:
        raise ValidationError(f"{what}: SHA-256 {got} does not match expected {expected}")
    return got


def load_form(path, expected_sha256=None):
    """Return (records, summary). Raises ValidationError on any invalid content."""
    sha = check_hash(path, expected_sha256, "review form")
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValidationError(f"review form is not UTF-8/ASCII: {e}")
    rows = list(csv.reader(io.StringIO(text.replace("\r", ""))))
    rows = [r for r in rows if r != []]
    if not rows or [h.strip() for h in rows[0]] != HEADER:
        raise ValidationError(f"header {rows[0] if rows else None} != {HEADER}")
    errors, recs, seen = [], [], Counter()
    blanks = []
    for n, r in enumerate(rows[1:], start=2):
        if len(r) != 4:
            errors.append(f"line {n}: {len(r)} columns, expected 4")
            continue
        cid, seg, it, reason = (x.strip() for x in r)
        seen[cid] += 1
        if cid not in CASE_IDS:
            errors.append(f"line {n}: case_id {cid!r} not in R001-R100")
        rec = {"case_id": cid, "segment_label": None, "individual_trace_label": None}
        for field, val in (("segment_label", seg), ("individual_trace_label", it)):
            if val.lower() in LABEL_MAP:
                rec[field] = LABEL_MAP[val.lower()]
            elif val == "" and reason:
                blanks.append((cid, field))
            elif val == "":
                errors.append(f"line {n}: {cid} {field} blank without a reason")
            else:
                errors.append(f"line {n}: {cid} {field} invalid value {val!r}")
        recs.append(rec)
    dups = sorted(c for c, k in seen.items() if k > 1)
    missing = [c for c in CASE_IDS if c not in seen]
    if dups:
        errors.append(f"duplicate case IDs: {dups}")
    if missing:
        errors.append(f"missing case IDs: {missing}")
    if errors:
        raise ValidationError("; ".join(errors))
    summary = {
        "review_form_sha256": sha,
        "rows": len(recs),
        "blank_with_reason": blanks,
        "rows_with_reason": sum(1 for r in rows[1:] if r[3].strip()),
        "segment_counts": dict(Counter(r["segment_label"] for r in recs)),
        "individual_trace_counts": dict(Counter(r["individual_trace_label"] for r in recs)),
    }
    return recs, summary


if __name__ == "__main__":
    recs, summary = load_form(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    print(json.dumps(summary, indent=1))
