"""
Star Dental (ClientID 19) and Jefferson (ClientID 11) Cigna Fill Form: BPO
feedback of 12/23.

  1. D9947 "benefit is not available on website but incorrectly updated 'No
     Frequency' & '60%'" (Star, appt 572925): Cigna's code search flags the
     code msgCode "M" and the website shows no benefit, while the benefits API
     answers with the class's coinsurance. A flagged code is left blank.
  2. Fluoride (D1206 / D1208) and sealant (D1351): the age Cigna's Frequency &
     Limitations states, else 99 (user 12/23), on both clients, whether the
     lookup answers covered or not.

Synthetic exports only.

Run:  python tests/test_star_jefferson_cigna_1223.py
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

from sabrina.star_dental.prefill import build_prefill as star     # noqa: E402
from sabrina.jefferson.prefill import build_prefill as jefferson  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


NET = {"networkId": "P0010", "networkName": "TOTAL"}


def proc(code, covered, member="", freq="", msg=""):
    return {"procedure_code": code, "covered": covered,
            "benefit_status": "Covered" if covered else "Not a covered service",
            "coinsurance_member_pct": member or ("N/A" if not covered else ""),
            "frequency_limit": freq or ("Not Applicable" if covered else "No benefits for this service"),
            "history_date": "No history on file",
            "api_details": {"history_dates": [], "search_msg_code": msg}}


def export(procs, fluoride_age="Exclude after age 18", sealant_age="Exclude after age 13"):
    freqs = [{"procedure_code": "D1208", "procedure": "Topical Fluoride", "limit": "Once Per Calendar Year",
              "network": "TOTAL", "network_id": "P0010"},
             {"procedure_code": "D1351", "procedure": "Topical Sealant Application",
              "limit": "Once Per 36 Consecutive Months", "network": "TOTAL", "network_id": "P0010"}]
    if fluoride_age:
        freqs[0]["age_limitation"] = fluoride_age
    if sealant_age:
        freqs[1]["age_limitation"] = sealant_age
    return {
        "source": "Cigna Portal",
        "summary": {"patient_id": "U1", "group_number": "1", "group_name": "ACME", "plan_type": "DENTAL PPO"},
        "patient": {"name": "P", "dob": "02/16/1995", "relationship": "Subscriber"},
        "plan_details": {"account_name": "ACME", "account_number": "1", "plan_type": "DENTAL PPO",
                         "plan_renews": "Every Calendar Year", "network": {"id": "P0010", "name": "TOTAL"}},
        "financials": {"maximum_records": [
            {"desc": "Individual Calendar Year Maximum", "amount": "$2,000.00", "met": "$0.00",
             "remaining": "$2,000.00", "covers": "IND", "classCode": "1,2,3,9",
             "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative,Implants", **NET}],
            "deductible_records": []},
        "coinsurance": [],
        "frequencies": freqs,
        "age_limits": [{"network": "TOTAL", "network_id": "P0010", "type": "Ortho Age Limitation **",
                        "age": "None"}],
        "notes": {},
        "procedures": {"results": [proc("D0120", True, "0%", "Twice Per Calendar Year")] + procs},
    }


def grid(build, payload):
    return {(g["code"], g["column"]): g["value"] for g in build(copy.deepcopy(payload), "In")["grid"]}


CELLS = ("percentage", "frequency", "ageLimit", "history", "covered")

print("── 1. D9947 FLAGGED msgCode M → BLANK (Star) ──")
g = grid(star, export([proc("D9947", True, "40%", msg="M")]))
check("covered 40% (would be 60% / No Frequency) → every cell blank",
      [g.get(("D9947", c)) for c in CELLS], [None] * 5)
g = grid(star, export([proc("D9947", False, msg="M")]))
check("Not Covered and flagged → blank, not NC / 0", [g.get(("D9947", c)) for c in CELLS], [None] * 5)
g = grid(star, export([proc("D9947", True, "40%")]))
check("not flagged: filled as before (60%)", g.get(("D9947", "percentage")), "60%")
g = grid(star, export([proc("D9947", True, "40%", msg="M"), proc("D2740", True, "50%", "Once Per 60 Consecutive Months")]))
check("other codes untouched (D2740 50%)", g.get(("D2740", "percentage")), "50%")

print("── 2. FLUORIDE / SEALANT AGE: STATED, ELSE 99 (Star and Jefferson) ──")
NOT_COVERED = [proc("D1206", False), proc("D1208", False), proc("D1351", False)]
COVERED = [proc("D1206", True, "0%", "Once Per Calendar Year"), proc("D1208", True, "0%", "Once Per Calendar Year"),
           proc("D1351", True, "0%", "Once Per 36 Consecutive Months")]
AGES = (("D1206", "ageLimit"), ("D1208", "ageLimit"), ("D1351", "ageLimit"))
for client, build in (("Star", star), ("Jefferson", jefferson)):
    for lookup, procs in (("lookup Not Covered", NOT_COVERED), ("lookup covered", COVERED)):
        g = grid(build, export(procs))
        check(f"{client}, {lookup}: stated ages kept (18 / 18 / 13)",
              [g.get(k) for k in AGES], ["18", "18", "13"])
        g = grid(build, export(procs, fluoride_age=None))
        check(f"{client}, {lookup}: no fluoride age → 99, sealant's 13 kept",
              [g.get(k) for k in AGES], ["99", "99", "13"])
        g = grid(build, export(procs, fluoride_age=None, sealant_age=None))
        check(f"{client}, {lookup}: no ages at all → 99",
              [g.get(k) for k in AGES], ["99", "99", "99"])

print("── 3. ORTHO AGE A NUMBER, ORTHO COVERED → SUBSCRIBER BLANK, NOT 0 (appt 441252) ──")
ORTHO = [proc("D8080", True, "50%"), proc("D8090", True, "50%")]
ROWS = (("DependentAgeLimit?", "ageLimit"), ("SubscriberAgeLimit?", "ageLimit"))
for client, build in (("Star", star), ("Jefferson", jefferson)):
    _p = export(ORTHO)
    _p["age_limits"][0]["age"] = "19"
    g = grid(build, _p)
    check(f"{client}: ortho age 19 → Dependent 19, Subscriber blank", [g.get(k) for k in ROWS], ["19", None])
    g = grid(build, export(ORTHO))
    check(f"{client}: ortho age None → Dependent 99, Subscriber 99 (never NAL)", [g.get(k) for k in ROWS], ["99", "99"])
check("Star: ortho age 19 → Is D8090 … covered? No (unchanged)",
      grid(star, dict(export(ORTHO), age_limits=[{"network": "TOTAL", "network_id": "P0010",
                                                   "type": "Ortho Age Limitation **", "age": "19"}]))
      .get(("D8090", "covered")), "No")

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
