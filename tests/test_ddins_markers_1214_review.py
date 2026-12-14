"""
DD INS Fill Form, Smile Partners: the 1 / 2 markers after "Contract benefit
level percentage covered by Delta Dental" (BPO guideline 12/12, user 12/14).
Synthetic data only.

  1 = Amount does not apply to deductible, 2 = Amount does not apply to maximum.
  Deductible Applies to Diagnostics      D0120's 1 → No, no 1 → Yes
  Deductible Applies to Preventative     D1110's 1 → No, no 1 → Yes
  Preventative Included in Yearly Max    D1110's 2 → No, no 2 → Yes

Run:  python -m pytest -q tests/test_ddins_markers_1214_review.py
"""

import copy
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.smile_partners.prefill import build_prefill   # noqa: E402

PERIOD = "Accumulation period for this program (1/1/2026 - 12/31/2026)"
# The Annual maximum's category list does not name Preventive: before the
# markers were read, that alone made "Preventative Included in Yearly Max" No.
ANNUAL = {"type": f"Calendar Individual Maximum {PERIOD}",
          "treatment_types": ["Diagnostic", "Restorative"],
          "networks": [], "amount": "$1,500.00", "used": "$200.00", "remaining": "$1,300.00"}
ANNUAL_WITH_PREV = dict(ANNUAL, treatment_types=["Diagnostic", "Preventive", "Restorative"])
LIFETIME = {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
            "networks": [], "amount": "$1,500.00", "used": "$0.00", "remaining": "$1,500.00"}
DEDUCTIBLE = {"type": f"Calendar Individual Deductible {PERIOD}", "treatment_types": ["Restorative"],
              "networks": [], "amount": "$50.00", "used": "$0.00", "remaining": "$50.00"}
ZERO_DED = dict(DEDUCTIBLE, amount="$0.00", remaining="$0.00")
EXAMS = "Benefit is limited to two of any oral evaluation procedure within a calendar year"

DIAG = "insuranceDetails.individualDeductibleAppliesDiag"
PREV = "insuranceDetails.individualDeductibleAppliesPrev"
IN_MAX = "Q:PreventativeIncludedinYearlymax?"


def _code(code, ded="Yes", maxi="Yes"):
    """A paid card as the extension exports it: markers resolved to Yes / No."""
    return {"code": code, "benefit_level": "100%",
            "deductible": "Does not apply" if ded == "No" else "Applies",
            "applies_to_deductible": ded, "applies_to_maximum": maxi,
            "rows": [{"description": code, "limitation": EXAMS, "service_date": "",
                      "age_limits": "None", "pre_approval": "None"}]}


def _export(d0120=("Yes", "Yes"), d1110=("Yes", "Yes"), d0220=("Yes", "Yes"),
            maximums=(ANNUAL, LIFETIME), deductibles=(DEDUCTIBLE,)):
    patient = {"name": "Test Member", "plan": "Delta Dental PPO", "group": "Test Group",
               "static_fields": {"Member type": "Subscriber", "Date of birth": "01/01/1990",
                                 "Member ID": "1234567890", "Group number": "11111-00001",
                                 "Member eligibility": "01/01/2025 - present"}}
    search = [_code("D0120", *d0120), _code("D0220", *d0220)]
    if d1110 is not None:
        search.append(_code("D1110", *d1110))
    return {
        "source": "Delta Dental",
        "timestamp": "2026-12-14T09:00:00.000Z",
        "primary_patient": patient,
        "eligibility": {"member_id": "1234567890", "all_fields": dict(patient["static_fields"])},
        "tabs": {
            "overview": {
                "benefits_overview": [{"treatment_type": "Diagnostic Oral Exams and X-Rays",
                                       "contract_benefit_level": "100%", "delta_dental_premier": "100%",
                                       "non_delta_dental": "100%"}],
                "maximums": [copy.deepcopy(m) for m in maximums],
                "deductibles": [copy.deepcopy(d) for d in deductibles],
                "claims_mailing_address": [],
                "deductible_applicability": {},
            },
            "plan_provisions": [{"provision_name": "COB Rule", "description": "Standard"}],
            "waiting_periods": {"rows": []},
            "benefits_search": search,
            "benefits_search_network": "Delta Dental PPO Dentist",
            "benefits_search_selected": "ppo",
            "treatment_history": {"procedures": []},
            "family_members": [patient],
        },
    }


def _fill(raw):
    result = build_prefill(raw, "In")
    out = {f["name"]: f["value"] for f in result["fields"]}
    out.update({"Q:" + q["question"]: q["value"] for q in result["questions"]})
    return out


def _three(out):
    return out.get(DIAG), out.get(PREV), out.get(IN_MAX)


# ── The email's two scenarios ────────────────────────────────────────────────
def test_scenario_1_both_markers_on_both_codes_all_no():
    raw = _export(d0120=("No", "No"), d1110=("No", "No"), maximums=(ANNUAL_WITH_PREV, LIFETIME))
    assert _three(_fill(raw)) == ("No", "No", "No")


def test_scenario_2_no_markers_all_yes():
    # Yes even though the Annual maximum's category list leaves Preventive out.
    assert _three(_fill(_export())) == ("Yes", "Yes", "Yes")


# ── Each marker read off its own code ────────────────────────────────────────
def test_diagnostic_reads_d0120_not_d0220():
    # Before: diagnostic came from D0220 and preventive from D0120.
    out = _fill(_export(d0120=("No", "Yes"), d0220=("Yes", "Yes")))
    assert out[DIAG] == "No"
    assert out[PREV] == "Yes"


def test_preventive_reads_d1110():
    out = _fill(_export(d1110=("No", "Yes")))
    assert out[DIAG] == "Yes"
    assert out[PREV] == "No"


def test_d0220_marker_no_longer_counts():
    assert _fill(_export(d0220=("No", "No")))[DIAG] == "Yes"


def test_yearly_max_reads_d1110_marker_2():
    assert _fill(_export(d1110=("Yes", "No")))[IN_MAX] == "No"
    # D0120's 2 alone does not take preventive out of the maximum.
    assert _fill(_export(d0120=("Yes", "No")))[IN_MAX] == "Yes"


def test_no_d1110_card_falls_back_to_d0120_for_yearly_max():
    assert _fill(_export(d1110=None, d0120=("Yes", "No")))[IN_MAX] == "No"


# ── Rules that still win over the markers ────────────────────────────────────
def test_zero_deductible_still_no_for_both():
    assert _three(_fill(_export(deductibles=(ZERO_DED,))))[:2] == ("No", "No")


def test_no_annual_maximum_still_no():
    # 12/11 (appt 369082): no yearly maximum, so preventive can't draw it down.
    assert _fill(_export(maximums=(LIFETIME,)))[IN_MAX] == "No"


def test_no_d1110_card_falls_back_to_d0120_for_preventive():
    assert _fill(_export(d1110=None, d0120=("No", "Yes")))[PREV] == "No"
