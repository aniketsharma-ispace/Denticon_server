"""
AI Extension Findings 12/08 (Smile Fill Form prefill): synthetic exports and
sentences only, no patient data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_toolkit as tk
from sabrina.smile_partners.carriers.delta_toolkit import prefill as tk_prefill
from sabrina.smile_partners.carriers.delta_dental import prefill as ins_prefill


# ── Toolkit: "once every three calendar years" (FMX / Pano) ─────────────────
@pytest.mark.parametrize("sentence, expected", [
    ("Full mouth x-rays (which include bitewing x-rays) or a panorex are payable "
     "once every three calendar years.", "1X3Years"),
    ("Full mouth x-rays are payable once every 5 years.", "1X5Years"),
    ("Sealants are payable once every 36 months.", "1X36Months"),
    ("Oral examinations are payable twice every calendar year.", "2X1Year"),
    # unchanged wordings
    ("Bitewing x-rays are payable twice per calendar year.", "2X1Year"),
    ("Full mouth x-rays are payable once in any five consecutive years.", "1X5Years"),
])
def test_frequency_every(sentence, expected):
    assert tk._frequency_from_text(sentence) == expected


def test_fmx_and_pano_take_every_three_years():
    lim = ["Full mouth x-rays (which include bitewing x-rays) or a panorex are payable "
           "once every three calendar years."]
    assert tk._derive_frequency("D0210", lim)[0] == "1X3Years"
    assert tk._derive_frequency("D0330", lim)[0] == "1X3Years"
    # the aside still keeps the limit away from bitewings
    assert tk._derive_frequency("D0274", lim)[0] == "Frequency not available"


# ── Toolkit: Relation to Insured from the member picked ─────────────────────
@pytest.mark.parametrize("relationship, expected", [
    ("Subscriber", "Self"), ("Spouse", "Spouse"), ("Dependent", "Dependent"),
    ("Child", "Child"), ("Life Partner", "Spouse"), ("", None),
])
def test_toolkit_relation(relationship, expected):
    raw = {"member_details": {"selectedMember": {"relationship": relationship}}}
    out = tk_prefill.form_only({}, {"_raw": raw})
    got = next((f["value"] for f in out if f.get("name") == "demographic.relationToInsured"), None)
    assert got == expected


# ── DD INS: Ortho Maximum Covered when a lifetime ortho maximum exists ──────
def test_ins_ortho_maximum_lifetime_beats_general_yearly_max():
    every = ["Diagnostic", "Endodontics", "Orthodontics", "Preventive", "Restorative"]
    raw = {"tabs": {"overview": {"maximums": [
        {"type": "Calendar Individual Maximum Accumulation period for this program "
                 "(1/1/2026 - 12/31/2026)", "treatment_types": every, "amount": "$1,500.00"},
        {"type": "Lifetime Individual Maximum", "treatment_types": ["Diagnostic", "Orthodontics"],
         "amount": "$1,000.00"},
    ]}}}
    assert ins_prefill._ortho_maximum_type(raw) == "Lifetime"


def test_ins_ortho_maximum_yearly_when_only_a_yearly_max_lists_ortho():
    raw = {"tabs": {"overview": {"maximums": [
        {"type": "Calendar Individual Maximum", "treatment_types": ["Orthodontics", "Preventive"],
         "amount": "$1,500.00"},
    ]}}}
    assert ins_prefill._ortho_maximum_type(raw) == "Yearly"


# ── DD INS: Ortho Payment Timing "paid within 12 months" → Yearly (user 12/08) ─
@pytest.mark.parametrize("text, expected", [
    ("Following the initial claim payment, the remaining orthodontic benefit will be paid "
     "within 12 months provided there has been no lapse in coverage.", "Yearly"),
    ("Following the initial claim payment, orthodontic payments will be made on a monthly "
     "basis until the plan maximum has been reached.", "Monthly"),
])
def test_ins_ortho_payment_timing(text, expected):
    raw = {"tabs": {"plan_provisions": {"rows": [
        {"provision_name": "Orthodontic Payment", "description": text}]}}}
    assert ins_prefill._ortho_payment_timing(raw) == expected


# ── DD INS: Endo and Ortho waiting period rows (user 12/08) ─────────────────
def test_ins_waiting_periods_endo_and_ortho():
    row = {"waiting_period_begins": "01/01/2011", "waiting_period_ends": "12/31/2011",
           "treatments_and_procedures": [
               {"treatment_type": "Endodontics D3110, D3220, D3310, D3320, D3330", "procedure_codes": ""},
               {"treatment_type": "Orthodontics D8010, D8070, D8080, D8090", "procedure_codes": ""},
               {"treatment_type": "Restorative D2542, D2740, D2750", "procedure_codes": ""}]}
    view = {"_raw_export": {"tabs": {"waiting_periods": {"rows": [row]}}}}
    got = {w["applies_to"]: (w["period"], w["unit"]) for w in ins_prefill.waiting_periods(view)}
    assert got == {"Major": ("12", "Months"), "Endo": ("12", "Months"), "Ortho": ("12", "Months")}


def test_ins_waiting_periods_basic_major_unchanged():
    row = {"waiting_period_begins": "12/01/2025", "waiting_period_ends": "08/31/2026",
           "treatments_and_procedures": [{"treatment_type": "Basic", "procedure_codes": "D2160, D2391"}]}
    view = {"_raw_export": {"tabs": {"waiting_periods": {"rows": [row]}}}}
    assert [(w["applies_to"], w["period"]) for w in ins_prefill.waiting_periods(view)] == [("Basic", "9")]


# ── "every" wording in every client's Toolkit reader (user 12/08) ───────────
@pytest.mark.parametrize("client", ["smile_partners", "star_dental", "jefferson", "park_dental"])
def test_every_wording_all_clients(client):
    import importlib
    mod = importlib.import_module(f"sabrina.{client}.portals.delta_toolkit")
    lim = ("Full mouth x-rays (which include bitewing x-rays) or a panorex are payable "
           "once every three calendar years.")
    assert mod._frequency_from_text(lim) == "1X3Years"
    assert mod._frequency_from_text("Sealants are payable once every 36 months.") == "1X36Months"
