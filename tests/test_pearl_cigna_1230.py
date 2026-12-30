"""
Pearl Street Dental Partners (ClientID 16), Cigna (user 12/30):

  1. "Did not update age of D2991, D2930. If age is not available for a
     covered code, update 99": every code row with an Age Limit cell
     (D1206, D1208, D1351, D1510, D2751, D2930/D2931, D2991, D9230) gets 99
     when its code is covered and no age is stated. A stated age, a Not
     Covered row and a code not looked up are left as they are.
  2. "D4341 Perio Scaling LL / LR / UL / UR - Do not update NH in history.
     This field should be blank": the four SRP quadrant History rows
     (Sabrina039-042) are not sent on Cigna. Other carriers still fill NH.
  3. ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT: from the website (an
     ortho-only deductible record); none listed -> 0.
  4. PRE-AUTHORIZE OVER $: the website's amount (notes.predetermination_amount).
  5. Family Deductible: whatever the website shows; no Individual Ded x 3
     (or INDIVIDUAL-account copy); no family deductible listed -> 0.

Synthetic exports only. Run: python tests/test_pearl_cigna_1230.py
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

from sabrina.pearl_street.prefill import build_prefill as pearl, _covered_ages_99, _srp_quadrants  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


NET = {"networkId": "P0010", "networkName": "TOTAL"}
SRP_ROWS = ("Sabrina039", "Sabrina040", "Sabrina041", "Sabrina042")


def proc(code, covered, member="", freq=""):
    return {"procedure_code": code, "covered": covered,
            "benefit_status": "Covered" if covered else "Not a covered service",
            "coinsurance_member_pct": member or ("N/A" if not covered else ""),
            "frequency_limit": freq or ("Not Applicable" if covered else "No benefits for this service"),
            "history_date": "No history on file",
            "api_details": {"history_dates": []}}


def export(procs, sealant_age="Exclude after age 13"):
    freqs = []
    if sealant_age:
        freqs.append({"procedure_code": "D1351", "procedure": "Topical Sealant Application",
                      "limit": "Once Per 36 Consecutive Months", "age_limitation": sealant_age,
                      "network": "TOTAL", "network_id": "P0010"})
    return {
        "source": "Cigna Portal",
        "summary": {"patient_id": "U1", "group_number": "1", "group_name": "ACME", "plan_type": "DENTAL PPO"},
        "patient": {"name": "P", "dob": "02/16/1995", "relationship": "Subscriber"},
        "plan_details": {"account_name": "ACME", "account_number": "1", "plan_type": "DENTAL PPO",
                         "plan_renews": "Every Calendar Year", "network": {"id": "P0010", "name": "TOTAL"}},
        "financials": {"maximum_records": [
            {"desc": "Individual Calendar Year Maximum", "amount": "$1,500.00", "met": "$0.00",
             "remaining": "$1,500.00", "covers": "IND", "classCode": "1,2,3,9",
             "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative,Implants", **NET}],
            "deductible_records": []},
        "coinsurance": [],
        "frequencies": freqs,
        "age_limits": [],
        "notes": {},
        "procedures": {"results": [proc("D0120", True, "0%", "Twice Per Calendar Year")] + procs},
    }


def fill(payload):
    return {(g["code"], g["column"]): g["value"] for g in pearl(copy.deepcopy(payload), "In")["grid"]}


print("── 1. COVERED CODE, NO AGE STATED → AGE LIMIT 99 (Cigna) ──")
_covered = export([proc("D2991", True, "10%", "Once Per 36 Consecutive Months"),
                   proc("D2930", True, "10%", "Once Per 60 Consecutive Months"),
                   proc("D2931", True, "10%", "Once Per 60 Consecutive Months"),
                   proc("D1351", True, "0%", "Once Per 36 Consecutive Months"),
                   proc("D4341", True, "10%")])
g = fill(_covered)
check("D2991 covered, no age → 99", g.get(("D2991", "ageLimit")), "99")
check("D2930 / D2931 covered, no age → 99", g.get(("D2930", "ageLimit")), "99")
check("D1351 'Exclude after age 13' → 13 (stated age kept)", g.get(("D1351", "ageLimit")), "13")
check("the codes' % still filled (D2991 90%)", g.get(("D2991", "percentage")), "90%")
g = fill(export([proc("D2991", False), proc("D2930", False), proc("D2931", False)]))
check("D2991 / D2930 Not Covered → no 99",
      [g.get(("D2991", "ageLimit")), g.get(("D2930", "ageLimit"))], [None, None])
g = fill(export([]))
check("D2991 / D2930 not looked up → no 99",
      [g.get(("D2991", "ageLimit")), g.get(("D2930", "ageLimit"))], [None, None])
check("_covered_ages_99: % above 0 only; Subscriber / Dependent rows never",
      [(x["code"], x["value"]) for x in _covered_ages_99(
          [{"code": "D2991", "column": "percentage", "value": "80%"},
           {"code": "D1510", "column": "percentage", "value": "0"},
           {"code": "D9230", "column": "percentage", "value": "50%"},
           {"code": "D9230", "column": "ageLimit", "value": "18"},
           {"code": "SubscriberAgeLimit?", "column": "percentage", "value": "50%"}])],
      [("D2991", "99")])

print("── 2. D4341 PERIO SCALING LL / LR / UL / UR HISTORY BLANK (Cigna) ──")
g = fill(_covered)
check("D4341's own History still NH", g.get(("D4341", "history")), "NH")
check("the four quadrant History rows not sent (no NH)",
      [g.get((r, "history")) for r in SRP_ROWS], [None, None, None, None])
check("other carriers keep the rule: NH on the four rows when D4341's History is NH",
      [x["value"] for x in _srp_quadrants([{"code": "D4341", "column": "history", "value": "NH"}])],
      ["NH", "NH", "NH", "NH"])

print("── 3-5. ORTHO DED / PRE-AUTHORIZE OVER / FAMILY DEDUCTIBLE (Cigna) ──")


def ded(desc, amount, met, covers, classes, class_desc):
    return {"desc": desc, "amount": amount, "met": met, "covers": covers,
            "classCode": classes, "classDesc": class_desc, **NET}


IND = ded("Individual Calendar Year Deductible", "$50.00", "$20.00", "IND", "2,3,9",
          "Basic Restorative,Major Restorative,Implants")
FAM = ded("Family Calendar Year Deductible", "$175.00", "$20.00", "FAM", "2,3,9",
          "Basic Restorative,Major Restorative,Implants")
ORTHO = ded("Individual Lifetime Deductible", "$100.00", "$40.00", "IND", "4", "Orthodontics")


def fields(records, notes=None, account="ACME"):
    payload = export([])
    payload["financials"]["deductible_records"] = records
    payload["plan_details"]["account_name"] = account
    payload["notes"] = notes or {}
    return {f["name"]: f["value"] for f in pearl(payload, "In")["fields"]}


f = fields([IND, FAM])
check("no ortho-only deductible on the website → Ortho Ded Amount 0",
      f.get("benefitsInfo.orthoDedAmount"), "0")
check("no ortho-only deductible on the website → Ortho Ded Met Amount 0",
      f.get("benefitsInfo.orthoDedMetAmount"), "0")
check("family deductible on the website → its amount (175, not 3 x 50)",
      f.get("insuranceDetails.familyDeductible"), "175")
f = fields([IND, FAM, ORTHO])
check("ortho-only deductible on the website → its amount / met (100 / 40)",
      [f.get("benefitsInfo.orthoDedAmount"), f.get("benefitsInfo.orthoDedMetAmount")], ["100", "40"])
f = fields([])
check("no deductible records at all → Ortho Ded / Met 0",
      [f.get("benefitsInfo.orthoDedAmount"), f.get("benefitsInfo.orthoDedMetAmount")], ["0", "0"])
f = fields([IND])
check("no family deductible on the website → 0 (no Individual Ded x 3)",
      f.get("insuranceDetails.familyDeductible"), "0")
f = fields([IND], account="GA INDIVIDUAL 2")
check("INDIVIDUAL account, no family deductible → 0 (no individual copy)",
      f.get("insuranceDetails.familyDeductible"), "0")
f = fields([IND, FAM], notes={"predetermination_amount": "200"})
check("Pre-Authorize Over = the website's amount (200)",
      f.get("insuranceDetails.preAuthRequiredAmount"), "200")
f = fields([IND, FAM], notes={"predetermination_amount": "$250.00"})
check("Pre-Authorize Over '$250.00' → 250.00",
      f.get("insuranceDetails.preAuthRequiredAmount"), "250.00")
f = fields([IND, FAM])
check("no amount on the website → Pre-Authorize Over not sent",
      f.get("insuranceDetails.preAuthRequiredAmount"), None)

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
