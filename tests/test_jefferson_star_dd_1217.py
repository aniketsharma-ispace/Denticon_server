"""
Jefferson and Star, DD INS and Toolkit Fill Form: the Web Extension Tracker rows
of 12/17 (Apps 442126, 444401, 527432, 529010) and the user's four answers.
Synthetic exports only, no customer data.

Run:  python -m pytest -q tests/test_jefferson_star_dd_1217.py
"""
import copy
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.jefferson.prefill import build_prefill as jefferson        # noqa: E402
from sabrina.star_dental.prefill import build_prefill as star           # noqa: E402
import test_jefferson_ddins_toolkit_1214 as base                        # noqa: E402  (synthetic exports)

YEARS_24 = "Benefit is limited to once per quadrant within a 24 month period"
SAME_DATE = "Benefit is limited by other services performed on same date"
COMPOSITE_24 = "Amalgam and composite resin restorations are payable once within a 24-month period."
COMPOSITE_COVERED = "Posterior composite resin restorations are covered services."
ROOT = "Root planing and scaling is payable once per quadrant within a 24-month period."
SPACE = "Space maintainers are payable once per area in a lifetime for age 14 and under."
BRIDGE = "Bridgework is limited to once in a five year period."
DENTURES = "Full and partial dentures are limited to once in a five year period."
MISSING = "Payment will be made to replace a tooth that has been missing prior to the effective date of coverage."


def out(build, raw):
    r = build(copy.deepcopy(raw), "In")
    got = {f["name"]: f["value"] for f in r["fields"]}
    got.update({"Q:" + q["question"]: q["value"] for q in r["questions"]})
    got.update({(g["code"], g["column"]): g["value"] for g in r["grid"]})
    assert len(got) == len(r["fields"]) + len(r["questions"]) + len(r["grid"])     # nothing sent twice
    return got


def ins(*codes, ages="None"):
    """The 1214 DD INS export with these (code, level, limitation) rows on top."""
    rows = {c: (c, level, lim, age) for c, level, lim, age in base._INS_CODES}
    for code, level, lim in codes:
        rows[code] = (code, level, lim, ages)
    return base.ins_export(codes=list(rows.values()))


INS = ins(("D4341", "80%", YEARS_24), ("D6010", "50%", "Benefit is limited to once per tooth within a 5 year period"),
          ("D2391", "80%", "Benefit is limited to once per surface, per tooth within a 24 month period"),
          ("D0230", "100%", SAME_DATE))


def toolkit(*codes, records=(), student="26", **kw):
    """The 1214 Toolkit export with these (code, %, category, limitations) rows on top."""
    rows = {c: (c, p, cat, lim) for c, p, cat, lim in base._TK_CODES}
    for row in codes:
        rows[row[0]] = row
    raw = base.tk_export(codes=list(rows.values()), **kw)
    raw["exclusions_and_limitations"]["records"] = [
        {"procedure": "Plan", "procedureId": "1", "exclusionsAndLimitations": [*records]}] if records else []
    raw["more_information"]["age_limitations"] = {"ageLimitations": {"studentMaxAgeLimit": student}}
    return raw


TK = toolkit(
    ("D1510", "100%", "Preventive", [SPACE]), ("D1526", "100%", "Preventive", [SPACE]),
    ("D2160", "80%", "Minor Restorative", [COMPOSITE_24]),
    ("D2391", "80%", "Minor Restorative", [COMPOSITE_COVERED]),
    ("D4341", "50%", "Periodontics", [ROOT]), ("D4342", "50%", "Periodontics", [ROOT]),
    ("D6250", "50%", "Prosthodontics", [BRIDGE]), ("D5211", "50%", "Prosthodontics", [DENTURES]),
    records=(COMPOSITE_24, COMPOSITE_COVERED, ROOT, SPACE, BRIDGE, DENTURES, MISSING), subscriber_max=19)

INSURANCE = {"insuranceDetails.familyMaxAmount": "0", "benefitsInfo.familyMaxUsed": "0",
             "insuranceDetails.preAuthRequiredAmount": "300"}


# ── both clients ─────────────────────────────────────────────────────────────
@pytest.mark.parametrize("build, raw", [(jefferson, INS), (jefferson, TK), (star, INS), (star, TK)],
                         ids=["jefferson-ins", "jefferson-toolkit", "star-ins", "star-toolkit"])
def test_insurance_defaults_and_d8090(build, raw):
    got = out(build, raw)
    assert {k: got.get(k) for k in INSURANCE} == INSURANCE
    assert ("D8090", "covered") not in got                   # "keep it blank"
    assert got[("D8090", "percentage")] in ("80%", "50%")    # its % still fills


@pytest.mark.parametrize("raw", [INS, TK], ids=["ins", "toolkit"])
def test_jefferson_shared_rows(raw):
    got = out(jefferson, raw)
    assert got["insuranceDetails.preAuthRequired"] == "Suggested"
    assert "insuranceDetails.planName" not in got
    if raw is INS:
        assert ("D4341", "quads") not in got
        assert ("D4341", "ageLimit") not in got
    else:
        assert got[("D4341", "quads")] == "2"
        assert got[("D4341", "ageLimit")] == "99"
        assert (got[("D2391", "percentage")], got[("D2391", "frequency")]) == ("80%", "1X24Months")


def test_jefferson_ins_fills_posterior_composite_percentage_and_frequency():
    raw = ins(("D2391", "80%", "Benefit is limited to once per surface, per tooth within a 24 month period"))
    got = out(jefferson, raw)
    assert (got[("D2391", "percentage")], got[("D2391", "frequency")]) == ("80%", "1X24Months")


@pytest.mark.parametrize("raw", [
    ins(("D4341", "N/A", "This procedure is not a benefit of most Delta Dental plans. The fee is the patient's "
                         "responsibility.")),
    toolkit(("D4341", "Not Covered", "Periodontics", []))], ids=["ins", "toolkit"])
def test_not_covered_srp_gets_no_default_quads(raw):
    got = out(jefferson, raw)
    assert ("D4341", "quads") not in got
    if raw.get("source") == "Delta Dental":
        assert ("D4341", "ageLimit") not in got
    else:
        assert got[("D4341", "ageLimit")] == "0"
    assert "Q:SRPQuadsperday?" not in out(star, raw)


def test_srp_not_in_the_export_fills_nothing():
    for raw in (base.ins_export(), base.tk_export()):
        got = out(jefferson, raw)
        assert not [k for k in got if k[0] == "D4341"]
        assert "Q:SRPQuadsperday?" not in out(star, raw)


# ── Jefferson DD INS ─────────────────────────────────────────────────────────
def test_jefferson_ins():
    got = out(jefferson, INS)
    assert got["benefitsInfo.orthoMaximumUnit"] == "%"
    assert ("D6010", "ageLimit") not in got
    assert "Q:Pre-MolarsCovered?" not in got
    assert got[("D8040", "covered")] == "Yes"                # Toolkit only


def test_jefferson_ins_stated_ages():
    got = out(jefferson, ins(("D4341", "80%", YEARS_24), ("D6010", "50%", YEARS_24), ages="12 years and older"))
    assert ("D4341", "ageLimit") not in got
    assert ("D6010", "ageLimit") not in got


# ── Jefferson Toolkit ────────────────────────────────────────────────────────
def test_jefferson_toolkit():
    got = out(jefferson, TK)
    assert got["benefitsInfo.orthoMaximumUnit"] == "$"
    assert "Q:DoesitshareFreqwithRoutineExams?" not in got
    assert got[("D1526", "frequency")] == got[("D1510", "frequency")] == "1XLifetime"
    assert got[("D4342", "frequency")] == got[("D4341", "frequency")] == "1X24Months"
    assert (got[("D4341", "percentage")], got[("D4342", "percentage")]) == ("50%", "50%")
    assert (got[("D6250", "frequency")], got[("D5211", "frequency")]) == ("1X5Years", "1X5Years")
    assert got[("BOT-CDQ-024", "ageLimit")] == "26"
    assert (got[("SubscriberAgeLimit?", "ageLimit")], got[("DependentAgeLimit?", "ageLimit")]) == ("19", "19")
    assert got[("SubscriberAgeLimit?", "covered")] == "No"   # no ortho for an adult
    assert ("D8040", "covered") not in got
    assert got[("D8040", "percentage")] == "50%"


def test_jefferson_toolkit_student_row_is_found_by_label():
    r = jefferson(copy.deepcopy(TK), "In")
    row = next(g for g in r["grid"] if g["code"] == "BOT-CDQ-024")
    assert row["form_labels"][0] == "Full time student required*"


@pytest.mark.parametrize("cap, shown", [(99, "98"), (26, "26")])
def test_jefferson_toolkit_ortho_age_cap(cap, shown):
    got = out(jefferson, toolkit(subscriber_max=cap))
    assert (got[("SubscriberAgeLimit?", "ageLimit")], got[("DependentAgeLimit?", "ageLimit")]) == (shown, shown)
    assert got[("D8090", "ageLimit")] == shown


def test_jefferson_toolkit_no_subscriber_ortho_or_student_age():
    got = out(jefferson, toolkit(student="0", subscriber_max=0))
    assert ("SubscriberAgeLimit?", "ageLimit") not in got
    assert ("BOT-CDQ-024", "ageLimit") not in got


def test_jefferson_toolkit_stated_quads_win():
    two = ROOT + " No more than two quadrants of scaling and root planing are payable on the same day."
    three = two.replace("two", "three")
    for text, want in ((two, "2"), (three, "3")):
        got = out(jefferson, toolkit(("D4341", "50%", "Periodontics", [text]), records=(text,)))
        assert got[("D4341", "quads")] == want


def test_jefferson_other_carriers_keep_the_bpo_blanks():
    from sabrina.jefferson import prefill as J
    grid = [{"code": "D2391", "column": "percentage", "value": "80%"},
            {"code": "D4341", "column": "quads", "value": "4", "source": "d4341__quads"}]
    for carrier in ("cigna", "aetna", "metlife", "ucci", "guardian", "delta_mo", "delta_dental_nj"):
        assert J._bpo_blanks([], list(grid), carrier)[1] == []


# ── Star DD INS ──────────────────────────────────────────────────────────────
def test_star_ins():
    got = out(star, INS)
    assert got[("D0230", "frequency")] == "Frequency not available"
    assert got[("D0150freqperprovider?", "frequency")] == "1XProvider"
    assert got["insuranceDetails.familyDeductible"] == "150"
    assert got["insuranceDetails.individualDeductible"] == "50"
    assert got[("D2391", "percentage")] == "80%"
    assert got[("D2391", "frequency")] == "1X24Months"
    assert "Q:SRPQuadsperday?" not in got        # the tracker's standard 4 is left blank (user 12/21)
    assert (got[("SubscriberAgeLimit?", "ageLimit")], got[("DependentAgeLimit?", "ageLimit")]) == ("99", "99")


def test_star_ins_does_not_derive_ortho_deductible_from_general_deductible():
    raw = copy.deepcopy(INS)
    individual = next(row for row in raw["tabs"]["overview"]["deductibles"]
                      if "individual deductible" in str(row.get("type") or "").lower())
    individual["treatment_types"].append("Orthodontics")

    got = out(star, raw)
    assert "benefitsInfo.orthoDedAmount" not in got
    assert "benefitsInfo.orthoDedMetAmount" not in got


def test_star_ins_fills_explicit_ortho_deductible():
    raw = copy.deepcopy(INS)
    raw["tabs"]["overview"]["deductibles"].append({
        "type": "Calendar Individual Deductible",
        "treatment_types": ["Orthodontics"],
        "networks": [],
        "amount": "$100.00",
        "used": "$25.00",
        "remaining": "$75.00",
    })

    got = out(star, raw)
    assert got["benefitsInfo.orthoDedAmount"] == "100"
    assert got["benefitsInfo.orthoDedMetAmount"] == "25"


@pytest.mark.parametrize(("network", "expected"), [
    ("Delta Dental PPO Dentist", "0"),
    ("Delta Dental Premier Dentist", "0"),
    ("Non-Delta Dental Dentist (Benefits based on contract allowance)", "100"),
])
def test_star_ins_ortho_deductible_is_selected_for_the_searched_network(network, expected):
    raw = copy.deepcopy(INS)
    raw["tabs"]["benefits_search_network"] = network
    raw["tabs"]["overview"]["deductibles"].append({
        "type": "Lifetime Individual Deductible",
        "treatment_types": ["Orthodontics", "Oral & Maxillofacial Surgery"],
        "networks": ["Non-Delta Dental Dentist (Benefits based on contract allowance)"],
        "amount": "$100.00",
        "used": "$25.00",
        "remaining": "$75.00",
    })

    got = out(star, raw)
    assert got["benefitsInfo.orthoDedAmount"] == expected
    assert got["benefitsInfo.orthoDedMetAmount"] == ("25" if expected == "100" else "0")


def test_star_ins_family_deductible_is_always_three_times_individual():
    raw = copy.deepcopy(INS)
    deductibles = raw["tabs"]["overview"]["deductibles"]
    for row in deductibles:
        if "individual deductible" in str(row.get("type") or "").lower():
            row["amount"] = "$10.00"
        if "family deductible" in str(row.get("type") or "").lower():
            row["amount"] = "$999.00"
    got = out(star, raw)
    assert got["insuranceDetails.individualDeductible"] == "10"
    assert got["insuranceDetails.familyDeductible"] == "30"


def test_star_ins_d0150_provider_default_overrides_portal_reading():
    raw = ins(("D0150", "100%", "This procedure is a benefit twice per provider per lifetime"))
    got = out(star, raw)
    assert got[("D0150freqperprovider?", "frequency")] == "1XProvider"


def test_star_ins_stated_or_not_covered_ortho_age_is_not_99():
    raw = ins(("D8080", "50%", base.PRO), ("D8090", "50%", base.PRO), ages="Child up to and not including age 19")
    got = out(star, raw)
    assert got[("DependentAgeLimit?", "ageLimit")] == "19"
    assert ("SubscriberAgeLimit?", "ageLimit") not in got
    none = "This procedure is not a benefit of most Delta Dental plans. The fee is the patient's responsibility."
    got = out(star, ins(("D8080", "N/A", none), ("D8090", "N/A", none)))
    assert "99" not in (got.get(("SubscriberAgeLimit?", "ageLimit")), got.get(("DependentAgeLimit?", "ageLimit")))


# ── Star Toolkit ─────────────────────────────────────────────────────────────
XRAYS = [(c, "100%", "Diagnostic", []) for c in ("D0220", "D0230", "D0240", "D0150")]
NO_REPLACEMENT = [(c, "Not Covered", "Prosthodontics", []) for c in
                  ("D5110", "D5120", "D5211", "D5213", "D6010", "D6240")]


def test_star_toolkit():
    got = out(star, toolkit(*XRAYS, ("D4341", "50%", "Periodontics", [ROOT]), records=(ROOT,)))
    assert [got[(c, "frequency")] for c in ("D0220", "D0230", "D0240")] == ["No Frequency"] * 3
    assert got[("D0150freqperprovider?", "frequency")] == "Frequency not available"
    assert "Q:SRPQuadsperday?" not in got        # the tracker's standard 4 is left blank (user 12/21)
    assert "Q:CrownDowngradebasedonmaterial?" not in got


def test_star_toolkit_stated_xray_frequency_kept():
    two = "Periapical x-rays are limited to two x-rays per calendar year."
    got = out(star, toolkit(("D0220", "100%", "Diagnostic", [two])))
    assert got[("D0220", "frequency")] == "2X1Year"


def test_star_toolkit_crown_downgrade_left_blank():
    text = ("Porcelain and ceramic crowns on posterior teeth are optioned to a full cast crown.")
    raw = toolkit(("D2740", "50%", "Major Restorative", [text]), records=(text,))
    assert "Q:CrownDowngradebasedonmaterial?" not in out(star, raw)


@pytest.mark.parametrize("codes, records, want", [
    (NO_REPLACEMENT, (ROOT,), "No"),          # nothing to replace: the page has no such clause
    ([], (ROOT,), "Yes"),                     # dentures covered, the sentence missing
    ([], (ROOT, MISSING), "No"),              # the page pays for a tooth missing before
])
def test_star_toolkit_missing_tooth(codes, records, want):
    assert out(star, toolkit(*codes, records=records))["Q:DoesMissingToothClauseApply?"] == want


def test_star_toolkit_optional_inlay_is_pre_d():
    optional = ("D2610", "Optional", "Inlays", [])
    got = out(star, toolkit(optional))
    assert got[("D2610", "frequency")] == "Pre-D"
    assert out(star, toolkit(("D2610", "Not Covered", "Inlays", [])))[("D2610", "frequency")] == "NC"
