"""
AI Extension Findings (Sanath, 12/03), DD MO rows 30 and 34 (appts 361888,
351496). User decisions 12/04, Smile Partners only (Star keeps the 12/02
sheet's three pairs):

  - D1120, D1110 and D4910 share history three ways (a Child Cleaning date is
    D1110's and D4910's, and each of those takes the other's).
  - D1206 <-> D1208 share both ways.
  - D0272 dates reach D0274 (one way).
  - Preventative Included in Yearly Max stays the MAXAdvantage flag as it reads
    (11/10 rule kept; rows 29, 35 and 36 are not changed).

Synthetic exports, no customer data.
"""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_mo as smile_mo
from sabrina.star_dental.portals import delta_mo as star_mo

_CODES = ("D0120", "D0150", "D0274", "D1110", "D1206", "D1208", "D4910")


def _export(history, max_advantage="No"):
    return {
        "carrier": "DELTA_MO",
        "source": "Delta Dental of Missouri provider portal",
        "extracted_at": "2026-12-04T10:00:00Z",
        "member_details": {
            "patient_name": "TEST CHILD", "dob": "01/02/2015", "relationship": "Child",
            "eligible": "Yes", "group_number": "12345", "group_name": "TEST GROUP",
            "program_type": "PPO", "benefit_cycle": "Calendar Year 01/01",
            "has_ortho": "No", "is_max_advantage": max_advantage,
        },
        "maximum_and_deductible": {
            "individual_regular_annual_maximum": {"amount": 1500, "used": 0, "remaining": 1500},
            "individual_regular_deductible": {"amount": 50, "met": 0, "remaining": 50},
        },
        "coverage_levels": [
            {"code": c, "listed": True, "description": "", "benefit_group": "DIAGNOSTIC & PREVENTIVE",
             "frequency": "2 per Calendar Year", "age_limit": "", "other_limitations": "",
             "ppo_pct": 100, "premier_pct": 100, "oon_pct": 80,
             "ppo_deductible_applies": "No", "premier_deductible_applies": "No",
             "oon_deductible_applies": "No"}
            for c in _CODES
        ],
        "patient_history": [{"code": c, "date_of_service": d} for c, d in history],
    }


def _hist(mod, history, **kw):
    norm = mod._normalize_dd_mo_portal(_export(history, **kw))
    return {p["procedure_code"]: set(p["late_date_of_service"].split(", ")) - {"—"}
            for p in norm["benefit_coverage"]["procedures"]}


# ── Smile: the new shares ──────────────────────────────────────────────────

def test_smile_child_cleaning_reaches_d1110_and_d4910():
    h = _hist(smile_mo, [("D1120", "09/10/2026")])
    assert h["D1110"] == h["D4910"] == {"09/10/2026"}


def test_smile_cleaning_codes_share_three_ways():
    h = _hist(smile_mo, [("D1120", "09/10/2026"), ("D1110", "03/01/2026"), ("D4910", "06/15/2026")])
    assert h["D1110"] == h["D4910"] == {"09/10/2026", "03/01/2026", "06/15/2026"}


def test_smile_fluoride_codes_share_both_ways():
    h = _hist(smile_mo, [("D1206", "02/02/2026"), ("D1208", "08/08/2026")])
    assert h["D1206"] == h["D1208"] == {"02/02/2026", "08/08/2026"}


def test_smile_d1206_alone_fills_d1208():
    h = _hist(smile_mo, [("D1206", "02/02/2026")])
    assert h["D1208"] == {"02/02/2026"}


def test_smile_d0272_reaches_d0274():
    h = _hist(smile_mo, [("D0272", "05/05/2026"), ("D0274", "01/01/2025")])
    assert h["D0274"] == {"05/05/2026", "01/01/2025"}


def test_smile_sheet_pairs_unchanged():
    h = _hist(smile_mo, [("D0120", "01/01/2026"), ("D0150", "02/02/2026")])
    assert h["D0120"] == h["D0150"] == {"01/01/2026", "02/02/2026"}


def test_smile_dates_newest_first():
    norm = smile_mo._normalize_dd_mo_portal(_export([("D1120", "09/10/2026"), ("D1110", "03/01/2026")]))
    by = {p["procedure_code"]: p["late_date_of_service"] for p in norm["benefit_coverage"]["procedures"]}
    assert by["D1110"] == "09/10/2026, 03/01/2026"


# ── Star: the same groups since 12/16 (user; Smile only from 12/04 until then) ─

def test_star_shares_the_same_groups():
    h = _hist(star_mo, [("D1120", "09/10/2026"), ("D1206", "02/02/2026"), ("D0272", "05/05/2026")])
    assert h["D1110"] == h["D4910"] == {"09/10/2026"}
    assert h["D1208"] == {"02/02/2026"} and h["D0274"] == {"05/05/2026"}


# ── Preventative Included in Yearly Max: the inverse of MAXAdvantage (12/08) ─

@pytest.mark.parametrize("flag, want", [("Yes", "No"), ("No", "Yes")])
def test_max_advantage_inverted(flag, want):
    norm = smile_mo._normalize_dd_mo_portal(_export([], max_advantage=flag))
    from sabrina.smile_partners.carriers.delta_mo.rules import _mo_prev_in_max
    assert _mo_prev_in_max(norm) == want
