import json
from pathlib import Path
"""
Sabrina Fill Form prefill (sabrina/smile_partners/prefill.py) and the scrape
store behind /api/scrapes and /api/prefill.

Run:  python tests/test_sabrina_prefill.py
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["SCRAPE_DB"] = os.path.join(tempfile.mkdtemp(), "scrapes.db")

from sabrina.smile_partners.prefill import build_prefill, member_key   # noqa: E402
from shared import scrape_store                                         # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


def _row(code, pct="", freq="N/A", hist="N/A", age="N/A", message=""):
    return {"procedure_code": code, "percentage_copay": pct, "frequency": freq,
            "history": hist, "age_limit": age, "message": message, "source": "in_and_out"}


def _network(basic):
    return {
        "maximums": [{"type": "DENTAL", "coverage": "Individual", "amount": "$1,500.00",
                      "remaining": "$1,200.00", "message": "Calendar Year", "source": "in_and_out"},
                     {"type": "Orthodontics", "coverage": "Individual", "amount": "$2,500.00",
                      "remaining": "$2,500.00", "message": "Lifetime", "source": "in_and_out"}],
        "deductibles": [],
        "co_insurance": [
            {"type": "Preventative", "percentage": "0% / 100%", "source": "in_and_out"},
            {"type": "Basic", "percentage": basic, "source": "in_and_out"},
            {"type": "Major", "percentage": "50% / 50%", "source": "in_and_out"},
        ],
        "service_level_benefits": [
            _row("D0120", "0% / 100%", "2 Units, for 1 Calendar Year PER FULL MOUTH.",
                 "1 Unit Remaining. Last paid date: 03/04/26", "Maximum Age: 99"),
            _row("D0274", "0% / 100%", "1 Unit, for 1 Calendar Year PER FULL MOUTH.",
                 "1 Unit Remaining.", "Maximum Age: 99"),
            _row("D1206", message="Not Covered"),
            _row("D2160", basic),
            _row("D4341", basic),
        ],
    }


# A made-up ClaimConnect (Aetna) export — no real patient.
EXPORT = {
    "source": "ClaimConnect - Extended Plan Benefits",
    "patient": {"name": "TEST PATIENT", "member_id_or_ssn": "W000111222",
                "date_of_birth": "02/03/1990"},
    "payer": {"name": "Aetna Dental Plans", "coverage": "Employee",
              "plan_type": "Preferred Provider Organization (PPO)",
              "group#": "012345678900001", "group_name": "TEST EMPLOYER"},
    "dates": {"plan_begin": "01/01/2026", "eligibility_begin": "01/01/2026"},
    "patient_information": {"name": "TEST PATIENT", "member_id_or_ssn": "W000111222",
                            "date_of_birth": "02/03/1990"},
    "coverage_details": {"payer": "Aetna Dental Plans", "group_number": "012345678900001",
                         "group_name": "TEST EMPLOYER"},
    "plan_level_remarks": ["MISSING TOOTH CLAUSE APPLIES",
                           "COMMERCIAL,CHLD TO 26 OR 26 IF FT STUDENT,Standard COB"],
    "claim_address": {"name": "Aetna Dental", "address": "PO Box 14094, Lexington, KY 40512"},
    "in_network": _network("20% / 80%"),
    "out_of_network": _network("40% / 60%"),
}


def field(result, name):
    return next((f["value"] for f in result["fields"] if f["name"] == name), None)


def cell(result, code, column):
    return next((g["value"] for g in result["grid"]
                 if g["code"] == code and g["column"] == column), None)


print("── PREFILL: AETNA ──")
r_in = build_prefill(EXPORT, "In")
r_out = build_prefill(EXPORT, "out")
check("carrier", r_in["carrier"], "aetna")
check("network echoed", (r_in["network"], r_out["network"]), ("In", "Out"))
check("yearly max: plain number, no commas or .00", field(r_in, "insuranceDetails.yearlyMaxAmount"), "1500")
check("yearly max used = max − remaining", field(r_in, "benefitsInfo.yearlyMaxUsed"), "300")
from sabrina.smile_partners.prefill import _money                      # noqa: E402
check("money formats", [_money("$1,250.00"), _money("154.37"), _money("0.00"), _money("$37.5")],
      ["1250", "154.37", "0", "37.50"])
check("plan start month", field(r_in, "insuranceDetails.planMonth"), "January")
check("PPO group number drops leading 0", field(r_in, "insuranceDetails.groupNumber"), "12345678900001")
check("basic % follows the picked network",
      (field(r_in, "insuranceDetails.basic"), field(r_out, "insuranceDetails.basic")), ("80", "60"))
check("grid % is the option text", cell(r_in, "D0120", "percentage"), "100%")
check("frequency in Sabrina's words", cell(r_in, "D0120", "frequency"), "2X1Year")
check("history date with 4-digit year", cell(r_in, "D0120", "history"), "03/04/2026")
check("no paid date → NH", cell(r_in, "D0274", "history"), "NH")
check("Aetna: Not Covered D1206 left blank, no NC / 0 (12/02)",
      (cell(r_in, "D1206", "frequency"), cell(r_in, "D1206", "percentage")), (None, None))
check("Aetna D4341 quads standard 4", cell(r_in, "D4341", "quads"), "4")
check("history is appointment-level",
      next(g["level"] for g in r_in["grid"] if g["column"] == "history"), "appointment")
check("missing tooth clause question",
      next((q["value"] for q in r_in["questions"]
            if q["question"] == "DoesMissingToothClauseApply?"), None), "Yes")
check("COB from the plan remarks: Standard COB → Standard (rule 11/26)",
      field(r_in, "insuranceDetails.coordinationOfBenefits"), "Standard")
check("relation: Employee → Self", field(r_in, "demographic.relationToInsured"), "Self")
check("plan type PPO", field(r_in, "insuranceDetails.planType"), "PPO")
check("calendar year", field(r_in, "insuranceDetails.calendarorfiscal"), "Calendar")
check("ortho maximum Lifetime", field(r_in, "benefitsInfo.orthoMaximumCovered"), "Lifetime")
spouse = dict(EXPORT, payer=dict(EXPORT["payer"], coverage="Spouse"))
check("relation: Spouse", field(build_prefill(spouse, "In"), "demographic.relationToInsured"), "Spouse")

print("── AETNA: BPO DATA CHECK 11/27 (Relation, COB) ──")
# A spouse on an "Employee and Spouse" plan was filled as Self: the Coverage
# tier says who is covered, not who the patient is. COB was never filled.
_rel = lambda export: field(build_prefill(export, "In"), "demographic.relationToInsured")
tier = dict(EXPORT, payer=dict(EXPORT["payer"], coverage="Employee and Spouse"))
check("a tier covering several people does not decide (was Self)", _rel(tier), None)
check("…nor does Family", _rel(dict(tier, payer=dict(tier["payer"], coverage="Family"))), None)
check("the member picked on the eligibility page decides: Spouse",
      _rel(dict(tier, selected_member={"name": "TEST PATIENT", "relationship": "Spouse"})), "Spouse")
check("…the patient's row in the member list (a child is Child, as the website says; 12/09)",
      _rel(dict(tier, eligibility_members=[{"name": "SOMEONE ELSE", "relationship": "Self"},
                                          {"name": "Test Patient", "relationship": "Child"}])), "Child")
check("…the patient is the subscriber (same name and DOB) → Self",
      _rel(dict(tier, subscriber={"name": "TEST PATIENT", "date_of_birth": "02/03/1990"})), "Self")
check("…another subscriber, no relationship stated → left blank",
      _rel(dict(tier, subscriber={"name": "OTHER PERSON", "date_of_birth": "09/13/1970"})), None)
check("a one-person tier: Individual → Self",
      _rel(dict(tier, payer=dict(tier["payer"], coverage="Individual"))), "Self")
nondup = dict(EXPORT, plan_level_remarks=["MISSING TOOTH CLAUSE DOES NOT APPLY",
                                          "Self Funded,CHLD TO 26 OR 26 IF FT STUDENT,Non-duplicating COB"])
check("COB: Non-duplicating COB → Non-Duplicate",
      field(build_prefill(nondup, "In"), "insuranceDetails.coordinationOfBenefits"), "Non-Duplicate")
check("COB: no COB remark → left blank",
      field(build_prefill(dict(EXPORT, plan_level_remarks=[]), "In"),
            "insuranceDetails.coordinationOfBenefits"), None)
no_ortho = dict(EXPORT, in_network=dict(EXPORT["in_network"],
                                         maximums=EXPORT["in_network"]["maximums"][:1]))
check("no ortho maximum row → left for the user",
      field(build_prefill(no_ortho, "In"), "benefitsInfo.orthoMaximumCovered"), None)
check("network is never filled",
      any(f["name"] == "insuranceDetails.network" for f in r_in["fields"]), False)
check("member key", member_key(EXPORT), ("W000111222", "02/03/1990"))
try:
    build_prefill(EXPORT, "")
    check("no network refused", "accepted", "ValueError")
except ValueError:
    check("no network refused", "ValueError", "ValueError")

print("── BPO FEEDBACK 11/19 ──")
check("unlimited max 9999999.99 → 99999", _money("$9,999,999.99"), "99999")
check("ordinary amounts untouched by the cap", _money("$2,500.00"), "2500")
hist = {g["code"]: g["value"] for g in r_in["grid"] if g["column"] == "history"}
_h1206 = next((g for g in r_in["grid"] if g["code"] == "D1206" and g["column"] == "history"), {})
# 12/22 (Aetna, every client): a Not Covered D1351 / D1206 / D1208 is left
# fully blank, so the 12/03 NH-for-an-existing-plan is gone for them.
check("Aetna: Not Covered D1206 History blank (12/22, was NH existing plan only 12/03)",
      (_h1206.get("value"), _h1206.get("existing_only")), (None, None))
check("answered code without a service date → NH",
      [hist.get(c) for c in ("D0274",) if c in hist], ["NH"])
check("a service date still wins over NH", hist.get("D0120"), "03/04/2026")
check("payer name/ID offered as hints are not also 'left for you'",
      ("PMS Payer Name" in r_in["hints"], "PMS Payer Name / INS E-Claim Payer ID" in r_in["left_for_user"]),
      (True, False))
print("── WAITING PERIODS (AETNA) ──")
import copy as _copy                                                    # noqa: E402


def _with_waits(waits):
    out = _copy.deepcopy(EXPORT)
    rows = out["in_network"]["service_level_benefits"]
    for code, wait in waits.items():
        row = next((r for r in rows if r["procedure_code"] == code), None)
        if row is None:
            row = _row(code)
            rows.append(row)
        row["waiting_period"] = wait
    return out


wp = build_prefill(_with_waits({"D2160": "6 months", "D2740": "12 months"}), "In")["waiting_periods"]
check("Basic from D2160, Major from D2740",
      [(w["applies_to"], w["period"], w["unit"], w["source"]) for w in wp],
      [("Basic", "6", "Months", "D2160"), ("Major", "12", "Months", "D2740")])
wp = build_prefill(_with_waits({"D2160": "", "D2391": "6 months"}), "In")["waiting_periods"]
check("Basic falls back to D2391", [(w["applies_to"], w["source"]) for w in wp], [("Basic", "D2391")])
wp = build_prefill(_with_waits({"D2740": "1 year"}), "In")
check("years read as Years", [(w["period"], w["unit"]) for w in wp["waiting_periods"]], [("1", "Years")])
check("rows set Is there a waiting period = Yes", field(wp, "insuranceDetails.waitingPeriodFlag"), "Yes")
check("no waiting periods stated → no rows", build_prefill(EXPORT, "In")["waiting_periods"], [])

print("── CIGNA: NETWORK FROM THE SCRAPE ──")
# Cigna's network is picked on the portal (Plan View) before the crawl, so the
# scrape holds one network: TOTAL / ADVANTAGE / … are In, Out-of-Network is Out.
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_sabrina.py"),
            encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _cigna_proc"):_src.index("_CG = _cigna_payload()")], _ns)
cg_total = _ns["_cigna_payload"]()
cg_oon = _ns["_cigna_payload"]()
cg_oon["plan_details"]["network"] = {"id": "OONET", "name": "Out-of-Network"}
r_cg = build_prefill(cg_total, "")
for _cov, _want in ((True, ["Seat Date"]), (False, [])):
    _cg_mj = _ns["_cigna_payload"]()
    _cg_mj["procedures"]["results"].append(
        _ns["_cigna_proc"]("D2740", _cov, member="50%" if _cov else "", freq="1 per 5 years" if _cov else ""))
    check(f"every carrier (Cigna): D2740 {'covered → Seat Date' if _cov else 'Not Covered → Prep/Seat blank'} (12/08)",
          [q["value"] for q in build_prefill(_cg_mj, "")["questions"]
           if q["question"] == "AreMajorServicesPaidonPreporSeatdate?"], _want)
check("Cigna TOTAL needs no pick → In", (r_cg["carrier"], r_cg["network"], r_cg["network_from_scrape"]),
      ("cigna", "In", True))
check("Cigna Out-of-Network → Out", build_prefill(cg_oon, "")["network"], "Out")
check("Cigna: a matching pick is fine", build_prefill(cg_total, "In")["network"], "In")
try:
    build_prefill(cg_total, "Out")
    check("Cigna: a pick against the scrape is refused", "accepted", "ValueError")
except ValueError:
    check("Cigna: a pick against the scrape is refused", "ValueError", "ValueError")
check("Cigna: IN OR OON not left for the user", "IN OR OON" in r_cg["left_for_user"], False)
check("Cigna frequency in Sabrina's words",
      [cell(r_cg, c, "frequency") for c in ("D0120", "D1208", "D1351")], ["2X1Year", "1X1Year", "1X36Months"])
check("Cigna 'Exclude after age 18' → 18", cell(r_cg, "D1208", "ageLimit"), "18")
from sabrina.smile_partners.prefill import _frequency                  # noqa: E402
check("frequency wordings",
      [_frequency(t) for t in ("Once Per 6 Consecutive Months", "Four Times Per Calendar Year",
                               "No benefits for this service", "Not Applicable", "2X1Year")],
      ["1X6Months", "4X1Year", "NC", "No Frequency", "2X1Year"])
check("Aetna still needs the pick", build_prefill(EXPORT, "In")["network_from_scrape"], False)

print("── DELTA DENTAL / TOOLKIT: NETWORK FROM THE SCRAPE ──")
# Both pick the network in the extension's pop-up before the crawl and scrape
# that network only: PPO and Premier are In, Out of Network is Out. A pick on
# the form against it is refused, as for Cigna, instead of filling the scraped
# network's figures under the other one.
from sabrina.smile_partners.prefill import scrape_network                # noqa: E402


def _refused(export, network):
    try:
        build_prefill(export, network)
        return "accepted"
    except ValueError as e:
        return "refused" if "only" in str(e) else f"other error: {e}"


def _dd(selected):
    return {"source": "Delta Dental", "primary_patient": {"name": "X", "plan": "Delta Dental PPO"},
            "tabs": {"benefits_search": [], "benefits_search_network": "",
                     "benefits_search_selected": selected}}


check("Delta Dental: PPO / Premier → In, Out of Network → Out, no pick → none",
      [scrape_network(_dd(s)) for s in ("ppo", "premier", "oon", "")], ["In", "In", "Out", None])
r_dd = build_prefill(_dd("oon"), "")
check("Delta Dental OON needs no pick → Out",
      (r_dd["carrier"], r_dd["network"], r_dd["network_from_scrape"]), ("delta_dental", "Out", True))
check("Delta Dental: In picked on a PPO scrape is fine", build_prefill(_dd("ppo"), "In")["network"], "In")
check("Delta Dental: Out picked on a Premier scrape is refused", _refused(_dd("premier"), "Out"), "refused")
check("Delta Dental: In picked on an OON scrape is refused", _refused(_dd("oon"), "In"), "refused")
check("Delta Dental before the pop-up still takes the pick",
      build_prefill(_dd(""), "Out")["network_from_scrape"], False)

exec(_src[_src.index("def _tk_result"):_src.index("_tk = _tk_export()")], _ns)


def _tk(choice, name):
    export = _ns["_tk_export"]()
    if choice:
        export["network_choice"] = choice
    export["selected_network"] = name
    return export


check("Toolkit: PPO / Premier → In, Nonparticipating / Non-PPO → Out",
      [scrape_network(_tk(c, n)) for c, n in (("ppo", "PPO Dentist"), ("premier", "Premier Dentist"),
                                               ("oon", "Nonparticipating Dentist"),
                                               ("oon", "Non-PPO Dentist"))],
      ["In", "In", "Out", "Out"])
r_tk = build_prefill(_tk("oon", "Nonparticipating Dentist"), "")
check("Toolkit Nonparticipating needs no pick → Out",
      (r_tk["carrier"], r_tk["network"], r_tk["network_from_scrape"]), ("delta_toolkit", "Out", True))
check("Toolkit: Out picked on a PPO scrape is refused", _refused(_tk("ppo", "PPO Dentist"), "Out"), "refused")
check("Toolkit: In picked on a Nonparticipating scrape is refused",
      _refused(_tk("oon", "Nonparticipating Dentist"), "In"), "refused")
check("Toolkit before the pop-up (no network_choice) still takes the pick",
      scrape_network(_tk(None, "PPO Dentist")), None)

print("── PREFILL: TOOLKIT FORM-ONLY CELLS (11/25) ──")
from sabrina.smile_partners import prefill as _pf                        # noqa: E402
from sabrina.smile_partners.carriers.delta_toolkit import prefill as _tkpf  # noqa: E402
check("Not Covered % → 0 (grid option and Insurance Details number)",
      (_pf._pct_option("Not Covered"), _pf._pct_number("Not Covered"), _pf._pct_option("80%")),
      ("0", "0", "80%"))
check("the Toolkit's major_payment_timing fills the Prep or Seat question",
      _pf.GRID_QUESTIONS.get("major_payment_timing"), "AreMajorServicesPaidonPreporSeatdate?")
check("Toolkit form-only rows: D0120/D2160/D2740 %, D4381, D4260 freq, D1510 age, ortho age",
      sorted(f["key"] for f in _tkpf.FORM_ONLY_SPEC),
      sorted(["pct_prev", "pct_basic", "pct_major", "d4381", "d4381__freq", "d4260__freq",
              "d1510__age", "ortho_coverage__age"]))
_tk_raw = {
    "more_information": {"client_benefit_information": {"display_fields": {
        "product": "Delta Dental PPO (Point-of-Service)"}}},
    "maximums_and_deductibles": {"accumulationPeriodType": "Calendar Year", "rows": [
        {"type": "Maximum", "category": "General", "isLifetime": False},
        {"type": "Maximum", "category": "Orthodontic", "isLifetime": True}]},
    "ortho_information": {"orthoPaymentSchedule": {"paymentFrequencyType": {"code": "M", "value": "Monthly"}}},
}
_extras = _tkpf.form_only({}, {"_raw": _tk_raw, "ortho_coverage": "60%"})
check("Toolkit Plan Type / Calendar / Ortho Max Covered",
      {f["name"]: f["value"] for f in _extras if "name" in f},
      {"insuranceDetails.planType": "PPO", "insuranceDetails.calendarorfiscal": "Calendar",
       "benefitsInfo.orthoMaximumCovered": "Lifetime"})
check("Toolkit Ortho Payment Timing is a grid question",
      [(q["question"], q["value"]) for q in _extras if "question" in q],
      [("OrthoPaymentTiming", "Monthly"),
       ("WhenIsFirstPerioMaintenanceAllowedAfterSRP?", "Not available in website")])
_tk_raw["maximums_and_deductibles"]["accumulationPeriodType"] = "Contract Year"
_tk_raw["maximums_and_deductibles"]["rows"][1]["isLifetime"] = False
_extras = _tkpf.form_only({}, {"_raw": _tk_raw, "ortho_coverage": "Not Covered"})
check("Contract Year → Fiscal, yearly ortho max → Yearly, no timing when ortho is not covered",
      ({f.get("name"): f["value"] for f in _extras}.get("insuranceDetails.calendarorfiscal"),
       {f.get("name"): f["value"] for f in _extras}.get("benefitsInfo.orthoMaximumCovered"),
       [q for q in _extras if q.get("question") == "OrthoPaymentTiming"]),
      ("Fiscal", "Yearly", []))

# AI Automation QA 1 (12/01): an unstated Toolkit frequency fills the form's
# "Frequency not available" option; an explicit no-limit stays "No Frequency".
check("Toolkit unstated frequency → Frequency not available",
      (_tkpf.form_frequency("Frequency not available"), _tkpf.form_frequency("No Frequency")),
      ("Frequency not available", None))
from sabrina.star_dental.carriers.delta_toolkit import prefill as _star_tkpf  # noqa: E402
check("Star Toolkit unstated frequency → Frequency not available",
      (_star_tkpf.form_frequency("Frequency not available"), _star_tkpf.form_frequency("No Frequency")),
      ("Frequency not available", None))
# 12/09 (user, Jayarama 362986): DD MO's blank Frequency cell fills "No Frequency"
# (the insurance representative's answer; replaces 12/08's "Frequency not
# available"). Smile, Star and Jefferson. The Toolkit keeps "Frequency not available".
from sabrina.smile_partners.carriers.delta_mo import prefill as _mopf      # noqa: E402
from sabrina.star_dental.carriers.delta_mo import prefill as _star_mopf    # noqa: E402
from sabrina.jefferson.carriers.delta_mo import prefill as _jef_mopf       # noqa: E402
for _name, _mod in (("Smile", _mopf), ("Star", _star_mopf), ("Jefferson", _jef_mopf)):
    check(f"{_name} DD MO blank frequency -> No Frequency",
          [_mod.form_frequency(v) for v in ("No Frequency", "Frequency not available", "2X1Year", "NC")],
          ["No Frequency", "No Frequency", None, None])
# 12/01: "Is D8090 … a covered benefit?" followed D8090's % on Star's Toolkit; left blank since 12/17.
check("Star Toolkit D8090 covered left blank",
      [[(i["code"], i["column"], i["value"]) for i in _star_tkpf.form_only({}, {"_raw": {}, "d8090": v})
        if i.get("code") == "D8090"] for v in ("50%", "0%", "Not Covered", "")],
      [[], [], [], []])

print("── BPO FEEDBACK 11/25 ──")
import copy as _c25                                                       # noqa: E402
fb = _c25.deepcopy(EXPORT)
fb["in_network"]["service_level_benefits"] += [
    _row("D1351", message="Not Covered", age="Maximum Age: 99"),
    _row("D1510", message="Not Covered"),
    _row("D8080", message="Not Covered"),
    _row("D4355", "20% / 80%", "1 Unit, per 999 Months PER FULL MOUTH."),   # plan pays 80% (a 0% plan share is NC since 12/09)
    _row("D1208", "0% / 100%", "1 Unit, for 1 Calendar Year PER FULL MOUTH.", age="Maximum Age: 14"),
]
r_fb = build_prefill(fb, "In")
check("Aetna: Not Covered D1351 left blank, its printed age too (12/02)",
      [cell(r_fb, "D1351", c) for c in ("frequency", "percentage", "ageLimit")], [None] * 3)
check("Aetna: Not Covered D1351 History blank (12/22, was NH existing plan only 12/03)",
      [(g["value"], g.get("existing_only")) for g in r_fb["grid"]
       if g["code"] == "D1351" and g["column"] == "history"], [])
check("Aetna: Not Covered D1510 left blank too (12/03)",
      [cell(r_fb, "D1510", c) for c in ("frequency", "percentage", "ageLimit")], [None] * 3)
check("Aetna: Not Covered D1206 → no Age 0 (12/02)", cell(r_fb, "D1206", "ageLimit"), None)
check("Ortho not covered: Ortho Coverage % and age, D8090 left blank (user 12/08)",
      [cell(r_fb, c, col) for c, col in (("D8080", "percentage"), ("D8080", "ageLimit"), ("D8090", "percentage"))],
      [None, None, None])
from sabrina.smile_partners.prefill import _ortho_not_covered_blank as _onc  # noqa: E402
_og = [{"code": "D8080", "column": "percentage", "value": "0"}, {"code": "D8090", "column": "percentage", "value": "0"},
       {"code": "D2160", "column": "percentage", "value": "80%"}]
_oq = [{"question": "OrthoPaymentTiming", "value": "Monthly"}, {"question": "Other", "value": "x"}]
check("Ortho not covered: Ortho Payment Timing left blank too, other rows kept (user 12/08)",
      ([g["code"] for g in _onc(_og, _oq)[0]], [q["question"] for q in _onc(_og, _oq)[1]]),
      (["D2160"], ["Other"]))
_og[0]["value"] = "50%"
check("Ortho covered: its rows and Payment Timing kept", (len(_onc(_og, _oq)[0]), len(_onc(_og, _oq)[1])), (3, 2))
from sabrina.smile_partners.carriers.aetna.rules import _aetna_history as _ah12  # noqa: E402
_h12 = {"service_level_benefits": [
    _row("D1110", "0% / 100%", "2 Visits, for 1 Calendar Year", hist="2 Visits Remaining.",
         message="Shares frequency with D1120,D4346,D4355"),
    _row("D4355", "0% / 100%", "1 Unit, per 24 Months", hist="Last paid date: 01/15/25"),
    _row("D4346", "0% / 100%", "2 Visits, for 1 Calendar Year", hist="Last paid date: 02/02/26"),
    _row("D4910", "50% / 50%", "2 Units, for 1 Calendar Year", hist="Last paid date: 06/10/26")]}
check("Aetna: D1110 history never from D4910 / D4346 / D4355 (12/07, 12/09)",
      _ah12(_h12, "D1110"), "NH")
_h12["service_level_benefits"].append(
    _row("D1120", "0% / 100%", "2 Visits, for 1 Calendar Year", hist="Last paid date: 04/04/26"))
check("Aetna: D1110 still counts D1120's date (12/07)", _ah12(_h12, "D1110"), "04/04/26")
# Aetna SOP "Sharing Histories" (12/09): D1110 and D4910 share only when either's
# Message lists the other, and then both ways; D1206 = D1208 both ways.
_sh = {"service_level_benefits": [
    _row("D1110", "0% / 100%", "2 Visits, for 1 Calendar Year", hist="2 Visits Remaining.",
         message="Shares frequency with D4910"),
    _row("D4910", "50% / 50%", "2 Units, for 1 Calendar Year", hist="Last paid date: 06/10/26"),
    _row("D1206", "0% / 100%", "2 Units, for 1 Calendar Year", hist="Last paid date: 02/02/26"),
    _row("D1208", "0% / 100%", "2 Units, for 1 Calendar Year", hist="2 Units Remaining.")]}
check("Aetna: D1110 lists D4910 → D1110 gets D4910's date", _ah12(_sh, "D1110"), "06/10/26")
_sh["service_level_benefits"][0]["message"] = ""
_sh["service_level_benefits"][1]["message"] = "Shares frequency with D1110"
_sh["service_level_benefits"][1]["history"] = "N/A"
_sh["service_level_benefits"][0]["history"] = "Last paid date: 05/05/26"
check("Aetna: D4910 lists D1110 → shared both ways (D4910 gets D1110's date)", _ah12(_sh, "D4910"), "05/05/26")
_sh["service_level_benefits"][1]["history"] = "Last paid date: 08/08/26"
check("Aetna: …and D1110 gets D4910's date when only D4910 lists D1110", _ah12(_sh, "D1110"), "05/05/26\n08/08/26")
_sh["service_level_benefits"][1]["message"] = ""
check("Aetna: neither lists the other → D1110 keeps only its own", _ah12(_sh, "D1110"), "05/05/26")
check("Aetna: D1206 history → D1208 too", _ah12(_sh, "D1208"), "02/02/26")
_h12["service_level_benefits"].pop()
_h12["service_level_benefits"][3]["history"] = "N/A"
check("Aetna: D1110 with no D1110/D1120/D4910 date → NH, even when D4355 has one (12/07)",
      _ah12(_h12, "D1110"), "NH")
_h1208 = {"service_level_benefits": [
    _row("D4341", "10% / 90%", "1 Unit, per 24 Months PER QUADRANT.", hist="N/A"),
    _row("D4342", "10% / 90%", "1 Unit, per 24 Months PER QUADRANT.", hist="Last paid date: 03/09/26")]}
check("Aetna: D4341 takes D4342's history even when its Message lists no D4342 (Smile 12/08)",
      _ah12(_h1208, "D4341"), "03/09/26")
_h1208["service_level_benefits"][0]["history"] = "Last paid date: 07/07/26"
_h1208["service_level_benefits"][1]["history"] = "N/A"
check("Aetna: D4342 takes D4341's history too (both ways, 12/09)", _ah12(_h1208, "D4342"), "07/07/26")
# 12/08 (restored after 35bc23b dropped them): Major not covered and no yearly max.
_mj = _c25.deepcopy(EXPORT)
_mj["in_network"]["service_level_benefits"] = [
    r for r in _mj["in_network"]["service_level_benefits"] if r["procedure_code"] != "D2740"
] + [_row("D2740", message="Not Covered")]
_r_mj = build_prefill(_mj, "In")
check("Aetna: D2740 Not Covered → crown downgrade and prep/seat left blank (12/08)",
      [q["value"] for q in _r_mj["questions"]
       if q["question"] in ("ArePosteriorCrownsDowngraded?", "AreMajorServicesPaidonPreporSeatdate?")], [])
check("Aetna: D2740 covered → Seat Date as before",
      [q["value"] for q in r_in["questions"] if q["question"] == "AreMajorServicesPaidonPreporSeatdate?"], ["Seat Date"])
_nm = _c25.deepcopy(EXPORT)
for _b in ("in_network", "out_of_network"):
    if isinstance(_nm.get(_b), dict):
        _nm[_b]["maximums"] = [m for m in _nm[_b].get("maximums") or [] if "ortho" in m["type"].lower()]
check("Aetna: no yearly maximum on the page (any plan, not only Federal) → Yearly Max 99999 (12/08)",
      field(build_prefill(_nm, "In"), "insuranceDetails.yearlyMaxAmount"), "99999")
from sabrina.smile_partners.carriers.aetna.prefill import _relation as _rel9  # noqa: E402
check("Aetna: Self by name when no member list and no subscriber DOB (BPO 12/09)",
      _rel9({"patient": {"name": "JOHN DOE", "date_of_birth": "01/01/1970"},
             "subscriber": {"name": "JOHN DOE"}, "payer": {"coverage": "Employee and Family"}})[0], "Self")
check("Aetna: a different subscriber name stays unknown (no guess)",
      _rel9({"patient": {"name": "JANE DOE"}, "subscriber": {"name": "JOHN DOE"},
             "payer": {"coverage": "Employee and Family"}})[0], None)
# 12/16: a Maximums / Deductibles message "Contract Year" → Fiscal; "Calendar Year" → Calendar.
for _msg, _want in (("Contract Year", "Fiscal"), ("Calendar Year", "Calendar")):
    _cy = _c25.deepcopy(EXPORT)
    for _b in ("in_network", "out_of_network"):
        if isinstance(_cy.get(_b), dict):
            for _t in ("maximums", "deductibles"):
                for _m in _cy[_b].get(_t) or []:
                    if "ortho" not in str(_m.get("type") or "").lower():
                        _m["message"] = _msg
    check(f"Aetna: Maximums message {_msg} → {_want} (12/16)",
          field(build_prefill(_cy, "In"), "insuranceDetails.calendarorfiscal"), _want)
# 12/18: an Out-of-Network row that only says "PAYMENT IS BASED ON THE PREFERRED
# GENERAL DENTIST'S NEGOTIATED FEES" (no %) does not blank the % from the
# "In and Out of Network" row for the same code.
_neg = _c25.deepcopy(EXPORT)
_neg["out_of_network"] = _c25.deepcopy(_neg["in_network"])
for _r in _neg["out_of_network"]["service_level_benefits"]:
    _r["source"] = "in_and_out"
_neg["out_of_network"]["service_level_benefits"] += [
    _row("D2160", message="PAYMENT IS BASED ON THE PREFERRED GENERAL DENTIST'S NEGOTIATED FEES")]
_want_pct = cell(build_prefill(_neg, "In"), "D2160", "percentage")
check("Aetna Out: negotiated-fees row without % keeps the In-and-Out % (12/18)",
      cell(build_prefill(_neg, "Out"), "D2160", "percentage"), _want_pct)
check("no existing_only codes left (Not Covered D1206 / D1351 blank since 12/22)",
      sorted({g["code"] for g in r_fb["grid"] if g.get("existing_only")}), [])
check("Aetna 12/22: covered D1208 still fills",
      [cell(r_fb, "D1208", c) for c in ("percentage", "frequency")], ["100%", "1X1Year"])
check("covered code keeps its own age", cell(r_fb, "D1208", "ageLimit"), "14")
check("D4341's age column is Quads, not touched", cell(r_fb, "D4341", "quads"), "4")
check("999 months → 1XLifetime", cell(r_fb, "D4355", "frequency"), "1XLifetime")
from sabrina.smile_partners.prefill import _frequency as _f25              # noqa: E402
check("other spans untouched", [_f25("1X36Months"), _f25("1X5Year"), _f25("1X84Year")],
      ["1X36Months", "1X5Year", "1XLifetime"])
# Ortho Coverage has no Frequency cell, so its Percentage 0 says Not Covered
# (Cigna U80013272201, 12/02: Ortho Coverage · Age Limit was left blank).
from sabrina.smile_partners.prefill import _not_covered_ages as _nca          # noqa: E402
from sabrina.smile_partners.carriers.cigna.spec import _SPEC as _cg_spec      # noqa: E402
_cg_by = {f["key"]: f for f in _cg_spec}
_ages = lambda grid: {(g["code"], g["column"]): g["value"] for g in _nca(_cg_spec, _cg_by, grid)}
check("Ortho Coverage 0 → Age 0",
      _ages([{"code": "D8080", "column": "percentage", "value": "0"}]).get(("D8080", "ageLimit")), "0")
check("Ortho Coverage 50% keeps its age",
      _ages([{"code": "D8080", "column": "percentage", "value": "50%"},
             {"code": "D8080", "column": "ageLimit", "value": "19"}]).get(("D8080", "ageLimit")), "19")
check("a 0% code with a Frequency cell is still judged by its Frequency",
      _ages([{"code": "D1206", "column": "percentage", "value": "0"},
             {"code": "D1206", "column": "frequency", "value": "1X1Year"},
             {"code": "D1206", "column": "ageLimit", "value": "13"}]).get(("D1206", "ageLimit")), "13")
for rel, want in (("Child", "Dependent"), ("Spouse", "Spouse"), ("Self", "Self"), ("", None)):
    cg_rel = _c25.deepcopy(cg_total)
    cg_rel.setdefault("patient", {})["relationship"] = rel
    check(f"Cigna relation {rel or '(none)'!r} → {want}",
          field(build_prefill(cg_rel, ""), "demographic.relationToInsured"), want)

print("── METLIFE: BPO QA 11/25 ──")
# A made-up MetLife export — no real patient. The QA sheet found codes left
# blank (FISCAL YEAR limits), months filled as years, no-deductible plans left
# blank, a $0 ortho maximum the portal never stated, and Relation / Plan Type /
# Calendar-Fiscal / Ortho Payment Timing not filled.


def _ml_proc(code, freq, lvl="80%", age="0-99"):
    return {"procedure_code": code, "description": code, "frequency_limit": freq,
            "benefit_level": lvl, "age_limit": age, "deductible": "NO",
            "late_date_of_service": "—", "network_fee": "N/A", "patient_responsibility": "20%"}


_NO_CARD = {"total": "N/A", "used": "N/A", "remaining": "N/A"}
ML = {
    "subscriber_info": {"name": "Test Subscriber", "dob": "01/01/1970", "relation": "Subscriber"},
    "metlife_data": {
        "source": "MetLife Portal - Plan Overview",
        "patient": {"name": "Test Spouse", "dob": "02/03/1972", "gender": "Female",
                    "relationship": "Spouse"},
        "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "TEST CO",
                         "start_date": "07/01/2026", "end_date": "N/A",
                         "subscriber_id": "XXXXXXX0000"},
        "provider_info": {"provider_network_status": "In-Network"},
        "financials_network": "In-Network",
        "financials": {
            "annual_max": {"description": "for Diagnostic, Preventive, Restorative",
                           "total": "$ 1500.00 total", "used": "$ 0.00 used to date",
                           "remaining": "$ 1500.00 remaining"},
            "deductible_ind": dict(_NO_CARD), "deductible_fam": dict(_NO_CARD),
            # The scraper's stand-in for "no Lifetime card found".
            "ortho_lifetime": {"category": "N/A", "total": "0.0", "used": "0.0", "remaining": "0.0"},
        },
        "deductible_notes": [],
        "covered_services": [
            {"category": "DIAGNOSTIC", "services": "Oral Exams",
             "in_network": "100% Deductible Applies : No", "out_of_network": "100% Deductible Applies : No"},
            {"category": "RESTORATIVE", "services": "Amalgams/ Fillings",
             "in_network": "80% Deductible Applies : No", "out_of_network": "80% Deductible Applies : No"},
        ],
        "provisions": [
            {"rule": "Benefit Period", "value": "FISCAL YEAR Start Date: 07/01/2026 End Date: 06/30/2027"},
            {"rule": "Orthodontic Coverage",
             "value": "Orthodontics is covered under this plan Percentage considered at initial ortho placement: 20%"},
            {"rule": "Ortho payment method", "value": "End of quarter"},
        ],
    },
    "benefit_coverage": {
        "source": "MetLife Portal - Benefit & Coverage Details",
        "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
        "procedures": [
            _ml_proc("D0120", "2 TIMES IN 1 FISCAL YEAR", "100%"),
            _ml_proc("D0210", "1 TIME IN 60 MONTHS", "100%"),
            _ml_proc("D1351", "1 TIME IN 60 MONTHS, PERMANENT MOLARS ONLY, EXCLUDING WISDOM TEETH", "100%", "0-14"),
            _ml_proc("D1510", "ONCE PER LIFETIME", "80%", "0-14"),
            _ml_proc("D2160", "No Limitations"),
            _ml_proc("D2740", "1 TIME IN 5 FISCAL YEARS", "50%"),
            _ml_proc("D4910", "4 TIMES IN 1 CALENDAR YEAR"),
            _ml_proc("D9944", "*NOT COVERED", "N/A", ""),
        ],
    },
}
r_ml = build_prefill(ML, "In")
check("MetLife export read by the MetLife folder", r_ml["carrier"], "metlife")
check("FISCAL YEAR limits fill (were left blank)",
      [cell(r_ml, "D0120", "frequency"), cell(r_ml, "D2740", "frequency")], ["2X1Year", "1X5Years"])
check("months stay months, as the website states them",
      [cell(r_ml, "D0210", "frequency"), cell(r_ml, "D1351", "frequency")], ["1X60Months", "1X60Months"])
check("years, lifetime, no limit and not covered as before",
      [cell(r_ml, c, "frequency") for c in ("D4910", "D1510", "D2160", "D9944")],
      ["4X1Year", "1XLifetime", "No Frequency", "NC"])
check("no-deductible plan → both deductibles 0",
      [field(r_ml, "insuranceDetails.individualDeductible"), field(r_ml, "insuranceDetails.familyDeductible")],
      ["0", "0"])
check("ortho covered but no Lifetime card read → ortho max / used left blank, not 0",
      [field(r_ml, "benefitsInfo.orthoMaximumAmount"), field(r_ml, "benefitsInfo.orthoUsedAmount"),
       field(r_ml, "benefitsInfo.orthoMaximumCovered")], [None, None, None])
check("Relation, Plan Type, Calendar/Fiscal from the export",
      [field(r_ml, "demographic.relationToInsured"), field(r_ml, "insuranceDetails.planType"),
       field(r_ml, "insuranceDetails.calendarorfiscal")], ["Spouse", "PPO", "Fiscal"])
check("Ortho Payment Timing: End of quarter → Quarterly",
      next((q["value"] for q in r_ml["questions"] if q["question"] == "OrthoPaymentTiming"), None), "Quarterly")

ml2 = _c25.deepcopy(ML)
ml2["metlife_data"]["financials"]["ortho_lifetime"] = {
    "category": "Orthodontics", "total": "$ 1000.00 total", "used": "$ 250.00 used to date",
    "remaining": "$ 750.00 remaining"}
ml2["metlife_data"]["financials"]["deductible_ind"] = {
    "total": "$ 50.00 total", "used": "$ 0.00 paid to date", "remaining": "$ 50.00 remaining"}
ml2["metlife_data"]["patient"]["relationship"] = "Subscriber"
ml2["metlife_data"]["provisions"][0]["value"] = "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"
ml2["metlife_data"]["provisions"][2]["value"] = "Monthly Repetitive"
r_ml2 = build_prefill(ml2, "In")
check("an Orthodontics Lifetime card fills max, used and Lifetime",
      [field(r_ml2, "benefitsInfo.orthoMaximumAmount"), field(r_ml2, "benefitsInfo.orthoUsedAmount"),
       field(r_ml2, "benefitsInfo.orthoMaximumCovered")], ["1000", "250", "Lifetime"])
check("a stated deductible is kept", field(r_ml2, "insuranceDetails.individualDeductible"), "50")
# BPO 12/10 (appointment 367626): ortho used amount missing. Sabrina refuses a
# used amount above Ortho Maximum (scrape 2807: $3823.40 used of $3500), so the
# maximum is filled, as the Toolkit does (user 12/09).
ml2u = _c25.deepcopy(ml2)
ml2u["metlife_data"]["financials"]["ortho_lifetime"].update(
    total="$ 3500.00 total", used="$ 3823.40 used to date", remaining="$ 0.00 remaining")
r_ml2u = build_prefill(ml2u, "In")
check("MetLife: ortho used above the maximum → Ortho Used Amount is the maximum (BPO 12/10)",
      [field(r_ml2u, "benefitsInfo.orthoMaximumAmount"), field(r_ml2u, "benefitsInfo.orthoUsedAmount"),
       sum(1 for f in r_ml2u["fields"] if f["name"] == "benefitsInfo.orthoUsedAmount")], ["3500", "3500", 1])
check("Subscriber → Self, CALENDAR YEAR → Calendar, Monthly Repetitive → Monthly",
      [field(r_ml2, "demographic.relationToInsured"), field(r_ml2, "insuranceDetails.calendarorfiscal"),
       next((q["value"] for q in r_ml2["questions"] if q["question"] == "OrthoPaymentTiming"), None)],
      ["Self", "Calendar", "Monthly"])

ml3 = _c25.deepcopy(ML)
ml3["metlife_data"]["covered_services"][1]["in_network"] = "80% Deductible Applies : Yes"
ml3["metlife_data"]["provisions"][1]["value"] = "Orthodontics is not covered under this plan"
r_ml3 = build_prefill(ml3, "In")
# BPO 12/15 (appointment 376407, New Plan): "missed updating 0 in the Used
# Amount field for Deductibles when the plan has no deductible". The Maximums
# cards decide: a row saying "Deductible Applies : Yes" no longer blocks the $0
# (scrapes 3833 / 3839 / 3856 / 4269). It used to leave all four blank.
check("MetLife: no deductible card (Annual read) but a row says Deductible Applies : Yes → 0 / 0 met (BPO 12/15)",
      [field(r_ml3, n) for n in ("insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible",
                                 "benefitsInfo.individualMetAmount", "benefitsInfo.familyMetAmount")],
      ["0", "0", "0", "0"])
check("ortho not covered → max 0 as before; no Payment Timing",
      [field(r_ml3, "benefitsInfo.orthoMaximumAmount"),
       [q for q in r_ml3["questions"] if q["question"] == "OrthoPaymentTiming"]], ["0", []])
ml4 = _c25.deepcopy(ML)
ml4["metlife_data"]["financials"]["annual_max"] = dict(_NO_CARD, description="")
check("Maximums not read at all → deductibles not guessed as 0",
      field(build_prefill(ml4, "In"), "insuranceDetails.individualDeductible"), None)
# BPO 12/07 (AI Extension Findings, appointment 347873): "no used amount for
# Deductibles, AI left blank instead of 0". No deductible in network, one out of
# network (scrapes 942 / 1404); the cards were read for In-Network and show none.
ml_oon_ded = _c25.deepcopy(ML)
for row in ml_oon_ded["metlife_data"]["covered_services"]:
    row["out_of_network"] = row["out_of_network"].replace(": No", ": Yes")
r_oon_ded = build_prefill(ml_oon_ded, "In")
check("MetLife: no deductible in network (one out of network), In-Network cards → 0 / 0 met",
      [field(r_oon_ded, n) for n in ("insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible",
                                     "benefitsInfo.individualMetAmount", "benefitsInfo.familyMetAmount")],
      ["0", "0", "0", "0"])
ml_oon_ded["metlife_data"]["financials_network"] = "Out-of-Network"
check("MetLife: the same rows on Out-of-Network cards showing no deductible → 0 too (cards decide, 12/15)",
      field(build_prefill(ml_oon_ded, "In"), "insuranceDetails.individualDeductible"), "0")
del ml_oon_ded["metlife_data"]["financials_network"]
check("MetLife: cards' network not recorded → 0 too (cards decide, 12/15)",
      field(build_prefill(ml_oon_ded, "In"), "insuranceDetails.individualDeductible"), "0")
ml_ded_card = _c25.deepcopy(ML)
ml_ded_card["metlife_data"]["financials"]["deductible_ind"] = {
    "total": "$ 50.00 total", "used": "$ 0.00 paid to date", "remaining": "$ 50.00 remaining"}
check("MetLife: an Individual deductible card is read as stated, not as no deductible",
      [field(build_prefill(ml_ded_card, "In"), n) for n in
       ("insuranceDetails.individualDeductible", "benefitsInfo.individualMetAmount")], ["50", "0"])

# Cleanings and Periodontal Maintenance "This plan combines … The combined limit
# is N" shares D1110 / D4910 History (each code's History is every date either
# carries) only when N is above 0. User 12/11 (appointments 368242 / 368892):
# "As per website D1110 & D4910 does not share frequency, however AI Extension
# updated history for D4910 from D1110 … If value is 0 then it doesn't share
# frequency but if it more than 0 then it is". That reverses BPO 12/10
# (appointment 379509, which shared at 0) and matches the audit's 11/20 rule.
# D5899 "We cannot currently provide coverage information …" is NC (12/07).
ml5 = _c25.deepcopy(ML)
ml5["metlife_data"]["provisions"].append({"rule": "Cleanings and Periodontal Maintenance", "value":
    "This plan combines the frequency limitation for cleanings and periodontal maintenance visits. "
    "The combined limit is 0"})
ml5["benefit_coverage"]["procedures"] += [
    dict(_ml_proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "100%"), late_date_of_service="11/19/26"),
    _ml_proc("D5899", "We cannot currently provide coverage information on the details shared.", "N/A", "")]
r_ml5 = build_prefill(ml5, "In")
check("MetLife: combined limit 0 → D1110 / D4910 don't share: D4910 keeps its own NH (user 12/11)",
      [cell(r_ml5, "D1110", "history"), cell(r_ml5, "D4910", "history")], ["11/19/2026", "NH"])
ml5r = _c25.deepcopy(ml5)
_ml5r = {p["procedure_code"]: p for p in ml5r["benefit_coverage"]["procedures"]}
_ml5r["D1110"]["late_date_of_service"] = "—"
_ml5r["D4910"]["late_date_of_service"] = "03/02/26"
check("MetLife: combined limit 0 → D4910's date stays off D1110 (user 12/11)",
      [cell(build_prefill(ml5r, "In"), c, "history") for c in ("D1110", "D4910")], ["NH", "03/02/2026"])
check("MetLife: 'cannot currently provide coverage information' → D5899 NC / 0 (BPO 12/07)",
      [cell(r_ml5, "D5899", "percentage"), cell(r_ml5, "D5899", "frequency")], ["0", "NC"])
check("MetLife: a stated *NOT COVERED is still 0 / NC",
      [cell(r_ml5, "D9944", "percentage"), cell(r_ml5, "D9944", "frequency")], ["0", "NC"])
ml5b = _c25.deepcopy(ml5)
ml5b["metlife_data"]["provisions"][-1]["value"] = ml5b["metlife_data"]["provisions"][-1]["value"].replace(
    "limit is 0", "limit is 4")
r_ml5b = build_prefill(ml5b, "In")
check("MetLife: combined limit 4 → D1110 / D4910 share: D4910 History is D1110's date (BPO 12/07)",
      [cell(r_ml5b, "D1110", "history"), cell(r_ml5b, "D4910", "history")], ["11/19/2026", "11/19/2026"])
ml5br = _c25.deepcopy(ml5b)
_ml5br = {p["procedure_code"]: p for p in ml5br["benefit_coverage"]["procedures"]}
_ml5br["D1110"]["late_date_of_service"] = "—"
_ml5br["D4910"]["late_date_of_service"] = "03/02/26"
check("MetLife: combined limit 4 → shared both ways: D4910's date fills D1110's blank History",
      [cell(build_prefill(ml5br, "In"), c, "history") for c in ("D1110", "D4910")], ["03/02/2026", "03/02/2026"])
# A not-covered D4910 takes no date from the Fill Form's own share. The audit's
# share (_portal_for_sheet, above 0) still stamps it afterwards, as on master
# before 12/11: open, the old check ran at limit 0 and never reached it.
from sabrina.smile_partners.carriers.metlife.prefill import prefill_export as _ml_prefill_export   # noqa: E402
ml5nc = _c25.deepcopy(ml5b)
next(p for p in ml5nc["benefit_coverage"]["procedures"] if p["procedure_code"] == "D4910").update(
    frequency_limit="*NOT COVERED", benefit_level="N/A")
check("MetLife: the Fill Form's share gives a not-covered D4910 no date (no frequency to share)",
      next(p["late_date_of_service"] for p in _ml_prefill_export(ml5nc)["benefit_coverage"]["procedures"]
           if p["procedure_code"] == "D4910"),
      next(p["late_date_of_service"] for p in ml5nc["benefit_coverage"]["procedures"]
           if p["procedure_code"] == "D4910"))
ml5x = _c25.deepcopy(ml5b)
ml5x["metlife_data"]["provisions"][-1]["value"] = "This plan does not combine the frequency limitation …"
check("MetLife: 'does not combine' → each code keeps its own History",
      cell(build_prefill(ml5x, "In"), "D4910", "history"), "NH")
ml5n = _c25.deepcopy(ml5b)
ml5n["metlife_data"]["provisions"][-1]["value"] = (
    "This plan combines the frequency limitation for cleanings and periodontal maintenance visits.")
check("MetLife: combines but no limit stated → each code keeps its own History",
      cell(build_prefill(ml5n, "In"), "D4910", "history"), "NH")
check("MetLife: shared history leaves each code's own Frequency",
      [cell(r_ml5b, "D1110", "frequency"), cell(r_ml5b, "D4910", "frequency")],
      [cell(r_ml5, "D1110", "frequency"), cell(r_ml5, "D4910", "frequency")])
ml6 = _c25.deepcopy(ml5b)
ml6["metlife_data"]["provisions"] = ml6["metlife_data"]["provisions"][:3]
check("MetLife: no combined provision → each code keeps its own history",
      cell(build_prefill(ml6, "In"), "D4910", "history"), "NH")
from sabrina.smile_partners.carriers.metlife.portal import _portal_for_sheet as _ml_sheet   # noqa: E402
_audit = {p["procedure_code"]: p for p in _ml_sheet(ml5, {})["benefit_coverage"]["procedures"]}
check("MetLife audit unchanged: limit 0 not shared, D5899 read as Not Covered",
      (_audit["D4910"]["late_date_of_service"], _audit["D5899"]["frequency_limit"]), ("—", "Not Covered"))

# BPO 12/10: "limited oral exams share frequency with comprehensive oral exams"
# (D0140's footnote) shares D0140 / D0150 History; one plan shape dates D0150
# only (scrapes 2186, 2414: D0140 was NH beside D0150 06/26/26).
_EXAM_FN = "* Problem focused/limited oral exams {}share frequency with comprehensive oral exams."
ml_ex = _c25.deepcopy(ML)
ml_ex["benefit_coverage"]["procedures"] += [
    dict(_ml_proc("D0150", "1 in 6 months", "100%"), late_date_of_service="06/26/26"),
    dict(_ml_proc("D0140", "1 in 6 months", "100%"), footnote=_EXAM_FN.format(""))]
r_ex = build_prefill(ml_ex, "In")
check("MetLife: D0140 footnote 'share frequency' → D0140 History is D0150's date (BPO 12/10)",
      [cell(r_ex, "D0140", "history"), cell(r_ex, "D0150", "history")], ["06/26/2026", "06/26/2026"])
check("MetLife: an exam code the plan doesn't say shares keeps its own History (D0120)",
      cell(r_ex, "D0120", "history"), "NH")
ml_ex["benefit_coverage"]["procedures"][-1]["footnote"] = _EXAM_FN.format("do not ")
check("MetLife: footnote 'do not share frequency' → D0140 keeps its own History",
      cell(build_prefill(ml_ex, "In"), "D0140", "history"), "NH")
_audit_ex = {p["procedure_code"]: p for p in _ml_sheet(ml_ex, {})["benefit_coverage"]["procedures"]}
check("MetLife audit: exam footnote not read (Fill Form only)", _audit_ex["D0140"]["late_date_of_service"], "—")

# BPO 12/10 (appointment 368492): "no Ortho coverage, AI missed to update Zero
# for percentage". The crawl ran with no provider selected (scrapes 2679–2711):
# no procedures came back, so Ortho Coverage had no D8080 row. The plan's own
# "Orthodontics is not covered under this plan" fills 0 / Age 0 / D8090 0.
ml_on = _c25.deepcopy(ML)
ml_on["metlife_data"]["provisions"][1]["value"] = (
    "Orthodontics is not covered under this plan Percentage considered at initial ortho placement: 0%")
ml_on["benefit_coverage"]["procedures"] = []
r_on = build_prefill(ml_on, "In")
check("MetLife: ortho not covered, no ortho rows returned → Ortho Coverage 0, Age 0, D8090 0",
      [cell(r_on, "D8080", "percentage"), cell(r_on, "D8080", "ageLimit"), cell(r_on, "D8090", "percentage")],
      ["0", "0", "0"])
check("MetLife: ...and only the ortho rows are made up (nothing else on the grid)",
      sorted({g["code"] for g in r_on["grid"]}), ["D8080", "D8090"])
ml_oc = _c25.deepcopy(ML)
ml_oc["benefit_coverage"]["procedures"] = []
check("MetLife: ortho covered, no ortho rows returned → Ortho Coverage left blank",
      cell(build_prefill(ml_oc, "In"), "D8080", "percentage"), None)

# User 12/09 (BPO appointment 360592): "whenever the percentage is 0% frequency
# should be NC". MetLife's 0% rows state frequency "NA" (D6010, D6057, D6058,
# D5995, D5899), which read as No Frequency. Every Smile carrier.
ml7 = _c25.deepcopy(ML)
ml7["benefit_coverage"]["procedures"] += [
    dict(_ml_proc(c, "NA", "0%", "0-0"), patient_responsibility="100%")
    for c in ("D5899", "D6010", "D6057", "D6058", "D5995")]
ml7["benefit_coverage"]["procedures"] += [
    dict(_ml_proc("D1351", "1 TIME IN 36 MONTHS", "0%", "0-15"), patient_responsibility="100%"),
    _ml_proc("D2740", "1 TIME IN 60 MONTHS", "50%")]
r_ml7 = build_prefill(ml7, "In")
check("0% with frequency NA → NC (user 12/09, appointment 360592)",
      [(cell(r_ml7, c, "percentage"), cell(r_ml7, c, "frequency"))
       for c in ("D5899", "D6010", "D6057", "D6058", "D5995")], [("0", "NC")] * 5)
check("0% with a stated frequency → NC too, and its age cell 0 (Not Covered)",
      [cell(r_ml7, "D1351", "frequency"), cell(r_ml7, "D1351", "ageLimit")], ["NC", "0"])
check("a covered code keeps its frequency", cell(r_ml7, "D2740", "frequency"), "1X60Months")
check("one frequency cell per 0% code",
      sum(1 for g in r_ml7["grid"] if g["code"] == "D6010" and g["column"] == "frequency"), 1)

# BPO 12/09 (MetLife): "1 per quadrant in any 60 month period" and "1 sealant per
# permanent 1st & 2nd non-restored molars in 60 months" were left blank.
ml8 = _c25.deepcopy(ML)
ml8["benefit_coverage"]["procedures"] += [
    _ml_proc("D4341", "1 per quadrant in any 60 month period"),
    _ml_proc("D4260", "1 per quadrant in any 60 month period", "50%"),
    _ml_proc("D1351", "1 sealant per permanent 1st & 2nd non-restored molars in 60 months"),
    _ml_proc("D2950", "1 per tooth in 10 calendar years", "50%"),
    _ml_proc("D1510", "1 per lifetime per area")]
r_ml8 = build_prefill(ml8, "In")
check("MetLife: a limit per quadrant / tooth / sealant reads its span (BPO 12/09)",
      [cell(r_ml8, c, "frequency") for c in ("D4341", "D1351", "D2950")],
      ["1X60Months", "1X60Months", "1X10Years"])
check("MetLife: per lifetime per area still 1XLifetime", cell(r_ml8, "D1510", "frequency"), "1XLifetime")
from sabrina.smile_partners.carriers.metlife.prefill import form_frequency as _mlff   # noqa: E402
check("MetLife: a wording with no 'in N months/years' is left to the shared reading",
      [_mlff("2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1 PER 1 PERIOD FOR ADULTS"),
       _mlff("1 per quadrant per lifetime"), _mlff("No Frequency Limit")], [None, None, None])

# BPO 11/30 (out-of-network 324069 / 326698 / 325271): the scrape read every
# Maximums card as N/A, and the Fill Form still wrote 0 met for both deductibles.
r_ml4 = build_prefill(ml4, "In")
check("MetLife: deductible cards not read → amounts met left blank, not 0",
      [field(r_ml4, "benefitsInfo.individualMetAmount"), field(r_ml4, "benefitsInfo.familyMetAmount")],
      [None, None])
check("MetLife: a plan with no deductible still reads 0 met",
      [field(r_ml, "benefitsInfo.individualMetAmount"), field(r_ml, "benefitsInfo.familyMetAmount")],
      ["0", "0"])
check("MetLife: a deductible card that was read keeps its amount met",
      field(r_ml2, "benefitsInfo.individualMetAmount"), "0")

# User, 12/02: a plan with no annual maximum fills Yearly Max 99999. Known by
# the Annual card being absent (N/A) while another card on the tab was read
# (scrapes 546 / 676: deductible $50, ortho $3,000).
ml7 = _c25.deepcopy(ML)
ml7["metlife_data"]["financials"]["annual_max"] = dict(_NO_CARD, description="")
ml7["metlife_data"]["financials"]["deductible_ind"] = {
    "total": "$ 50.00 total", "used": "$ 0.00 used to date", "remaining": "$ 50.00 remaining"}
check("MetLife: no annual maximum, other cards read → Yearly Max 99999",
      field(build_prefill(ml7, "In"), "insuranceDetails.yearlyMaxAmount"), "99999")
check("MetLife: every card N/A (tab not loaded; the 0.0 Lifetime stand-in is no card) → Yearly Max blank",
      field(r_ml4, "insuranceDetails.yearlyMaxAmount"), None)
check("MetLife: a stated annual maximum fills as before",
      field(r_ml, "insuranceDetails.yearlyMaxAmount"), "1500")

# BPO 12/07, appointment 324361 (scrape 1789): a federal MetLife plan with no
# annual maximum and no in-network deductible (one out of network). The
# In-Network cards show only the Ortho Lifetime card ($3,000), so the $0
# deductible rule, which wanted an Annual card as proof the tab loaded, never
# ran: Met Amounts, Deductible Met? and Yearly Max Used were all left blank.
ml8 = _c25.deepcopy(ML)
ml8["metlife_data"]["financials"]["annual_max"] = dict(_NO_CARD, description="")
ml8["metlife_data"]["financials"]["ortho_lifetime"] = {
    "category": "Orthodontics", "total": "$ 3000.00 total", "used": "$ 0.00 used to date",
    "remaining": "$ 3000.00 remaining"}
for row in ml8["metlife_data"]["covered_services"]:
    row["out_of_network"] = row["out_of_network"].replace(": No", ": Yes")
r_ml8 = build_prefill(ml8, "In")
check("MetLife 324361: no annual max, only the Ortho card read → deductibles 0, met 0",
      [field(r_ml8, n) for n in ("insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible",
                                 "benefitsInfo.individualMetAmount", "benefitsInfo.familyMetAmount")],
      ["0", "0", "0", "0"])
check("MetLife 324361: $0 deductibles → Individual / Family Deductible Met? Yes (user 12/07)",
      [field(r_ml8, "benefitsInfo.individualDeductibleMet"), field(r_ml8, "benefitsInfo.familyDeductibleMet")],
      ["Yes", "Yes"])
check("MetLife 324361: Yearly Max 99999 with Yearly Max Used 0",
      [field(r_ml8, "insuranceDetails.yearlyMaxAmount"), field(r_ml8, "benefitsInfo.yearlyMaxUsed")],
      ["99999", "0"])
check("MetLife: every card N/A → deductibles, Deductible Met? and Yearly Max Used stay blank",
      [field(r_ml4, n) for n in ("insuranceDetails.individualDeductible", "benefitsInfo.individualDeductibleMet",
                                 "benefitsInfo.yearlyMaxUsed")], [None, None, None])
ml8b = _c25.deepcopy(ml8)
ml8b["metlife_data"]["financials_network"] = "Out-of-Network"
check("MetLife 324361 shape on Out-of-Network cards showing no deductible → 0 too (cards decide, 12/15)",
      field(build_prefill(ml8b, "In"), "insuranceDetails.individualDeductible"), "0")
ml9 = _c25.deepcopy(ML)
ml9["metlife_data"]["financials"]["annual_max"]["remaining"] = "$ 1200.00 remaining"
check("MetLife: a stated annual maximum keeps the portal's used amount (max − remaining)",
      [field(build_prefill(ml9, "In"), n) for n in ("insuranceDetails.yearlyMaxAmount", "benefitsInfo.yearlyMaxUsed")],
      ["1500", "300"])
check("MetLife: $50 deductible, $0 met → Deductible Met? No, as before",
      field(r_ml2, "benefitsInfo.individualDeductibleMet"), "No")

# Shared rule, every Smile carrier (user 12/07): a $0 deductible is met.
from sabrina.smile_partners.prefill import _met_flags   # noqa: E402
check("Deductible Met?: $0 deductible → Yes whatever the amount met; met ≥ deductible → Yes",
      [(f["name"].split(".")[1], f["value"]) for f in _met_flags(
          {"indiv_ded": "0", "family_ded": "150.00", "family_ded_paid": "150"})],
      [("individualDeductibleMet", "Yes"), ("familyDeductibleMet", "Yes")])
check("Deductible Met?: deductible not read, or amount met not read → blank",
      _met_flags({"indiv_ded_paid": "0", "family_ded": "50"}), [])

print("── GUARDIAN: BPO QA 11/30 ──")
# A made-up Guardian export (no real patient) in the shape content_guardian.js
# sends. BPO QA 11/30: Relation to Insured and Calendar/Fiscal not filled;
# "No Frequency" where Guardian gives no frequency (should be "Frequency not
# available"); and an answer with no benefits in it filled 33 fields.


def _gd_row(service, in_pct, messages=()):
    return {"service": service, "category": None, "message": list(messages), "last_visit_date": None,
            "ehb_plan_indicator": "N",
            "coinsurance": [{"network": "DG Preferred", "amount": in_pct},
                            {"network": "Out-Network", "amount": in_pct}] if in_pct else []}


def _gd_rec(code, covered, service, frequency, pct="", messages=(), status="Derived from Guardian Plan Options"):
    return {"code": code, "covered": covered, "coverage_status": {True: "Covered", False: "Not Covered"}.get(
                covered, "Not Determined"),
            "dental_service": service, "frequency": frequency, "age_limit": None, "age_eligible": None,
            "last_visit_date": None, "message": list(messages), "lookup_status": status,
            "coinsurance": [{"network": "DG Preferred", "amount": pct},
                            {"network": "Out-Network", "amount": pct}] if pct else []}


_GD_XRAY = ["Intraoral periapical and occlusal x-rays (D0220, D0230, D0240) are covered up to a maximum "
            "allowable amount of a full mouth series of x-rays (D0210)."]
_GD_PALL = ["Palliative (emergency) treatment (D9110) is covered with no frequency limitation."]
GD = {
    "source": "Guardian", "scraped_at": "2026-11-30T18:00:00.000Z", "patient_name": "TEST SPOUSE",
    "relation_to_member": "W",
    "plan_information": {"benefit_period": "January 01 - December 31", "date_of_birth": "02/03/1972",
                         "dependent_age_limit": "26", "orthodontics_age_limit": "99",
                         "group_name": "TEST CO", "group_number": "00012345",
                         "plan_type": "Dentalguard Preferred", "missing_tooth_exclusion_applies": False},
    "effective_dates_of_coverage": [
        {"service_category": c, "effective_date": "01/01/25", "in_network_deductible_waived": w,
         "out_network_deductible_waived": w} for c, w in (("Preventive", "Y"), ("Basic", "N"), ("Major", "N"))],
    "deductibles": [
        {"coverage": "Individual Dental", "network": "DG Preferred", "deductible": "$50.00",
         "met_to_date": "$0.00", "remaining_deductible": "$50.00"}],
    "plan_allowance": [
        {"coverage": "Dental", "network": "DG Preferred", "yearly_plan_limit": "$2000.00",
         "year_met_to_date": "$623.00", "remaining_individual_maximum": "$1377.00"}],
    "plan_options": [
        _gd_row("Exams/Oral Evaluations", "100%"), _gd_row("X-Rays", "100%", _GD_XRAY),
        _gd_row("Palliative Emergency Treatment", "100%", _GD_PALL),
        _gd_row("Repair/Reline/Rebase", "50%"), _gd_row("Other Basic", None, ["(D4381) is not covered."]),
    ],
    "procedure_codes": [
        _gd_rec("D0120", True, "Exams/Oral Evaluations", "twice in any 12 consecutive month period", "100%"),
        _gd_rec("D0140", True, "Exams/Oral Evaluations", "Frequency not available", "100%"),
        _gd_rec("D0220", True, "X-Rays", "Frequency not available", "100%", _GD_XRAY),
        _gd_rec("D9110", True, "Palliative Emergency Treatment", "Frequency not available", "100%", _GD_PALL),
        _gd_rec("D2980", True, "Repair/Reline/Rebase", "Frequency not available", "50%",
                status="Guardian CDT code search"),
        _gd_rec("D4381", False, "Other Basic", "Frequency not available"),
        _gd_rec("D5899", None, None, "Frequency not available", status="No matching Guardian Plan Options row"),
    ],
}
r_gd = build_prefill(GD, "In")
check("Guardian export read by the Guardian folder", r_gd["carrier"], "guardian")
check("Guardian: relation W → Spouse, January benefit period → Calendar",
      [field(r_gd, "demographic.relationToInsured"), field(r_gd, "insuranceDetails.calendarorfiscal")],
      ["Spouse", "Calendar"])
from sabrina.smile_partners.carriers.guardian.prefill import _relation as _gd_relation   # noqa: E402
check("Guardian: relation codes and words",
      [_gd_relation(v) for v in ("M", "W", "H", "Husband", "Son", "D", "S", "")],
      ["Self", "Spouse", "Spouse", "Spouse", "Dependent", "Dependent", None, None])
gd_fy = _c25.deepcopy(GD)
gd_fy["plan_information"]["benefit_period"] = "July 01 - June 30"
check("Guardian: a benefit period starting in July → Fiscal",
      field(build_prefill(gd_fy, "In"), "insuranceDetails.calendarorfiscal"), "Fiscal")
check("Guardian: a stated frequency is kept", cell(r_gd, "D0120", "frequency"), "2X12Months")
check("Guardian: no frequency stated → Frequency not available (was blank, or No Frequency)",
      [cell(r_gd, c, "frequency") for c in ("D0140", "D0220", "D2980")],
      ["Frequency not available"] * 3)
check("Guardian: 'with no frequency limitation' stays No Frequency",
      cell(r_gd, "D9110", "frequency"), "No Frequency")
check("Guardian: Not Covered stays NC; a code Guardian did not answer stays blank",
      [cell(r_gd, "D4381", "frequency"), cell(r_gd, "D5899", "frequency"), cell(r_gd, "D5899", "percentage")],
      ["NC", None, None])
check("Guardian: one Frequency cell per code",
      sum(1 for g in r_gd["grid"] if g["code"] == "D2980" and g["column"] == "frequency"), 1)
from sabrina.smile_partners.portals.guardian import _normalize_guardian_portal as _gd_norm   # noqa: E402
_gd_audit = {p["procedure_code"]: p["frequency_limit"] for p in _gd_norm(GD)["benefit_coverage"]["procedures"]
             if p["procedure_code"] in ("D0140", "D0220", "D2980")}
check("Guardian audit unchanged: D0220 / D2980 No Frequency, D0140 unstated",
      _gd_audit, {"D0140": "", "D0220": "No Frequency", "D2980": "No Frequency"})
gd_empty = _c25.deepcopy(GD)
for _row_ in gd_empty["plan_options"]:
    _row_["coinsurance"], _row_["message"] = [], []
try:
    build_prefill(gd_empty, "In")
    _gd_refusal = ""
except ValueError as _e:
    _gd_refusal = str(_e)
check("Guardian: an answer with no percentage on any Plan Options row is refused",
      "came without its benefits" in _gd_refusal, True)
check("…and the scrape can still be matched to its patient", member_key(gd_empty)[1], "02/03/1972")

# BPO 12/02 (Leslie Johnson's fill): Ortho Maximum Covered was left blank.
# Guardian's Plan Allowance "Orthodontic" row: lifetime limit → Lifetime.
check("Guardian: no Orthodontic allowance → Ortho Maximum Covered blank",
      field(r_gd, "benefitsInfo.orthoMaximumCovered"), None)
gd_ortho = _c25.deepcopy(GD)
gd_ortho["plan_options"].append(_gd_row("Orthodontics", "50%"))
gd_ortho["plan_allowance"].append(
    {"coverage": "Orthodontic", "network": "DG Preferred", "yearly_plan_limit": "$2000.00",
     "year_met_to_date": "N/A", "lifetime_plan_limit": "$2000.00", "lifetime_met_to_date": "$0.00",
     "remaining_lifetime_maximum": "$2000.00"})
check("Guardian: Orthodontic lifetime limit → Ortho Maximum Covered Lifetime (with the $ maximum)",
      [field(build_prefill(gd_ortho, "In"), "benefitsInfo.orthoMaximumCovered"),
       field(build_prefill(gd_ortho, "In"), "benefitsInfo.orthoMaximumAmount")], ["Lifetime", "2000"])
gd_ortho_yr = _c25.deepcopy(gd_ortho)
gd_ortho_yr["plan_allowance"][-1].update(lifetime_plan_limit="N/A", lifetime_met_to_date="N/A",
                                         remaining_lifetime_maximum=None, yearly_plan_limit="$1000.00")
check("Guardian: no lifetime orthodontic amount → no maximum, Covered blank",
      [field(build_prefill(gd_ortho_yr, "In"), "benefitsInfo.orthoMaximumAmount"),
       field(build_prefill(gd_ortho_yr, "In"), "benefitsInfo.orthoMaximumCovered")], [None, None])
gd_ortho_nc = _c25.deepcopy(gd_ortho)
gd_ortho_nc["plan_options"][-1] = _gd_row("Orthodontics", None, ["Not Covered"])
check("Guardian: orthodontics Not Covered → Ortho Maximum Covered blank",
      field(build_prefill(gd_ortho_nc, "In"), "benefitsInfo.orthoMaximumCovered"), None)

print("── STAR DENTAL: ITS OWN FILL FORM (ClientID 19, 11/26) ──")
# sabrina/star_dental/prefill.py: Star's own copy, run on Star's carrier
# readers, with the rows of Star's Insurance Plan Breakdown.
from sabrina.star_dental.prefill import build_prefill as star_prefill   # noqa: E402
from sabrina.star_dental.prefill import scrape_network as star_network  # noqa: E402
from sabrina.star_dental import prefill as star_pf                       # noqa: E402
r_star = star_prefill(EXPORT, "In")
check("Star: plan amounts under Sabrina's usual names",
      [field(r_star, "insuranceDetails.yearlyMaxAmount"), field(r_star, "benefitsInfo.orthoMaximumAmount")],
      ["1500", "2500"])
check("Star: Preventive / Basic / Major % (on the form, not in Star's audit list)",
      [field(r_star, f"insuranceDetails.{k}") for k in ("preventive", "basic", "major")], ["100", "80", "50"])
check("Star: its own question names",
      sorted(q["question"] for q in r_star["questions"]),
      ["Aremajorpaidatpreporseatdate?", "DoesMissingToothClauseApply?"])
check("Star: Ortho Maximum Covered is a form field, not a grid question (11/30)",
      field(r_star, "benefitsInfo.orthoMaximumCovered"), "Lifetime")
check("Star: Seat Date in Star's words (Seat)",
      next(q["value"] for q in r_star["questions"] if q["question"] == "Aremajorpaidatpreporseatdate?"), "Seat")
check("Star: Orthodontics' Dependent Age Limit? is D8080's age, not the plan's 26 (Aetna, 12/23)",
      cell(r_star, "DependentAgeLimit?", "ageLimit"), None)
check("Star: no Quads column (Smile's D4341 quads)", cell(r_star, "D4341", "quads"), None)
check("Star: bitewings row also tried by its label",
      next(g.get("aliases") for g in r_star["grid"] if g["code"] == "D0274"),
      ["Xray_Bitewings", "Diagnostic:XraysBitewings"])
# The live form's row labels (BPO's check against the All Clients Excel, 30-Nov-2026).
check("Star: rows labelled without 'D' + code (Xray_Bitewings, Implant Crown 6104, Implant 6190)",
      [star_pf._form_labels({"code": c}) for c in ("D0274", "D6104", "D6190")],
      [["*D0274", "Xray_Bitewings*"], ["*D6104", "*6104"], ["*D6190", "*6190"]])
check("Star: insurance phone offered as a hint", r_star["hints"].get("Insurance phone"), "8004517715")
r_star_cg = star_prefill(cg_total, "")
check("Star Cigna: network from the scrape",
      (r_star_cg["carrier"], r_star_cg["network"], r_star_cg["network_from_scrape"]), ("cigna", "In", True))
check("Star Cigna: SRP Quads per day? left blank (BPO 12/18)",
      next((q["value"] for q in r_star_cg["questions"] if q["question"] == "SRPQuadsperday?"), None), None)
check("Star Delta Dental: network from the pop-up pick",
      [star_network(_dd(s)) for s in ("ppo", "premier", "oon", "")], ["In", "In", "Out", None])
check("Star Toolkit: network from the export",
      [star_network(_tk(c, n)) for c, n in (("ppo", "PPO Dentist"), ("oon", "Nonparticipating Dentist"),
                                            (None, "PPO Dentist"))], ["In", "Out", None])
r_star_tk = star_prefill(_tk("ppo", "PPO Dentist"), "")
check("Star ortho: the Coverage row and Orthodontics Child D8080 both get the ortho %",
      sorted((g["code"], g["value"]) for g in r_star_tk["grid"]
             if g["code"] in ("Coverage", "D8080") and g["column"] == "percentage"),
      [("Coverage", "0"), ("D8080", "0")])
print("── STAR DENTAL: TOOLKIT FORM-ONLY CELLS (11/30) ──")
# Star's Toolkit had no form_only: these cells stayed blank on Star's form.
_tk_pp = _tk("ppo", "PPO Dentist")
_tk_pp["more_information"] = {"client_benefit_information": {"display_fields": {
    "product": "Delta Dental PPO (Point-of-Service) *"}}}
r_star_pp = star_prefill(_tk_pp, "")
_tk_trio = lambda r: [field(r, n) for n in ("insuranceDetails.planType", "insuranceDetails.calendarorfiscal",
                                            "benefitsInfo.orthoMaximumCovered")]
check("Star Toolkit: Plan Type, Calendar/Fiscal, Ortho Maximum Covered as Smile's form gets them",
      _tk_trio(r_star_pp), _tk_trio(build_prefill(_tk_pp, "")))
check("Star Toolkit: PPO product → Plan Type PPO; Calendar Year → Calendar",
      _tk_trio(r_star_pp)[:2], ["PPO", "Calendar"])
check("Star Toolkit: no Ortho Payment Timing question (Star's form has no such row)",
      [q for q in r_star_pp["questions"] if q["question"] == "OrthoPaymentTiming"], [])
check("Star Toolkit: plan year Day from the benefit period's start (01/01 → 1)",
      field(r_star_pp, "insuranceDetails.planDay"), "1")
check("Star Toolkit: Family Preventative / Diagnostic? from the one deductible's exemptions",
      [field(r_star_pp, f"insuranceDetails.familyDeductibleApplies{k}") for k in ("Prev", "Diag")],
      [field(r_star_pp, f"insuranceDetails.individualDeductibleApplies{k}") for k in ("Prev", "Diag")])
check("Star Toolkit: Family Preventative? answered (not blank)",
      field(r_star_pp, "insuranceDetails.familyDeductibleAppliesPrev"), "No")


def _tk_rel(rel):
    export = _tk("ppo", "PPO Dentist")
    export["member_details"] = {"selectedMember": {"relationship": rel, "selected": True}}
    return field(star_prefill(export, ""), "demographic.relationToInsured")


# Since 12/17 (BPO, every Star carrier): Self / Spouse only; a child is left blank.
check("Star Toolkit: Relation to Insured Self / Spouse only (a child is left blank, 12/17)",
      [_tk_rel(r) for r in ("Subscriber", "Spouse", "Dependent", "Child", "", None)],
      ["Self", "Spouse", None, None, None, None])
check("Smile Toolkit is not given Star's Day / family fields",
      [field(build_prefill(_tk_pp, ""), n) for n in
       ("insuranceDetails.planDay", "insuranceDetails.familyDeductibleAppliesPrev")], [None, None])


def _tk_rel_smile(rel):
    export = _tk("ppo", "PPO Dentist")
    export["member_details"] = {"selectedMember": {"relationship": rel, "selected": True}}
    return field(build_prefill(export, ""), "demographic.relationToInsured")


# 12/08 (AI Extension Findings): Smile's Toolkit fill sets Relation to Insured
# too, as the website says it (Dependent stays Dependent, a child is Child).
check("Smile Toolkit: Relation to Insured (Self / Spouse / Dependent / Child)",
      [_tk_rel_smile(r) for r in ("Subscriber", "Spouse", "Dependent", "Child", "", None)],
      ["Self", "Spouse", "Dependent", "Child", None, None])

# BPO data check 11/30 (Janice Dempster, Star's form): D1351's Age Limit stayed
# blank — the Toolkit words it "to age 16", which the reader did not know.
_tk_seal = _tk("ppo", "PPO Dentist")
_tk_seal["coverages"]["procedure_code_search"]["results"].append(_ns["_tk_result"](
    "D1351", "100%", ["Sealants are payable for permanent molars to age 16. Sealants are payable "
                      "once per tooth per three-year period."], category="Sealants"))
_seal_age = lambda r: next((g["value"] for g in r["grid"]
                            if g["code"] == "D1351" and g["column"] == "ageLimit"), None)
check("Star Toolkit: D1351 'to age 16' → Age Limit 16", _seal_age(star_prefill(_tk_seal, "")), "16")
check("Star Toolkit: 'age 18 and under' still reads 18 (D1206)",
      next((g["value"] for g in star_prefill(_tk("ppo", "PPO Dentist") | {"coverages": {
          "coverage_rows": [], "procedure_code_search": {"results": [_ns["_tk_result"](
              "D1206", "100%", ["Fluoride treatments are payable twice per calendar year for age 18 "
                                "and under."], category="Fluoride")]}}}, "")["grid"]
            if g["code"] == "D1206" and g["column"] == "ageLimit"), None), "18")

print("── STAR DENTAL: CIGNA DATA CHECK 11/30 ──")
# Tyler Wright on Star's form: Plan Type, Calendar/Fiscal, Day, Family
# Preventative / Diagnostic?, Ortho Maximum Covered and the share questions
# stayed blank; Dependent Age Limit? was given the plan's 26 for the ortho age.
st_cg = _c25.deepcopy(cg_total)
st_cg["plan_details"]["plan_renews"] = "Every Calendar Year"
st_cg["financials"]["deductible_records"] = [
    {"desc": f"{who} Calendar Year Deductible", "amount": amt, "met": "$50.00", "covers": covers,
     "classCode": "2,3", "classDesc": "Basic Restorative,Major Restorative",
     "networkName": "TOTAL", "networkId": "P0010"}
    for who, covers, amt in (("Individual", "IND", "$50.00"), ("Family", "FAM", "$150.00"))]
st_cg["financials"]["maximum_records"].append(
    {"desc": "Individual Lifetime Maximum", "amount": "$2,000.00", "met": "$0.00", "covers": "IND",
     "planPeriodCode": "LFT", "classCode": "4", "classDesc": "Orthodontics",
     "networkName": "TOTAL", "networkId": "P0010"})
st_cg["age_limits"] = [{"network": "TOTAL", "type": "Dependent Age Limitation **", "age": "26"},
                       {"network": "TOTAL", "type": "Ortho Age Limitation **", "age": "19"}]


def _grouped(code, group):
    result = _ns["_cigna_proc"](code, True, "0%", "Twice Per Calendar Year")
    result["api_details"] = {"procedure_group": group}
    return result


st_cg["procedures"]["results"] = [r for r in st_cg["procedures"]["results"] if r["procedure_code"] != "D0120"] + [
    _grouped("D0120", ["D0150", "D0140", "D0120"]), _grouped("D0140", ["D0150", "D0140", "D0120"]),
    _grouped("D0210", ["D0330", "D0210"]), _grouped("D0330", ["D0330", "D0210"]),
    _grouped("D1110", []), dict(_grouped("D4910", []), alternate_benefit=True)]
_qv = lambda r, name: next((q["value"] for q in r["questions"] if q["question"] == name), None)
r_st_cg = star_prefill(st_cg, "")
check("Star Cigna: Plan Type / Calendar-Fiscal / Day / Ortho Maximum Covered / Relation",
      [field(r_st_cg, n) for n in ("insuranceDetails.planType", "insuranceDetails.calendarorfiscal",
                                   "insuranceDetails.planDay", "benefitsInfo.orthoMaximumCovered",
                                   "demographic.relationToInsured")],
      ["PPO", "Calendar", "1", "Lifetime", "Self"])
check("Star Cigna: Family Preventative / Diagnostic? always 0 (user 12/22)",
      [field(r_st_cg, f"insuranceDetails.familyDeductibleApplies{k}") for k in ("Prev", "Diag")], ["0", "0"])
check("Star Cigna: share questions from Cigna's frequency groups; Prophy / Perio left blank (user 12/18)",
      [_qv(r_st_cg, q) for q in ("D0120andD0140sharefreq?", "FMXandPanosharefreq?",
                                "ProphyandPeriomaintenancesharefreq?")], ["Yes", "Yes", None])
check("Star Cigna: no frequency groups in the export → no share answers",
      [_qv(star_prefill(cg_total, ""), q) for q in ("D0120andD0140sharefreq?", "FMXandPanosharefreq?")],
      [None, None])
check("Star Cigna: Dependent Age Limit? is the ortho age (19), not the plan's 26, and only once",
      [g["value"] for g in r_st_cg["grid"] if g["code"] == "DependentAgeLimit?"], ["19"])
# Is D8090 … covered? (its Yes/No): blank since BPO 12/24 (appt 457849), was Yes / No from the ortho age.
check("Star Cigna: ortho age 19 → Subscriber Age Limit? blank, Is D8090 … blank (BPO 12/23, 12/24)",
      [cell(r_st_cg, "SubscriberAgeLimit?", "ageLimit"), cell(r_st_cg, "D8090", "covered")], [None, None])
for _age in ("None", "NAL", "99"):
    _r = star_prefill(cg_total | {"age_limits": [{"network": "TOTAL", "type": "Ortho Age Limitation **",
                                                  "age": _age}]}, "")
    check(f"Star Cigna: Ortho Age Limitation {_age!r} → Dependent 99, Subscriber 99, Is D8090 … blank (12/24)",
          [cell(_r, "DependentAgeLimit?", "ageLimit"), cell(_r, "SubscriberAgeLimit?", "ageLimit"),
           cell(_r, "D8090", "covered")], ["99", "99", None])
check("Star Cigna: no Ortho Age Limitation row → ortho age rows and D8090 question blank",
      [cell(star_prefill(cg_total | {"age_limits": []}, ""), *k)
       for k in (("DependentAgeLimit?", "ageLimit"), ("SubscriberAgeLimit?", "ageLimit"), ("D8090", "covered"))],
      [None, None, None])

print("── STAR DENTAL: CIGNA BPO 12/18 ──")
_sf = __import__("importlib").import_module("sabrina.star_dental.carriers.cigna.prefill").form_frequency
check("Star Cigna: frequencies keep Cigna's months (1X12Months, not 1X1Year); Life time → 1XLifetime",
      [_sf(t) for t in ("Once Per 12 Consecutive Months", "Once Per 24 Consecutive Months",
                        "Once Per 60 Consecutive Months", "Once Per 36 Consecutive Months",
                        "Once Per Life time", "Once Per Lifetime", "Twice Per Policy Year",
                        "Twice Per Calendar Year", "No benefits for this service")],
      ["1X12Months", "1X24Months", "1X60Months", "1X36Months", "1XLifetime", "1XLifetime", "2X1Year",
       None, None])
_cg18 = _c25.deepcopy(cg_total)
_cg18["notes"] = dict(_cg18.get("notes") or {}, predetermination_amount="200")
_cg18["procedures"]["results"] += [_ns["_cigna_proc"]("D9944", True, "50%", "Once Per Calendar Year")]
_r18 = star_prefill(_cg18, "")
check("Star Cigna: PRE-AUTHORIZE OVER from Predetermination of Benefits ($200)",
      field(_r18, "insuranceDetails.preAuthRequiredAmount"), "200")
check("Star Cigna: no predetermination in the scrape → PRE-AUTHORIZE OVER blank",
      field(r_star_cg, "insuranceDetails.preAuthRequiredAmount"), None)
check("Star Cigna: FAMILY MAX / USED 0 when Cigna lists no family maximum",
      [field(_r18, "insuranceDetails.familyMaxAmount"), field(_r18, "benefitsInfo.familyMaxUsed")], ["0", "0"])
check("Star Cigna: D9944 covered → D9944 Bruxism only? Yes", _qv(_r18, "D9944Bruxismonly?"), "Yes")
# OON 12/18 (Thomas Chen, Out-of-Network scrape): D1351 / D1206 / D1208 are
# "not covered" on the lookup (past the age limits); their % is D0120's (user
# 12/18). It used the in-network Preventive row, which an OON scrape doesn't have.
_oon = json.load(open(Path(__file__).parent / "fixtures" / "cigna_oon_star_1218.json"))
_roon = star_prefill(_oon, "Out")
check("Star Cigna OON: not-covered D1351 / D1206 / D1208 take D0120's % (100%)",
      [cell(_roon, c, "percentage") for c in ("D0120", "D1351", "D1206", "D1208")], ["100%"] * 4)
_oon80 = _c25.deepcopy(_oon)
next(r for r in _oon80["procedures"]["results"] if r["procedure_code"] == "D0120")["coinsurance_member_pct"] = "20%"
check("Star Cigna OON: D1351 / D1206 / D1208 follow D0120 (80%), not the Preventive row (100%)",
      [cell(star_prefill(_oon80, "Out"), c, "percentage") for c in ("D1351", "D1206", "D1208")], ["80%"] * 3)
check("Star Cigna OON: Family Preventative / Diagnostic always 0 (user 12/22)",
      [field(_roon, "insuranceDetails.familyDeductibleAppliesPrev"),
       field(_roon, "insuranceDetails.familyDeductibleAppliesDiag")], ["0", "0"])
check("Star Cigna OON: Preventative / Basic / Major % sent (100 / 80 / 50)",
      [field(_roon, f"insuranceDetails.{n}") for n in ("preventive", "basic", "major")], ["100", "80", "50"])
# OON 12/18 (Thomas Chen): the only family deductible covers 2,3,4,9 (Basic,
# Major, Orthodontics, Implants); it was skipped as "ortho" and both questions went blank.
_cgo = _c25.deepcopy(cg_total)
_cgo["financials"]["deductible_records"] = [
    {"desc": "Family Calendar Year Deductible", "amount": "$300.00", "met": "$100.00", "remaining": "$200.00",
     "covers": "FAM", "networkId": "P0010", "networkName": "TOTAL", "classCode": "2,3,4,9",
     "classDesc": "Basic Restorative,Major Restorative,Orthodontics,Implants"}]
_ro = star_prefill(_cgo, "")
check("Star Cigna: family deductible that also lists Orthodontics → Family Preventative / Diagnostic 0",
      [field(_ro, "insuranceDetails.familyDeductibleAppliesPrev"),
       field(_ro, "insuranceDetails.familyDeductibleAppliesDiag")], ["0", "0"])
_cgo["financials"]["deductible_records"] = [
    dict(r, classCode="4", classDesc="Orthodontics") for r in _cgo["financials"]["deductible_records"]]
# User 12/22: Family Preventative / Diagnostic? are always 0 on Cigna.
check("Star Cigna: only an ortho-only deductible → Family Preventative / Diagnostic 0 (user 12/22)",
      [field(star_prefill(_cgo, ""), "insuranceDetails.familyDeductibleAppliesPrev"),
       field(star_prefill(_cgo, ""), "insuranceDetails.familyDeductibleAppliesDiag")], ["0", "0"])
_cgo["financials"]["deductible_records"] = [
    {"desc": "Individual Calendar Year Deductible", "amount": "$50.00", "covers": "IND", "networkId": "P0010",
     "networkName": "TOTAL", "classCode": "1,2,3", "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative"}]
check("Star Cigna: class 1 under the deductible → Family Preventative / Diagnostic still 0 (user 12/22)",
      [field(star_prefill(_cgo, ""), "insuranceDetails.familyDeductibleAppliesPrev"),
       field(star_prefill(_cgo, ""), "insuranceDetails.familyDeductibleAppliesDiag")], ["0", "0"])
_cgo["financials"]["deductible_records"] = []
check("Star Cigna: no deductible at all → Family Preventative / Diagnostic 0 (user 12/22)",
      field(star_prefill(_cgo, ""), "insuranceDetails.familyDeductibleAppliesPrev"), "0")
_cg18["procedures"]["results"][-1] = _ns["_cigna_proc"]("D9944", False, "", "")
for _rel, _dob, _want in (("Dependent", "04/08/2013", "Child"), ("Dependent", "10/13/2005", None),
                          ("Child", "01/01/2010", "Child"), ("Spouse", "01/01/1980", "Spouse")):
    _cgr = _c25.deepcopy(cg_total)
    _cgr["patient"] = dict(_cgr.get("patient") or {}, relationship=_rel, dob=_dob)
    _cgr["summary"] = dict(_cgr.get("summary") or {}, as_of_date="12/18/2026")
    check(f"Star Cigna: Relation {_rel}, born {_dob} → {_want} (Child only under 18, user 12/18)",
          field(star_prefill(_cgr, ""), "demographic.relationToInsured"), _want)
check("Star Cigna: D9944 not covered → D9944 Bruxism only? still Yes (user 12/22: always Yes)",
      _qv(star_prefill(_cg18, ""), "D9944Bruxismonly?"), "Yes")
check("Star: no D1208 History cell (Star's form has none)", cell(r_st_cg, "D1208", "history"), None)
check("Star: rows carry the label the panel can match when the name differs",
      (next(q.get("form_labels") for q in r_st_cg["questions"] if q["question"] == "DoesMissingToothClauseApply?"),
       next(g.get("form_labels") for g in r_st_cg["grid"] if g["code"] == "D0120" and g["column"] == "percentage")),
      (["Does Missing Tooth Clause Apply?*"], ["*D0120"]))
r_sm_cg = build_prefill(st_cg, "")
check("Smile Cigna is not given Star's Day / share questions / form labels",
      (field(r_sm_cg, "insuranceDetails.planDay"), _qv(r_sm_cg, "D0120andD0140sharefreq?"),
       any("form_labels" in x for x in r_sm_cg["grid"] + r_sm_cg["questions"])), (None, None, False))
print("── STAR DENTAL: FORM-ONLY CELLS ON EVERY CARRIER (11/30) ──")
# Plan Type, Calendar/Fiscal, Day, Family Prev/Diag, Ortho Maximum Covered and
# Relation were blank on every Star fill from Aetna, Delta Dental and MetLife,
# while Star's Toolkit, Cigna, DD MO and DD RI filled them.
_st_dd = _dd("ppo")
_st_dd["primary_patient"]["static_fields"] = {"Member type": "Subscriber"}
_st_dd["tabs"]["overview"] = {
    "maximums": [
        {"type": "Calendar Individual Maximum Accumulation period for this program (1/1/2026 - 12/31/2026)",
         "treatment_types": ["Diagnostic", "Orthodontics", "Preventive"], "amount": "$1,000.00"},
        {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"], "amount": "$1,500.00"}],
    "deductibles": [
        {"type": "Calendar Individual Deductible Accumulation period for this program (1/1/2026 - 12/31/2026)",
         "treatment_types": ["Diagnostic", "Restorative"], "amount": "$50.00"},
        {"type": "Calendar Family Deductible Accumulation period for this program (1/1/2026 - 12/31/2026)",
         "treatment_types": ["Diagnostic", "Restorative"], "amount": "$150.00"}]}
_r_st_dd = star_prefill(_st_dd, "")
check("Star Delta Dental: Plan Type, Calendar, Day, Relation, Ortho Maximum Covered",
      [field(_r_st_dd, n) for n in ("insuranceDetails.planType", "insuranceDetails.calendarorfiscal",
                                     "insuranceDetails.planDay", "demographic.relationToInsured",
                                     "benefitsInfo.orthoMaximumCovered")],
      ["PPO", "Calendar", "1", "Self", "Lifetime"])
check("Star Delta Dental: family answers are the individual ones, not the deductible's treatment list",
      [field(_r_st_dd, f"insuranceDetails.familyDeductibleApplies{k}") for k in ("Prev", "Diag")],
      [field(_r_st_dd, f"insuranceDetails.individualDeductibleApplies{k}") for k in ("Prev", "Diag")])
_st_dd["primary_patient"]["static_fields"] = {"Member type": "Dependent"}
check("Star Delta Dental: Member type Dependent (a spouse too, on Delta) is left to the user",
      field(star_prefill(_st_dd, ""), "demographic.relationToInsured"), None)
_st_ml = _c25.deepcopy(ML)
_st_ml["metlife_data"]["provisions"].append({"rule": "Cleanings and Periodontal Maintenance", "value":
    "This plan combines the frequency limitation for cleanings and periodontal maintenance visits."})
_st_ml["metlife_data"]["financials"]["deductible_fam"] = {"total": "$ 150.00 total", "used": "$ 0.00 paid to date",
                                                         "remaining": "$ 150.00 remaining"}
_r_st_ml = star_prefill(_st_ml, "In")
check("Star MetLife: Relation (Star's options), Plan Type, Fiscal, Day from the Benefit Period",
      [field(_r_st_ml, n) for n in ("demographic.relationToInsured", "insuranceDetails.planType",
                                     "insuranceDetails.calendarorfiscal", "insuranceDetails.planDay")],
      ["Spouse", "PPO", "Fiscal", "1"])
check("Star MetLife: cleanings and perio maintenance combined → Prophy/Perio share Yes",
      next((q["value"] for q in _r_st_ml["questions"] if q["question"] == "ProphyandPeriomaintenancesharefreq?"), None),
      "Yes")
check("Star MetLife: family answers with a family deductible",
      [field(_r_st_ml, f"insuranceDetails.familyDeductibleApplies{k}") for k in ("Prev", "Diag")],
      [field(_r_st_ml, f"insuranceDetails.individualDeductibleApplies{k}") for k in ("Prev", "Diag")])
check("Star MetLife: no Ortho Payment Timing row (Star's form has none)",
      [q for q in _r_st_ml["questions"] if q["question"] == "OrthoPaymentTiming"], [])
print("── STAR DENTAL: AETNA DATA CHECK 11/27 ──")
# Stephen Shearin on Star's form: Relation, COB and the share-freq questions
# were blank although the export states them in its own words.
st_ae = _c25.deepcopy(EXPORT)
st_ae["payer"]["coverage"] = "Employee and Spouse"
st_ae["selected_member"] = {"name": "TEST PATIENT", "relationship": "Spouse"}
for _net in ("in_network", "out_of_network"):
    st_ae[_net]["service_level_benefits"] += [
        dict(_row("D0140", "0% / 100%"), message="Alternate benefit D0120"),
        dict(_row("D0210", "0% / 100%"), shares_frequency_with="D0330,D0372,DEDUCTIBLE DOES NOT APPLY"),
        _row("D0330", "0% / 100%"),
        dict(_row("D1110", "0% / 100%"), message="Shares frequency with D1120,D4346,DEDUCTIBLE DOES NOT APPLY"),
        _row("D4910", "0% / 100%"),
    ]
r_st_ae = star_prefill(st_ae, "In")
_q = lambda r, name: next((q["value"] for q in r["questions"] if q["question"] == name), None)
check("Star Aetna: Relation to Subscriber from the picked member (Spouse)",
      field(r_st_ae, "demographic.relationToInsured"), "Spouse")
check("Star Aetna: COB from the plan remarks (Standard COB → Standard)",
      field(r_st_ae, "insuranceDetails.coordinationOfBenefits"), "Standard")
check("Star Aetna: FMX and Pano share freq? Yes (D0210 lists D0330)",
      _q(r_st_ae, "FMXandPanosharefreq?"), "Yes")
check("Star Aetna: Prophy and Perio maintenance share freq? No (D1110 lists D1120, D4346)",
      _q(r_st_ae, "ProphyandPeriomaintenancesharefreq?"), "No")
check("Star Aetna: D0120 and D0140 share freq? No (an alternate-benefit mention is not a share)",
      _q(r_st_ae, "D0120andD0140sharefreq?"), "No")
check("Star Aetna: Ortho Maximum Covered from the ortho maximum (Lifetime)",
      field(r_st_ae, "benefitsInfo.orthoMaximumCovered"), "Lifetime")
check("Star Aetna: Plan Type, Calendar/Fiscal, Day, Family Prev/Diag (11/30)",
      [field(r_st_ae, n) for n in ("insuranceDetails.planType", "insuranceDetails.calendarorfiscal",
                                    "insuranceDetails.planDay", "insuranceDetails.familyDeductibleAppliesPrev",
                                    "insuranceDetails.familyDeductibleAppliesDiag")],
      [field(r_st_ae, "insuranceDetails.planType") or "PPO", "Calendar", "1", None, None])
_st_fam = _c25.deepcopy(st_ae)
for _net in ("in_network", "out_of_network"):
    _st_fam.setdefault(_net, {}).setdefault("deductibles", []).append(
        {"type": "Dental", "coverage": "Family", "amount": "$150.00", "remaining": "$150.00",
         "message": "Calendar Year"})
_r_fam = star_prefill(_st_fam, "In")
check("Star Aetna: with a family deductible, the family answers are the individual ones",
      [field(_r_fam, f"insuranceDetails.familyDeductibleApplies{k}") for k in ("Prev", "Diag")],
      [field(_r_fam, f"insuranceDetails.individualDeductibleApplies{k}") for k in ("Prev", "Diag")])
check("Star Aetna: ... and they are answered", field(_r_fam, "insuranceDetails.familyDeductibleAppliesPrev") is not None,
      True)
check("Star Aetna: a child is left blank (Self / Spouse only, BPO 12/17)",
      field(star_prefill(dict(st_ae, selected_member={"name": "TEST PATIENT", "relationship": "Child"}), "In"),
            "demographic.relationToInsured"), None)
check("Star Aetna: an export stating no shared frequency answers none of them",
      [_q(r_star, q) for q in ("FMXandPanosharefreq?", "D0120andD0140sharefreq?")], [None, None])
check("Star: COB wording mapped to the dropdown", star_pf._cob_option("Non-duplicating COB"), "Non-Duplicate")
check("Smile Aetna is not given Star's questions",
      _q(build_prefill(st_ae, "In"), "FMXandPanosharefreq?"), None)
check("Smile unchanged: no Star rows, questions or hints",
      [cell(r_in, "DependentAgeLimit?", "ageLimit"), "Insurance phone" in r_in["hints"],
       any(q["question"] == "Aremajorpaidatpreporseatdate?" for q in r_in["questions"])],
      [None, False, False])

print("── DD NJ: FILL FORM FROM THE SCRAPE (12/02) ──")
# Synthetic, in the shape of the first real export (content_D_NJ.js, 12/01).
def _nj_export(network="premier", service_year="May 1, 2026 through Apr 30, 2027"):
    look = lambda code, pays, freq="", hist="N/A; Related", cov="Covered": {
        "code": code, "plan_pays": pays, "coverage_type": cov, "frequency": freq,
        "treatment_history": hist, "variations": []}
    return {
        "source": "Delta Dental NJ", "state_code": "NJ", "selected_network": network,
        "scraped_at": "2026-12-01T06:20:39.386Z", "data_warnings": [],
        "patient_info": {
            "patient_name": "TEST PATIENT", "subscriber_name": "Test Patient",
            "relationship": "Subscriber",
            "subscriber_number": "900111", "date_of_birth": "Oct 13, 1986",
            "coverage_status": "Active", "effective_date": "Jan 1, 2026", "eligible_through": "Dec 31, 9999",
            "cob_coverage_type": "Standard", "plan_type": "PPO Plus Premier",
            "group_number": "00000-00001", "group_name": "TEST GROUP",
            "individual_deductible": "$50.00 per year, $50.00 remains to be paid",
            "family_deductible": "$150.00 per year, $150.00 remains to be paid",
            "dependent_eligibility": "Through age 26", "service_year": service_year,
            "individual_annual_maximum": "$0.00 used - $2,000.00 max",
            "orthodontic_maximum": "$0.00 used - $2,000.00 max",
        },
        "procedure_lookup": [
            look("D0120", "100%", "2x Per Benefit Period - 1 out of 2 remaining for covered period",
                 "05/13/2026; Related; D0120 - 05/13/2026"),
            look("D0210", "100%", "1x Per 60 Months"),
            look("D0220", "100%", "N/A"),
            look("D2160", "80%", "1x Per 2 Years -"),
            look("D2740", "50%", "1x Per 7 Years"),
            look("D4260", "50%", "1x Per 3 Years -"),
            look("D9243", "50%", "3x Per Day - 3 out of 3 remaining for covered period"),
            {"code": "D4381", "status": "Not covered under plan"},
        ],
        "eligible_benefits_all_networks": [
            {"benefit_class": "Amalgam", "networks": {"ppo": "80%", "premier": "80%", "out_of_network": "80%"}},
            {"benefit_class": "Dental Crowns", "networks": {"ppo": "50%", "premier": "50%", "out_of_network": "50%"}},
            {"benefit_class": "Surgical Perio", "networks": {"ppo": "50%", "premier": "50%", "out_of_network": "50%"}},
            {"benefit_class": "IV Sedation", "networks": {"ppo": "50%", "premier": "50%", "out_of_network": "50%"}},
        ],
        "eligible_benefits": [{"category": "Unknown", "rows": [
            {"benefit_class": "Orthodontics", "plan_pays": "50%", "deductible": "No", "waiting_period": "N/A",
             "services_and_usage": "Age limit: None\nLifetime:"}]}],
        "procedure_notes": ["This plan does not include a missing tooth exclusion."],
    }


r_nj = build_prefill(_nj_export(), "")
check("DD NJ: IN OR OON from the scrape (Premier → In)", (r_nj["network"], r_nj["network_from_scrape"]), ("In", True))
check("DD NJ: Out of Network scrape → Out", build_prefill(_nj_export("out_of_network"), "")["network"], "Out")
check("DD NJ: an export without a pick needs IN OR OON from the form",
      build_prefill(_nj_export(None), "In")["network_from_scrape"], False)
check("DD NJ: 'Jan 1, 2026' fills Patient Eff Date", field(r_nj, "benefitsInfo.effectiveDate"), "01/01/2026")
check("DD NJ: the patient's DOB is checked as MM/DD/YYYY", r_nj["checks"].get("patient_dob"), "10/13/1986")
check("DD NJ: Preventive / Basic / Major % from D0120 / D2160 / D2740",
      [field(r_nj, f"insuranceDetails.{k}") for k in ("preventive", "basic", "major")], ["100", "80", "50"])
check("DD NJ: Relation Self (portal's Relationship: Subscriber), Plan Type PPO, Fiscal for a May service year",
      [field(r_nj, n) for n in ("demographic.relationToInsured", "insuranceDetails.planType",
                                "insuranceDetails.calendarorfiscal")], ["Self", "PPO", "Fiscal"])
_nj_no_rel = _nj_export()
_nj_no_rel["patient_info"].pop("relationship")
check("DD NJ: no Relationship in the export (builds before PR #97) → Relation left blank, names not compared",
      field(build_prefill(_nj_no_rel, ""), "demographic.relationToInsured"), None)
check("DD NJ: a January–December service year is Calendar",
      field(build_prefill(_nj_export(service_year="Jan 1, 2026 through Dec 31, 2026"), ""),
            "insuranceDetails.calendarorfiscal"), "Calendar")
check("DD NJ: Ortho Maximum Covered and Seat Date",
      (field(r_nj, "benefitsInfo.orthoMaximumCovered"), _q(r_nj, "AreMajorServicesPaidonPreporSeatdate?")),
      ("Lifetime", "Seat Date"))
check("DD NJ: Are Posterior Crowns Downgraded? stays blank on the Fill Form",
      _q(r_nj, "ArePosteriorCrownsDowngraded?"), None)
check("DD NJ: frequencies in the portal's own span (60 Months, 1 Day)",
      [cell(r_nj, "D0210", "frequency"), cell(r_nj, "D9243", "frequency")], ["1X60Months", "3X1Day"])
check("DD NJ: covered with no frequency → Frequency not available", cell(r_nj, "D0220", "frequency"),
      "Frequency not available")
check("DD NJ: D4260 Frequency, D4381 NC 0, Ortho Coverage age 99 (cells the NJ spec doesn't read)",
      [cell(r_nj, "D4260", "frequency"), cell(r_nj, "D4381", "percentage"), cell(r_nj, "D4381", "frequency"),
       cell(r_nj, "D8080", "ageLimit")], ["1X3Year", "0", "NC", "99"])
from sabrina.smile_partners.carriers.delta_dental_nj.audit import compare_sabrina_to_portal as _nj_audit  # noqa: E402
check("DD NJ: the audit still reads the export as sent",
      next(r["portal"] for s in _nj_audit({"fields": {}}, _nj_export())["sections"] for r in s["rows"]
           if r["key"] == "eff_date"), "Jan 1, 2026")

print("── SCRAPE STORE ──")
sid = scrape_store.save("smile_partners", "aetna", "w000-111 222", "2/3/1990", EXPORT)
check("found by member ID, any format",
      (scrape_store.find_pending("smile_partners", "W000111222") or {}).get("id"), sid)
check("DOB must agree when both state one",
      scrape_store.find_pending("smile_partners", "W000111222", "01/01/1980"), None)
check("other client cannot see it",
      scrape_store.find_pending("star_dental", "W000111222"), None)
check("the user's own scrape by id",
      (scrape_store.get_pending("smile_partners", sid) or {}).get("member_id"), "W000111222")
check("own scrape id is per client", scrape_store.get_pending("star_dental", sid), None)
check("ANY_CLIENT finds it whoever saved it (the form decides the client)",
      [(scrape_store.find_pending(scrape_store.ANY_CLIENT, "W000111222") or {}).get("id"),
       (scrape_store.get_pending(scrape_store.ANY_CLIENT, sid) or {}).get("id")], [sid, sid])
check("mark used", scrape_store.mark_used(sid), True)
check("used scrape not returned by id", scrape_store.get_pending("smile_partners", sid), None)
check("used scrape is not returned again",
      scrape_store.find_pending("smile_partners", "W000111222"), None)

print("── ENDPOINTS: PORTALS WITHOUT A MEMBER ID ──")
# Guardian states no member ID, the Toolkit not always, MetLife masks it:
# such a scrape is kept and matched on the DOB.
import copy                                                             # noqa: E402
import logging                                                          # noqa: E402
logging.disable(logging.INFO)
from fastapi.testclient import TestClient                              # noqa: E402
import main                                                             # noqa: E402
api = TestClient(main.app)

no_id = copy.deepcopy(EXPORT)
for block in ("patient", "patient_information"):
    no_id[block]["member_id_or_ssn"] = ""
saved = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": no_id})
check("scrape with only a DOB is kept", (saved.status_code, saved.json().get("dob")), (200, "02/03/1990"))
sid2 = saved.json().get("id")
ask = lambda **q: api.get("/api/prefill", params=dict(client="smile_partners", network="In",
                                                       scrape_id=sid2, only_own="true", **q))
check("fills the form with the same DOB", ask(member_id="123456789", dob="02/03/1990").status_code, 200)
check("refused for another DOB", ask(member_id="123456789", dob="05/05/1980").status_code, 409)
check("blank member IDs are not a match", ask(member_id="", dob="05/05/1980").status_code, 409)
check("Aetna with no pick asks for it (422)",
      api.get("/api/prefill", params=dict(client="smile_partners", member_id="x", dob="02/03/1990",
                                          scrape_id=sid2, only_own="true")).status_code, 422)
nothing = copy.deepcopy(no_id)
for block in ("patient", "patient_information"):
    nothing[block]["date_of_birth"] = ""
check("no member ID and no DOB is refused",
      api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": nothing}).status_code, 422)

print("── ENDPOINTS: FAMILY MEMBERS ON ONE MEMBER ID ──")
# Delta, Cigna and MetLife often give a whole family the subscriber's member
# ID: when the form and the scrape both state a DOB, the DOB decides.
saved = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORT})
sid3 = saved.json().get("id")
own = lambda **q: api.get("/api/prefill", params=dict(client="smile_partners", network="In",
                                                       scrape_id=sid3, only_own="true", **q))
check("same member ID and DOB fills", own(member_id="W000111222", dob="02/03/1990").status_code, 200)
child = own(member_id="W000111222", dob="03/14/2012")
check("same member ID, another DOB is refused (a family member)", child.status_code, 409)
check("the refusal names the family member case",
      "family member" in str(child.json().get("detail")), True)
check("same member ID, no DOB on the form still fills",
      own(member_id="W000111222", dob="").status_code, 200)
check("member ID worded differently, same DOB still fills",
      own(member_id="123-45-6789", dob="2/3/1990").status_code, 200)
check("not the user's own scrape: same member ID, another DOB finds nothing",
      api.get("/api/prefill", params=dict(client="smile_partners", network="In",
                                          member_id="W000111222", dob="03/14/2012")).status_code, 404)
two_digit = copy.deepcopy(EXPORT)
for block in ("patient", "patient_information"):
    two_digit[block]["date_of_birth"] = "02/03/90"
check("a 2-digit portal DOB is stored in the right century",
      member_key(two_digit)[1], "02/03/1990")

print("── ENDPOINTS: SCRAPED IN ANOTHER BROWSER (Firefox → Edge, 11/23) ──")
# The portal is scraped in Firefox and the Fill Form is open in Edge: Edge's
# extension has no scrape of its own. It then fills from the newest pending
# scrape for the same member ID and DOB made in the last
# SCRAPE_OTHER_BROWSER_MINUTES (60), never from an older or used one.
other = copy.deepcopy(EXPORT)
for block in ("patient", "patient_information"):
    other[block]["member_id_or_ssn"] = "W999000111"
    other[block]["date_of_birth"] = "07/04/1985"
fx = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": other}).json()["id"]
edge = lambda **q: api.get("/api/prefill", params=dict(client="smile_partners", network="In",
                                                        only_own="true", **q))
got = edge(member_id="W999-000-111", dob="7/4/1985")
check("no scrape in this browser: fills from the other browser's scrape",
      (got.status_code, got.json().get("scrape_id")), (200, fx))
check("…but not without a DOB on the form", edge(member_id="W999000111", dob="").status_code, 404)
check("…nor for another DOB (a family member)",
      edge(member_id="W999000111", dob="01/01/2010").status_code, 404)
check("…nor for another member", edge(member_id="W123123123", dob="07/04/1985").status_code, 404)
check("…nor with a blank member ID", edge(member_id="", dob="07/04/1985").status_code, 404)
got = edge(member_id="W999000111", dob="07/04/1985", scrape_id=sid3)
check("this browser's last scrape is another patient: the other browser's scrape fills",
      (got.status_code, got.json().get("scrape_id")), (200, fx))
check("this browser's own matching scrape still comes first",
      own(member_id="W000111222", dob="02/03/1990").json().get("scrape_id"), sid3)
with scrape_store._lock, scrape_store._connect() as conn:
    conn.execute("UPDATE scrapes SET scraped_at = ? WHERE id = ?",
                 ((scrape_store._now() - scrape_store.timedelta(minutes=61)).isoformat(), fx))
check("a scrape older than 60 minutes is not used across browsers",
      edge(member_id="W999000111", dob="07/04/1985").status_code, 404)
check("…and the refusal for another patient in this browser stays (409)",
      edge(member_id="W999000111", dob="07/04/1985", scrape_id=sid3).status_code, 409)
fx2 = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": other}).json()["id"]
api.post(f"/api/scrapes/{fx2}/used")
check("a used scrape is not used across browsers",
      edge(member_id="W999000111", dob="07/04/1985").status_code, 404)

print("── ENDPOINTS: WHOSE FORM — SABRINA CLIENTID (11/26) ──")
# The Fill Form states its Sabrina ClientID; that client's prefill fills it.
# The scrape was saved before anyone knew whose form it would fill (the
# extension's setting, Smile Partners by default), so any client's form finds it.
sm = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORT}).json()["id"]
form = lambda **q: api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990",
                                                        scrape_id=sm, only_own="true", **q))
got = form(client="smile_partners", sabrina_client_id="19")
check("ClientID 19 → Star Dental's form, from a scrape saved as Smile Partners",
      (got.status_code, got.json().get("client"), got.json().get("client_label"), got.json().get("scrape_id")),
      (200, "star_dental", "Star Dental", sm))
check("…filled with Star's own questions",
      any(q["question"] == "Aremajorpaidatpreporseatdate?" for q in got.json().get("questions", [])), True)
got = form(client="star_dental", sabrina_client_id="26")
check("ClientID 26 → Smile Partners, whatever the setting says",
      (got.status_code, got.json().get("client"), got.json().get("sabrina_client_id")),
      (200, "smile_partners", 26))
check("no ClientID on the form → the extension's setting",
      form(client="smile_partners").json().get("client"), "smile_partners")
check("no ClientID and no setting → refused (400)", form().status_code, 400)
got = form(client="smile_partners", sabrina_client_id="3")
check("a known client not set up yet is named (400)",
      (got.status_code, "Kidscare Dental" in str(got.json().get("detail"))), (400, True))
check("an unknown ClientID is refused (400)", form(sabrina_client_id="999").status_code, 400)
check("an old extension (client only) is served as before",
      form(client="smile_partners").json().get("scrape_id"), sm)

print("── ENDPOINTS: DD NJ SCRAPE SENT BY THE EXTENSION (12/02) ──")
saved = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": _nj_export()})
check("DD NJ scrape kept under its member ID and an MM/DD/YYYY DOB",
      (saved.status_code, saved.json().get("member_id"), saved.json().get("dob")), (200, "900111", "10/13/1986"))
got = api.get("/api/prefill", params=dict(client="smile_partners", network="", member_id="900111",
                                          dob="10/13/1986", scrape_id=saved.json().get("id"), only_own="true",
                                          sabrina_client_id="26"))
check("the Smile Fill Form fills from it, IN OR OON set from the scrape",
      (got.status_code, got.json().get("carrier"), got.json().get("network")), (200, "delta_dental_nj", "In"))
check("no client saved in the popup: scraped_for_client is empty", got.json().get("scraped_for_client"), None)
_nj_star = _nj_export()
_nj_star["scraped_for_client"] = {"id": 19, "name": "Star Dental"}
saved = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": _nj_star})
got = api.get("/api/prefill", params=dict(client="smile_partners", network="", member_id="900111",
                                          dob="10/13/1986", scrape_id=saved.json().get("id"), only_own="true",
                                          sabrina_client_id="26"))
check("a scrape saved for Star Dental fills a Smile form, and says whose it was (12/08)",
      (got.status_code, got.json().get("scraped_for_client"), got.json().get("sabrina_client_id")),
      (200, {"id": 19, "name": "Star Dental"}, 26))

print(f"\n{'all passed' if not _failed else f'{_failed} failed'}")
sys.exit(1 if _failed else 0)