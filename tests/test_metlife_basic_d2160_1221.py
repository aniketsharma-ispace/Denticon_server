"""
MetLife, every client's Fill Form: BASIC(D2160)% is D2160's own percentage
(BPO appointments 386604 / 377032, 12/21: "it captured 50 but in website its 80").

The MetLife Basic class used to come from the first of D2140 / D2331 / D4341 /
D3310 with a %. Most crawls don't search D2140 or D2331, so it fell to D4341
(scaling and root planing) or D3310 (root canal), which MetLife plans often pay
at 50% while fillings are at 80%. D2160 is now read first; the old codes and
the Covered Services class remain the fallback when D2160 is N/A or missing.

Synthetic values only.
"""

import copy
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

FAILED = []

CLIENTS = ("smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "pearl_street",
           "marquee", "willis", "affinity", "chord", "park_dental", "henritze", "beacon", "plum")


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"      got:  {got!r}\n      want: {want!r}")
        FAILED.append(label)


def proc(code, lvl, freq="1 TIME IN 12 MONTHS"):
    return {"procedure_code": code, "description": code, "frequency_limit": freq,
            "benefit_level": lvl, "age_limit": "0-99", "deductible": "NO",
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
        "covered_services": [{"category": "RESTORATIVE", "services": "Fillings",
                              "in_network": "70% Deductible Applies : Yes",
                              "out_of_network": "70% Deductible Applies : Yes"}],
        "provisions": [{"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"}],
    },
    "benefit_coverage": {
        "source": "MetLife Portal - Benefit & Coverage Details",
        "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
        # The shape of appointments 386604 / 377032: fillings 80%, perio / endo 50%,
        # D2140 / D2331 not searched.
        "procedures": [proc("D0120", "100%"), proc("D1110", "100%"),
                       proc("D2160", "80%"), proc("D4341", "50%"), proc("D3310", "50%"),
                       proc("D2740", "50%")],
    },
}


def with_d2160(level):
    e = copy.deepcopy(EXPORT)
    procs = e["benefit_coverage"]["procedures"]
    if level is None:
        procs[:] = [p for p in procs if p["procedure_code"] != "D2160"]
    else:
        next(p for p in procs if p["procedure_code"] == "D2160")["benefit_level"] = level
    return e


def basic(client, raw):
    pf = import_module(f"sabrina.{client}.prefill").build_prefill(raw, "In")
    return next((f["value"] for f in pf["fields"] if f["name"] == "insuranceDetails.basic"), "not sent")


print("── D2160 80%, D4341 / D3310 50%: BASIC(D2160)% is 80 ──")
for c in CLIENTS:
    check(f"{c}: Basic 80 (D2160), not 50 (D4341 / D3310)", basic(c, EXPORT), "80")

print("── D2160 N/A or not returned: the old reading stays ──")
for c in CLIENTS:
    if c == "jefferson":        # Jefferson's own MetLife Basic rule (12/17), not this fallback
        continue
    check(f"{c}: D2160 N/A → D4341's 50", basic(c, with_d2160("N/A")), "50")
    check(f"{c}: no D2160 row → D4341's 50", basic(c, with_d2160(None)), "50")

print("── Other % rows unchanged ──")
for c in ("smile_partners", "star_dental", "eastern"):
    pf = import_module(f"sabrina.{c}.prefill").build_prefill(EXPORT, "In")
    f = {x["name"]: x["value"] for x in pf["fields"]}
    check(f"{c}: Preventive 100, Major 50", (f.get("insuranceDetails.preventive"), f.get("insuranceDetails.major")),
          ("100", "50"))

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
