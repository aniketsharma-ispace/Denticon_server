"""
MetLife, every client's Fill Form: Smile Partners' 0% rule (user 12/17: "in
metlife for percentage keep the same rule as we have in smile partners for all
the other clients").

Smile (BPO appointment 360592, 12/09): whenever a code's percentage is 0%, its
Frequency is NC whatever MetLife printed ("NA"), and as any Not Covered code
its Age Limit is 0 and a History with no date is NH. Every other client now
fills a 0% MetLife code the same way. Since the afternoon of 12/17 (user:
"make every MetLife of every client as Smile Partners") every client fills
MetLife's other codes as Smile too: NH where MetLife gave no date, on Eastern,
Pearl Street, Marquee, Willis and Affinity as well. Riccobene keeps its own
words for a Not Covered code (Age "Not Covered", no NH: NH is for covered
codes, 12/15).

Synthetic values only.
"""

import copy
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"      got:  {got!r}\n      want: {want!r}")
        FAILED.append(label)


def proc(code, freq, lvl, age="0-99"):
    return {"procedure_code": code, "description": code, "frequency_limit": freq,
            "benefit_level": lvl, "age_limit": age, "deductible": "NO",
            "late_date_of_service": "—", "network_fee": "N/A", "patient_responsibility": "20%"}


NO_CARD = {"total": "N/A", "used": "N/A", "remaining": "N/A"}
EXPORT = {
    "subscriber_info": {"name": "Test Subscriber", "dob": "01/01/1970", "relation": "Subscriber"},
    "metlife_data": {
        "source": "MetLife Portal - Plan Overview",
        "patient": {"name": "Test Subscriber", "dob": "01/01/1970", "gender": "Female", "relationship": "Subscriber"},
        "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "TEST CO",
                         "start_date": "01/01/2026", "end_date": "N/A", "subscriber_id": "XXXXXXX0000"},
        "provider_info": {"provider_network_status": "In-Network"},
        "financials_network": "In-Network",
        "financials": {"annual_max": {"description": "for Diagnostic, Preventive, Restorative",
                                      "total": "$ 1500.00 total", "used": "$ 0.00 used to date",
                                      "remaining": "$ 1500.00 remaining"},
                       "deductible_ind": dict(NO_CARD), "deductible_fam": dict(NO_CARD),
                       "ortho_lifetime": {"category": "N/A", "total": "0.0", "used": "0.0", "remaining": "0.0"}},
        "deductible_notes": [],
        "covered_services": [],
        "provisions": [{"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"}],
    },
    "benefit_coverage": {
        "source": "MetLife Portal - Benefit & Coverage Details",
        "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
        "procedures": [proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
                       proc("D1351", "1 TIME IN 36 MONTHS", "80%", "0-14")],
    },
}
ZERO = copy.deepcopy(EXPORT)
ZERO["benefit_coverage"]["procedures"][1] = proc("D1351", "NA", "0%", "0-0")

CLIENTS = ["smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
           "willis", "affinity"]
LATER_FIVE = {"eastern", "pearl_street", "marquee", "willis", "affinity"}


def cells(client, export):
    m = import_module(f"sabrina.{client}.prefill")
    r = m.build_prefill(copy.deepcopy(export), "In")
    return {(g["code"], g["column"]): g["value"] for g in r["grid"]}


print("── MetLife: a 0% code fills as on Smile's form ──")
for client in CLIENTS:
    paid, zero = cells(client, EXPORT), cells(client, ZERO)
    columns = {col for (code, col) in paid if code == "D1351"} | {col for (code, col) in zero if code == "D1351"}
    got = {col: zero.get(("D1351", col)) for col in sorted(columns)}
    want = dict(got)
    if "percentage" in columns:
        want["percentage"] = "0"
    if "frequency" in columns:
        want["frequency"] = "NC"
    if "history" in columns:
        want["history"] = None if client == "riccobene" else "NH"   # Riccobene: NH on covered codes only (12/15)
    if "ageLimit" in columns:
        want["ageLimit"] = "Not Covered" if client == "riccobene" else "0"   # Riccobene's own word (12/15)
    check(f"{client}: D1351 at 0% → {want}", got, want)
    if client in LATER_FIVE:
        check(f"{client}: the 100% code with no date is NH too (every Smile rule, 12/17)",
              zero.get(("D0120", "history")), "NH")

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
