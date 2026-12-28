"""
Smile DD MO: D4341's History takes D4342's dates, one way (Web Extension
Tracker, 12/28; user). SRP on one to three teeth is filed as D4342 only, and
the team records those dates on the form's one SRP row, D4341. The 12/02
Sharing Histories sheet had dropped this pair. Star and Jefferson unchanged.

Synthetic exports, no customer data.
"""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_ddmo_1204_review as base        # noqa: E402  (its synthetic DD MO export)
from sabrina.jefferson.portals import delta_mo as jefferson_mo
from sabrina.smile_partners.portals import delta_mo as smile_mo
from sabrina.smile_partners.prefill import build_prefill
from sabrina.star_dental.portals import delta_mo as star_mo

# Four quadrants over two days, as the portal lists them.
FOUR_QUADS = [("D4342", "01/08/2026"), ("D4342", "01/08/2026"),
              ("D4342", "01/07/2026"), ("D4342", "01/07/2026")]


def _export(history):
    raw = base._export(history)
    row = copy.deepcopy(raw["coverage_levels"][0])
    raw["coverage_levels"] += [
        {**row, "code": code, "frequency": "1 every 24 Months from the last date of service of the same treatment"}
        for code in ("D4341", "D4342")]
    return raw


def _hist(mod, history):
    norm = mod._normalize_dd_mo_portal(_export(history))
    return {p["procedure_code"]: p["late_date_of_service"] for p in norm["benefit_coverage"]["procedures"]}


def _filled(history):
    raw = {**_export(history), "extracted_at": "2026-12-28T09:00:00Z"}
    cells = {(g["code"], g["column"]): g["value"] for g in build_prefill(raw, "In")["grid"]}
    return cells[("D4341", "history")]


def test_d4342_dates_are_d4341s_newest_first():
    assert _hist(smile_mo, FOUR_QUADS)["D4341"] == "01/08/2026, 01/07/2026"


def test_both_codes_dates_together():
    h = _hist(smile_mo, [("D4341", "03/03/2026")] + FOUR_QUADS)
    assert h["D4341"] == "03/03/2026, 01/08/2026, 01/07/2026"


def test_one_way_only():
    assert _hist(smile_mo, [("D4341", "03/03/2026")])["D4342"] == "—"


def test_fill_form():
    assert _filled(FOUR_QUADS) == "01/08/2026, 01/07/2026"


@pytest.mark.parametrize("history", [[], [("D4342", "05/05/2022")], [("D4910", "05/05/2026")]],
                         ids=["none", "older than the 24 months", "another code"])
def test_fill_form_stays_nh(history):
    assert _filled(history) == "NH"


@pytest.mark.parametrize("mod", [star_mo, jefferson_mo], ids=["star", "jefferson"])
def test_other_clients_unchanged(mod):
    assert _hist(mod, FOUR_QUADS)["D4341"] == "—"
