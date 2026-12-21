"""
Web Extension Tracker rows of 12/17 still open on master (synthetic exports only).

Star, Toolkit tab, App 529010: D2610 the website calls "Optional" filled Pre-D as
its Frequency but 0 as its Percentage; "% should also be Pre-D".

Smile, DD Toolkit tab, App 384256: major not covered, so the website prints no
"replace a tooth that has been missing" sentence, and Does Missing Tooth Clause
Apply? was left blank instead of "No" (as Star's Toolkit since 12/17).

Run:  python -m pytest -q tests/test_tracker_1217_followup.py
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.smile_partners.prefill import build_prefill as smile       # noqa: E402
from sabrina.star_dental.prefill import build_prefill as star           # noqa: E402
from test_jefferson_star_dd_1217 import (                               # noqa: E402
    MISSING, NO_REPLACEMENT, ROOT, out, toolkit)


# ── Star: D2610 Optional ─────────────────────────────────────────────────────
def test_star_optional_inlay_percentage_is_pre_d():
    got = out(star, toolkit(("D2610", "Optional", "Inlays", [])))
    assert got[("D2610", "frequency")] == "Pre-D"
    assert got[("D2610", "percentage")] == "Pre-D"


def test_star_optional_inlay_keeps_an_inherited_percentage():
    # Optional inheritance: Optional under a covered category reads that %.
    raw = toolkit(("D2610", "Optional", "Inlays", []))
    from sabrina.star_dental.carriers.delta_toolkit import prefill as tk
    values = {"d2610": "50%", "_raw": raw}
    assert not [r for r in tk._tracker_rows(raw, values) if r.get("column") == "percentage"]


@pytest.mark.parametrize("pct, freq", [("Not Covered", "NC"), ("50%", None)])
def test_star_inlay_not_optional_keeps_its_percentage(pct, freq):
    got = out(star, toolkit(("D2610", pct, "Inlays", [])))
    assert got[("D2610", "percentage")] == ("0" if pct == "Not Covered" else pct)
    if freq:
        assert got[("D2610", "frequency")] == freq


# ── Smile: Missing Tooth when no tooth replacement is covered ────────────────
@pytest.mark.parametrize("codes, records, want", [
    (NO_REPLACEMENT, (ROOT,), "No"),          # nothing to replace: no such sentence on the page
    ([], (ROOT,), "Yes"),                     # dentures covered, the sentence missing
    ([], (ROOT, MISSING), "No"),              # the page pays for a tooth missing before
])
def test_smile_toolkit_missing_tooth(codes, records, want):
    assert out(smile, toolkit(*codes, records=records))["Q:DoesMissingToothClauseApply?"] == want
