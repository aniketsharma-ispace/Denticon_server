"""
DD MO (Smile Partners) review 12/15, appt 369533 (New Plan): the website lists
an individual deductible of $35 and no family deductible; the Fill Form gave
Family Deductible $0. User 12/15: no family deductible on the website under an
individual one is three times the individual ($105), as the Toolkit (12/10).

Synthetic exports, no customer data.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_mo as smile_mo   # noqa: E402
from sabrina.smile_partners.prefill import build_prefill   # noqa: E402

_NO_FAMILY = {"amount": None, "met": None, "remaining": None}


def _export(individual=35, individual_met=0, family=_NO_FAMILY):
    acc = {
        "individual_regular_annual_maximum": {"amount": 1500, "used": 0, "remaining": 1500},
        "individual_regular_deductible": {"amount": individual, "met": individual_met,
                                          "remaining": individual - individual_met},
        "individual_orthodontic_lifetime_maximum": {"amount": None, "used": None, "remaining": None},
        "individual_orthodontic_deductible": {"amount": None, "met": None, "remaining": None},
    }
    if family is not None:
        acc["family_regular_deductible"] = family
    return {
        "carrier": "DELTA_MO",
        "source": "Delta Dental of Missouri provider portal",
        "extracted_at": "2026-12-15T10:00:00Z",
        "member_details": {
            "patient_name": "TEST PATIENT", "dob": "01/02/1980", "relationship": "Self",
            "eligible": "Yes", "group_number": "12345", "group_name": "TEST GROUP",
            "program_type": "PPO", "benefit_cycle": "Calendar Year 01/01",
            "has_ortho": "No", "is_max_advantage": "No",
        },
        "maximum_and_deductible": acc,
        "coverage_levels": [
            {"code": "D0120", "listed": True, "description": "", "benefit_group": "DIAGNOSTIC & PREVENTIVE",
             "frequency": "2 per Calendar Year", "age_limit": "", "other_limitations": "",
             "ppo_pct": 100, "premier_pct": 100, "oon_pct": 80,
             "ppo_deductible_applies": "No", "premier_deductible_applies": "No",
             "oon_deductible_applies": "No"},
        ],
        "patient_history": [],
    }


def _family(raw):
    fin = smile_mo._normalize_dd_mo_portal(raw)["metlife_data"]["financials"]
    return fin["deductible_fam"]


def _fill(raw):
    return {f["name"]: f["value"] for f in build_prefill(raw, "In")["fields"]}


def test_no_family_row_is_three_times_individual():
    fam = _family(_export())
    assert fam["total"] == "$105.00"
    assert fam["used"] == "$0.00"


def test_family_stated_zero_is_three_times_individual():
    fam = _family(_export(family={"amount": 0, "met": 0, "remaining": 0}))
    assert fam["total"] == "$105.00"


def test_family_stated_is_kept():
    fam = _family(_export(family={"amount": 150, "met": 20, "remaining": 130}))
    assert fam["total"] == "$150.00" and fam["used"] == "$20.00"


def test_no_deductible_keeps_zero_family():
    fam = _family(_export(individual=0))
    assert fam["total"] == "$0.00"


def test_old_export_without_family_key_stays_unstated():
    fam = _family(_export(family=None))
    assert fam["total"] == ""


def test_fill_form_family_deductible_105():
    got = _fill(_export())
    assert got["insuranceDetails.individualDeductible"] == "35"
    assert got["insuranceDetails.familyDeductible"] == "105"
    assert got["benefitsInfo.familyMetAmount"] == "0"
    assert got["benefitsInfo.familyDeductibleMet"] == "No"


def test_fill_form_no_deductible_keeps_zero():
    got = _fill(_export(individual=0))
    assert got["insuranceDetails.familyDeductible"] == "0"
    assert got["benefitsInfo.familyDeductibleMet"] == "Yes"
