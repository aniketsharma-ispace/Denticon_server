"""
Pearl Street Dental Partners (ClientID 16), Cigna, fill report of 12/31:

  1. Are Major Services Paid on Prep? / -or- Seat?: "It is default seat when
     Major (D2740) services are covered" -> Prep No, Seat Yes; D2740 Not
     Covered -> both blank.
  2. If Yes Covered as Major? and Is D8670 ... adult dentition a covered
     benefit?: blank.
  3. Are D2620 / D2630 / D2642 / D2643 Downgraded?: the Yes/No (C-question)
     cell blank; Frequency and Percentage still filled from the website.
  4. Are Composite Fillings Covered on Posterior Teeth?: D2391 with an
     alternate benefit -> No, without one -> Yes (a covered question, not a
     downgrade one); D2391 Not Covered -> No.
  5. Subscriber / Dependent Age Limit?: Ortho age "None" -> 99 for both (was NAL).
  6. FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: "default No whenever there is
     no family deductible" (was: the individual answers copied).

Synthetic exports only. Run: python tests/test_pearl_cigna_1231.py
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

from sabrina.pearl_street.prefill import build_prefill as pearl  # noqa: E402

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




def run(payload):
    r = pearl(copy.deepcopy(payload), "In")
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    qs = {(q.get("label") or q["question"]): q["value"] for q in r["questions"]}
    return grid, qs


def p(code, covered, member, freq, alt=False):
    d = proc(code, covered, member, freq)
    d["alternate_benefit"] = alt
    return d


PREP, SEAT = "Are Major Services Paid on Prep?", "-or- Seat?"
COMPOSITE = "Are Composite Fillings Covered on Posterior Teeth?"
MAJOR = "If Yes Covered as Major?"
ADULT = "Is D8670 Comprehensive orthodontic treatment of the adult dentition a covered benefit?"
D26 = ("D2620", "D2630", "D2642", "D2643")


def base(procs, ortho_age="None"):
    e = export(procs)
    if ortho_age is not None:
        e["age_limits"] = [{"type": "Dependent Age Limitation **", "age": "26", "network_id": "P0010"},
                           {"type": "Ortho Age Limitation **", "age": ortho_age, "network_id": "P0010"}]
    return e


FULL = [p("D2740", True, "50%", "Once Per 60 Consecutive Months"),
        p("D2391", True, "20%", "Not Applicable"),
        p("D4260", True, "50%", "Not Applicable"),
        p("D8090", True, "50%", "Not Applicable", alt=True),
        *[p(c, True, "50%", "Once Per 60 Consecutive Months", alt=(c in ("D2620", "D2642"))) for c in D26]]

print("── 1. PREP / SEAT ──")
g, q = run(base(FULL))
check("D2740 covered → Prep No, Seat Yes", [q.get(PREP), q.get(SEAT)], ["No", "Yes"])
g, q = run(base([p("D2740", False, "", "")]))
check("D2740 Not Covered → Prep / Seat blank", [q.get(PREP), q.get(SEAT)], [None, None])
g, q = run(base([]))
check("D2740 not looked up → Prep / Seat blank", [q.get(PREP), q.get(SEAT)], [None, None])

print("── 2. COVERED AS MAJOR / D8670 ADULT ORTHO BLANK ──")
g, q = run(base(FULL))
check("If Yes Covered as Major? not sent (D4260 at the Major %)", q.get(MAJOR), None)
check("Is D8670 ... adult dentition a covered benefit? not sent (D8090 covered)", q.get(ADULT), None)

print("── 3. ARE D26xx DOWNGRADED? ──")
g, q = run(base(FULL))
check("Yes/No (C-question) cell blank on all four", [g.get((c, "covered")) for c in D26], [None] * 4)
check("Percentage still filled on all four", [g.get((c, "percentage")) for c in D26], ["50%"] * 4)
check("Frequency still filled on all four", [g.get((c, "frequency")) for c in D26], ["1X60Months"] * 4)

print("── 4. COMPOSITE FILLINGS ON POSTERIOR TEETH ──")
g, q = run(base([p("D2391", True, "20%", "Not Applicable", alt=True)]))
check("D2391 alternate benefit → No", q.get(COMPOSITE), "No")
g, q = run(base([p("D2391", True, "20%", "Not Applicable", alt=False)]))
check("D2391 no alternate benefit → Yes", q.get(COMPOSITE), "Yes")
d = p("D2391", True, "20%", "Not Applicable")
d["benefit_status"] = "Covered - Alternate benefit may apply"
g, q = run(base([d]))
check("'Alternate benefit may apply' in the website text → No", q.get(COMPOSITE), "No")
g, q = run(base([p("D2391", False, "", "")]))
check("D2391 Not Covered → No", q.get(COMPOSITE), "No")

print("── 5. ORTHO AGE \"None\" → 99 ──")
g, q = run(base(FULL))
check("Subscriber / Dependent Age Limit? 99 (not NAL)",
      [g.get(("SubscriberAgeLimit?", "ageLimit")), g.get(("DependentAgeLimit?", "ageLimit"))], ["99", "99"])
g, q = run(base(FULL, ortho_age="19"))
check("a stated ortho age is kept (Dependent 19), Subscriber not made up",
      [g.get(("SubscriberAgeLimit?", "ageLimit")), g.get(("DependentAgeLimit?", "ageLimit"))], [None, "19"])

print("── 6. FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? ──")
NET2 = {"networkId": "P0010", "networkName": "TOTAL"}


def ded(covers, amount, classes, class_desc):
    return {"desc": f"{covers} Calendar Year Deductible", "amount": amount, "met": "$0.00",
            "covers": covers, "classCode": classes, "classDesc": class_desc, **NET2}


def fam_fields(records):
    e = base([])
    e["financials"]["deductible_records"] = records
    return {f["name"]: f["value"] for f in pearl(copy.deepcopy(e), "In")["fields"]}


PREV, DIAG = "insuranceDetails.familyDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesDiag"
ALL = ("1,2,3", "Diagnostic and Preventive,Basic Restorative,Major Restorative")
f = fam_fields([ded("IND", "$50.00", *ALL)])
check("no family deductible → No / No, even when the individual applies to Prev / Diag",
      [f.get(PREV), f.get(DIAG)], ["No", "No"])
f = fam_fields([])
check("no deductible records at all → No / No", [f.get(PREV), f.get(DIAG)], ["No", "No"])
f = fam_fields([ded("IND", "$50.00", *ALL), ded("FAM", "$150.00", *ALL)])
check("family deductible covering class 1 → Yes / Yes (its own classes)",
      [f.get(PREV), f.get(DIAG)], ["Yes", "Yes"])
f = fam_fields([ded("IND", "$50.00", "2,3", "Basic Restorative,Major Restorative"),
                ded("FAM", "$150.00", "2,3", "Basic Restorative,Major Restorative")])
check("family deductible not covering class 1 → No / No", [f.get(PREV), f.get(DIAG)], ["No", "No"])

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
