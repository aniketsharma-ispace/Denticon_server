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


@pytest.mark.parametrize("values", [
    {"d2610": "50%", "d2610__freq": "Frequency not available"},     # % inherited from a covered sibling
    {"d2610": "50%", "d2610__freq": "1X5Years"},                    # and a frequency read for it
    {"d2610": "0"},
])
def test_star_optional_inlay_is_pre_d_whatever_was_read(values):
    # User 12/23: Optional is Pre-D in both cells; the inherited % is no longer kept.
    from sabrina.star_dental.carriers.delta_toolkit import prefill as tk
    rows = tk._tracker_rows(toolkit(("D2610", "Optional", "Inlays", [])), values)
    got = {r["column"]: (r["value"], r["replace"]) for r in rows if r.get("code") == "D2610"}
    assert got == {"frequency": ("Pre-D", True), "percentage": ("Pre-D", True)}


@pytest.mark.parametrize("pct, freq", [("Not Covered", "NC"), ("50%", None)])
def test_star_inlay_not_optional_keeps_its_percentage(pct, freq):
    got = out(star, toolkit(("D2610", pct, "Inlays", [])))
    assert got[("D2610", "percentage")] == ("0" if pct == "Not Covered" else pct)
    if freq:
        assert got[("D2610", "frequency")] == freq


# ── Star: SRP Quads per day? always blank (user 12/23) ───────────────────────
def test_star_toolkit_srp_quads_blank_even_when_stated():
    two = ROOT + " No more than two quadrants of scaling and root planing are payable on the same day."
    raw = toolkit(("D4341", "50%", "Periodontics", [two]), records=(two,))
    assert out(star, raw)[("D4341", "percentage")] == "50%"
    assert "Q:SRPQuadsperday?" not in out(star, raw)


# ── Smile: Missing Tooth when no tooth replacement is covered ────────────────
@pytest.mark.parametrize("codes, records, want", [
    (NO_REPLACEMENT, (ROOT,), "No"),          # nothing to replace: no such sentence on the page
    ([], (ROOT,), "Yes"),                     # dentures covered, the sentence missing
    ([], (ROOT, MISSING), "No"),              # the page pays for a tooth missing before
])
def test_smile_toolkit_missing_tooth(codes, records, want):
    assert out(smile, toolkit(*codes, records=records))["Q:DoesMissingToothClauseApply?"] == want
