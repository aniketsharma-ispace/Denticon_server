"""
DD Toolkit review 12/17 (New Plans).

Appt 379416, every client: "Cast restorations (including crowns and onlays) and
associated procedures (such as cores and substructures) replaced within 60
months are subject to review." gave D2740 and D2950 "Frequency not available";
it is 1X60Months.

Appt 384256, Smile: major not covered left "Are Major Services Paid on Prep or
Seat date?" blank; the Toolkit fills what the website states, Seat Date.

Synthetic data only (no customer data).
"""
import importlib
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CLIENTS = ["affinity", "beacon", "chord", "dentologie", "eastern", "henritze", "jefferson", "marquee", "park_dental", "pearl_street", "plum",
           "riccobene", "smile_partners", "star_dental", "willis"]
NONE = "Frequency not available"
CAST = ("Cast restorations (including crowns and onlays) and associated procedures "
        "(such as cores and substructures) replaced within {} are subject to review.")
INLAYS = "Inlays are not covered services and will be optioned to an amalgam or resin restoration."


@pytest.fixture(params=CLIENTS)
def dt(request):
    return importlib.import_module(f"sabrina.{request.param}.portals.delta_toolkit")


def _frequency(dt, code, sentences, age=None):
    # Park Dental's reader takes no patient age.
    extra = [age] if "age" in inspect.signature(dt._derive_frequency).parameters else []
    return dt._derive_frequency(code, sentences, *extra)[0]


@pytest.mark.parametrize("code", ["D2740", "D2950"])
@pytest.mark.parametrize("age", [None, 13, 45])
def test_crowns_and_buildups_replaced_within_60_months(dt, code, age):
    assert _frequency(dt, code, [CAST.format("60 months"), INLAYS], age) == "1X60Months"


@pytest.mark.parametrize("span, want", [
    ("sixty months", "1X60Months"), ("60 consecutive months", "1X60Months"),
    ("five years", "1X5Years"), ("a five-year period", "1X5Years"), ("7 calendar years", "1X7Years")])
def test_other_spans(dt, span, want):
    assert _frequency(dt, "D2740", [CAST.format(span)]) == want


def test_a_stated_frequency_wins(dt):
    stated = "Crowns are payable once per tooth in any seven-year period."
    for sentences in ([CAST.format("60 months"), stated], [stated, CAST.format("60 months")]):
        assert _frequency(dt, "D2740", sentences) == "1X7Years"


@pytest.mark.parametrize("text", [
    "Crowns replaced within the same quadrant are subject to review.",
    "Crowns completed within 60 months of the effective date are subject to review.",
    "Crowns are subject to review."])
def test_other_review_wording_states_no_frequency(dt, text):
    assert _frequency(dt, "D2740", [text]) == NONE


def test_other_codes_do_not_take_it(dt):
    assert _frequency(dt, "D1110", [CAST.format("60 months")]) == NONE


def _export(crown, note):
    return {
        "source": "Delta Dental Toolkit", "portal": "toolkit", "selected_network": "PPO Dentist",
        "member_details": {"selectedMember": {"relationship": "Self"}},
        "coverages": {"coverage_rows": [], "procedure_code_search": {"results": [
            {"procedureCode": "D2740", "status": "Covered" if crown != "Not Covered" else crown,
             "percentCovered": crown, "selected_network": "PPO Dentist"}]}},
        "exclusions_and_limitations": {"records": []},
        "maximums_and_deductibles": {"rows": []},
        "ortho_information": {"crowns_bridges_dentures_payment_note": note},
    }


@pytest.mark.parametrize("crown", ["50%", "Not Covered"])
@pytest.mark.parametrize("note, want", [
    ("Payment for crowns, bridges, full and partial dentures are based on the seat/delivery date "
     "of the permanent appliance.", ["Seat Date"]),
    (None, [])])
def test_prep_or_seat_is_what_the_website_states(crown, note, want):
    prefill = importlib.import_module("sabrina.smile_partners.prefill")
    out = prefill.build_prefill(_export(crown, note), "In")
    assert out["carrier"] == "delta_toolkit"
    assert [q["value"] for q in out["questions"]
            if q["question"] == "AreMajorServicesPaidonPreporSeatdate?"] == want
