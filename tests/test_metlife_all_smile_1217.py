"""
MetLife, every client's Fill Form: all of Smile Partners' MetLife rules (user
12/17: "make every metlife of every client as smile partners. Made all rules
to other clients for metlife as we have for smile partner"), Star Dental's
Relation to Insured rule from the same message, and Jefferson's 12/21
Self/Spouse-only relation rule.

Every client's MetLife fills what Smile's does wherever its form has the item:

  · a plan with no deductible card is a $0 deductible, and $0 is met (Yes);
  · no annual maximum → Yearly Max 99999 and Yearly Max Used 0;
  · no family deductible card → 3 × the individual one;
  · Ortho Deductible / Met 0, and Ortho Used Amount capped at the maximum;
  · "1 per quadrant in any 36 month period" → 1X36Months;
  · D1110 / D4910 share History above a combined limit of 0, not at 0;
  · a 0% / NA crown (D2740) drops the Prep / Seat question.

Kept per client (their own decisions, not Smile's): Jefferson's Relation is
blank (BPO 12/17), and Jefferson's form has no Ortho Deductible; Riccobene
keeps its own Not Covered words (test_metlife_zero_pct_1217). Star's form has
no Ortho Payment Timing row (11/30).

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


def proc(code, freq, lvl, age="0-99", date="—"):
    return {"procedure_code": code, "description": code, "frequency_limit": freq,
            "benefit_level": lvl, "age_limit": age, "deductible": "NO",
            "late_date_of_service": date, "network_fee": "N/A", "patient_responsibility": "20%"}


def combined(limit):
    return {"rule": "Cleanings and Periodontal Maintenance",
            "value": "This plan combines the frequency limitation for cleanings and periodontal "
                     f"maintenance visits. The combined limit is {limit}"}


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
        "provisions": [{"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"},
                       {"rule": "Basis of Payment", "value": "Benefits are paid based on the completion date"},
                       combined(4)],
    },
    "benefit_coverage": {
        "source": "MetLife Portal - Benefit & Coverage Details",
        "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
        "procedures": [proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
                       proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "100%", date="03/02/2026"),
                       proc("D4910", "4 TIMES IN 1 CALENDAR YEAR", "80%"),
                       proc("D4341", "1 per quadrant in any 36 month period", "80%"),
                       proc("D2740", "1 TIME IN 60 MONTHS", "50%")],
    },
}


def variant(**kw):
    e = copy.deepcopy(EXPORT)
    ml, procs = e["metlife_data"], e["benefit_coverage"]["procedures"]
    if kw.get("no_max"):
        ml["financials"]["annual_max"] = dict(NO_CARD)
        ml["financials"]["deductible_ind"] = {"total": "$ 50.00 total", "used": "$ 0.00 used to date",
                                              "remaining": "$ 50.00 remaining"}
    if kw.get("ortho"):
        ml["provisions"] += [{"rule": "Orthodontic Coverage", "value": "Orthodontics is covered under this plan"},
                             {"rule": "Ortho payment method", "value": "Monthly Repetitive"}]
        ml["financials"]["ortho_lifetime"] = {"category": "Orthodontics", "total": "$ 1500.00 total",
                                              "used": "$ 2000.00 used to date", "remaining": "$ 0.00 remaining"}
    if kw.get("major_nc"):
        procs[4] = proc("D2740", "NA", "0%", "0-0")
    if "limit" in kw:
        ml["provisions"][2] = combined(kw["limit"])
    if "relationship" in kw:
        ml["patient"]["relationship"] = kw["relationship"]
    return e


CLIENTS = ["smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
           "willis", "affinity"]
# Forms with a D4910 History cell (Riccobene, Pearl Street and Willis have none). Jefferson's
# MetLife leaves the D4910 row blank since 12/18 (Neha, 8b5e6aa: Jefferson / MetLife instruction).
D4910_HISTORY = {"smile_partners", "star_dental", "eastern", "marquee", "affinity"}
# Engines whose form has a Prep / Seat question that MetLife's crown rule drops.
PREP_SEAT = {"smile_partners": ("major_paid_on",), "star_dental": ("major_paid_on",),
             "jefferson": ("major_paid_prep", "major_paid_seat"), "riccobene": ("major_paid_on",),
             "eastern": ("major_paid_on",)}


def fill(client, export):
    r = import_module(f"sabrina.{client}.prefill").build_prefill(copy.deepcopy(export), "In")
    fields = {}
    for f in r["fields"]:
        fields.setdefault(f["name"], f["value"])
    grid = {(g["code"], g["column"]): g.get("value") for g in r["grid"]}
    questions = {q.get("source"): q.get("value") for q in r.get("questions", [])}
    labels = {q.get("label"): q.get("value") for q in r.get("questions", [])}
    return fields, grid, questions, labels


BASE = {c: fill(c, EXPORT) for c in CLIENTS}

print("── No deductible card: $0, met ──")
for c in CLIENTS:
    fields = BASE[c][0]
    check(f"{c}: deductible 0 / Met Yes",
          (fields.get("insuranceDetails.individualDeductible"), fields.get("benefitsInfo.individualDeductibleMet"),
           fields.get("insuranceDetails.familyDeductible"), fields.get("benefitsInfo.familyDeductibleMet")),
          ("0", "Yes", "0", "Yes"))

print("── No annual maximum: 99999 / Used 0; family 3 × individual ──")
for c in CLIENTS:
    fields = fill(c, variant(no_max=True))[0]
    check(f"{c}: 99999 / 0, family 150 of individual 50",
          (fields.get("insuranceDetails.yearlyMaxAmount"), fields.get("benefitsInfo.yearlyMaxUsed"),
           fields.get("insuranceDetails.individualDeductible"), fields.get("insuranceDetails.familyDeductible")),
          ("99999", "0", "50", "150"))

print("── Ortho: deductible 0, used amount capped at the maximum ──")
for c in CLIENTS:
    fields, _, questions, _ = fill(c, variant(ortho=True))
    check(f"{c}: Ortho Used Amount 2000 of 1500 → 1500", fields.get("benefitsInfo.orthoUsedAmount"), "1500")
    want = (None, None) if c == "jefferson" else ("0", "0")   # Jefferson's form has no Ortho Deductible
    check(f"{c}: Ortho Deductible / Met {want}",
          (fields.get("benefitsInfo.orthoDedAmount"), fields.get("benefitsInfo.orthoDedMetAmount")), want)
    if c in ("smile_partners", "star_dental"):
        timing = [v for k, v in questions.items() if "ortho payment" in str(k).lower()]
        check(f"{c}: Ortho Payment Timing", timing, ["Monthly"] if c == "smile_partners" else [])

print("── Frequency counted per quadrant / tooth ──")
for c in CLIENTS:
    check(f"{c}: D4341 '1 per quadrant in any 36 month period' → 1X36Months",
          BASE[c][1].get(("D4341", "frequency")), "1X36Months")

print("── D1110 / D4910 History: shared above a combined limit of 0 ──")
LIMIT0 = {c: fill(c, variant(limit=0)) for c in CLIENTS}
for c in sorted(D4910_HISTORY):
    check(f"{c}: limit 4 → D4910 gets D1110's date", BASE[c][1].get(("D4910", "history")), "03/02/2026")
    check(f"{c}: limit 0 → D4910 NH", LIMIT0[c][1].get(("D4910", "history")), "NH")
check("star_dental: Prophy and Perio share freq? at limit 4", BASE["star_dental"][3].get(
    "Prophy and Perio maintenance share freq?"), "Yes")
check("star_dental: Prophy and Perio share freq? at limit 0", LIMIT0["star_dental"][3].get(
    "Prophy and Perio maintenance share freq?"), "No")
check("jefferson: D4910_Shared_Freq_Prophy at limit 0", LIMIT0["jefferson"][3].get("D4910_Shared_Freq_Prophy"), "No")

print("── D2740 0% / NA: no Prep / Seat answer ──")
for c, keys in PREP_SEAT.items():
    nc = fill(c, variant(major_nc=True))[2]
    check(f"{c}: crowns covered → Prep / Seat answered", all(BASE[c][2].get(k) for k in keys), True)
    check(f"{c}: crowns 0% → Prep / Seat left blank", [k for k in keys if k in nc], [])

print("── SRP Quads per day?: Star blank, Smile 4 ──")
check("star_dental: SRP Quads per day? left blank, D4341 covered (user 12/21)",
      BASE["star_dental"][2].get("d4341__age", "not sent"), "not sent")
check("smile_partners: Quads 4 when D4341 is covered (unchanged)", BASE["smile_partners"][1].get(("D4341", "quads")), "4")

print("── Relation to Insured ──")
for relationship, star, smile, jefferson in (
        ("Self", "Self", "Self", "Self"), ("Spouse", "Spouse", "Spouse", "Spouse"),
        ("Subscriber", "Self", "Self", None), ("Child", None, "Dependent", None),
        ("Dependent", None, "Dependent", None), ("Domestic Partner", "Spouse", "Spouse", None)):
    got = {c: fill(c, variant(relationship=relationship))[0].get("demographic.relationToInsured")
           for c in ("smile_partners", "star_dental", "jefferson")}
    check(f"MetLife '{relationship}': client-specific relation rule",
          got, {"smile_partners": smile, "star_dental": star, "jefferson": jefferson})

print("── Star Dental's Self / Spouse rule on its other carriers' readings ──")
from sabrina.star_dental.prefill import _relation_self_or_spouse  # noqa: E402

for value, want in (("Self", "Self"), ("spouse", "Spouse"), ("Dependent", None), ("Child", None), ("", None)):
    out = _relation_self_or_spouse([{"name": "demographic.relationToInsured", "value": value},
                                    {"name": "insuranceDetails.groupNumber", "value": "1"}])
    check(f"Star relation {value!r} → {want!r}",
          (next((f["value"] for f in out if f["name"] == "demographic.relationToInsured"), None), len(out)),
          (want, 2 if want else 1))

print("── Only MetLife joins Smile's rules on the later clients ──")
for c in ("eastern", "pearl_street", "marquee", "willis", "affinity", "star_dental", "jefferson", "riccobene"):
    carriers = import_module(f"sabrina.{c}.prefill").SMILE_RULE_CARRIERS
    check(f"{c}: MetLife in, Cigna / Aetna / UCCI out",
          ("metlife" in carriers, any(x in carriers for x in ("cigna", "aetna", "ucci"))), (True, False))
from sabrina.eastern.breakdown import _family_deductible_v2  # noqa: E402

check("breakdown: family 3 × individual only when asked (MetLife)",
      (_family_deductible_v2("N/A", "$50.00", "", derive_missing=True),
       _family_deductible_v2("N/A", "$50.00", "", derive_missing=False)), ("150.00", ""))

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
