"""
Smile's DD INS, DD MO and DD Toolkit rules on the other clients (user, 12/28).
Synthetic exports only, no customer data.

  INS      the 1 / 2 markers of D1110 and D0120; Endo, Ortho, Perio and O.S
           waiting-period rows; Star's family met amount
  Toolkit  Missing Tooth No when no tooth replacement is covered; family met;
           NH where a routine row reads Eligible Yes; D4910's frequency from
           D1110 on the same service dates (Pearl Street's rule); Yearly Max
           Used with no annual maximum; Star's "General including Orthodontic"
  MO       the composite downgrade answer
  All      ortho amounts the website doesn't give are 0

Run:  python -m pytest -q tests/test_smile_rules_port_1228.py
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

import test_ddins_1211_review as ins                    # noqa: E402  (synthetic exports)
import test_ddins_markers_1214_review as marker         # noqa: E402
import test_ddmo_1215_review as mo                      # noqa: E402
from test_jefferson_star_dd_1217 import toolkit         # noqa: E402

TEN = ["eastern", "marquee", "pearl_street", "willis", "affinity", "chord", "dentologie", "park_dental",
       "henritze", "plum"]
TWELVE = ["riccobene"] + TEN + ["beacon"]
FOURTEEN = ["star_dental", "jefferson"] + TWELVE
ORTHO_FIVE = ["riccobene", "pearl_street", "henritze", "plum", "beacon"]

DIAG, PREV = marker.DIAG, marker.PREV
FAMILY = ("insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount")


def clients(names):
    return pytest.mark.parametrize("client", names)


def mod(client, path):
    return import_module(f"sabrina.{client}.{path}")


def values(client, raw):
    return mod(client, "prefill").portal_values(copy.deepcopy(raw), "In")[1]


def result(client, raw):
    return mod(client, "prefill").build_prefill(copy.deepcopy(raw), "In")


def fill(client, raw):
    r = result(client, raw)
    out = {f["name"]: f["value"] for f in r["fields"]}
    out.update({"Q:" + q["question"]: q["value"] for q in r["questions"]})
    out.update({(g["code"], g["column"]): g["value"] for g in r["grid"]})
    return out


def cell(client, got, code, column):
    engine = mod(client, "prefill")
    row = getattr(engine, "CELL_TO_ROW", {}).get((code, column)) or getattr(engine, "CODE_TO_ROW", {}).get(code, code)
    return got.get((row, column))


# ── DD INS: the 1 / 2 markers ────────────────────────────────────────────────
@clients([c for c in TWELVE if c != "plum"])             # Plum's form has neither question
def test_deductible_applies_reads_d1110_and_d0120(client):
    got = fill(client, marker._export(d1110=("No", "Yes")))
    assert (got[DIAG], got[PREV]) == ("Yes", "No")
    got = fill(client, marker._export(d0120=("No", "Yes"), d0220=("Yes", "Yes")))
    assert (got[DIAG], got[PREV]) == ("No", "Yes")
    assert fill(client, marker._export(d0220=("No", "No")))[DIAG] == "Yes"


@clients([c for c in TWELVE if c != "plum"])
def test_no_d1110_card_falls_back_to_d0120(client):
    assert fill(client, marker._export(d1110=None, d0120=("No", "Yes")))[PREV] == "No"


@clients(TWELVE)
def test_preventive_in_yearly_max_reads_d1110s_marker_2(client):
    norm = mod(client, "portals.delta_dental")._normalize_dd_portal
    read = mod(client, "carriers.delta_dental.portal")._portal_prev_in_max

    def answer(**cards):
        return read({}, norm(marker._export(**cards)))
    assert answer(d1110=("Yes", "No")) == "No"
    assert answer() == "Yes"                              # though the maximum's list leaves Preventive out
    assert answer(d0120=("Yes", "No")) == "Yes"           # D0120's 2 alone does not take it out
    assert answer(d1110=None, d0120=("Yes", "No")) == "No"


@pytest.mark.parametrize("client, question", [("willis", None), ("park_dental", None), ("riccobene", "CDQ1711")])
def test_preventive_in_yearly_max_is_filled(client, question):
    question = question or mod(client, "prefill").FORM_QUESTIONS.get("prev_in_max", [None])[0] \
        or mod(client, "prefill").WEBSITE_QUESTION_NAMES["prev_in_max"]
    assert fill(client, marker._export())["Q:" + question] == "Yes"
    assert fill(client, marker._export(d1110=("Yes", "No")))["Q:" + question] == "No"


# ── DD INS: waiting periods ──────────────────────────────────────────────────
def _waits(*rows):
    raw = ins._export()
    raw["tabs"]["waiting_periods"] = {"rows": [
        {"waiting_period_begins": begins, "waiting_period_ends": ends,
         "treatments_and_procedures": [{"treatment_type": listed, "procedure_codes": ""}]}
        for begins, ends, listed in rows]}
    return raw


@clients(FOURTEEN)
def test_waiting_rows_for_endo_ortho_perio_and_oral_surgery(client):
    raw = _waits(("01/01/2026", "12/31/2026", "Endodontics D3310, D3320 Orthodontics D8080 Major D2740"),
                 ("01/01/2026", "06/30/2026", "Periodontics D4341 Oral Surgery D7210 Restorative D2160"))
    r = result(client, raw)
    assert {w["applies_to"]: (w["period"], w["unit"]) for w in r["waiting_periods"]} == {
        "Basic": ("6", "Months"), "Major": ("12", "Months"), "Endo": ("12", "Months"),
        "Ortho": ("12", "Months"), "Perio": ("6", "Months"), "O.S": ("6", "Months")}


@clients(FOURTEEN)
def test_a_wait_on_basic_alone_gives_one_row(client):
    r = result(client, _waits(("01/01/2026", "06/30/2026", "Restorative D2160")))
    assert [w["applies_to"] for w in r["waiting_periods"]] == ["Basic"]


# ── Family met amount ────────────────────────────────────────────────────────
@pytest.mark.parametrize("deductible, want", [("$50.00", ("150", "50")), ("$20.00", ("150", "20")),
                                              ("$0.00", ("150", "0"))])
def test_star_ins_family_met_is_the_individuals(deductible, want):
    row = dict(ins.DEDUCTIBLE, used=deductible)
    got = fill("star_dental", ins._export(deductibles=(row,)))
    assert tuple(got[n] for n in FAMILY) == want


def test_star_ins_stated_family_deductible_keeps_its_met_amount():
    family = dict(ins.DEDUCTIBLE, type=ins.DEDUCTIBLE["type"].replace("Individual", "Family"),
                  amount="$150.00", used="$64.00", remaining="$86.00")
    got = fill("star_dental", ins._export(deductibles=(dict(ins.DEDUCTIBLE, used="$50.00"), family)))
    assert tuple(got[n] for n in FAMILY) == ("150", "64")


def _row(raw, kind, category="General"):
    return next(r for r in raw["maximums_and_deductibles"]["rows"] if r["type"] == kind and r["category"] == category)


def _amounts(amount, used):
    return {"amount": amount, "used": used, "remaining": max(amount - used, 0)}


@clients([c for c in FOURTEEN if c != "dentologie"])     # its form has no family deductible
@pytest.mark.parametrize("individual, family, want", [
    ((25, 25), (0, 0), ("75", "25")),
    ((50, 0), (0, 0), ("150", "0")),
    ((50, 50), (150, 64), ("150", "64")),                # a family deductible the website states
    ((50, 50), (150, 0), ("150", "0")),
])
def test_toolkit_family_met_is_the_individuals_when_derived(client, individual, family, want):
    raw = toolkit()
    row = _row(raw, "Deductible")
    row["individual"], row["family"] = _amounts(*individual), _amounts(*family)
    got = fill(client, raw)
    assert tuple(got[n] for n in FAMILY) == want


# ── DD Toolkit: Missing Tooth ────────────────────────────────────────────────
NO_REPLACEMENT = [(c, "Not Covered", "Prosthodontics", []) for c in ("D5110", "D5120", "D5211", "D5213", "D6010")]
MISSING = {"jefferson": "Q:DoesMissingToothClauseApply?", "riccobene": "Q:BOT-CDQ-007", "eastern": "Q:BOT-CDQ-007",
           "pearl_street": "Q:CDQ1101", "willis": "Q:DoesMissingtoothClauseapply?",
           "affinity": "insuranceDetails.missingTooth", "chord": "insuranceDetails.missingTooth",
           "dentologie": "Q:BOT-CDQ-007", "park_dental": "Q:DoesMissingToothClauseApply?",
           "henritze": "Q:BOT-CDQ-007", "plum": "Q:BOT-CDQ-007", "beacon": "Q:IsthereanyMissingToothClause?"}


def _answer(got, name):
    """A yes/no row goes out as a question, or as its own row's Covered cell."""
    return got.get(name) or got.get((name[2:], "covered"))


@clients(sorted(MISSING))
def test_missing_tooth_is_no_without_tooth_replacement(client):
    assert _answer(fill(client, toolkit(*NO_REPLACEMENT)), MISSING[client]) == "No"


@clients(sorted(MISSING))
def test_missing_tooth_keeps_the_websites_answer(client):
    # Dentures are paid and no "replace a missing tooth" sentence is printed: the clause applies.
    paid = toolkit(records=("Cosmetic services are not covered.",))
    assert _answer(fill(client, paid), MISSING[client]) == "Yes"


def test_jefferson_missing_tooth_reaches_its_own_input():
    assert fill("jefferson", toolkit(*NO_REPLACEMENT))["insuranceDetails.missingTooth"] == "No"


def test_marquee_yes_no_rows_stay_blank():
    assert not any(q["question"] == "BOT-CDQ-007" for q in result("marquee", toolkit(*NO_REPLACEMENT))["questions"])


@clients(sorted(MISSING))
def test_audit_still_reads_the_clause_as_not_stated(client):
    v = values(client, toolkit(*NO_REPLACEMENT))
    assert not v.get("missing_tooth") and not v.get("q_missing_tooth")


# ── DD Toolkit: history ──────────────────────────────────────────────────────
def _with_routine(eligible, code="D0120", dates=("03/02/2026",)):
    raw = toolkit()
    raw["routine_procedures"]["rows"] = [
        {"procedureCode": code, "description": "Exam", "eligibleNow": eligible, "serviceDates": list(dates)}]
    return raw


@clients(FOURTEEN)
def test_eligible_yes_is_nh_whatever_dates_are_listed(client):
    read = mod(client, "portals.delta_toolkit")._history_for_code
    row = {"D0120": {"eligibleNow": "Yes", "serviceDates": ["03/02/2026"]}}
    assert read("D0120", {"serviceDates": ["03/02/2026"]}, row) == "NH"
    row["D0120"]["eligibleNow"] = "No"
    assert "03/02/2026" in read("D0120", {}, row)
    assert "03/02/2026" in read("D0120", {"serviceDates": ["03/02/2026"]}, {})      # no routine row


@clients([c for c in TWELVE if c != "beacon"])           # Beacon's form has no D0120 history cell
def test_eligible_yes_fills_nh(client):
    assert cell(client, fill(client, _with_routine("Yes")), "D0120", "history") == "NH"
    assert "03/02/2026" in cell(client, fill(client, _with_routine("No")), "D0120", "history")


# ── DD Toolkit: D4910 takes D1110's frequency on the same service dates ──────
D4910_FORMS = ["star_dental", "jefferson", "riccobene", "eastern", "marquee", "willis", "affinity", "park_dental",
               "henritze", "plum"]
CLEANINGS = "Prophylaxes (cleanings) are payable twice per calendar year."


def _visits(perio, prophy, perio_pct="80%", perio_limits=()):
    raw = toolkit(("D1110", "100%", "Preventive", [CLEANINGS]), ("D4910", perio_pct, "Periodontics", list(perio_limits)))
    for r in raw["coverages"]["procedure_code_search"]["results"]:
        if r["procedureCode"] in ("D4910", "D1110"):
            r["utilization_history"] = list(perio if r["procedureCode"] == "D4910" else prophy)
    return raw


def _d4910(client, *args, **kw):
    return cell(client, fill(client, _visits(*args, **kw)), "D4910", "frequency")


DATES = ["03/02/2026", "09/14/2025"]


@clients(D4910_FORMS + ["pearl_street"])
def test_d4910_with_d1110s_dates_takes_its_frequency(client):
    assert _d4910(client, DATES, DATES) == "2X1Year"
    assert _d4910(client, DATES, DATES[::-1]) == "2X1Year"           # the same dates in another order


@clients(D4910_FORMS)
def test_d4910_otherwise_keeps_its_own_reading(client):
    own = "Frequency not available"
    assert _d4910(client, DATES[:1], DATES) == own                   # not the same dates
    assert _d4910(client, [], []) == own                             # no dates: nothing shows a shared limit
    assert _d4910(client, DATES, DATES, perio_pct="Not Covered") == "NC"
    stated = "Periodontal cleanings are limited to 4 per calendar year."
    assert _d4910(client, DATES, DATES, perio_limits=[stated]) == "4X1Year"


def test_smile_d4910_is_unchanged():
    assert _d4910("smile_partners", DATES[:1], DATES) == "2X1Year"


# ── DD Toolkit: Yearly Max Used with no annual maximum ───────────────────────
@clients(FOURTEEN)
@pytest.mark.parametrize("amount, used, remaining, want", [
    (99999999.99, 145, 99999854.99, "145"),
    (99999999.99, 0, 99999999.99, "0"),
    (2000, 100, 1900, "100"),
    (99999999.99, None, None, None),                     # nothing stated: still blank
])
def test_yearly_max_used(client, amount, used, remaining, want):
    raw = toolkit()
    _row(raw, "Maximum")["individual"] = {"amount": amount, "used": used, "remaining": remaining}
    assert fill(client, raw).get("benefitsInfo.yearlyMaxUsed") == want


# ── DD Toolkit: Star's "General including Orthodontic" deductible ────────────
def test_star_reads_the_general_including_orthodontic_deductible():
    raw = toolkit()
    row = _row(raw, "Deductible")
    row["category"], row["individual"] = "General including Orthodontic", _amounts(50, 20)
    got = fill("star_dental", raw)
    assert (got["insuranceDetails.individualDeductible"], got["benefitsInfo.individualMetAmount"]) == ("50", "20")


def test_star_an_exact_general_deductible_wins():
    raw = toolkit()
    rows = raw["maximums_and_deductibles"]["rows"]
    other = copy.deepcopy(_row(raw, "Deductible"))
    other["category"], other["individual"] = "General including Orthodontic", _amounts(75, 0)
    rows.insert(0, other)
    want = _row(raw, "Deductible")["individual"]["amount"]
    assert float(fill("star_dental", raw)["insuranceDetails.individualDeductible"]) == float(want)


# ── DD MO: composites downgraded ─────────────────────────────────────────────
def _mo_rows(*rows, **member):
    raw = mo._export()
    base = raw["coverage_levels"][0]
    raw["coverage_levels"] = [base] + [dict(base, **r) for r in rows]
    raw["member_details"].update(member)
    return raw


def _pays(code, pct, limitation=""):
    return {"code": code, "ppo_pct": pct, "premier_pct": pct, "oon_pct": pct, "other_limitations": limitation}


@clients(TWELVE)
@pytest.mark.parametrize("rows, want", [
    ([_pays("D2391", 80)], "No"),
    ([_pays("D2391", 80, "Covered as amalgam on molars")], "Yes"),
    ([_pays("D2391", 0), _pays("D2160", 80)], "Yes"),     # only the amalgam is paid
    ([_pays("D2391", 0), _pays("D2160", 0)], None),
    ([], None),
])
def test_mo_composite_downgrade(client, rows, want):
    read = mod(client, "portals.delta_mo")
    data = mod(client, "breakdown")._extract(read._normalize_dd_mo_portal(_mo_rows(*rows)), {})
    data = read._apply_dd_mo_output_rules(data, read._normalize_dd_mo_portal(_mo_rows(*rows)))
    assert {"—": None, "": None}.get(data.get("posterior_composite_downgrade"),
                                     data.get("posterior_composite_downgrade")) == want


@pytest.mark.parametrize("client", ["riccobene", "eastern", "park_dental"])
def test_mo_composite_question_is_filled(client):
    engine = mod(client, "prefill")
    name = {"riccobene": "D2391", "eastern": "CDQPCD"}.get(client) or engine.WEBSITE_QUESTION_NAMES["d2391_downgrade"]
    assert _answer(fill(client, _mo_rows(_pays("D2391", 80))), "Q:" + name) == "No"


@clients(TWELVE)
def test_mo_crowns_with_a_limitation_are_not_called_downgraded(client):
    read = mod(client, "portals.delta_mo")
    norm = read._normalize_dd_mo_portal(_mo_rows(_pays("D2740", 50, "Once per tooth in 5 years")))
    data = read._apply_dd_mo_output_rules(mod(client, "breakdown")._extract(norm, {}), norm)
    assert data.get("porcelain_posterior_downgrade") != "Yes"


# ── Ortho amounts the website doesn't give are 0 ─────────────────────────────
ORTHO = {"ortho_max": "benefitsInfo.orthoMaximumAmount", "ortho_max_paid": "benefitsInfo.orthoUsedAmount",
         "ortho_ded": "benefitsInfo.orthoDedAmount", "ortho_ded_paid": "benefitsInfo.orthoDedMetAmount"}


def _ortho(client, raw):
    """The form's own ortho amount fields (Beacon's has no ortho deductible)."""
    got, field_map = fill(client, raw), mod(client, "prefill").FORM_FIELDS
    return {k: got.get(name) for k, name in ORTHO.items() if k in field_map}


@clients(ORTHO_FIVE)
def test_ins_unstated_ortho_deductible_is_zero(client):
    got = _ortho(client, ins._export())
    assert got.pop("ortho_max") == "1500"                 # the stated maximum is kept
    assert set(got.values()) == {"0"}


@clients(ORTHO_FIVE)
def test_mo_unstated_ortho_amounts_are_zero(client):
    got = _ortho(client, _mo_rows(_pays("D8080", 50), has_ortho="Yes"))
    assert set(got.values()) == {"0"}


@clients(["star_dental", "jefferson"])
def test_mo_unstated_ortho_maximum_is_zero_on_star_and_jefferson(client):
    got = fill(client, _mo_rows(_pays("D8080", 50), has_ortho="Yes"))
    assert (got.get(ORTHO["ortho_max"]), got.get(ORTHO["ortho_max_paid"])) == ("0", "0")


@clients(ORTHO_FIVE + ["star_dental", "jefferson"])
def test_mo_stated_ortho_maximum_is_kept(client):
    raw = _mo_rows(_pays("D8080", 50), has_ortho="Yes")
    raw["maximum_and_deductible"]["individual_orthodontic_lifetime_maximum"] = {
        "amount": 1500, "used": 200, "remaining": 1300}
    got = fill(client, raw)
    assert (got[ORTHO["ortho_max"]], got[ORTHO["ortho_max_paid"]]) == ("1500", "200")


@clients(ORTHO_FIVE)
def test_toolkit_unstated_ortho_deductible_is_zero(client):
    raw = toolkit()
    ortho = copy.deepcopy(_row(raw, "Deductible"))
    ortho.update(category="Orthodontic", individual={"amount": 0, "used": 0, "remaining": 0})
    raw["maximums_and_deductibles"]["rows"].append(ortho)
    got = _ortho(client, raw)
    assert got.get("ortho_ded", "0") == "0" and got["ortho_ded_paid"] == "0"


def test_star_ins_ortho_deductible_stays_blank():
    assert ORTHO["ortho_ded"] not in fill("star_dental", ins._export())           # tracker: blank on purpose


@clients(ORTHO_FIVE)
@pytest.mark.parametrize("source", ["delta dental nj", "delta dental of rhode island", "united concordia"])
def test_other_portals_ortho_deductible_is_left_alone(client, source):
    norm = mod(client, "portals.delta_dental")._normalize_dd_portal(ins._export())
    data = mod(client, "breakdown")._extract(dict(norm, _source_insurer=source), {})
    assert not data["ortho_ded"] and not data["ortho_ded_paid"]
