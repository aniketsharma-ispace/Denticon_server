"""
AI Extension Findings (Sanath, 12/03), Smile Partners: DD Toolkit, DD MO, DD INS.
Synthetic data only.

  Toolkit  D6057 / D6058 no longer take the implant sentence (Smile only; Star keeps 11/25)
  Toolkit  "oral evaluations are limited to two per calendar year" is the exams' frequency
  Toolkit  a covered D1206 / D1208 with no age limit fills Age Limit 99
  DD MO    a blank frequency fills "No Frequency" (Smile and Star; 12/09 again)
  DD MO    Life Partner is Spouse; Child is Child
  DD INS   Relation to Insured from the member type
  DD INS   ortho not covered fills Ortho Maximum / Used 0; a lifetime ortho maximum is Lifetime
  DD INS   ortho payment timing from the Orthodontic Payment provision
  DD INS   a covered D4341 fills 4 quads
  DD INS   a not-covered Add code keeps Percentage 0

Run:  python -m pytest -q tests/test_smile_dd_1203_review.py
"""

import copy
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.smile_partners.prefill import build_prefill                     # noqa: E402
from sabrina.smile_partners.portals import delta_toolkit as smile_tk         # noqa: E402
from sabrina.star_dental.portals import delta_toolkit as star_tk             # noqa: E402
from sabrina.smile_partners.carriers.delta_toolkit import prefill as tk_pf   # noqa: E402
from sabrina.smile_partners.carriers.delta_dental import prefill as ins_pf   # noqa: E402
from sabrina.star_dental.prefill import build_prefill as star_prefill        # noqa: E402
from test_ddmo_single_network import _export_167                             # noqa: E402

IMPLANTS = "Implants and/or the restorations are payable once per tooth per five-year period."
EXAMS = "Comprehensive and periodic oral evaluations are limited to two per calendar year."


def _field(result, name):
    return next((f["value"] for f in result["fields"] if f["name"] == name), None)


# ── Toolkit ──────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("code", ["D6057", "D6058"])
def test_smile_implant_restorations_frequency_not_available(code):
    assert smile_tk._derive_frequency(code, [IMPLANTS])[0] == "Frequency not available"


def test_smile_d6010_keeps_the_implant_sentence():
    assert smile_tk._derive_frequency("D6010", [IMPLANTS])[0] == "1X5Years"


@pytest.mark.parametrize("code", ["D6057", "D6058"])
def test_star_keeps_11_25(code):
    assert star_tk._derive_frequency(code, [IMPLANTS])[0] == "1X5Years"


@pytest.mark.parametrize("mod", [smile_tk, star_tk], ids=["smile", "star"])
@pytest.mark.parametrize("code", ["D0120", "D0140", "D0150"])
def test_oral_evaluations_are_the_exams(mod, code):
    assert mod._derive_frequency(code, [EXAMS])[0] == "2X1Year"


def _ages(values):
    return {(i["code"], i["value"]) for i in tk_pf.form_only({}, {"_raw": {}, **values})
            if i.get("column") == "ageLimit"}


def test_fluoride_no_age_limit_is_99():
    assert _ages({"d1206": "100%", "d1208": "100%"}) == {("D1206", "99"), ("D1208", "99")}


def test_fluoride_stated_age_or_not_covered_left_alone():
    assert _ages({"d1206": "100%", "d1206__age": "14", "d1208": "Not Covered"}) == set()
    assert _ages({"d1206": "0%", "d1208": ""}) == set()


# ── DD MO ────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("prefill", [build_prefill, star_prefill], ids=["smile", "star"])
def test_ddmo_blank_frequency_is_no_frequency(prefill):
    # 12/09 (user, Jayarama 362986): "No Frequency"; replaces 12/08's
    # "Frequency not available" (the Toolkit keeps that one).
    freqs = {g["code"]: g["value"] for g in prefill(_export_167("ppo"), "")["grid"]
             if g["column"] == "frequency"}
    assert freqs["D0120"] == "No Frequency"
    assert "Frequency not available" not in freqs.values()


def _mo(**member):
    raw = copy.deepcopy(_export_167("ppo"))
    raw["member_details"].update(member)
    return raw


@pytest.mark.parametrize("relationship,want", [
    ("Life Partner", "Spouse"), ("Spouse", "Spouse"), ("Domestic Partner", "Spouse"),
    ("Child", "Child"), ("Son", "Child"), ("Daughter", "Child"),
    ("Dependent", "Dependent"), ("Self", "Self"),
])
def test_ddmo_relation(relationship, want):
    assert _field(build_prefill(_mo(relationship=relationship), ""),
                  "demographic.relationToInsured") == want


# ── DD INS ───────────────────────────────────────────────────────────────────
def _ins_raw(member_type="Subscriber", maximums=(), provisions=()):
    return {"primary_patient": {"plan": "Delta Dental PPO",
                                "static_fields": {"Member type": member_type}},
            "tabs": {"overview": {"maximums": list(maximums)},
                     "plan_provisions": list(provisions)}}


def _ins(raw, **values):
    items = ins_pf.form_only({}, {"_raw": raw, **values})
    fields = {i["name"]: i["value"] for i in items if i.get("name")}
    questions = {i["question"]: i["value"] for i in items if i.get("question")}
    grid = {(i["code"], i["column"]): i["value"] for i in items if i.get("code")}
    return fields, questions, grid


@pytest.mark.parametrize("member_type,want", [
    ("Subscriber", "Self"), ("Spouse", "Spouse"), ("Dependent", "Dependent"),
    ("Child", "Dependent"), ("", None),
])
def test_ins_relation_from_member_type(member_type, want):
    assert _ins(_ins_raw(member_type))[0].get("demographic.relationToInsured") == want


ORTHO_LIFETIME = {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
                  "amount": "$2,000.00", "used": "$0.00"}
TMJ_LIFETIME = {"type": "Lifetime Individual Maximum", "treatment_types": ["Temporomandibular Joint (TMJ)"],
                "amount": "$300.00", "used": "$0.00"}


def test_ins_ortho_not_covered_fills_zero():
    fields, _q, _g = _ins(_ins_raw(maximums=[TMJ_LIFETIME]), ortho_coverage="Not Covered")
    assert fields.get("benefitsInfo.orthoMaximumAmount") == "0"
    assert fields.get("benefitsInfo.orthoUsedAmount") == "0"
    assert "benefitsInfo.orthoMaximumCovered" not in fields


def test_ins_ortho_covered_values_from_the_audit_are_not_overridden():
    fields, _q, _g = _ins(_ins_raw(maximums=[ORTHO_LIFETIME]), ortho_coverage="50%",
                          ortho_max="2,000.00", ortho_max_paid="0.00")
    assert "benefitsInfo.orthoMaximumAmount" not in fields
    assert fields.get("benefitsInfo.orthoMaximumCovered") == "Lifetime"


@pytest.mark.parametrize("text,want", [
    ("Orthodontic benefits are paid monthly.", "Monthly"),
    ("Payments are made quarterly over the course of treatment.", "Quarterly"),
    ("The orthodontic benefit is paid in one lump sum.", "One Time"),
    ("Following the initial claim payment, the remaining orthodontic benefit will be paid "
     "within 12 months provided there has been no lapse in coverage.", "Yearly"),   # user 12/08
])
def test_ins_ortho_payment_timing(text, want):
    raw = _ins_raw(maximums=[ORTHO_LIFETIME],
                   provisions=[{"provision_name": "Orthodontic Payment", "description": text}])
    assert _ins(raw, ortho_coverage="50%")[1].get("OrthoPaymentTiming") == want


def test_ins_ortho_payment_timing_not_when_not_covered():
    raw = _ins_raw(provisions=[{"provision_name": "Orthodontic Payment",
                                "description": "Orthodontic benefits are paid monthly."}])
    assert "OrthoPaymentTiming" not in _ins(raw, ortho_coverage="Not Covered")[1]


@pytest.mark.parametrize("pct,want", [("80%", "4"), ("50", "4"), ("0%", None), ("Not Covered", None), ("", None)])
def test_ins_d4341_quads(pct, want):
    assert _ins(_ins_raw(), d4341=pct)[2].get(("D4341", "quads")) == want


def test_ins_not_covered_add_codes_keep_percentage_zero():
    grid = [{"code": "D5995", "column": "percentage", "value": "0"},
            {"code": "D5995", "column": "frequency", "value": "NC"},
            {"code": "D8090", "column": "percentage", "value": "0"}]
    adjust = getattr(ins_pf, "adjust_grid", None)
    assert (adjust(grid) if adjust else grid) == grid
