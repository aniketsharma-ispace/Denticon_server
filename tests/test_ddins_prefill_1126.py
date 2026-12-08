"""DDINS prefill (QA sheet 11/25, decisions 11/26): synthetic data only."""

from sabrina.smile_partners import prefill as sp
from sabrina.smile_partners.carriers.delta_dental import prefill as dd


def _raw(plan="Delta Dental PPO", limitation="three evaluations within a calendar year", rows=None):
    return {"primary_patient": {"plan": plan},
            "tabs": {"benefits_search": {"D0120": {"limitations": [limitation]}},
                     "waiting_periods": {"rows": rows or []}}}


def test_plan_type_ppo_only():
    assert dd.form_only({}, {"_raw": _raw()})[0]["value"] == "PPO"
    names = [f["name"] for f in dd.form_only({}, {"_raw": _raw(plan="Delta Dental Premier")})]
    assert "insuranceDetails.planType" not in names


def test_calendar_or_fiscal_from_limitations():
    assert dd._calendar_or_fiscal(_raw()) == "Calendar"
    assert dd._calendar_or_fiscal(_raw(limitation="twice per contract year")) == "Fiscal"
    assert dd._calendar_or_fiscal(_raw(limitation="twice per 12 months")) is None


def test_waiting_period_recorded_even_when_ended():
    rows = [{"waiting_period_begins": "12/01/2025", "waiting_period_ends": "08/31/2026",
             "treatments_and_procedures": [
                 {"treatment_type": "Restorative D2542, D2740, D2750", "procedure_codes": ""},
                 {"treatment_type": "Endodontics D3310", "procedure_codes": ""}]}]
    out = dd.waiting_periods({"_raw_export": _raw(rows=rows)})
    # 12/08 (user): Endo and Ortho rows too, the form's APPLIES TO has both.
    assert out == [{"applies_to": "Major", "period": "9", "unit": "Months",
                    "source": "waiting_periods (D2740)"},
                   {"applies_to": "Endo", "period": "9", "unit": "Months",
                    "source": "waiting_periods (D3310)"}]


def test_months_between():
    assert dd._months_between("01/01/2026", "12/31/2026") == 12
    assert dd._months_between("12/01/2025", "05/31/2026") == 6
    assert dd._months_between("", "05/31/2026") is None


def test_not_covered_add_codes_keep_percentage_zero():
    # 12/03 (AI Extension Findings, user): Percentage 0, as every other code.
    # The 11/26 blank-Percentage hook is gone.
    assert not hasattr(dd, "adjust_grid")


def test_cob_options():
    assert sp._cob_option("AARP Dental Insurance Plan is always considered the primary plan.") == "Standard"
    assert sp._cob_option("Non-duplication of benefits applies.") == "Non-Duplicate"
    assert sp._cob_option("Standard") == "Standard"
    assert sp._cob_option("Carve-out") == "Carve-Out Clause"
    assert sp._cob_option("Birthday rule") is None
