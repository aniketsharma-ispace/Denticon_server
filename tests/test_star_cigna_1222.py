"""
Star Dental (ClientID 19) Cigna Fill Form: BPO feedback of 12/22.

  1. A covered code with no age stated: Age Limit 99.
  2. (D9947 "not available on website" filled No Frequency / 60%: fixed
     12/23, see tests/test_star_jefferson_cigna_1223.py.)
  3. Deductibles and their met amounts whatever period Cigna names on them
     ("Individual Plan Year Deductible", "... Lifetime ...").
  4. D2740 not covered: "Are major paid at prep or seat date?" blank.
  5. Ortho Maximum / used from a maximum covering ortho with other
     non-general classes ("Orthodontics,TMJ").
  6. Yearly Maximum not on the website, or unlimited: 99999.
  7. D1110 / D4910 History with two or more dates (Cigna lists them one per
     line).

Synthetic exports only.

Run:  python tests/test_star_cigna_1222.py
"""

import copy
import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

from sabrina.star_dental.prefill import build_prefill, _history     # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


NET = {"networkId": "P0010", "networkName": "TOTAL"}


def proc(code, covered, member="", freq="", hist=None):
    return {"procedure_code": code, "covered": covered,
            "benefit_status": "Covered" if covered else "Not a covered service",
            "coinsurance_member_pct": member, "frequency_limit": freq,
            "history_date": "No history on file",
            "api_details": {"history_dates": hist or []}}


def export(ded_desc="Individual Calendar Year Deductible", fam_desc="Family Calendar Year Deductible",
           ortho_max=None, annual=True, annual_amount="$2,000.00", d2740=False):
    maxes = []
    if annual:
        maxes.append({"desc": "Individual Calendar Year Maximum", "amount": annual_amount, "met": "$222.20",
                      "remaining": "$1,777.80", "covers": "IND", "classCode": "1,2,3,9",
                      "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative,Implants",
                      **NET})
    if ortho_max:
        maxes.append({**ortho_max, **NET})
    return {
        "source": "Cigna Portal",
        "summary": {"patient_id": "U1", "group_number": "1", "group_name": "ACME", "plan_type": "DENTAL PPO"},
        "patient": {"name": "P", "dob": "02/16/1995", "relationship": "Subscriber"},
        "plan_details": {"account_name": "ACME", "account_number": "1", "plan_type": "DENTAL PPO",
                         "plan_renews": "Every Calendar Year", "network": {"id": "P0010", "name": "TOTAL"}},
        "financials": {
            "maximum_records": maxes,
            "deductible_records": [
                {"desc": ded_desc, "amount": "$50.00", "met": "$20.00", "remaining": "$30.00", "covers": "IND",
                 "classCode": "2,3", "classDesc": "Basic Restorative,Major Restorative", **NET},
                {"desc": fam_desc, "amount": "$150.00", "met": "$40.00", "remaining": "$110.00", "covers": "FAM",
                 "classCode": "2,3", "classDesc": "Basic Restorative,Major Restorative", **NET}]},
        "coinsurance": [{"network": "TOTAL", "network_id": "P0010", "category": "Orthodontics",
                         "patient_pays": "50%"}],
        "frequencies": [],
        "age_limits": [{"network": "TOTAL", "network_id": "P0010", "type": "Ortho Age Limitation", "age": "19"}],
        "notes": {},
        "procedures": {"results": [
            proc("D0120", True, "0%", "Twice Per Calendar Year", ["2026-03-02"]),
            proc("D1110", True, "0%", "Twice Per Calendar Year", ["2026-06-10", "2026-01-12"]),
            proc("D4910", True, "20%", "Four Per Calendar Year", ["2026-09-01", "2026-05-20", "2026-02-11"]),
            proc("D1208", True, "0%", "Once Per Calendar Year"),
            proc("D1351", False),
            proc("D2740", d2740, "50%" if d2740 else "", "Once Per 60 Consecutive Months" if d2740 else ""),
        ]},
    }


def fill(payload):
    r = build_prefill(payload, "")
    fields = {f["name"]: f["value"] for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    questions = {q["question"]: q["value"] for q in r["questions"]}
    return fields, grid, questions


AMOUNTS = ("insuranceDetails.individualDeductible", "benefitsInfo.individualMetAmount",
           "insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount")
PREP_SEAT = "Aremajorpaidatpreporseatdate?"

print("── 1. COVERED CODE, NO AGE STATED → 99 ──")
f, g, q = fill(export())
check("D1208 covered, no age → 99", g.get(("D1208", "ageLimit")), "99")
check("D1206 (reads D1208) covered, no age → 99", g.get(("D1206", "ageLimit")), "99")
_stated = export()
_stated["procedures"]["results"][3]["api_details"]["age_limit"] = "Exclude after age 16"
# Star Cigna fills the next age since user 12/24: "Exclude after age 16" → 17.
check("a stated 'Exclude after age 16' → 17 (next age)", fill(_stated)[1].get(("D1208", "ageLimit")), "17")
_nc = export()
_nc["procedures"]["results"] = [p for p in _nc["procedures"]["results"] if p["procedure_code"] != "D1351"]
_nc["procedures"]["results"].append(proc("D1351", True, "0%", "Once Per 36 Consecutive Months"))
check("D1351 covered, no age → 99", fill(_nc)[1].get(("D1351", "ageLimit")), "99")
_none = export()
_none["procedures"]["results"] = [p for p in _none["procedures"]["results"] if p["procedure_code"] != "D1208"]
check("a code not looked up stays blank", fill(_none)[1].get(("D1208", "ageLimit")), None)

print("── 3. DEDUCTIBLES WHATEVER THE PERIOD ──")
for ind, fam in (("Individual Calendar Year Deductible", "Family Calendar Year Deductible"),
                 ("Individual Policy Year Deductible", "Family Policy Year Deductible"),
                 ("Individual Plan Year Deductible", "Family Plan Year Deductible"),
                 ("Individual Benefit Year Deductible", "Family Benefit Year Deductible"),
                 ("Individual Lifetime Deductible", "Family Lifetime Deductible"),
                 ("", "")):
    f3 = fill(export(ind, fam))[0]
    check(f"deductibles and met: {ind or '(no description)'}",
          [f3.get(k) for k in AMOUNTS], ["50", "20", "150", "40"])
_ortho_ded = export("Individual Lifetime Deductible", "Family Lifetime Deductible")
for rec in _ortho_ded["financials"]["deductible_records"]:
    rec.update(classCode="4", classDesc="Orthodontics")
check("an ortho-only deductible is not the plan's (no plan deductible: 0, user 12/22)",
      fill(_ortho_ded)[0].get("insuranceDetails.individualDeductible"), "0")

print("── 4. D2740 NOT COVERED → PREP OR SEAT BLANK ──")
check("D2740 not covered → blank", q.get(PREP_SEAT), None)
check("D2740 covered → Seat", fill(export(d2740=True))[2].get(PREP_SEAT), "Seat")

print("── 5. ORTHO MAXIMUM / USED ──")
_lifetime = {"desc": "Individual Lifetime Maximum", "amount": "$1,500.00", "met": "$300.00",
             "remaining": "$1,200.00", "covers": "IND", "planPeriodCode": "LFT"}
for classes, desc in (("4", "Orthodontics"), ("4,7", "Orthodontics,Class 7"), ("4,5", "Orthodontics,TMJ")):
    f5 = fill(export(ortho_max={**_lifetime, "classCode": classes, "classDesc": desc}))[0]
    check(f"ortho max classes {classes} → 1500 / 300",
          (f5.get("benefitsInfo.orthoMaximumAmount"), f5.get("benefitsInfo.orthoUsedAmount")), ("1500", "300"))
_unscoped = export()
_unscoped["financials"]["maximum_records"].append({**_lifetime, "classCode": "4", "classDesc": "Orthodontics"})
f5 = fill(_unscoped)[0]
check("ortho max with no network fields → 1500 / 300",
      (f5.get("benefitsInfo.orthoMaximumAmount"), f5.get("benefitsInfo.orthoUsedAmount")), ("1500", "300"))
f5 = fill(export())[0]
check("the yearly maximum is never taken as the ortho maximum (none: 0, user 12/22)",
      f5.get("benefitsInfo.orthoMaximumAmount"), "0")

print("── 6. YEARLY MAXIMUM NOT AVAILABLE / UNLIMITED → 99999 ──")
check("stated $2,000 kept", f.get("insuranceDetails.yearlyMaxAmount"), "2000")
check("no yearly maximum → 99999", fill(export(annual=False))[0].get("insuranceDetails.yearlyMaxAmount"), "99999")
check("Unlimited → 99999",
      fill(export(annual_amount="Unlimited"))[0].get("insuranceDetails.yearlyMaxAmount"), "99999")
check("9999999.99 → 99999",
      fill(export(annual_amount="$9,999,999.99"))[0].get("insuranceDetails.yearlyMaxAmount"), "99999")
_nofin = export()
del _nofin["financials"]["maximum_records"]
check("no maximum data in the export at all → 99999 (BPO 12/24, appt 441252; was blank)",
      fill(_nofin)[0].get("insuranceDetails.yearlyMaxAmount"), "99999")

print("── 7. HISTORY WITH SEVERAL DATES ──")
check("D1110 two dates", g.get(("D1110", "history")), "06/10/2026, 01/12/2026")
check("D4910 three dates", g.get(("D4910", "history")), "09/01/2026, 05/20/2026, 02/11/2026")
check("D0120 one date", g.get(("D0120", "history")), "03/02/2026")
check("_history: new lines and commas", _history("06/10/2026\n01/12/2026, 2025-11-03"),
      "06/10/2026, 01/12/2026, 11/03/2025")

print("── FAMILY PREVENTATIVE? / DIAGNOSTIC? ALWAYS 0 (user 12/22) ──")
FAMILY_QS = ("insuranceDetails.familyDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesDiag")
_cls1 = export()
for rec in _cls1["financials"]["deductible_records"]:
    rec.update(classCode="1,2,3", classDesc="Diagnostic and Preventive,Basic Restorative,Major Restorative")
check("class 1 under the deductible: still 0 / 0", [fill(_cls1)[0].get(k) for k in FAMILY_QS], ["0", "0"])
_noded = export()
_noded["financials"]["deductible_records"] = []
f8 = fill(_noded)[0]
check("no deductible: 0 / 0", [f8.get(k) for k in FAMILY_QS], ["0", "0"])

print("── DEDUCTIBLES: NONE ON THE PORTAL → 0 (user 12/22) ──")
check("no deductible on the portal: deductibles and met 0", [f8.get(k) for k in AMOUNTS], ["0", "0", "0", "0"])
check("stated deductibles kept", [f.get(k) for k in AMOUNTS], ["50", "20", "150", "40"])
_ind_only = export()
_ind_only["financials"]["deductible_records"] = _ind_only["financials"]["deductible_records"][:1]
check("individual only: family 3 x 50 = 150, met the individual's 20 (Cigna rule)",
      [fill(_ind_only)[0].get(k) for k in AMOUNTS], ["50", "20", "150", "20"])
_nodata = export()
del _nodata["financials"]["deductible_records"]
# (Family Met there was already 0 before 12/22; not this rule.)
check("no deductible data in the export at all → deductibles and individual met blank",
      [fill(_nodata)[0].get(k) for k in AMOUNTS[:3]], [None, None, None])

print("── OTHER AMOUNTS: A NUMBER ON THE PORTAL IS FILLED, NONE → 0 (user 12/22) ──")
ORTHO = ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount",
         "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount")
check("no ortho maximum / deductible on the portal → 0", [f.get(k) for k in ORTHO], ["0", "0", "0", "0"])
fo = fill(export(ortho_max={**_lifetime, "classCode": "4", "classDesc": "Orthodontics"}))[0]
check("a stated ortho maximum is filled (1500 / 300)", [fo.get(k) for k in ORTHO[:2]], ["1500", "300"])
check("Yearly Max Used stated: 222.20", f.get("benefitsInfo.yearlyMaxUsed"), "222.20")
check("no yearly maximum: Yearly Max 99999, Used 0",
      [fill(export(annual=False))[0].get(k) for k in ("insuranceDetails.yearlyMaxAmount",
                                                      "benefitsInfo.yearlyMaxUsed")], ["99999", "0"])
check("no maximum data in the export at all → ortho maximum blank",
      fill(_nofin)[0].get("benefitsInfo.orthoMaximumAmount"), None)

print("── FAMILY ? LABELS; BRUXISM ONLY ALWAYS YES (user 12/22) ──")
_r = build_prefill(export(), "")
_fam = {x["name"]: x for x in _r["fields"]}
FAMILY_QS = ("insuranceDetails.familyDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesDiag")
check("Family ? carry the form's label and No as a dropdown's second choice",
      [(_fam[k].get("field_labels", [])[:1], _fam[k].get("option_fallback")) for k in FAMILY_QS],
      [(["FAMILY PREVENTATIVE?*"], "No"), (["FAMILY DIAGNOSTIC?*"], "No")])
check("D9944 Bruxism only? Yes", q.get("D9944Bruxismonly?"), "Yes")
_nc9944 = export()
_nc9944["procedures"]["results"].append(proc("D9944", False))
check("D9944 Bruxism only? Yes even with D9944 Not Covered", fill(_nc9944)[2].get("D9944Bruxismonly?"), "Yes")
_bq = [x for x in _r["questions"] if x["question"] == "D9944Bruxismonly?"]
check("Bruxism carries both wordings of the label",
      bool(_bq) and {"D9944 Bruxism only?*", "Is this for Bruxism Only?*"} <= set(_bq[0].get("form_labels", [])),
      True)

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
