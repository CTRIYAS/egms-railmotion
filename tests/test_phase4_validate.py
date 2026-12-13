"""Strict validation of returned review forms (scripts/phase4_map_validate.py)."""
import hashlib
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from phase4_map_validate import ValidationError, load_form  # noqa: E402

HDR = "case_id,label_yes_no_unsure,individual_trace_yes_no_unsure,reason"


def form(tmp_path, rows, header=HDR, eol="\r\r\n"):
    p = tmp_path / "review_form.csv"
    p.write_bytes((eol.join([header] + rows)).encode())
    return str(p)


def good_rows():
    return [f"R{i:03d},n,n," for i in range(1, 101)]


def test_valid_form_maps_labels(tmp_path):
    rows = good_rows()
    rows[2] = "R003,n,y,LL rate change"
    rows[6] = "R007,N,U,UL suspicious"
    recs, s = load_form(form(tmp_path, rows))
    by = {r["case_id"]: r for r in recs}
    assert by["R003"]["individual_trace_label"] == "YES"
    assert by["R007"]["segment_label"] == "NO" and by["R007"]["individual_trace_label"] == "UNSURE"
    assert s["rows"] == 100 and s["rows_with_reason"] == 2


def test_wrong_header(tmp_path):
    with pytest.raises(ValidationError, match="header"):
        load_form(form(tmp_path, good_rows(), header="case,label,trace,reason"))


def test_duplicate_and_missing_ids(tmp_path):
    rows = good_rows()
    rows[1] = "R001,n,n,"
    with pytest.raises(ValidationError, match="duplicate.*R001.*missing.*R002|missing"):
        load_form(form(tmp_path, rows))


def test_invalid_label(tmp_path):
    rows = good_rows()
    rows[0] = "R001,maybe,n,"
    with pytest.raises(ValidationError, match="invalid value"):
        load_form(form(tmp_path, rows))


def test_blank_without_reason_fails_but_with_reason_passes(tmp_path):
    rows = good_rows()
    rows[0] = "R001,,n,"
    with pytest.raises(ValidationError, match="blank without a reason"):
        load_form(form(tmp_path, rows))
    rows[0] = "R001,,n,plot unreadable"
    recs, s = load_form(form(tmp_path, rows))
    assert s["blank_with_reason"] == [("R001", "segment_label")]


def test_unknown_case_id(tmp_path):
    rows = good_rows() + ["R101,n,n,"]
    with pytest.raises(ValidationError, match="R101"):
        load_form(form(tmp_path, rows))


def test_hash_mismatch(tmp_path):
    p = form(tmp_path, good_rows())
    with pytest.raises(ValidationError, match="SHA-256"):
        load_form(p, "0" * 64)
    assert load_form(p, hashlib.sha256(open(p, "rb").read()).hexdigest())[1]["rows"] == 100
