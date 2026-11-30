"""Smile DD Toolkit 11/30 review: a sheet whose Patient Name is misspelled.

The sheet reads "Ahkia HOUIE"; the Toolkit export and the Delta benefit page
inside the same Sabrina PDF both read "AHKIRA N HOUIE" (date of birth, member ID
and group agree). The 11/10 short-form rule accepts a sheet name the Delta page
corroborates only when every sheet word is one of the portal's, so the one
missing letter blocked the whole audit: 126 rows not comparable.

From 11/30 the Delta-page rule also accepts one sheet word spelled one letter
off a portal word (both 4+ letters), the other words exact. The comparison
runs, and the Patient Name row stays a mismatch so the misspelling is fixed.

No customer data is committed: the end-to-end test runs the reviewer's files
from Downloads when present.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sabrina.smile_partners.carriers.delta_toolkit import audit, rules

DELTA_PAGE = "Page 1\n\nPatient Name: AHKIRA N HOUIE\n"


def _name_issues(sheet: str, portal: str, text: str = DELTA_PAGE) -> list[str]:
    _, issues = rules._toolkit_identity_gate(
        {"fields": {"patient_name": sheet}, "text": text},
        {"patient_info": {"name": portal}},
    )
    return [i for i in issues if "name mismatch" in i]


def test_one_letter_typo_passes_when_the_delta_page_names_the_portal_patient() -> None:
    assert _name_issues("Ahkia HOUIE", "AHKIRA N HOUIE") == []


@pytest.mark.parametrize("sheet", [
    "Ahkira Houei",          # surname misspelled instead: still one word one letter off
    "AHKIRAA HOUIE",         # an extra letter
    "Ahkora HOUIE",          # one letter changed
])
def test_other_single_letter_slips_pass(sheet) -> None:
    assert _name_issues(sheet, "AHKIRA N HOUIE") == []


def test_typo_without_a_delta_page_still_fails() -> None:
    assert _name_issues("Ahkia HOUIE", "AHKIRA N HOUIE", text="") != []


def test_typo_fails_when_the_delta_page_names_someone_else() -> None:
    assert _name_issues("Ahkia HOUIE", "AHKIRA N HOUIE",
                        text="Patient Name: EDWARD L HOUIE\n") != []


@pytest.mark.parametrize("sheet", [
    "Akia HOUIE",            # two letters off
    "Ahkia HOUEI",           # two words misspelled
    "Ahkia SMITH",           # a different surname
    "Ahkia",                 # first name alone
])
def test_bigger_differences_still_fail(sheet) -> None:
    assert _name_issues(sheet, "AHKIRA N HOUIE") != []


def test_short_words_are_not_read_as_typos() -> None:
    # 11/10: "Ann Lee" vs "ANNA LEE" stays a different person.
    assert _name_issues("Ann Lee", "ANNA LEE", text="Patient Name: ANNA LEE\n") != []


def _patient_name_row(sheet: str, portal: str, monkeypatch) -> dict:
    monkeypatch.setattr(audit, "_toolkit_identity_gate", lambda *a, **k: (True, []))
    monkeypatch.setattr(audit, "_portal_normalized", lambda raw, network=None: {"_toolkit": True, "_toolkit_meta": {}})
    monkeypatch.setattr(audit, "_portal_breakdown", lambda raw, network=None: {})
    real_value = audit._portal_value
    monkeypatch.setattr(audit, "_portal_value",
                        lambda field, bd, norm, sab=None: portal if field["key"] == "patient_name"
                        else real_value(field, bd, norm, sab))
    result = audit.compare_sabrina_to_portal({"fields": {"patient_name": sheet}}, {})
    return next(r for s in result["sections"] for r in s["rows"] if r["key"] == "patient_name")


def test_misspelled_patient_name_row_is_a_mismatch_with_a_note(monkeypatch) -> None:
    row = _patient_name_row("Ahkia HOUIE", "AHKIRA N HOUIE", monkeypatch)
    assert row["status"] == "mismatch"
    assert "spelled differently" in row["note"]


# ── End to end: the reviewer's files (local only) ───────────────────────────

DOWNLOADS = Path.home() / "Downloads"
AHKIRA = (DOWNLOADS / "e85b0c21-0adc-44f7-8499-6c7059c3fd75_341824_11_20261127_182133.pdf",
          DOWNLOADS / "delta_toolkit_Ahkira_N_Houie_2026-11-27(1).json")


@pytest.mark.skipif(not all(p.exists() for p in AHKIRA), reason="reviewer files not present")
def test_ahkira_houie_is_compared() -> None:
    import asyncio

    pdf, export = AHKIRA
    result = asyncio.run(audit.audit_sabrina_pdf(pdf.read_bytes(),
                                                 json.loads(export.read_text(encoding="utf-8"))))
    rows = {r["key"]: r for s in result["sections"] for r in s["rows"]}
    assert result["summary"]["compared"] > 100, result["summary"]
    assert not any("Identity/network validation failed" in (r.get("note") or "") for r in rows.values())
    assert rows["patient_name"]["status"] == "mismatch"
    for key in ("patient_dob", "member_id", "group_number"):
        assert rows[key]["status"] == "match", (key, rows[key])
