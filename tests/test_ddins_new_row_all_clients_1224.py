"""
DD INS after the website change (12/23), every client (12/24). Star's and
Jefferson's fixes of test_star_jefferson_ddins_1224.py, brought to the others:
  1. the "Limitations apply to:D0210, D0330" row shares service dates between
     codes, except codes the plan does not cover; dates are newest first.
     Smile has read the row since 12/23, by its own every-date rule.
  2. "within a group contract period", "within a contract year" and "per
     calendar year" are the benefit year. Smile too.
Synthetic exports, no customer data.
"""
import os
import sys
from importlib import import_module

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_star_jefferson_ddins_1224 import (BITEWINGS, CLEANINGS, EXAMS, NOT_PAYABLE, XRAYS, _export,
                                            _hist, _new_layout, _old_layout, _proc)

SHARED = ["star_dental", "jefferson", "riccobene", "eastern", "marquee", "pearl_street", "willis",
          "affinity", "chord", "park_dental", "dentologie", "henritze", "beacon"]
LAYOUTS = pytest.mark.parametrize("layout", [_old_layout, _new_layout], ids=["column", "row"])
CLIENTS = pytest.mark.parametrize("client", SHARED)


def _portal(client):
    return import_module(f"sabrina.{client}.portals.delta_dental")


def _dates(client, export):
    """The reader's service dates, by code: what the audit and the Fill Form both read."""
    norm = _portal(client)._normalize_dd_portal(export)
    return {p["procedure_code"]: p["late_date_of_service"] for p in norm["benefit_coverage"]["procedures"]}


@CLIENTS
@LAYOUTS
def test_dates_are_shared_and_newest_first(client, layout):
    d = _dates(client, _export(
        [_proc("D0120", EXAMS, "02/23/2026"), _proc("D0150", EXAMS, "08/24/2026"),
         _proc("D0210", XRAYS), _proc("D0330", XRAYS, "09/17/2024"),
         _proc("D1110", CLEANINGS, "08/24/2026"), _proc("D4910", CLEANINGS)],
        [layout("D0120", ["02/23/2026"], "D0120, D0150"), layout("D0150", ["08/24/2026"], "D0120, D0150"),
         layout("D0330", ["09/17/2024"], "D0210, D0330"), layout("D1110", ["08/24/2026"], "D1110, D4910")]))
    assert d["D0120"] == d["D0150"] == "08/24/2026, 02/23/2026"
    assert d["D0210"] == "09/17/2024"
    assert d["D4910"] == "08/24/2026"


@CLIENTS
def test_a_not_covered_code_takes_nothing_from_the_row(client):
    d = _dates(client, _export(
        [_proc("D1110", CLEANINGS, "08/24/2026"), _proc("D9932", NOT_PAYABLE, pct="N/A"),
         _proc("D9933", NOT_PAYABLE, "02/23/2026", pct="N/A"), _proc("D4910", CLEANINGS, pct="0%")],
        [_new_layout("D1110", ["08/24/2026"], "D1110, D4910, D9932, D9933")]))
    assert (d["D9932"], d["D9933"], d["D4910"]) == ("—", "02/23/2026", "—")


@CLIENTS
def test_a_code_that_shares_with_none_keeps_its_dates(client):
    d = _dates(client, _export([_proc("D0120", EXAMS, "08/24/2026"), _proc("D0150", EXAMS)],
                               [_new_layout("D0120", ["08/24/2026"], "None")]))
    assert (d["D0120"], d["D0150"]) == ("08/24/2026", "—")


@CLIENTS
def test_the_sheets_own_pairs_still_share(client):
    d = _dates(client, _export([_proc("D0274", BITEWINGS)],
                               [_new_layout("D0270", ["02/23/2026"], "None")]))
    assert d["D0274"] == "02/23/2026"


@pytest.mark.parametrize("client,code", [
    ("eastern", "D0210"), ("marquee", "D0150"), ("pearl_street", "D0150"), ("willis", "D0210"),
    ("affinity", "D4910"), ("chord", "D0210"), ("park_dental", "D0150"), ("dentologie", "D4910"),
    ("henritze", "D4910")])
def test_the_fill_form_gets_the_shared_date(client, code):
    # A History cell of each form that shares one; Riccobene's and Beacon's forms have none of these.
    h = _hist(import_module(f"sabrina.{client}.prefill"), _export(
        [_proc("D0120", EXAMS, "08/24/2026, 08/08/2025"), _proc("D0150", EXAMS), _proc("D0210", XRAYS),
         _proc("D0330", XRAYS, "08/24/2026"), _proc("D1110", CLEANINGS, "08/24/2026"),
         _proc("D4910", CLEANINGS)],
        [_new_layout("D0120", ["08/24/2026, 08/08/2025"], "D0120, D0150"),
         _new_layout("D0330", ["08/24/2026"], "D0210, D0330"),
         _new_layout("D1110", ["08/24/2026"], "D1110, D4910")]))
    # 08/08/2025 is outside the window: Smile fills it, and Marquee and Pearl Street since 12/29.
    every_date = client in ("marquee", "pearl_street")
    assert h[code] == ("08/24/2026, 08/08/2025" if every_date else "08/24/2026")


@pytest.mark.parametrize("client", ["smile_partners", *SHARED])
@pytest.mark.parametrize("limitation,frequency", [
    ("Benefit is limited to two fluoride procedures within a group contract period", "2X1Year"),
    ("Benefit is limited to four of either D4910 or D4346 within a group contract period. Prophylaxis "
     "procedures are a benefit once a 30 day post-operative period has completed.", "4X1Year"),
    ("Benefit is limited to twice per tooth within a contract year. Recementation of crowns is included in "
     "the fee for the crown when performed within six months of the initial placement.", "2X1Year"),
    ("Benefit is limited to four quadrants per calendar year. Requires radiographs.", "4X1Year"),
    ("Benefit is limited to two within a contract period", "2X1Year"),
    ("Benefit is limited to once per quadrant per lifetime", "1XLifetime"),
    ("Benefit is limited to twice per date of service", "2X1Day"),
    ("Benefit is limited to once per tooth within a 6 month period", "1X6Months"),
])
def test_frequency(client, limitation, frequency):
    assert _portal(client)._dd_frequency(limitation) == frequency
