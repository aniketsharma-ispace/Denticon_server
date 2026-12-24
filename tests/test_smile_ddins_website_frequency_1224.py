"""
Smile DD INS, Web Extension Tracker 12/24 (Apps 404754, 401553, 405125): since
12/23 the website hides the limitation of a code the patient cannot use
("This procedure is covered only for: Dependents Only."), and QA records
"Frequency not available" unless the website's summary PDF still prints one.
Synthetic exports, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.prefill import build_prefill

NA = "Frequency not available"
SEALANT = "Benefit is limited to once per tooth within a 24 month period for teeth without caries"
FLUORIDE = "Benefit is limited to two fluoride procedures within a calendar year"
LIFETIME = "Benefit is limited to once per lifetime"
HIDDEN = "This procedure is covered only for: Dependents Only."


def _code(code, limitation, age="None", pct="100%", **website):
    return {"code": code, "benefit_level": pct, "deductible": "Does not apply", "applies_to_deductible": "No",
            "applies_to_maximum": "Yes", **website,
            "rows": [{"description": code, "limitation": limitation, "service_date": "None",
                      "age_limits": age, "pre_approval": "None"}]}


def _child(age):
    return f"Child up to and not including age {age}"


def _grid(codes, dob="01/15/1990"):
    raw = {"source": "Delta Dental", "timestamp": "2026-12-24T09:00:00.000Z",
           "primary_patient": {"name": "Test Member", "plan": "Delta Dental PPO", "group": "Test Group",
                               "static_fields": {"Member type": "Subscriber", "Date of birth": dob,
                                                 "Member ID": "1", "Group number": "1-1"}},
           "tabs": {"overview": {}, "benefits_search": codes, "benefits_search_network": "Delta Dental PPO Dentist",
                    "benefits_search_selected": "ppo", "treatment_history": []}}
    return {(g["code"], g["column"]): g["value"] for g in build_prefill(raw, "In")["grid"]}


def test_a_hidden_code_outside_the_summary_has_no_frequency():
    g = _grid([_code("D1510", LIFETIME, _child(14), not_applicable_reason=HIDDEN, summary_limitation="")])
    assert (g["D1510", "frequency"], g["D1510", "percentage"], g["D1510", "ageLimit"]) == (NA, "100%", "14")


def test_a_hidden_code_the_summary_answers_with_limitations_apply():
    g = _grid([_code("D1351", SEALANT, _child(16), not_applicable_reason=HIDDEN, summary_limitation="Limitations apply")])
    assert (g["D1351", "frequency"], g["D1351", "ageLimit"], g["D1351", "history"]) == (NA, "16", "NH")


def test_a_hidden_code_keeps_the_limit_the_summary_prints():
    g = _grid([_code("D1351", SEALANT, _child(16), not_applicable_reason=HIDDEN, summary_limitation=SEALANT),
               _code("D1206", FLUORIDE, _child(19), not_applicable_reason=HIDDEN, summary_limitation=FLUORIDE)])
    assert (g["D1351", "frequency"], g["D1206", "frequency"]) == ("1X24Months", "2X1Year")


def test_a_code_the_card_shows_is_unchanged():
    g = _grid([_code("D1510", LIFETIME, _child(14), not_applicable_reason="", summary_limitation=""),
               _code("D0150", "Benefit is limited to two of any oral evaluation procedure within a calendar year",
                     not_applicable_reason="", summary_limitation="Limitations apply")])
    assert (g["D1510", "frequency"], g["D0150", "frequency"]) == ("1XLifetime", "2X1Year")


def test_a_not_covered_code_stays_nc():
    g = _grid([_code("D1510", LIFETIME, _child(14), pct="0%", not_applicable_reason=HIDDEN, summary_limitation="")])
    assert g["D1510", "frequency"] == "NC"


# Scrapes of an extension before 1.106 do not say what the card shows. D1510 is
# read from the patient's age: past the space maintainer's age, the card hides it.
@pytest.mark.parametrize("dob, age, want", [
    ("01/15/1990", _child(14), NA),
    ("12/24/2012", _child(14), NA),              # 14 today
    ("12/25/2012", _child(14), "1XLifetime"),    # 14 tomorrow
    ("01/15/1990", "None", "1XLifetime"),
    ("", _child(14), "1XLifetime"),
])
def test_older_scrapes_read_d1510_from_the_patients_age(dob, age, want):
    assert _grid([_code("D1510", LIFETIME, age)], dob)["D1510", "frequency"] == want


def test_older_scrapes_keep_the_other_codes():
    g = _grid([_code("D1351", SEALANT, _child(16)), _code("D1206", FLUORIDE, _child(19))])
    assert (g["D1351", "frequency"], g["D1206", "frequency"]) == ("1X24Months", "2X1Year")
