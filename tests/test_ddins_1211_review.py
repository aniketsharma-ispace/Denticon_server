"""
DD INS Fill Form, Smile Partners (user, 12/11). Synthetic data only.

  COB             no COB row on Plan Provisions → Standard (Delta Dental's default)
  Ortho timing    "payments will be made on a payment-in-full basis" → One Time (Smile and Jefferson)
  No annual max   Yearly Max 99999, Yearly Max Used 0, Preventative Included in Yearly Max No
  Plan month      read from the deductible's accumulation period, else "calendar year"
                  limitations, when the plan has no annual maximum (was the member's
                  effective-date month: September for a January plan, appt 369082)

Run:  python -m pytest -q tests/test_ddins_1211_review.py
"""

import copy
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.smile_partners.prefill import build_prefill                       # noqa: E402
from sabrina.smile_partners.carriers.delta_dental import prefill as ins_pf     # noqa: E402
from sabrina.jefferson.carriers.delta_dental import prefill as jeff_pf         # noqa: E402
from sabrina.star_dental.carriers.delta_dental import portal as star_portal    # noqa: E402
from sabrina.star_dental.portals.delta_dental import _normalize_dd_portal as star_normalize  # noqa: E402

PERIOD = "Accumulation period for this program (1/1/2026 - 12/31/2026)"
ANNUAL = {"type": f"Calendar Individual Maximum {PERIOD}",
          "treatment_types": ["Diagnostic", "Preventive", "Restorative"],
          "networks": [], "amount": "$1,500.00", "used": "$200.00", "remaining": "$1,300.00"}
LIFETIME = {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
            "networks": [], "amount": "$1,500.00", "used": "$0.00", "remaining": "$1,500.00"}
DEDUCTIBLE = {"type": f"Calendar Individual Deductible {PERIOD}", "treatment_types": ["Restorative"],
              "networks": [], "amount": "$50.00", "used": "$0.00", "remaining": "$50.00"}
COB_ROW = {"provision_name": "COB Rule", "description": "Non-duplication of benefits"}
DUAL = {"provision_name": "Group Internal Dual Coverage",
        "description": "This program does not coordinate internal dual coverage for any family member. "
                       "Secondary coverage is not a benefit. Coordination of benefits is also not allowed "
                       "with group 11111, 22222"}
PAYMENT_IN_FULL = ("Following the initial claim payment, orthodontic payments will be made on a "
                   "payment-in-full basis until the plan maximum has been reached. Payments cease "
                   "with the enrollment end date.")
EXAMS = "Benefit is limited to two of any oral evaluation procedure within a calendar year"


def _code(code, pct="100%", limitation=EXAMS):
    return {"code": code, "benefit_level": pct, "deductible": "Does not apply",
            "applies_to_deductible": "No", "applies_to_maximum": "Yes",
            "rows": [{"description": code, "limitation": limitation, "service_date": "",
                      "age_limits": "None", "pre_approval": "None"}]}


def _export(maximums=(ANNUAL, LIFETIME), deductibles=(DEDUCTIBLE,), provisions=(COB_ROW,),
            limitation=EXAMS, eligibility="09/01/2025 - present"):
    patient = {"name": "Test Member", "plan": "Delta Dental PPO", "group": "Test Group",
               "static_fields": {"Member type": "Subscriber", "Date of birth": "01/01/1990",
                                 "Member ID": "1234567890", "Group number": "11111-00001",
                                 "Member eligibility": eligibility}}
    return {
        "source": "Delta Dental",
        "timestamp": "2026-12-11T09:00:00.000Z",
        "primary_patient": patient,
        "eligibility": {"member_id": "1234567890", "all_fields": dict(patient["static_fields"])},
        "tabs": {
            "overview": {
                "benefits_overview": [{"treatment_type": "Diagnostic Oral Exams and X-Rays",
                                       "contract_benefit_level": "100%", "delta_dental_premier": "100%",
                                       "non_delta_dental": "100%"}],
                "maximums": [copy.deepcopy(m) for m in maximums],
                "deductibles": [copy.deepcopy(d) for d in deductibles],
                "claims_mailing_address": ["Delta Dental Insurance Company", "PO Box 1",
                                           "Alpharetta, GA 30023", "Claim payer ID: 94276"],
                "deductible_applicability": {},
            },
            "plan_provisions": [copy.deepcopy(p) for p in provisions],
            "waiting_periods": {"rows": []},
            "benefits_search": [_code("D0120", limitation=limitation), _code("D1110", limitation=limitation),
                                _code("D8080", "50%", "Orthodontic services"),
                                _code("D8090", "50%", "Orthodontic services")],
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


# ── COB ──────────────────────────────────────────────────────────────────────
def test_no_cob_row_is_standard():
    # The "Group Internal Dual Coverage" row is not a COB rule (369153 shape).
    assert _fill(_export(provisions=(DUAL,)))["insuranceDetails.coordinationOfBenefits"] == "Standard"


def test_stated_cob_row_still_read():
    assert _fill(_export(provisions=(COB_ROW, DUAL)))["insuranceDetails.coordinationOfBenefits"] == "Non-Duplicate"


def test_plan_provisions_not_read_leaves_cob_blank():
    assert "insuranceDetails.coordinationOfBenefits" not in _fill(_export(provisions=()))


def test_star_cob_is_standard_too():
    # Smile only on 12/11; every client since 12/16 (user).
    norm = star_normalize(_export(provisions=(DUAL,)))
    assert star_portal._portal_cob({}, norm) == "Standard"


# ── Ortho Payment Timing ─────────────────────────────────────────────────────
ORTHO_VALUES = {"ortho_coverage": "50%"}


def _ortho_raw(text):
    return {"tabs": {"plan_provisions": [{"provision_name": "Orthodontic Payment", "description": text}],
                     "overview": {"maximums": [LIFETIME]}}}


@pytest.mark.parametrize("module", [ins_pf, jeff_pf], ids=["smile", "jefferson"])
def test_payment_in_full_basis_is_one_time(module):
    assert module._ortho_payment_timing(_ortho_raw(PAYMENT_IN_FULL)) == "One Time"


@pytest.mark.parametrize("module", [ins_pf, jeff_pf], ids=["smile", "jefferson"])
def test_monthly_basis_still_monthly(module):
    text = ("Following the initial claim payment, orthodontic payments will be made on a monthly basis "
            "until the plan maximum has been reached.")
    assert module._ortho_payment_timing(_ortho_raw(text)) == "Monthly"


def test_payment_in_full_fills_one_time_end_to_end():
    raw = _export(provisions=(COB_ROW, {"provision_name": "Orthodontic Payment", "description": PAYMENT_IN_FULL}))
    assert _fill(raw)["Q:OrthoPaymentTiming"] == "One Time"


# ── No annual maximum (369082) ───────────────────────────────────────────────
def test_no_annual_maximum_fills_99999_used_0_prev_no():
    out = _fill(_export(maximums=(LIFETIME,)))
    assert out["insuranceDetails.yearlyMaxAmount"] == "99999"
    assert out["benefitsInfo.yearlyMaxUsed"] == "0"
    assert out["Q:PreventativeIncludedinYearlymax?"] == "No"


def test_no_maximums_at_all_still_99999():
    out = _fill(_export(maximums=()))
    assert out["insuranceDetails.yearlyMaxAmount"] == "99999"


def test_overview_not_read_leaves_yearly_max_blank():
    raw = _export()
    raw["tabs"]["overview"] = {}
    out = _fill(raw)
    assert "insuranceDetails.yearlyMaxAmount" not in out
    assert "Q:PreventativeIncludedinYearlymax?" not in out


def test_annual_maximum_unchanged():
    out = _fill(_export())
    assert out["insuranceDetails.yearlyMaxAmount"] == "1500"
    assert out["benefitsInfo.yearlyMaxUsed"] == "200"
    assert out["Q:PreventativeIncludedinYearlymax?"] == "Yes"
    assert out["insuranceDetails.planMonth"] == "January"


def test_plan_month_from_deductible_period():
    out = _fill(_export(maximums=(LIFETIME,)))
    assert out["insuranceDetails.planMonth"] == "January"
    assert out["insuranceDetails.calendarorfiscal"] == "Calendar"


def test_plan_month_from_contract_deductible_period():
    ded = dict(DEDUCTIBLE, type="Contract Individual Deductible Accumulation period for this program "
                                "(7/1/2026 - 6/30/2027)")
    out = _fill(_export(maximums=(LIFETIME,), deductibles=(ded,)))
    assert out["insuranceDetails.planMonth"] == "July"


CARRYOVER = dict(DEDUCTIBLE, type="Carryover Individual Deductible Accumulation period for this program "
                                  "(10/1/2025 - 12/31/2026)")


def test_plan_month_from_carryover_deductible_is_the_plan_year():
    # The carryover quarter (10/1/2025) is not the plan year: it ends 12/31/2026,
    # so the year began 1/1/2026 (a real export's shape, its maximum removed).
    out = _fill(_export(maximums=(LIFETIME,), deductibles=(CARRYOVER,)))
    assert out["insuranceDetails.planMonth"] == "January"


def test_plan_year_deductible_preferred_over_carryover():
    ded = dict(DEDUCTIBLE, type="Contract Individual Deductible Accumulation period for this program "
                                "(7/1/2026 - 6/30/2027)")
    out = _fill(_export(maximums=(LIFETIME,), deductibles=(CARRYOVER, ded)))
    assert out["insuranceDetails.planMonth"] == "July"


def test_plan_month_from_calendar_year_limitations():
    out = _fill(_export(maximums=(LIFETIME,), deductibles=()))
    assert out["insuranceDetails.planMonth"] == "January"


def test_plan_month_contract_year_limitations_keep_effective_date():
    out = _fill(_export(maximums=(LIFETIME,), deductibles=(), limitation="two within a contract year"))
    assert out["insuranceDetails.planMonth"] == "September"
