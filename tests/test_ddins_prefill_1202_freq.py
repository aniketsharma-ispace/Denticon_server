"""
DD INS prefill (12/02, as DD MO 12/02 and the Toolkit 12/01): a code the
portal lists as covered but whose limitation states no frequency fills
"Frequency not available". A limitation saying the code has no frequency
limit keeps "No Frequency"; a not-covered code stays NC. Smile and Star.
Synthetic export, no customer data.
"""
import os, sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners import prefill as smile
from sabrina.star_dental import prefill as star

NO_COUNT = "Benefit is limited by other services performed on same date"
NO_LIMIT = "For this program, this procedure has no frequency limitation"
TWICE = "Benefit is limited to two of any oral evaluation procedure within a calendar year"


def _proc(code, pct, limitation):
    return {"code": code, "benefit_level": pct, "deductible": "Does not apply",
            "applies_to_deductible": "No", "applies_to_maximum": "Yes",
            "rows": [{"description": code, "limitation": limitation, "service_date": "None",
                      "age_limits": "None", "pre_approval": "None"}]}


def _export(procs):
    return {
        "source": "delta_dental", "timestamp": "2026-12-02T10:00:00",
        "primary_patient": {"name": "Test Patient", "plan": "Delta Dental PPO",
                            "static_fields": {"Member type": "Subscriber", "Date of birth": "01/01/1980",
                                              "Member ID": "100000000001"}},
        "tabs": {"benefits_search_selected": "ppo", "benefits_search": procs},
        "eligibility": {},
    }


CLIENTS = pytest.mark.parametrize("mod", [smile, star], ids=["smile", "star"])
# A restorative code each client's form has a Frequency cell for.
FILLING = {smile: "D2160", star: "D2140"}


def _freq(mod, procs):
    p = mod.build_prefill(_export(procs), "In")
    return {c["code"]: c["value"] for c in p["grid"] if c["column"] == "frequency"}


@CLIENTS
def test_covered_without_frequency_fills_frequency_not_available(mod):
    code = FILLING[mod]
    freq = _freq(mod, [_proc("D0120", "100%", TWICE), _proc(code, "80%", NO_COUNT)])
    assert freq.get("D0120") == "2X1Year"
    assert freq.get(code) == "Frequency not available"


@CLIENTS
def test_no_frequency_limitation_keeps_no_frequency(mod):
    code = FILLING[mod]
    assert _freq(mod, [_proc(code, "80%", NO_LIMIT)]).get(code) == "No Frequency"


@CLIENTS
def test_not_covered_is_not_touched(mod):
    code = FILLING[mod]
    assert _freq(mod, [_proc(code, "0%", NO_COUNT)]).get(code) != "Frequency not available"


def test_star_d0230_keeps_portal_frequency_when_available():
    assert _freq(star, [_proc("D0230", "100%", "Benefit is limited to three of this procedure per day")]).get("D0230") == "3X1Day"


def test_star_dd_ins_tracker_fields_and_rows_left_blank():
    p = star.build_prefill(_export([
        _proc("D0230", "100%", NO_COUNT),
        _proc("D0430", "100%", NO_COUNT),
        _proc("D2391", "80%", NO_LIMIT),
        _proc("D2740", "50%", NO_LIMIT),
        _proc("D8080", "50%", NO_LIMIT),
        _proc("D8090", "50%", NO_LIMIT),
    ]), "In")
    assert [g["value"] for g in p["grid"]
            if g["code"] == "D0230" and g["column"] == "frequency"] == ["1X1Day"]
    assert [g["value"] for g in p["grid"]
            if g["code"] == "D0430" and g["column"] == "frequency"] == []
    d2391 = {(g["code"], g["column"]): g for g in p["grid"] if g["code"] == "D2391"}
    assert d2391[("D2391", "percentage")]["value"] == "80%"
    assert d2391[("D2391", "frequency")]["value"] == "No Frequency"
    assert d2391[("D2391", "percentage")]["form_labels"] == ["D2391 Composite Fillings*", "*D2391*"]
    assert d2391[("D2391", "frequency")]["form_labels"] == ["D2391 Composite Fillings*", "*D2391*"]
    assert "CrownDowngradebasedonmaterial?" not in {q["question"] for q in p["questions"]}
    assert [g["value"] for g in p["grid"]
            if g["code"] in {"D8080", "D8090"} and g["column"] == "covered"] == []


def test_star_dd_ins_tracker_standard_defaults():
    p = star.build_prefill(_export([_proc("D4341", "80%", NO_LIMIT)]), "In")
    fields = {f["name"]: f["value"] for f in p["fields"]}
    questions = {q["question"]: q["value"] for q in p["questions"]}
    assert fields["insuranceDetails.familyMaxAmount"] == "0"
    assert fields["benefitsInfo.familyMaxUsed"] == "0"
    assert fields["insuranceDetails.preAuthRequiredAmount"] == "300"
    assert "SRPQuadsperday?" not in questions


# DD INS waiting periods: Jefferson fills a stated wait. Star leaves the answer
# and all three detail cells blank.
@CLIENTS
def test_waiting_period_rows(mod):
    raw = _export([_proc("D2160", "80%", NO_LIMIT), _proc("D2740", "50%", NO_LIMIT)])
    raw["tabs"]["waiting_periods"] = {"rows": [
        {"waiting_period_begins": "12/01/2025", "waiting_period_ends": "05/31/2026",
         "treatments_and_procedures": [{"treatment_type": "Restorative D2140, D2160, D2161",
                                        "procedure_codes": ""}]},
        {"waiting_period_begins": "01/01/2026", "waiting_period_ends": "12/31/2026",
         "treatments_and_procedures": [{"treatment_type": "Major D2740", "procedure_codes": ""}]},
    ]}
    p = mod.build_prefill(raw, "In")
    if mod is star:
        assert p["waiting_periods"] == []
        assert [f["value"] for f in p["fields"] if f["name"] == "insuranceDetails.waitingPeriodFlag"] == []
        assert "Waiting period details (Period / Applies To)" in p["left_for_user"]
    else:
        assert [(w["applies_to"], w["period"], w["unit"]) for w in p["waiting_periods"]] == [
            ("Basic", "6", "Months"), ("Major", "12", "Months")]
        assert [f["value"] for f in p["fields"] if f["name"] == "insuranceDetails.waitingPeriodFlag"] == ["Yes"]


# Star: "Is D8090 … a covered benefit?" followed D8090's % (12/02); left blank
# on DD INS and the Toolkit since the tracker of 12/17.
@pytest.mark.parametrize("pct", ["50%", "0%"])
def test_star_d8090_covered_left_blank(pct):
    p = star.build_prefill(_export([_proc("D8090", pct, NO_LIMIT)]), "In")
    assert [g["value"] for g in p["grid"] if g["code"] == "D8090" and g["column"] == "covered"] == []
