"""
MetLife and DD RI, every client's Fill Form (BPO QA 12/30). Synthetic exports only.

MetLife (appointments 402321 on 12/22 and 397701 on 12/30, "re-occurring"):
  · D0272 / D0274 "2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1 PER 1
    PERIOD FOR ADULTS (LIBERAL INTERPRETATION)": a period is the benefit
    period, one year. Adults 1X1Year, children 2X1Year (the patient's band by
    date of birth, Jefferson's 12/16 reading); no date of birth, the most
    restrictive band. The sentence used to go to the form, which refused it.
  · "This plan does not coordinate benefits." → COB Standard (user 12/30: "if
    there is no COB, then Default as Standard"). Regular / Non-duplication
    plans are unchanged.
  · A preventive-only plan (Restorative / Prosthodontics "Not Covered", D2160 /
    D2740 "*NOT COVERED"): Basic 0 and Major 0. Basic took Diagnostic's 100%
    and Major went blank.

DD RI (appointment 398369, 12/28): when every code lookup failed (the 12/24
guard), D4346's percentage stays blank, not "NA". A D4346 the website answers
fills its own % (100%).

Run: venv/Scripts/python.exe tests/test_metlife_ddri_1230.py
"""
import copy
import os
import sys
import warnings
from importlib import import_module

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
warnings.filterwarnings("ignore")

FAILED = []
CLIENTS = ["smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "marquee",
           "pearl_street", "willis", "affinity", "chord", "dentologie", "park_dental",
           "henritze", "plum", "beacon"]


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"      got:  {got!r}\n      want: {want!r}")
        FAILED.append(label)


# ── MetLife ──────────────────────────────────────────────────────────────────

PERIOD_BW = ("2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, "
             "1 PER 1 PERIOD FOR ADULTS (LIBERAL INTERPRETATION)")
NO_COB = "Coordination of Benefits with any other dental plan: This plan does not coordinate benefits."


def proc(code, freq, lvl):
    return {"procedure_code": code, "description": code, "frequency_limit": freq,
            "benefit_level": lvl, "age_limit": "0-99" if lvl != "N/A" else "",
            "deductible": "NO" if lvl != "N/A" else "N/A", "late_date_of_service": "—",
            "network_fee": "N/A", "patient_responsibility": "0%"}


def svc(category, in_network):
    return {"category": category, "in_network": in_network, "out_of_network": in_network, "services": category}


def metlife(dob="01/01/1980", preventive_only=True, cob=NO_COB):
    cut = "Not Covered"
    return {
        "subscriber_info": {"name": "Test Subscriber", "dob": dob, "relation": "Subscriber"},
        "metlife_data": {
            "source": "MetLife Portal - Plan Overview",
            "patient": {"name": "Test Subscriber", "dob": dob, "gender": "Female", "relationship": "Subscriber"},
            "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "TEST CO",
                             "start_date": "01/01/2026", "end_date": "N/A", "subscriber_id": "XXXXXXX0000"},
            "provider_info": {"provider_network_status": "In-Network"},
            "financials_network": "In-Network",
            "financials": {"annual_max": {"description": "for Diagnostic, Preventive",
                                          "total": "$ 1000.00 total", "used": "$ 0.00 used to date",
                                          "remaining": "$ 1000.00 remaining"},
                           "deductible_ind": {"total": "N/A", "used": "N/A", "remaining": "N/A"},
                           "deductible_fam": {"total": "N/A", "used": "N/A", "remaining": "N/A"},
                           "ortho_lifetime": {"category": "N/A", "total": "0.0", "used": "0.0", "remaining": "0.0"}},
            "deductible_notes": [],
            "covered_services": [
                svc("DIAGNOSTIC", "100% Deductible Applies : No"),
                svc("PREVENTIVE", "100% Deductible Applies : No"),
                svc("RESTORATIVE", cut if preventive_only else "80% Deductible Applies : No"),
                svc("PROSTHODONTICS (Removable)", cut if preventive_only else "50% Deductible Applies : Yes"),
                svc("IMPLANT SERVICES", cut if preventive_only else "50% Deductible Applies : Yes"),
                svc("PROSTHODONTICS (Fixed)", cut if preventive_only else "50% Deductible Applies : Yes"),
            ],
            "provisions": [{"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"},
                           {"rule": "Coordination of Benefits Rule", "value": cob}],
        },
        "benefit_coverage": {
            "source": "MetLife Portal - Benefit & Coverage Details",
            "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
            "procedures": [proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
                           proc("D0274", PERIOD_BW, "100%"),
                           proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
                           proc("D2160", "*NOT COVERED" if preventive_only else "1 TIME IN 24 MONTHS",
                                "N/A" if preventive_only else "80%"),
                           proc("D2740", "*NOT COVERED" if preventive_only else "1 TIME IN 60 MONTHS",
                                "N/A" if preventive_only else "50%")],
        },
    }


def fill(client, export):
    r = import_module(f"sabrina.{client}.prefill").build_prefill(copy.deepcopy(export), "In")
    fields = {}
    for f in r.get("fields") or []:
        fields.setdefault(f["name"], f["value"])
    grid = {(g["code"], g["column"]): g.get("value") for g in r.get("grid") or []}
    return fields, grid


BASIC, MAJOR, COB = "insuranceDetails.basic", "insuranceDetails.major", "insuranceDetails.coordinationOfBenefits"

print("── MetLife, preventive-only plan with no COB (appointment 397701) ──")
for c in CLIENTS:
    fields, grid = fill(c, metlife())
    if BASIC in fields or MAJOR in fields:
        check(f"{c}: Basic / Major 0", (fields.get(BASIC), fields.get(MAJOR)), ("0", "0"))
    if COB in fields:
        check(f"{c}: no COB → Standard", fields.get(COB), "Standard")
    if ("D0274", "frequency") in grid:
        check(f"{c}: D0274 per period, adult → 1X1Year", grid[("D0274", "frequency")], "1X1Year")

print("── MetLife, D0274 per period: child and no date of birth ──")
for c in CLIENTS:
    _f, grid = fill(c, metlife(dob="06/15/2018"))
    if ("D0274", "frequency") in grid:
        # Star's fill has no export step: no date of birth, the most restrictive band.
        want = "1X1Year" if c == "star_dental" else "2X1Year"
        check(f"{c}: D0274 per period, child → {want}", grid[("D0274", "frequency")], want)
    _f, grid = fill(c, metlife(dob=""))
    if ("D0274", "frequency") in grid:
        check(f"{c}: D0274 per period, no DOB → most restrictive 1X1Year", grid[("D0274", "frequency")], "1X1Year")

print("── MetLife, a regular plan is unchanged ──")
for c in CLIENTS:
    fields, _g = fill(c, metlife(preventive_only=False,
                                 cob="Coordination of Benefits with any other dental plan: Birthday rule, Regular COB"))
    if BASIC in fields:
        check(f"{c}: Basic 80 from D2160", fields.get(BASIC), "80")
    if MAJOR in fields:
        check(f"{c}: Major 50 from D2740", fields.get(MAJOR), "50")
    if COB in fields:
        check(f"{c}: Regular COB → Standard", fields.get(COB), "Standard")
    fields, _g = fill(c, metlife(preventive_only=False,
                                 cob="Coordination of Benefits with any other dental plan: Birthday rule, "
                                     "Non-duplication of benefits applies"))
    if COB in fields:
        check(f"{c}: Non-duplication → Non-Duplicate", fields.get(COB), "Non-Duplicate")


# ── DD RI ────────────────────────────────────────────────────────────────────

DDRI_CODES = ["D0120", "D0140", "D0150", "D0210", "D0274", "D1110", "D1206", "D2160", "D2740",
              "D3310", "D4341", "D4346", "D4910", "D7140"]


def ddri(failed=True):
    procedures = []
    for code in DDRI_CODES:
        ok = not failed
        procedures.append({
            "procedure_code": code, "description": "Test service" if ok else "N/A",
            "coverage_status": "COVERED" if ok else "NOT COVERED",
            "coverage_percentage": "100 %" if ok else "N/A",
            "deductible_applies": "No" if ok else "N/A", "waiting_period": "N/A",
            "alternate_benefit": "N/A", "frequency": "N/A", "age_limit": "N/A", "history": [],
            "frequency_details": "N/A"})
    return {
        "patient": {"name": "Test Patient", "subscriber_name": "Test Patient", "member_id": "0000000001",
                    "dob": "01/01/1990", "relationship": "Subscriber"},
        "plan_details": {"insurance_name": "Delta Dental of Rhode Island", "employer_group": "TEST GROUP",
                         "group_number": "1234 - 0001", "effective_date": "01/01/2026",
                         "termination_date": "12/31/2026", "network_status": "Delta Dental PPO",
                         "in_network": "Yes", "coverage_type": "Subscriber Only", "plan_type": "National Coverage",
                         "calendar_year": "Calendar Year", "major_services_paid_on": "Seat Date",
                         "orthodontic_age_limit": "99", "posterior_composite_downgrade": "No"},
        "financials": {
            "maximums": [{"category": "Annual Maximum", "total": "$1,500.00", "used": "$0.00", "remaining": "$1,500.00"}],
            "deductibles": [{"category": "Individual Deductible", "total": "$50.00", "used": "$0.00", "remaining": "$50.00"}]},
        "benefit_categories": [
            {"category": "DIAGNOSTIC", "services": [
                {"procedure": "Oral exam", "covered_at": "100%", "waiting_period": "None",
                 "frequency_limitations": "Twice per calendar year", "deductible_applies": "No"}]},
            {"category": "PREVENTIVE", "services": [
                {"procedure": "Cleanings", "covered_at": "100%", "waiting_period": "None",
                 "frequency_limitations": "Twice per calendar year", "deductible_applies": "No"}]}],
        "missing_tooth_clause": "No",
        "dependent_age_limit": "26",
        "benefit_coverage": {"procedures": procedures},
        "ddri_data": True,
    }


def d4346_pct(client, export):
    r = import_module(f"sabrina.{client}.prefill").build_prefill(copy.deepcopy(export), "In")
    return next((g.get("value") for g in r.get("grid") or []
                 if g.get("code") == "D4346" and g.get("column") == "percentage"), None), r


print("── DD RI, every lookup failed: no D4346 'NA' (appointment 398369) ──")
for c in CLIENTS:
    pct, r = d4346_pct(c, ddri(failed=True))
    check(f"{c}: lookups failed → guard on, D4346 % blank", (bool(r.get("ddri_lookups_failed")), pct), (True, None))

print("── DD RI, D4346 answered by the website ──")
for c in ("smile_partners", "star_dental", "jefferson"):
    pct, _r = d4346_pct(c, ddri(failed=False))
    check(f"{c}: D4346 100% from the website", pct, "100%")

print()
if FAILED:
    print(f"{len(FAILED)} failed")
    sys.exit(1)
print("all passed")
