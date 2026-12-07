"""
Smile DD Toolkit audit, 12/07 review (user): a Sabrina "No Frequency" against the
Toolkit's "Frequency not available" is a match (D1351, D1510, D6010 on the
reviewer's export). Supersedes the Smile-only "no alias" rule. Synthetic values only.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.carriers.delta_toolkit import audit


def _row(sheet, portal, monkeypatch, key="d1351__freq"):
    monkeypatch.setattr(audit, "_toolkit_identity_gate", lambda *a, **k: (True, []))
    monkeypatch.setattr(audit, "_portal_normalized", lambda raw, network=None: {"_toolkit": True, "_toolkit_meta": {}})
    monkeypatch.setattr(audit, "_portal_breakdown", lambda raw, network=None: {})
    real_value = audit._portal_value
    monkeypatch.setattr(audit, "_portal_value",
                        lambda field, bd, norm, sab=None: portal if field["key"] == key
                        else real_value(field, bd, norm, sab))
    result = audit.compare_sabrina_to_portal({"fields": {key: sheet}}, {})
    return next(r for s in result["sections"] for r in s["rows"] if r["key"] == key)


@pytest.mark.parametrize("key", ["d1351__freq", "d1510__freq", "d6010__freq"])
def test_sheet_no_frequency_matches_portal_frequency_not_available(key, monkeypatch):
    assert _row("No Frequency", "Frequency not available", monkeypatch, key)["status"] == "match"


@pytest.mark.parametrize("sheet, portal", [
    ("Frequency not available", "No Frequency"),
    ("Frequency not available", "Frequency not available"),
    ("no frequency", "FREQUENCY NOT AVAILABLE"),
])
def test_alias_pairs_match(sheet, portal, monkeypatch):
    assert _row(sheet, portal, monkeypatch)["status"] == "match"


def test_sheet_no_frequency_against_real_limit_still_mismatches(monkeypatch):
    # D0330 on the same export: sheet No Frequency, portal 1X3Years.
    assert _row("No Frequency", "1X3Years", monkeypatch)["status"] == "mismatch"


def test_sheet_limit_against_frequency_not_available_unchanged(monkeypatch):
    assert _row("1X3Years", "Frequency not available", monkeypatch)["status"] == "mismatch"


@pytest.mark.parametrize("value", ["1X3Years", "Not Available In Web", "Pre-D", "No Frequency Limit"])
def test_other_values_are_not_aliases(value):
    assert not audit._no_frequency_alike(value)
