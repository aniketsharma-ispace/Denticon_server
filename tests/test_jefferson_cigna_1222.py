"""
Jefferson (ClientID 11) Cigna Fill Form: BPO feedback of 12/22.

  * A covered code with no age stated: Age Limit 99 (D1206, D1208, D1351,
    D1354, D2991, D8090).
  * Subscriber Age Limit? not 0 when ortho is covered (blank).
  * Deductibles and met amounts whatever period Cigna names on them (they
    read as 0 for "Plan Year" / "Lifetime" deductibles).
  * D2740 not covered: Prep? / Seat? blank (already so since 12/18).
  * Yearly Maximum not on the website, or unlimited: 99999.
  * Ortho maximum in a "4,7" record (Smile's reading): no longer 0.

Not covered here (need the export / fill report): ORTHO MAXIMUM COVERED on
the page, Dependent Age Limit? NAL, D6069, D1206 / D1208 / D1351 %.

Synthetic exports only.

Run:  python tests/test_jefferson_cigna_1222.py
"""

import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

from sabrina.jefferson.prefill import build_prefill     # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


NET = {"networkId": "P0010", "networkName": "TOTAL"}


def proc(code, covered, member="", freq="", age=None):
    details = {"history_dates": []}
    if age:
        details["age_limit"] = age
    return {"procedure_code": code, "covered": covered,
            "benefit_status": "Covered" if covered else "Not a covered service",
            "coinsurance_member_pct": member,
            "frequency_limit": freq if covered else "No benefits for this service",
            "history_date": "No history on file", "api_details": details}


def export(ded="Individual Calendar Year Deductible", fam="Family Calendar Year Deductible",
           annual="$2,000.00", ortho_classes="4", ortho_age="19", ortho=True, d2740=False):
    maxes = []
    if annual:
        maxes.append({"desc": "Individual Calendar Year Maximum", "amount": annual, "met": "$222.20",
                      "remaining": "$1,777.80", "covers": "IND", "classCode": "1,2,3,9",
                      "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative,Implants",
                      **NET})
    if ortho_classes:
        maxes.append({"desc": "Individual Lifetime Maximum", "amount": "$1,500.00", "met": "$300.00",
                      "remaining": "$1,200.00", "covers": "IND", "planPeriodCode": "LFT",
                      "classCode": ortho_classes, "classDesc": "Orthodontics,Class 7", **NET})
    return {
        "source": "Cigna Portal",
        "summary": {"patient_id": "U1", "group_number": "1", "group_name": "ACME", "plan_type": "DENTAL PPO"},
        "patient": {"name": "P", "dob": "02/16/2012", "relationship": "Child"},
        "plan_details": {"account_name": "ACME", "account_number": "1", "plan_type": "DENTAL PPO",
                         "plan_renews": "Every Calendar Year", "network": {"id": "P0010", "name": "TOTAL"}},
        "financials": {"maximum_records": maxes, "deductible_records": [
            {"desc": ded, "amount": "$50.00", "met": "$20.00", "remaining": "$30.00", "covers": "IND",
             "classCode": "2,3", "classDesc": "Basic Restorative,Major Restorative", **NET},
            {"desc": fam, "amount": "$150.00", "met": "$40.00", "remaining": "$110.00", "covers": "FAM",
             "classCode": "2,3", "classDesc": "Basic Restorative,Major Restorative", **NET}]},
        "coinsurance": [{"network": "TOTAL", "network_id": "P0010", "category": "Diagnostic and Preventive",
                         "patient_pays": "0%"}],
        "frequencies": [
            {"network": "TOTAL", "procedure_code": "D1208", "procedure": "Topical Fluoride",
             "age_limitation": "Exclude after age 18", "limit": "Once Per Calendar Year"},
            {"network": "TOTAL", "procedure_code": "D1351", "procedure": "Sealant",
             "limit": "Once Per 36 Consecutive Months"}],
        "age_limits": ([{"network": "TOTAL", "network_id": "P0010", "type": "Ortho Age Limitation **",
                         "age": ortho_age}] if ortho_age else []),
        "notes": {},
        "procedures": {"results": [
            proc("D0120", True, "0%", "Twice Per Calendar Year"),
            proc("D1206", False), proc("D1208", False), proc("D1351", False),
            proc("D1354", True, "0%", "Once Per Calendar Year"),
            proc("D2991", True, "0%", "Once Per Calendar Year", age="Exclude after age 15"),
            proc("D8080", ortho, "50%", "Not Applicable"), proc("D8090", ortho, "50%", "Not Applicable"),
            proc("D2740", d2740, "50%", "Once Per 60 Consecutive Months"),
        ]},
    }


def fill(payload):
    r = build_prefill(payload, "In")
    fields = {f["name"]: f["value"] for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    questions = {q["question"]: q["value"] for q in r["questions"]}
    return fields, grid, questions


AMOUNTS = ("insuranceDetails.individualDeductible", "benefitsInfo.individualMetAmount",
           "insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount")

print("── COVERED CODE, NO AGE STATED → 99 ──")
f, g, q = fill(export())
check("D1351 (D0120's %, no age in Frequency & Limitations) → 99", g.get(("D1351", "ageLimit")), "99")
# "Exclude after age 18" → 19 on Jefferson Cigna since 12/24 (user); D2991 keeps its number.
check("D1208 'Exclude after age 18' → 19", g.get(("D1208", "ageLimit")), "19")
check("D1206 reads D1208's 'Exclude after age 18' → 19", g.get(("D1206", "ageLimit")), "19")
check("D1354 → 99", g.get(("D1354", "ageLimit")), "99")
check("D2991 keeps its stated 15", g.get(("D2991", "ageLimit")), "15")
check("D8090 covered → 99", g.get(("D8090", "ageLimit")), "99")
f0, g0, q0 = fill(export(ortho=False))
check("D8090 not covered → 0, not 99", g0.get(("D8090", "ageLimit")), "0")

print("── SUBSCRIBER AGE LIMIT? NOT 0 WHEN ORTHO IS COVERED ──")
check("ortho covered, age 19: Dependent 19", g.get(("DependentAgeLimit?", "ageLimit")), "19")
check("ortho covered, age 19: Subscriber blank", g.get(("SubscriberAgeLimit?", "ageLimit")), None)
check("ortho not covered, age 19: Subscriber 0", g0.get(("SubscriberAgeLimit?", "ageLimit")), "0")
gn = fill(export(ortho_age="None"))[1]
check("no ortho age limit: Dependent 99, Subscriber 99",
      (gn.get(("DependentAgeLimit?", "ageLimit")), gn.get(("SubscriberAgeLimit?", "ageLimit"))), ("99", "99"))

print("── DEDUCTIBLES WHATEVER THE PERIOD ──")
for ind, fam in (("Individual Calendar Year Deductible", "Family Calendar Year Deductible"),
                 ("Individual Plan Year Deductible", "Family Plan Year Deductible"),
                 ("Individual Benefit Year Deductible", "Family Benefit Year Deductible"),
                 ("Individual Lifetime Deductible", "Family Lifetime Deductible")):
    check(f"deductibles and met: {ind}", [fill(export(ind, fam))[0].get(k) for k in AMOUNTS],
          ["50", "20", "150", "40"])

print("── D2740 NOT COVERED → PREP? / SEAT? BLANK ──")
check("D2740 not covered → both blank",
      (q.get("AreMajorServicesPaidonPrep?"), q.get("-or-Seat?")), (None, None))
q2 = fill(export(d2740=True))[2]
check("D2740 covered → Prep No, Seat Yes",
      (q2.get("AreMajorServicesPaidonPrep?"), q2.get("-or-Seat?")), ("No", "Yes"))

print("── YEARLY MAXIMUM NOT AVAILABLE / UNLIMITED → 99999 ──")
check("stated $2,000 kept", f.get("insuranceDetails.yearlyMaxAmount"), "2000")
check("no yearly maximum → 99999", fill(export(annual=None))[0].get("insuranceDetails.yearlyMaxAmount"), "99999")
check("Unlimited → 99999", fill(export(annual="Unlimited"))[0].get("insuranceDetails.yearlyMaxAmount"), "99999")
_nofin = export()
del _nofin["financials"]["maximum_records"]
check("no maximum data in the export at all → 99999 (BPO 12/24, appt 441252; was blank)",
      fill(_nofin)[0].get("insuranceDetails.yearlyMaxAmount"), "99999")

print("── ORTHO MAXIMUM IN A 4,7 RECORD ──")
for classes in ("4", "4,7"):
    fo = fill(export(ortho_classes=classes))[0]
    check(f"classes {classes}: ortho max 1500 / used 300, Lifetime",
          (fo.get("benefitsInfo.orthoMaximumAmount"), fo.get("benefitsInfo.orthoUsedAmount"),
           fo.get("benefitsInfo.orthoMaximumCovered")), ("1500", "300", "Lifetime"))

print("── D1206 / D1208 / D1351 % WHEN THE LOOKUP GAVE NO ANSWER ──")
check("Not Covered answers → D0120's 100%",
      [g.get((c, "percentage")) for c in ("D1206", "D1208", "D1351")], ["100%", "100%", "100%"])
_failed = export()
for r in _failed["procedures"]["results"]:
    if r["procedure_code"] in ("D1206", "D1208", "D1351"):
        r.update(covered=None, benefit_status="Benefit lookup failed", frequency_limit="",
                 api_details={"lookup_error": "Benefit lookup failed."})
gf = fill(_failed)[1]
check("failed lookups → D0120's 100%",
      [gf.get((c, "percentage")) for c in ("D1206", "D1208", "D1351")], ["100%", "100%", "100%"])
check("failed lookups → the Frequency & Limitations limit (D1208, D1351)",
      [gf.get((c, "frequency")) for c in ("D1208", "D1351")], ["1X1Year", "1X36Months"])
check("failed lookups → D1208's 'Exclude after age 18' → 19, D1351 none stated → 99",
      [gf.get((c, "ageLimit")) for c in ("D1208", "D1351")], ["19", "99"])
_missing = export()
_missing["procedures"]["results"] = [r for r in _missing["procedures"]["results"]
                                     if r["procedure_code"] not in ("D1206", "D1208", "D1351")]
check("not looked up at all → D0120's 100%",
      [fill(_missing)[1].get((c, "percentage")) for c in ("D1206", "D1208", "D1351")], ["100%"] * 3)
_own = export()
_own["procedures"]["results"].append(proc("D1351", True, "20%", "Once Per 36 Consecutive Months"))
_own["procedures"]["results"] = [r for r in _own["procedures"]["results"]
                                 if not (r["procedure_code"] == "D1351" and r["covered"] is False)]
check("a covered D1351 keeps its own 80%", fill(_own)[1].get(("D1351", "percentage")), "80%")

print("── D6069 ──")
_d6069 = export()
_d6069["procedures"]["results"].append(proc("D6069", True, "40%", "Once Per 60 Consecutive Months"))
check("its own answer (60%)", fill(_d6069)[1].get(("D6069", "percentage")), "60%")
_sib = export()
_sib["procedures"]["results"] += [
    {"procedure_code": "D6069", "covered": None, "benefit_status": "Benefit lookup failed",
     "frequency_limit": "", "api_details": {"lookup_error": "INVALID OR MISSING TOOTH"}},
    proc("D6067", True, "50%", "Once Per 60 Consecutive Months")]
check("failed lookup → D6067's 50%", fill(_sib)[1].get(("D6069", "percentage")), "50%")
_nc = export()
_nc["procedures"]["results"] += [proc("D6069", False), proc("D6067", True, "50%", "x")]
check("Not Covered stays 0, not a sibling's %", fill(_nc)[1].get(("D6069", "percentage")), "0")
check("nothing for it or its siblings → blank", g.get(("D6069", "percentage")), None)

print("── DEPENDENT AGE LIMIT? NEVER NAL ──")
import importlib                                                          # noqa: E402
_cg = importlib.import_module("sabrina.jefferson.carriers.cigna.prefill")
_orig = _cg._star_bpo_1218


def _boom(*a, **k):
    raise RuntimeError("an export corner the reader trips on")


_cg._star_bpo_1218 = _boom
try:
    fb, gb, qb = fill(export(ortho_age="None"))
finally:
    _cg._star_bpo_1218 = _orig
check("one reading failing: the spec's no-limit Dependent is 99, not NAL",
      gb.get(("DependentAgeLimit?", "ageLimit")), "99")
check("one reading failing: ORTHO MAXIMUM COVERED still Lifetime",
      fb.get("benefitsInfo.orthoMaximumCovered"), "Lifetime")
check("one reading failing: D1354 still 99", gb.get(("D1354", "ageLimit")), "99")

print("── ORTHO MAXIMUM COVERED ──")
_r = build_prefill(export(), "In")
_omc = [x for x in _r["fields"] if x["name"] == "benefitsInfo.orthoMaximumCovered"]
check("Lifetime by name, its label as a fallback; no Yes sent to it (fill 12/22: 'kept existing')",
      [(x["value"], x.get("field_labels", [])[:1]) for x in _omc], [("Lifetime", ["Ortho Maximum Covered*"])])

print("── FAMILY PREVENTATIVE? / DIAGNOSTIC? ALWAYS 0; NO DEDUCTIBLE → 0 (user 12/22) ──")
FAMILY_QS = ("insuranceDetails.familyDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesDiag")
_cls1 = export()
for rec in _cls1["financials"]["deductible_records"]:
    rec.update(classCode="1,2,3", classDesc="Diagnostic and Preventive,Basic Restorative,Major Restorative")
check("class 1 under the family deductible: still 0 / 0",
      [fill(_cls1)[0].get(k) for k in FAMILY_QS], ["0", "0"])
_noded = export()
_noded["financials"]["deductible_records"] = []
fd = fill(_noded)[0]
check("no deductible: 0 / 0", [fd.get(k) for k in FAMILY_QS], ["0", "0"])
check("no deductible on the portal: deductibles and met 0", [fd.get(k) for k in AMOUNTS], ["0", "0", "0", "0"])
check("stated deductibles kept", [f.get(k) for k in AMOUNTS], ["50", "20", "150", "40"])
_fam = {x["name"]: x for x in build_prefill(export(), "In")["fields"]}
check("Family ? carry the form's label and No as a dropdown's second choice",
      [(_fam[k].get("field_labels", [])[:1], _fam[k].get("option_fallback")) for k in FAMILY_QS],
      [(["FAMILY PREVENTATIVE?*"], "No"), (["FAMILY DIAGNOSTIC?*"], "No")])

print("── IS THIS FOR BRUXISM ONLY? BLANK (user 12/23; always Yes 12/22); D4910 YES/NO FILLED ──")
check("Bruxism Only blank", q.get("IsthisforBruxismOnly?"), None)
_d9944_nc = export()
_d9944_nc["procedures"]["results"].append(proc("D9944", False))
check("Bruxism Only blank with D9944 Not Covered", fill(_d9944_nc)[2].get("IsthisforBruxismOnly?"), None)
_d9944_c = export()
_d9944_c["procedures"]["results"].append(proc("D9944", True, "50%", "Once Per Calendar Year"))
check("Bruxism Only blank with D9944 covered", fill(_d9944_c)[2].get("IsthisforBruxismOnly?"), None)
check("no D4910 or D4341 looked up: D4910 Yes/No blank (nothing to read)", g.get(("D4910", "covered")), None)
_p = export()
_p["procedures"]["results"].append(proc("D4910", True, "20%", "Four Per Calendar Year"))
# D4910's Yes/No: filled from D4910's / D4341's % 12/22, blank since BPO 12/24
# (appt 457849: "Leave the Covered field of D4910 – Perio Maintenance blank").
check("D4910 covered 80% → Yes/No blank (12/24)", fill(_p)[1].get(("D4910", "covered")), None)
_p = export()
_p["procedures"]["results"].append(proc("D4910", False))
check("D4910 Not Covered → Yes/No blank (12/24)", fill(_p)[1].get(("D4910", "covered")), None)
_p = export()
_p["procedures"]["results"].append(proc("D4341", True, "20%", "Once Per 24 Consecutive Months"))
check("D4910 not looked up, D4341 covered → Yes/No blank (12/24)", fill(_p)[1].get(("D4910", "covered")), None)

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
