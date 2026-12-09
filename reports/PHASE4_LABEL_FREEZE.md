# Phase 4: reviewer 1 label freeze (before key join)

Recorded 9 Dec 2026, per protocol §6.1 / Amendment 1 A3, **before** the case-to-segment key (`key.csv`, `6b3fd1aa…`) is joined to any label.

Reviewer 1 (primary reviewer, first independent human reviewer) returned the completed packet v3.1 forms by email on 9 Dec 2026. The raw files are archived byte-for-byte outside this repository (raw reviewer data is not committed).

| File (as returned, unedited) | Bytes | SHA-256 |
|---|---|---|
| `review_form.csv` | 1425 | `09f3b226ffab3803083f82aa4515309f50ff4d49b40f4cb30ca2e3e4fd2f3762` |
| `reviewer_info.csv` | 967 | `99306a17726614d0e8f7b9b9053c2a0bf97f9ea2429dcd0c40a1c9e1ac4a328b` |

## Validation (done before key join)
- Header matches the v3.1 form: `case_id, label_yes_no_unsure, individual_trace_yes_no_unsure, reason`.
- 100 rows; case IDs R001–R100 each present exactly once; none missing, none extra.
- Both label fields filled in all 100 rows; every value is one of `y` / `n` / `u`. No blanks, no unrecognised values.
- Notation mapped as stated by the reviewer in the covering email: `y` = YES, `n` = NO, `u` = UNSURE. Free-text track/panel notes (e.g. `LL`, `UL`, `Dsc`) are kept verbatim as comments and not used in any metric.
- Reason text present for 14 of 100 rows; the other 86 rows (all NO / NO) have no reason. Recorded, not treated as invalid (A3 validation concerns label values).
- File format note: lines end in CR CR LF and there is no final newline. The raw file is not modified; CRs are stripped only when parsing.

No label was changed, inferred or adjudicated.
