"""
Smile's DD INS, DD Toolkit and DD MO Fill Form rules on the other clients
(user, 12/16): the eight portal readings, Star's plan start month included, the
blanks Eastern, Marquee, Pearl Street, Willis and Affinity now fill as Smile
(NH, Age 0, "No Frequency"), and Smile's six team rules.

The engine's rules (NH, Age 0, $0 deductible met, 0% → NC) are on for the three
Delta carriers only. Waiting-period rows for Endo / Ortho / Perio / O.S came on
12/28 (tests/test_smile_rules_port_1228.py). Synthetic exports, no customer data.

Run:  python -m pytest -q tests/test_smile_dd_port_1216.py
"""
import copy
import os
import sys
from importlib import import_module

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

import test_ddins_1211_review as ins      # noqa: E402  (its synthetic DD INS export)
import test_ddmo_1215_review as mo        # noqa: E402  (its synthetic DD MO export)

FIVE = ["eastern", "marquee", "pearl_street", "willis", "affinity"]
SIX = ["riccobene"] + FIVE
EIGHT = ["star_dental", "jefferson"] + SIX
DELTA = ("delta_dental", "delta_toolkit", "delta_mo")


def clients(names):
    return pytest.mark.parametrize("client", names)


def mod(client, path):
    return import_module(f"sabrina.{client}.{path}")


def values(client, raw, network="In"):
    return mod(client, "prefill").portal_values(copy.deepcopy(raw), network)[1]


def fill(client, raw, network="In"):
    r = mod(client, "prefill").build_prefill(copy.deepcopy(raw), network)
    out = {f["name"]: f["value"] for f in r["fields"]}
    out.update({"Q:" + q["question"]: q["value"] for q in r["questions"]})
    out.update({(g["code"], g["column"]): g["value"] for g in r["grid"]})
    return out


# ── DD INS: portal readings ──────────────────────────────────────────────────
PPO, OON = "Delta Dental PPO Dentist", "Non-Delta Dental Dentist"
ORTHO_PPO = {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
             "networks": [PPO], "amount": "$2,000.00"}


@clients(SIX)
def test_ortho_maximum_of_another_network_is_not_used(client):
    dd = mod(client, "portals.delta_dental")
    assert dd._dd_maximum([ORTHO_PPO], lifetime=True, network=OON) == {}


@clients(SIX)
def test_ortho_maximum_of_the_network_or_of_none_is_used(client):
    dd = mod(client, "portals.delta_dental")
    assert dd._dd_maximum([ORTHO_PPO], lifetime=True, network=PPO)["amount"] == "$2,000.00"
    assert dd._dd_maximum([{**ORTHO_PPO, "networks": []}], lifetime=True, network=OON)["amount"] == "$2,000.00"


CONTRACT = dict(ins.DEDUCTIBLE, type="Contract Individual Deductible Accumulation period for this program "
                                     "(7/1/2026 - 6/30/2027)")


@clients(EIGHT)
@pytest.mark.parametrize("deductibles, month", [
    ((ins.DEDUCTIBLE,), "January"),
    ((CONTRACT,), "July"),
    ((ins.CARRYOVER,), "January"),            # the carryover quarter is not the plan year
    ((ins.CARRYOVER, CONTRACT), "July"),
    ((), "January"),                          # "within a calendar year" limitations only
], ids=["calendar", "contract", "carryover", "contract-over-carryover", "limitations"])
def test_start_month_with_no_annual_maximum(client, deductibles, month):
    raw = ins._export(maximums=(ins.LIFETIME,), deductibles=deductibles)
    assert values(client, raw)["plan_year_start"] == month


@clients(EIGHT)
def test_start_month_with_an_annual_maximum_unchanged(client):
    assert values(client, ins._export())["plan_year_start"] == "January"


@clients(EIGHT)
def test_contract_year_limitations_keep_the_effective_month(client):
    raw = ins._export(maximums=(ins.LIFETIME,), deductibles=(), limitation="two within a contract year")
    assert values(client, raw)["plan_year_start"] == "September"


@clients(SIX)
def test_calendar_or_fiscal_from_the_overview_period_first(client):
    read = mod(client, "carriers.delta_dental.prefill")._calendar_or_fiscal
    both = "two within a contract period. two within a calendar year. once per 3 contract year"

    def raw(kind):
        return {"tabs": {"overview": {"maximums": [{"type": kind}] if kind else []},
                         "benefits_search": [{"code": "D0120", "rows": [{"limitation": both}]}]}}
    assert read(raw("Calendar Individual Maximum … (1/1/2026 - 12/31/2026)")) == "Calendar"
    assert read(raw("Contract Individual Maximum … (7/1/2026 - 6/30/2027)")) == "Fiscal"
    assert read(raw(None)) is None


@clients(SIX)
def test_lifetime_ortho_maximum_wins_over_the_calendar_one(client):
    read = mod(client, "carriers.delta_dental.prefill")._ortho_maximum_type
    calendar = {**ins.ANNUAL, "treatment_types": ["Diagnostic", "Orthodontics"]}
    assert read({"tabs": {"overview": {"maximums": [calendar, ins.LIFETIME]}}}) == "Lifetime"
    assert read({"tabs": {"overview": {"maximums": [calendar]}}}) == "Yearly"


def test_willis_ortho_maximum_covered_reads_d8080():
    assert fill("willis", ins._export())["benefitsInfo.orthoMaximumCovered"] == "Lifetime"


def test_willis_not_covered_ortho_is_zero():
    raw = ins._export(maximums=(ins.ANNUAL,))
    for entry in raw["tabs"]["benefits_search"]:
        if entry["code"].startswith("D8"):
            entry["benefit_level"] = "Not Covered"
    got = fill("willis", raw)
    assert (got["benefitsInfo.orthoMaximumAmount"], got["benefitsInfo.orthoUsedAmount"]) == ("0", "0")
    assert "benefitsInfo.orthoMaximumCovered" not in got


WITHIN_12 = ("The initial payment is 50 percent. The remaining orthodontic benefit will be paid within 12 months "
             "provided there has been no lapse in coverage.")


@clients(SIX)
def test_ortho_benefit_paid_within_12_months_is_yearly(client):
    read = mod(client, "carriers.delta_dental.prefill")._ortho_payment_timing

    def raw(text):
        return {"tabs": {"plan_provisions": [{"provision_name": "Orthodontic Payment", "description": text}]}}
    assert read(raw(WITHIN_12)) == "Yearly"
    assert read(raw("Orthodontic payments will be made on a monthly basis, within 12 months.")) == "Monthly"


def test_pearl_street_fills_yearly_ortho_timing():
    raw = ins._export(provisions=(ins.COB_ROW, {"provision_name": "Orthodontic Payment", "description": WITHIN_12}))
    assert fill("pearl_street", raw)["insuranceDetails.orthoPaymentTiming"] == "Yearly"


# ── DD INS: Smile's team rules ───────────────────────────────────────────────
@clients(EIGHT)
def test_no_cob_row_is_standard(client):
    assert values(client, ins._export(provisions=(ins.DUAL,)))["cob"] == "Standard"


@clients(EIGHT)
def test_cob_stated_or_tab_not_read(client):
    assert values(client, ins._export())["cob"] != "Standard"
    assert "cob" not in values(client, ins._export(provisions=()))


@clients(EIGHT)
def test_ddins_family_deductible_is_three_times_the_individual(client):
    got = values(client, ins._export())
    assert float(str(got["family_ded"]).replace(",", "").replace("$", "")) == 150


@clients(EIGHT)
def test_no_annual_maximum_is_99999_and_0_used(client):
    got = fill(client, ins._export(maximums=(ins.LIFETIME,)))
    assert (got["insuranceDetails.yearlyMaxAmount"], got["benefitsInfo.yearlyMaxUsed"]) == ("99999", "0")


@clients(EIGHT)
def test_annual_maximum_or_overview_not_read_unchanged(client):
    assert fill(client, ins._export())["insuranceDetails.yearlyMaxAmount"] == "1500"
    raw = ins._export()
    raw["tabs"]["overview"] = {}
    assert "insuranceDetails.yearlyMaxAmount" not in fill(client, raw)


def test_riccobene_preventive_applies_to_max_is_no_without_a_maximum():
    assert fill("riccobene", ins._export(maximums=(ins.LIFETIME,)))["Q:CDQ1711"] == "No"


# ── Engine rules, the three Delta carriers ───────────────────────────────────
@clients(EIGHT)
def test_zero_deductible_is_met(client):
    got = fill(client, mo._export(individual=0))
    assert got["benefitsInfo.individualDeductibleMet"] == "Yes"
    assert got["benefitsInfo.familyDeductibleMet"] == "Yes"


@clients(EIGHT)
def test_overview_never_loaded_states_no_deductible(client):
    raw = ins._export()
    raw["tabs"]["overview"] = {"note": "Overview tables did not load within 15 seconds"}
    got = fill(client, raw)
    for name in ("insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible",
                 "benefitsInfo.individualDeductibleMet", "benefitsInfo.familyDeductibleMet"):
        assert name not in got


@clients(EIGHT)
def test_empty_deductible_table_is_still_zero(client):
    got = fill(client, ins._export(deductibles=()))
    assert got["insuranceDetails.individualDeductible"] == "0"
    assert got["benefitsInfo.individualDeductibleMet"] == "Yes"


@clients(EIGHT)
def test_zero_deductible_met_flag_is_delta_only(client):
    met = mod(client, "prefill")._met_flags
    zero = {"indiv_ded": "0", "indiv_ded_paid": "0"}
    assert [f["value"] for f in met(zero, zero_is_met=True)] == ["Yes"]
    assert met(zero) == []
    assert [f["value"] for f in met({"indiv_ded": "50", "indiv_ded_paid": "20"}, zero_is_met=True)] == ["No"]


@clients(EIGHT)
def test_rules_are_on_for_the_three_delta_carriers(client):
    assert set(mod(client, "prefill").SMILE_DELTA_CARRIERS) == set(DELTA)


@clients(EIGHT)
def test_zero_percent_code_is_nc(client):
    engine = mod(client, "prefill")
    spec = mod(client, "carriers.delta_dental.spec")._SPEC
    by_key = {f["key"]: f for f in spec}
    grid = [{"code": "D1110", "column": "percentage", "value": "0"},
            {"code": "D1110", "column": "frequency", "value": "2X1Year"},
            {"code": "D0120", "column": "percentage", "value": "100"},
            {"code": "D0120", "column": "frequency", "value": "2X1Year"}]
    got = {(g["code"], g["column"]): g["value"] for g in engine._zero_percent_not_covered(spec, by_key, grid)}
    assert got[("D1110", "frequency")] == "NC"
    assert got[("D0120", "frequency")] == "2X1Year"


def _mo_rows(*rows):
    raw = mo._export()
    base = raw["coverage_levels"][0]
    raw["coverage_levels"] = [base] + [dict(base, **r) for r in rows]
    return raw


FLUORIDE_NC = {"code": "D1208", "ppo_pct": 0, "premier_pct": 0, "oon_pct": 0, "frequency": "", "age_limit": ""}
CLEANING = {"code": "D1110", "frequency": "2 per Calendar Year"}


def _cell(client, code, column):
    row = getattr(mod(client, "prefill"), "CODE_TO_ROW", {}).get(code, code)
    return row, column


@clients(FIVE)
def test_no_history_is_nh(client):
    got = fill(client, _mo_rows(CLEANING, FLUORIDE_NC))
    assert got[_cell(client, "D1110", "history")] == "NH"


@clients(FIVE)
def test_not_covered_age_is_zero(client):
    code = "D1206" if client == "eastern" else "D1208"      # the fluoride row with an Age column
    got = fill(client, _mo_rows(dict(FLUORIDE_NC, code=code)))
    assert got[_cell(client, code, "ageLimit")] == "0"


ORTHO_NC = {"code": "D8080", "ppo_pct": 0, "premier_pct": 0, "oon_pct": 0, "frequency": "", "age_limit": ""}


@pytest.mark.parametrize("client, row", [("eastern", "BOT-CDQ-005"), ("marquee", "DependentAgeLimit?"),
                                         ("pearl_street", "DependentAgeLimit?"), ("willis", "Ortho-Agelimit")])
def test_ortho_age_is_zero_when_ortho_is_not_covered(client, row):
    raw = _mo_rows(ORTHO_NC)
    raw["member_details"].update(has_ortho="Yes", ortho_age="Dependents through age 18.")
    assert fill(client, raw)[(row, "ageLimit")] == "0"
    raw["coverage_levels"][1].update(ppo_pct=50, premier_pct=50, oon_pct=50)
    assert fill(client, raw)[(row, "ageLimit")] == "18"


# ── DD MO ────────────────────────────────────────────────────────────────────
@clients(FIVE)
def test_mo_blank_frequency_is_no_frequency(client):
    assert mod(client, "portals.delta_mo")._mo_frequency("") == "No Frequency"


def test_mo_blank_frequency_riccobene_keeps_its_own_rule():
    assert mod("riccobene", "portals.delta_mo")._mo_frequency("") == ""


@clients(EIGHT)
def test_mo_family_deductible_is_three_times_the_individual(client):
    def family(raw):
        return mod(client, "portals.delta_mo")._normalize_dd_mo_portal(raw)["metlife_data"]["financials"][
            "deductible_fam"]["total"]
    assert family(mo._export()) == "$105.00"
    assert family(mo._export(family={"amount": 0, "met": 0, "remaining": 0})) == "$105.00"
    assert family(mo._export(family={"amount": 150, "met": 20, "remaining": 130})) == "$150.00"
    assert family(mo._export(individual=0)) == "$0.00"
    assert family(mo._export(family=None)) == ""


@clients(EIGHT)
def test_mo_shared_history_groups(client):
    groups = mod(client, "portals.delta_mo")._mo_shared_history_groups([])
    cleanings = {"D1110", "D4910", "D1120"}
    assert {c: groups[c] for c in cleanings} == {c: cleanings for c in cleanings}
    assert groups["D1206"] == groups["D1208"] == {"D1206", "D1208"}
    assert groups["D0274"] == {"D0274", "D0272"}
    assert "D0272" not in groups                      # one way only
    assert groups["D0120"] == {"D0120", "D0150"} and groups["D0210"] == {"D0210", "D0330"}


# ── DD Toolkit ───────────────────────────────────────────────────────────────
ROUTINE = "Routine prophylaxes (cleanings) are limited to 2 in 1 calendar year."
PERIO_OWN = ("Periodontal cleanings are limited to 4 per calendar year and will be reduced by "
             "the number of cleanings received during the same calendar year.")
NOT_INCL = "Prophylaxes (cleanings), not including periodontal cleanings, are payable twice per calendar year."
UNLIMITED = "In addition, unlimited periodontal cleanings are payable per calendar year."


def _freq(client, code, *sentences):
    return mod(client, "portals.delta_toolkit")._derive_frequency(code, [" ".join(sentences)], None)[0]


@clients(EIGHT)
def test_toolkit_cleanings_limited_to_a_digit_count(client):
    assert _freq(client, "D1110", ROUTINE, PERIO_OWN) == "2X1Year"
    assert _freq(client, "D4910", ROUTINE, PERIO_OWN) == "4X1Year"


@clients(EIGHT)
def test_toolkit_unlimited_periodontal_cleanings(client):
    assert _freq(client, "D1110", NOT_INCL, UNLIMITED) == "2X1Year"
    assert _freq(client, "D4910", NOT_INCL, UNLIMITED) == "No Frequency"
    assert _freq(client, "D1110", UNLIMITED) == "Frequency not available"


@clients(EIGHT)
def test_toolkit_an_amount_is_never_a_count(client):
    read = mod(client, "portals.delta_toolkit")._frequency_from_text
    assert read("Benefits are limited to $1,500 per calendar year.") is None
    assert read("Fluoride treatments are payable for age 18 and under.") is None


def test_star_keeps_its_additional_periodontal_count():
    assert _freq("star_dental", "D4910", "Prophylaxes (cleanings) are payable twice per calendar year.",
                 "Four additional periodontal prophylaxes are payable per calendar year.") == "4X1Year"


@clients(SIX)
@pytest.mark.parametrize("code", ["D6750", "D6245"])
def test_toolkit_bridges_take_the_prosthetic_sentence(client, code):
    assert _freq(client, code, "Fixed and removable prosthetic procedures are benefits once per "
                               "eight-year period.") == "1X8Years"


def _composite(client, *limitations):
    raw = {"exclusions_and_limitations": {"records": [
        {"procedure": "Minor Restorative", "exclusionsAndLimitations": list(limitations)}]}}
    provisions = mod(client, "portals.delta_toolkit")._normalize_delta_toolkit_portal(raw)["metlife_data"]["provisions"]
    return next((p["value"].rsplit(": ", 1)[1] for p in provisions if p["rule"] == "Alternate Benefit"), None)


@clients(EIGHT)
def test_toolkit_composite_downgrade_only_when_stated(client):
    assert _composite(client, "Metallic inlays are covered benefits.") is None
    assert _composite(client, "Posterior composite resin restorations are covered services.") == "No"
    assert _composite(client, "Composite resin restorations on posterior teeth are paid at the "
                              "amalgam allowance.") == "Yes"


def _row(kind, cat, ind, fam):
    return {"type": kind, "category": cat, "name": cat, "from": "01/01/2026", "to": "12/31/2026",
            "individual": {"amount": ind[0], "used": ind[1], "remaining": ind[0] - ind[1]},
            "family": {"amount": fam[0], "used": fam[1], "remaining": fam[0] - fam[1]},
            "isLifetime": False, "isMaximum": kind == "Maximum"}


@clients(EIGHT)
def test_toolkit_family_deductible_is_three_times_the_individual(client):
    def family(ind, fam):
        raw = {"maximums_and_deductibles": {"accumulationPeriodType": "Calendar Year", "rows": [
            _row("Maximum", "General", (2000, 0), (0, 0)), _row("Deductible", "General", ind, fam)]}}
        return mod(client, "portals.delta_toolkit")._normalize_delta_toolkit_portal(raw)["metlife_data"][
            "financials"]["deductible_fam"]["total"]
    assert family((30, 30), (0, 0)) == "$90.00"
    assert family((50, 0), (150, 50)) == "$150.00"
    assert family((0, 0), (0, 0)) == "$0.00"


def _toolkit_extras(client, raw):
    return {e["name"]: e["value"] for e in mod(client, "carriers.delta_toolkit.prefill").form_only({}, {"_raw": raw})
            if e.get("name")}


@clients(FIVE)
@pytest.mark.parametrize("stated, option", [("Subscriber", "Self"), ("Spouse", "Spouse"), ("Child", "Child"),
                                            ("Dependent", "Dependent")])
def test_toolkit_relation_to_insured(client, stated, option):
    raw = {"member_details": {"selectedMember": {"relationship": stated}}}
    assert _toolkit_extras(client, raw)["demographic.relationToInsured"] == option


@clients(FIVE)
def test_toolkit_relation_not_stated(client):
    assert "demographic.relationToInsured" not in _toolkit_extras(client, {})


@clients(["star_dental"] + SIX)
@pytest.mark.parametrize("period, start, end, want", [
    ("Benefit Period", "04/01/2026", "03/31/2027", "Fiscal"),
    ("Benefit Period", "01/01/2026", "12/31/2026", "Calendar"),
    ("Benefit Period", "", "", None),
    ("Calendar Year", "01/01/2026", "12/31/2026", "Calendar"),
    ("Contract Year", "07/01/2026", "06/30/2027", "Fiscal"),
])
def test_toolkit_calendar_fiscal_from_the_dates(client, period, start, end, want):
    raw = {"maximums_and_deductibles": {"accumulationPeriodType": period, "rows": [
        dict(_row("Maximum", "General", (1000, 0), (0, 0)), **{"from": start, "to": end})]}}
    assert _toolkit_extras(client, raw).get("insuranceDetails.calendarorfiscal") == want


# ── Pearl Street: ortho payment timing under its form's option names ─────────
@pytest.mark.parametrize("smile, form", [("Semi Yearly", "Semi"), ("One Time", "OneTime"), ("Monthly", "Monthly")])
def test_pearl_street_ortho_payment_timing(smile, form):
    fields = mod("pearl_street", "prefill")._to_pearl_street(
        [], [], [{"question": "OrthoPaymentTiming", "value": smile}])[0]
    assert [f["value"] for f in fields if f["name"] == "insuranceDetails.orthoPaymentTiming"] == [form]
