"""
Riccobene's Fill Form (ClientID 17): the fields the 12/16 fill reports
(Material/Sabrinaa Int, "RICCOBENE PREFILL UNFILLED FIELDS.zip": DD INS,
Aetna, UCCI) found blank although the export states them.

Synthetic exports only (the reports' plan shapes, made-up members); no
patient data.

Every carrier (sabrina/riccobene/prefill.py):
  * ORTHO MAXIMUM COVERED is Yes / No on Riccobene's form (DD INS report:
    "the form only offers Yes / No here"): the ortho covered answer, never
    Lifetime / Yearly.
  * D2930/D2931 Frequency / % / Age Limit (Excel row 60), read for the form
    only: D2930, else D2931.
DD INS: Day, INS PLAN NAME, ortho deductible 0, Pre-Molars, the three
  shared-frequency questions, Medical EOB.
Aetna: Day, the shared-frequency questions from "Shares frequency with",
  Pre-Molars from D1351's tooth numbers, "MISSING TOOTH CLAUSE DOES NOT
  APPLY" → No.
UCCI: Day, Pre-Molars and the shared-frequency questions from each code's
  Related Procedures group.
"""

import copy
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

from sabrina.riccobene.prefill import build_prefill, _ortho_covered_field  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


def grid(r):
    return {(g["code"], g["column"]): g["value"] for g in r["grid"]}


def qs(r):
    return {q["question"]: q["value"] for q in r["questions"]}


def fields(r):
    return {f["name"]: f["value"] for f in r["fields"]}


PREMOLARS, D4910_SHARE, D0140_SHARE, D0210_SHARE, EOB, MISSING = (
    "BOT-CDQ-017", "CDQ0722", "CDQ1714", "D0210", "IsaMedicalEOBRequiredtoProcessOralSurgeryClaims",
    "BOT-CDQ-007")
ORTHO = "benefitsInfo.orthoMaximumCovered"

print("── Every carrier: ORTHO MAXIMUM COVERED ──")
q_yes = [{"question": "IsOrthodonticsaCoveredBenefit?", "value": "Yes"}]
f, dropped = _ortho_covered_field([{"name": ORTHO, "value": "Lifetime"}], q_yes)
check("Lifetime → Yes (the ortho covered answer); Lifetime listed, not sent",
      ([x["value"] for x in f if x["name"] == ORTHO], [d["value"] for d in dropped]), (["Yes"], ["Lifetime"]))
f, dropped = _ortho_covered_field([{"name": ORTHO, "value": "Yearly"}], [])
check("…no ortho answer: left blank", [x for x in f if x["name"] == ORTHO], [])
f, _ = _ortho_covered_field([], [{"question": "IsOrthodonticsaCoveredBenefit?", "value": "No"}])
check("…ortho not covered → No", [x["value"] for x in f if x["name"] == ORTHO], ["No"])
f, _ = _ortho_covered_field([{"name": ORTHO, "value": "No"}], [])
check("…a carrier's own Yes / No kept when nothing answers the question", [x["value"] for x in f], ["No"])

print("── DD INS ──")


def _dd_code(code, level, limitation="None", deductible="Applies", age="None", service="None"):
    return {"code": code, "benefit_level": level, "deductible": deductible,
            "applies_to_deductible": "No" if deductible == "Does not apply" else "Yes",
            "applies_to_maximum": "Yes",
            "rows": [{"description": "", "limitation": limitation, "service_date": service,
                      "age_limits": age, "pre_approval": "None"}]}


_ANY_EXAM = "Benefit is limited to two of any oral evaluation procedure within a calendar year"
_PROPHY = ("Benefit is limited to two of any prophylaxis procedures within a calendar year for codes "
           "D1110, D1120, D4346, D4355, and D4910.")
_FMX_PANO = ("Benefit is limited to either one (D0210) intraoral complete series, or (D0330) panoramic "
             "radiographic image within a 3 year period from the last date performed")
_TREATMENTS = ["Diagnostic", "Endodontics", "Periodontics", "Restorative"]


def dd_export():
    period = "Accumulation period for this program (1/1/2026 - 12/31/2026)"
    return {
        "source": "Delta Dental",
        "primary_patient": {"name": "TEST MEMBER", "plan": "Delta Dental PPO", "group": "Test Group",
                            "static_fields": {"Member type": "Dependent"}},
        "tabs": {
            "benefits_search_selected": "ppo",
            "benefits_search_network": "Delta Dental PPO Dentist",
            "overview": {
                "maximums": [
                    {"type": f"Calendar Individual Maximum {period}", "treatment_types": _TREATMENTS + ["Orthodontics"],
                     "networks": ["Delta Dental PPO Dentist"], "amount": "$1,500.00", "used": "$0.00",
                     "remaining": "$1,500.00"},
                    {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
                     "networks": ["Delta Dental PPO Dentist"], "amount": "$2,000.00", "used": "$0.00",
                     "remaining": "$2,000.00"}],
                "deductibles": [
                    {"type": f"Calendar Individual Deductible {period}", "treatment_types": _TREATMENTS,
                     "networks": ["Delta Dental PPO Dentist"], "amount": "$50.00", "used": "$0.00",
                     "remaining": "$50.00"}],
            },
            "plan_provisions": [
                {"provision_name": "Removal of Impacted Teeth",
                 "description": "If the removal of impacted teeth with procedure codes D7220, D7230, D7240 or "
                                "D7241 is covered under your plan, claims should first be submitted to your "
                                "dental plan."}],
            "benefits_search": [
                _dd_code("D0120", "100%", _ANY_EXAM, "Does not apply"),
                _dd_code("D0140", "100%", "Benefit is limited to two problem focused evaluations within a "
                                          "calendar year", "Does not apply"),
                _dd_code("D0160", "100%", "Benefit is limited to once per provider per lifetime " + _ANY_EXAM,
                         "Does not apply"),
                _dd_code("D0210", "100%", _FMX_PANO, "Does not apply"),
                _dd_code("D0330", "100%", _FMX_PANO, "Does not apply"),
                _dd_code("D1110", "100%", _PROPHY, "Does not apply"),
                _dd_code("D4910", "80%", _PROPHY),
                _dd_code("D1351", "100%", "Benefit is limited to once per tooth within a 3 year period for teeth "
                                          "without caries", "Does not apply", "Child up to and not including age 16"),
                _dd_code("D2930", "80%", "Benefit is limited to one crown procedure per tooth within a 24 month "
                                         "period", age="Child up to and not including age 16"),
                _dd_code("D2931", "80%", "Benefit is limited to one crown procedure per tooth within a 24 month "
                                         "period", age="16 years and older"),
                _dd_code("D8080", "50%", "Benefit is based on professional determination", "Does not apply"),
                _dd_code("D8090", "50%", "Benefit is based on professional determination", "Does not apply"),
            ],
        },
    }


r = build_prefill(dd_export(), "")
G, Q, F = grid(r), qs(r), fields(r)
check("Day 1 from the accumulation period (1/1/2026 - …)", F.get("insuranceDetails.planDay"), "1")
check("INS PLAN NAME: the member's plan", F.get("insuranceDetails.planName"), "Delta Dental PPO")
check("ORTHO MAXIMUM COVERED Yes (not Yearly, read off the calendar maximum listing Orthodontics)",
      F.get(ORTHO), "Yes")
check("ortho deductible / met 0: no deductible lists Orthodontics, ortho codes 'Does not apply'",
      (F.get("benefitsInfo.orthoDedAmount"), F.get("benefitsInfo.orthoDedMetAmount")), ("0", "0"))
od = dd_export()
od["tabs"]["overview"]["deductibles"][0]["treatment_types"].append("Orthodontics")
check("…a general deductible that also lists Orthodontics: 0 too, as Smile's (user 12/28; blank before)",
      fields(build_prefill(od, "")).get("benefitsInfo.orthoDedAmount"), "0")
check("D2930/D2931 row: 1X24Months, 80%, age 16 (D2930's)",
      (G.get(("D2930", "frequency")), G.get(("D2930", "percentage")), G.get(("D2930", "ageLimit"))),
      ("1X24Months", "80%", "16"))
only31 = dd_export()
only31["tabs"]["benefits_search"] = [e for e in only31["tabs"]["benefits_search"] if e["code"] != "D2930"]
check("…D2930 not looked up: D2931's %", grid(build_prefill(only31, "")).get(("D2930", "percentage")), "80%")
check("Pre-Molars Yes: D1351 'once per tooth … teeth without caries' (no molars-only limit)", Q.get(PREMOLARS), "Yes")
pm = dd_export()
pm["tabs"]["benefits_search"][7]["rows"][0]["limitation"] = "Benefit is limited to permanent first and second molars"
check("…molars only → No", qs(build_prefill(pm, "")).get(PREMOLARS), "No")
nc = dd_export()
nc["tabs"]["benefits_search"][7]["benefit_level"] = "0%"
check("…sealants Not Covered → No", qs(build_prefill(nc, "")).get(PREMOLARS), "No")
check("D4910/D1110 Yes: the prophylaxis code list names D4910", Q.get(D4910_SHARE), "Yes")
sp = dd_export()
sp["tabs"]["benefits_search"][5]["rows"][0]["limitation"] = _PROPHY.replace(", and D4910", "")
sp["tabs"]["benefits_search"][6]["rows"][0]["limitation"] = "Benefit is limited to four per calendar year"
check("…D4910 left out of the list → No", qs(build_prefill(sp, "")).get(D4910_SHARE), "No")
check("D0140/D0160 No: D0140 limited to its own problem focused evaluations", Q.get(D0140_SHARE), "No")
ae = dd_export()
ae["tabs"]["benefits_search"][1]["rows"][0]["limitation"] = _ANY_EXAM
check("…D0140 and D0160 both 'any oral evaluation' → Yes", qs(build_prefill(ae, "")).get(D0140_SHARE), "Yes")
check("D0210/D0330 Yes: one limitation names both", Q.get(D0210_SHARE), "Yes")
fp = dd_export()
fp["tabs"]["benefits_search"][3]["rows"][0]["limitation"] = "Benefit is limited to one complete series within 5 years"
fp["tabs"]["benefits_search"][4]["rows"][0]["limitation"] = "Benefit is limited to one panoramic image within 5 years"
check("…each limited on its own → No", qs(build_prefill(fp, "")).get(D0210_SHARE), "No")
check("Medical EOB No: impacted-teeth claims go first to the dental plan", Q.get(EOB), "No")
mp = dd_export()
mp["tabs"]["plan_provisions"][0]["description"] = "Claims should first be submitted to your medical plan."
check("…to the medical plan → Yes", qs(build_prefill(mp, "")).get(EOB), "Yes")
check("Lifetime / Yearly listed, not sent (a lifetime ortho maximum wins, Smile's rule since 12/16)",
      [d["value"] for d in r["not_on_riccobene_form"] if d["item"] == ORTHO], ["Lifetime"])

print("── Aetna ──")


def _row(code, pct="", freq="N/A", hist="N/A", age="N/A", message="", shares=""):
    return {"procedure_code": code, "percentage_copay": pct, "frequency": freq, "history": hist,
            "age_limit": age, "shares_frequency_with": shares,
            "message": message or (f"Shares frequency with {shares}" if shares else ""), "source": "in_and_out"}


_EXAM = "2 Units, for 1 Calendar Year PER FULL MOUTH."
_FMX = "1 Unit, per 36 Months PER FULL MOUTH."


def _network():
    return {
        "maximums": [{"type": "DENTAL", "coverage": "Individual", "amount": "$1,500.00", "remaining": "$1,500.00",
                      "message": "Calendar Year", "source": "in_and_out"}],
        "deductibles": [{"type": "Dental", "coverage": "Individual", "amount": "$50.00", "remaining": "$50.00",
                         "message": "Calendar Year", "source": "in_and_out"}],
        "co_insurance": [{"type": "Preventative", "percentage": "0% / 100%", "source": "in_and_out"},
                         {"type": "Basic", "percentage": "20% / 80%", "source": "in_and_out"},
                         {"type": "Major,Ortho", "percentage": "50% / 50%", "source": "in_and_out"}],
        "service_level_benefits": [
            _row("D0120", "0% / 100%", _EXAM, age="Maximum Age: 99", shares="D0145,D0150,D0180"),
            _row("D0140", "0% / 100%", _EXAM, age="Maximum Age: 99", shares="D0160,D0170,D0461"),
            _row("D0160", "0% / 100%", _EXAM, age="Maximum Age: 99", shares="D0140,D0170,D0461"),
            _row("D0210", "0% / 100%", _FMX, age="Maximum Age: 99", shares="D0330,D0372"),
            _row("D0330", "0% / 100%", _FMX, age="Maximum Age: 99", shares="D0210,D0372"),
            _row("D1110", "0% / 100%", "2 Visits, for 1 Calendar Year DENTAL PROPHYLAXIS COUNTER.",
                 age="Maximum Age: 99", shares="D1120,D4346,DEDUCTIBLE DOES NOT APPLY"),
            _row("D4910", "20% / 80%", _EXAM, age="Maximum Age: 99"),
            _row("D1351", "0% / 100%", "1 Unit, per 36 Months TOOTH NUMBER 01 TO 03 14 TO 16,TOOTH NUMBER 17 TO 19 "
                                       "30 TO 32.", age="Maximum Age: 16", shares="D1352"),
            _row("D2930", "20% / 80%", age="Maximum Age: 99"),
            _row("D2160", "20% / 80%"),
        ],
    }


AE = {
    "source": "ClaimConnect - Extended Plan Benefits",
    "patient": {"name": "TEST PATIENT", "member_id_or_ssn": "W000111222", "date_of_birth": "02/03/1990"},
    "payer": {"name": "Aetna Dental Plans", "coverage": "Employee", "plan_type": "Preferred Provider Organization (PPO)",
              "group#": "012345678900001", "group_name": "TEST EMPLOYER"},
    "dates": {"plan_begin": "01/01/2026", "eligibility_begin": "05/06/2024"},
    "patient_information": {"name": "TEST PATIENT", "member_id_or_ssn": "W000111222", "date_of_birth": "02/03/1990"},
    "coverage_details": {"payer": "Aetna Dental Plans", "group_number": "012345678900001",
                         "group_name": "TEST EMPLOYER"},
    "plan_level_remarks": ["MISSING TOOTH CLAUSE DOES NOT APPLY", "Self Funded,CHLD TO 26,Standard COB"],
    "claim_address": {"name": "Aetna Dental", "address": "PO Box 14094, Lexington, KY 40512"},
    "in_network": _network(),
    "out_of_network": _network(),
}

r = build_prefill(AE, "In")
G, Q, F = grid(r), qs(r), fields(r)
check("Day 1: a Calendar Year plan", F.get("insuranceDetails.planDay"), "1")
cy = copy.deepcopy(AE)
cy["dates"]["plan_begin"] = "05/17/2024"
check("…plan_begin 05/17/2024 (not the plan year's start) is not read",
      fields(build_prefill(cy, "In")).get("insuranceDetails.planDay"), "1")
for net in ("in_network", "out_of_network"):
    for table in ("maximums", "deductibles"):
        for row in cy[net][table]:
            row["message"] = "Contract Year"
check("…a Contract Year plan: Day left blank", fields(build_prefill(cy, "In")).get("insuranceDetails.planDay"), None)
check("'MISSING TOOTH CLAUSE DOES NOT APPLY' → No", Q.get(MISSING), "No")
ap = copy.deepcopy(AE)
ap["plan_level_remarks"][0] = "MISSING TOOTH CLAUSE APPLIES"
check("…'APPLIES' → Yes", qs(build_prefill(ap, "In")).get(MISSING), "Yes")
ap["plan_level_remarks"] = ["Self Funded"]
check("…not stated → not sent", qs(build_prefill(ap, "In")).get(MISSING), None)
check("D0140/D0160 Yes, D0210/D0330 Yes (named in each other's list)",
      (Q.get(D0140_SHARE), Q.get(D0210_SHARE)), ("Yes", "Yes"))
check("D4910/D1110 No: D4910 lists nothing, D1110 names D1120 / D4346", Q.get(D4910_SHARE), "No")
check("Pre-Molars No: teeth 01-03, 14-16, 17-19, 30-32 (molars)", Q.get(PREMOLARS), "No")
pm = copy.deepcopy(AE)
for net in ("in_network", "out_of_network"):
    pm[net]["service_level_benefits"][7]["frequency"] = ("1 Unit, per 36 Months TOOTH NUMBER 01 TO 05 12 TO 16,"
                                                          "TOOTH NUMBER 17 TO 21 28 TO 32.")
check("…teeth 01-05 (premolars 04, 05) → Yes", qs(build_prefill(pm, "In")).get(PREMOLARS), "Yes")
nc = copy.deepcopy(AE)
for net in ("in_network", "out_of_network"):
    nc[net]["service_level_benefits"][7] = _row("D1351", message="Not Covered")
check("…D1351 'Not Covered' (the patient's age) answers nothing", qs(build_prefill(nc, "In")).get(PREMOLARS), None)
check("D2930/D2931 row: 80%", G.get(("D2930", "percentage")), "80%")

print("── UCCI ──")


def _uc(covered, pct, limitations, groups=()):
    return {"procedure_name": "",
            "details": {"covered": covered, "coverage_or_copay": pct, "coverage_lines": [pct],
                        "limitations": list(limitations), "applies_to_deductible": "No",
                        "applies_to_maximum": "Yes"},
            "related_groups": [{"limitation": lim, "codes": [{"code": c} for c in codes]} for lim, codes in groups],
            "history": []}


def uc_export():
    return {
        "source": "UCCI",
        "scraped_at": "2026-12-16T10:00:00.000Z",
        "patient_info": {"patient_name": "TEST MEMBER", "dob": "01/01/2012", "age": "14", "member_id": "000000001",
                         "relationship": "CHILD", "network_status": "In",
                         "policyholder": "TEST SUBSCRIBER", "subscriber_name": "TEST SUBSCRIBER"},
        "deductibles_and_maximums": [
            {"benefit": "Family Deductible", "coverage": "$100 Per Calendar Year"},
            {"benefit": "Individual Deductible", "coverage": "$50 Per Calendar Year"},
            {"benefit": "Individual Maximum", "coverage": "$1,000 Per Calendar Year"},
        ],
        "financial_accumulators": [
            {"type": "PROGRAM DOLLAR MAX", "status": "available", "entries": [
                {"label": "INDIVIDUAL", "period": "01/01/2026 - 12/31/2026", "period_start": "01/01/2026",
                 "period_end": "12/31/2026", "applied": "$0.00", "total": "$1,000.00", "remaining": "$1,000.00"}]}],
        "coordination_and_other_benefits": [],
        "procedures": {
            "D0120": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D0120", "D0150"])]),
            "D0140": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D0140", "D0160"])]),
            "D0210": _uc("Yes", "100%", ["1 Per 60 Months"], [("1 Per 60 Months", ["D0210", "D0330"])]),
            "D1110": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D1110", "D1120"])]),
            "D1351": _uc("Yes", "100%", ["1 Per Tooth ~ Per 36 Months ~ Under 15 Years Of Age ~ Permanent Molars"],
                         [("1 Per Tooth ~ Per 36 Months ~ Under 15 Years Of Age ~ Permanent Molars", ["D1351"])]),
            "D4910": _uc("Yes", "80%", ["4 Per 12 Months ~ In Addition To Routine Prophylaxis"],
                         [("4 Per 12 Months ~ In Addition To Routine Prophylaxis", ["D4910"])]),
        },
    }


r = build_prefill(uc_export(), "In")
Q, F = qs(r), fields(r)
check("Day 1 from the benefit period start 01/01/2026", F.get("insuranceDetails.planDay"), "1")
check("Pre-Molars No: 'Permanent Molars'", Q.get(PREMOLARS), "No")
check("D0140/D0160 Yes (D0160 in D0140's group)", Q.get(D0140_SHARE), "Yes")
ex = uc_export()
ex["procedures"]["D0140"]["related_groups"][0]["codes"] = [{"code": "D0140"}, {"code": "D9310"}]
check("…D0140's group D0140, D9310 → No", qs(build_prefill(ex, "In")).get(D0140_SHARE), "No")
check("D0210/D0330 Yes (D0330 in D0210's group)", Q.get(D0210_SHARE), "Yes")
check("D4910/D1110 No ('In Addition To Routine Prophylaxis')", Q.get(D4910_SHARE), "No")
pp = uc_export()
pp["procedures"]["D4910"] = _uc("Yes", "80%", ["4 Per 12 Months"], [("4 Per 12 Months", ["D4910", "D1110"])])
check("…D1110 in D4910's group → Yes", qs(build_prefill(pp, "In")).get(D4910_SHARE), "Yes")
nd = uc_export()
nd["financial_accumulators"] = []
check("…no accumulator: 'Per Calendar Year' → Day 1", fields(build_prefill(nd, "In")).get("insuranceDetails.planDay"), "1")

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
