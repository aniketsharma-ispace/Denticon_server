"""
Star Dental (ClientID 19), MetLife Fill Form: the BPO findings of 12/16
(apps 431369 / 554696, MetLife New Plan).

  * RELATION TO INSURED: MetLife's "Dependent" is left blank (it was "Child").
    Since 12/17 (BPO, every Star carrier) only Self / Spouse are sent.
  * Frequencies in the website's months: "1 TIME IN 24 MONTHS" → 1X24Months
    (it was 1X2Year). Since 12/17 (user: every MetLife of every client as
    Smile Partners) a limit stated in years reads as on Smile's form too:
    "1 TIME IN 7 YEARS" → 1X7Years (the panel picks Year / Years alike).
  * Dependent Age Limit?: the child's orthodontic age ("Maximum age for
    orthodontics: Child: 19"), not the non-orthodontic dependent age 26.
  * IND / FAMILY PREVENTATIVE? and DIAGNOSTIC?: No from the Deductibles
    footnote, also when Covered Services never loaded.
  * DOES PLAN HAS OON BENEFITS?: Yes when the export doesn't say.
  * FAMILY MAX:$: 0.

Every export below is made up.

Run:  python tests/test_star_metlife_1216.py
"""

import copy
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from sabrina.star_dental import prefill as ST  # noqa: E402
from sabrina.star_dental.carriers.metlife import prefill as STML  # noqa: E402

FAILS = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n         got  {got!r}\n         want {want!r}"))
    if not ok:
        FAILS.append(label)


def proc(code, freq, pct="80%", ded="YES", age="0-99"):
    return {"procedure_code": code, "frequency_limit": freq, "benefit_level": pct, "deductible": ded,
            "age_limit": age, "description": code, "late_date_of_service": "", "network_fee": "$1.00",
            "patient_responsibility": "20%"}


EXPORT = {
    "scraped_for_client": {"id": 19, "name": "Star Dental"},
    "subscriber_info": {"relation": "Subscriber", "dob": "01/01/1980"},
    "benefit_coverage": {
        "codes_not_returned": [], "provider_network_status": "In-Network",
        "procedures": [
            proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%", "NO"),
            proc("D0210", "1 TIME IN 60 MONTHS", "100%", "NO"),
            proc("D2391", "1 TIME IN 24 MONTHS"),
            proc("D4341", "1 TIME IN 24 MONTHS"),
            proc("D9310", "1 TIME IN 12 MONTHS", "50%"),
            proc("D2740", "1 TIME IN 7 CALENDAR YEARS", "50%"),
            proc("D8080", "No Limitations", "50%", "NO", "0-19"),
        ]},
    "metlife_data": {
        "covered_services": [],
        "deductible_notes": ["No deductible applies for Diagnostic & Preventive services",
                             "This deductible can be combined with other types of procedures, such as TMJ or Periodontics."],
        "financials": {
            "annual_max": {"total": "$ 1500.00 total", "used": "$ 100.00 used to date", "remaining": "$ 1400.00 remaining"},
            "deductible_ind": {"total": "$ 50.00 total", "used": "$ 0.00 paid to date", "remaining": "$ 50.00 remaining"},
            "deductible_fam": {"total": "$ 150.00 total", "used": "$ 0.00 paid to date", "remaining": "$ 150.00 remaining"},
            "ortho_lifetime": {"category": "Orthodontics", "total": "$ 1500.00 total", "used": "$ 0.00 used to date",
                               "remaining": "$ 1500.00 remaining"}},
        "financials_network": "In-Network",
        "patient": {"relationship": "Dependent", "dob": "01/01/2015"},
        "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "ACME"},
        "provider_info": {"provider_network_status": "In-Network"},
        "provisions": [
            {"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"},
            {"rule": "Maximum child age", "value": "Maximum age for non-orthodontic services for a child: 26, End Of Month"},
            {"rule": "Orthodontic Coverage", "value": "Orthodontics is covered under this plan Percentage considered at initial ortho placement: 33%"},
            {"rule": "Maximum age for orthodontics",
             "value": "Child: 19, End Of Month Student: 19, End Of Month Employee: Not Covered Spouse: Not Covered"},
        ]},
}


def fill(raw):
    r = ST.build_prefill(raw, "In")
    fields = {f["name"]: f["value"] for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    return fields, grid


F, G = fill(EXPORT)
print("── RELATION ──")
check("Dependent → blank (Star's form has no Dependent option)", F.get("demographic.relationToInsured"), None)
for said, want in (("Subscriber", "Self"), ("Spouse", "Spouse"), ("Child", None)):
    raw = copy.deepcopy(EXPORT)
    raw["metlife_data"]["patient"]["relationship"] = said
    check(f"{said} → {want}", fill(raw)[0].get("demographic.relationToInsured"), want)

print("── FREQUENCY IN MONTHS ──")
check("24 / 60 / 12 months stay months",
      [G.get((c, "frequency")) for c in ("D2391", "D4341", "D0210", "D9310")],
      ["1X24Months", "1X24Months", "1X60Months", "1X12Months"])
r = ST.build_prefill(EXPORT, "In")
check("SRP Quads per day? stays blank for Star / MetLife",
      [q for q in r["questions"] if q["question"] == "SRPQuadsperday?"], [])
check("a limit in years reads as on Smile's form (2X1Year, 1X7Years; 12/17)",
      [G.get((c, "frequency")) for c in ("D0120", "D2740")], ["2X1Year", "1X7Years"])
check("form_frequency: qualified months, years as Smile, no limit left alone",
      [STML.form_frequency(v) for v in ("1 per quadrant in any 36 month period", "1 TIME IN 5 CALENDAR YEARS",
                                        "No Limitations", "1 TIME IN 999 MONTHS")],
      ["1X36Months", "1X5Years", None, "1XLifetime"])

print("── DEPENDENT AGE LIMIT? ──")
check("the child's orthodontic age 19, not the non-orthodontic 26", G.get(("DependentAgeLimit?", "ageLimit")), "19")
raw = copy.deepcopy(EXPORT)
raw["metlife_data"]["provisions"][-1]["value"] = ("Child: Not Covered Student: Not Covered "
                                                 "Employee: No age limit Spouse: No age limit")
check("Child: Not Covered → blank (never the plan's 26)", fill(raw)[1].get(("DependentAgeLimit?", "ageLimit")), None)
raw["metlife_data"]["provisions"].pop()
check("no orthodontic age provision → blank", fill(raw)[1].get(("DependentAgeLimit?", "ageLimit")), None)
check("Child: No age limit → 99",
      STML._ortho_child_age({"maximum age for orthodontics": "Child: No age limit Student: No age limit"}), "99")

print("── DEDUCTIBLE APPLIES, OON, FAMILY MAX ──")
check("IND / FAMILY PREVENTATIVE? and DIAGNOSTIC? = No from the footnote, Covered Services empty",
      [F.get(f"insuranceDetails.{w}DeductibleApplies{k}") for w in ("individual", "family") for k in ("Prev", "Diag")],
      ["No"] * 4)
raw = copy.deepcopy(EXPORT)
raw["metlife_data"]["deductible_notes"] = []
check("no footnote and no Covered Services → left blank",
      [fill(raw)[0].get(f"insuranceDetails.individualDeductibleApplies{k}") for k in ("Prev", "Diag")], [None, None])
check("DOES PLAN HAS OON BENEFITS? defaults to Yes", F.get("insuranceDetails.planHasOonBenefits"), "Yes")
check("FAMILY MAX:$ = 0", F.get("insuranceDetails.familyMaxAmount"), "0")
names = [f["name"] for f in ST.build_prefill(EXPORT, "In")["fields"]]
check("no field sent twice", sorted({n for n in names if names.count(n) > 1}), [])

print("── STAR METLIFE OBSERVATION: PRE-AUTHORIZE OVER DEFAULT ──")
blank_overrides = STML.form_only(EXPORT, {"_raw": EXPORT})
check("Pre-Authorize Over defaults to 300 and Crown Downgrade has a clear directive",
      [(item.get("name") or item.get("question"), item.get("value"), item.get("replace"), item.get("clear"))
       for item in blank_overrides
       if item.get("name") == "insuranceDetails.preAuthRequiredAmount"
       or item.get("question") == "CrownDowngradebasedonmaterial?"],
      [("insuranceDetails.preAuthRequiredAmount", "300", True, None),
       ("CrownDowngradebasedonmaterial?", None, True, True)])
result = ST.build_prefill(EXPORT, "In")
check("Pre-Authorize Over is sent as 300",
      [f["value"] for f in result["fields"] if f["name"] == "insuranceDetails.preAuthRequiredAmount"],
      ["300"])
check("Crown Downgrade is sent as an explicit clear instruction",
      [(q["value"], q.get("clear")) for q in result["questions"]
       if q["question"] == "CrownDowngradebasedonmaterial?"],
      [(None, True)])

print()
if FAILS:
    print(f"{len(FAILS)} FAILED")
    sys.exit(1)
print("all passed")
