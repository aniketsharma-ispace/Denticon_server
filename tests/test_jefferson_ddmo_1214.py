"""
Jefferson's Fill Form on Delta Dental of Missouri: the fields the 12/14 fill
report (Material/Sabrinaa Int/jefferson_ddmo_prefill_unfilled_fields.txt,
appointment 429053) found blank although the export states them.

Synthetic export only (the report's plan shape, made-up member); no patient
data.

  * INS PLAN NAME from member_details.plan_name (sent with its form label).
  * FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers where a
    family deductible is listed.
  * ORTHO USED AMOUNT 0, and the ortho maximum 0 when the table has none (12/28).
  * Is Orthodontics a Covered Benefit? from has_ortho; Adult Ortho Coverage
    and the Subscriber Age Limit? Yes/No from the ortho age.
  * Pre-Molars Covered? from D1351's limitation; the composite downgrade
    rows No when posterior composites are covered with no amalgam wording;
    If Yes Covered as Major? from periodontal surgery's benefit group.
  * D6100 Frequency; the Yes/No cell beside D4910, D8040 and D0140.
"""


import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sabrina.jefferson.prefill import build_prefill  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


# (code, benefit group, %, deductible applies, frequency, other limitations)
_ROWS = [
    ("D0120", "Preventative", 100, "NA", "2 per Calendar Year", None),
    ("D0140", "Preventative", 100, "NA", "2 per Calendar Year", None),
    ("D0150", "Preventative", 100, "NA", "2 per Calendar Year", None),
    ("D0220", "Basic", 90, "Yes", None, None),
    ("D0230", "Basic", 90, "Yes", None, None),
    ("D1110", "Preventative", 100, "NA", "2 per Calendar Year", None),
    ("D1351", "Preventative", 100, "NA", "1 every 36 Months from the last date of service of the same treatment",
     "On first and second permanent caries free molars only."),
    ("D2160", "Basic", 90, "Yes", "1 every 24 Months from the last date of service of the same treatment", None),
    *[(c, "Basic", 90, "Yes", "1 every 24 Months from the last date of service of the same treatment", None)
      for c in ("D2391", "D2392", "D2393", "D2394")],
    ("D2740", "Major", 60, "Yes", "1 every 60 Months from the last date of service of the same treatment", None),
    ("D4240", "Major", 60, "Yes", "1 every 36 Months from the last date of service of the same treatment", None),
    ("D4260", "Major", 60, "Yes", "1 every 36 Months from the last date of service of the same treatment", None),
    ("D4341", "Basic", 90, "Yes", "1 every 24 Months from the last date of service of the same treatment", None),
    ("D4910", "Basic", 90, "Yes", "2 per Calendar Year", None),
    ("D6100", "Major", 60, "Yes", None, None),
    ("D7140", "Basic", 90, "Yes", None, None),
    ("D7210", "Major", 60, "Yes", None, None),
]


def export(**member):
    md = {
        "patient_name": "TEST PATIENT", "relationship": "Self", "dob": "01/02/1990", "age": 36,
        "eligible": "Yes", "effective_date": "06/01/2026", "subscriber_id": "990000000001",
        "group_name": "TEST GROUP", "group_number": "MO00000001", "plan_name": "TESTPLAN_00000001_1",
        "program_type": "Delta Dental (PPO)", "benefit_cycle": "Calendar Year 01/01", "cob_type": "Standard",
        "waiting_period": "No", "has_ortho": "Yes", "ortho_age": "Dependents through age 18.",
        "ortho_pay_cycle": "Quarterly", "existing_tooth_clause": "No", "family_members": [],
    }
    md.update(member)
    return {
        "source": "Delta Dental of Missouri Provider Portal", "carrier": "DELTA_MO",
        "extracted_at": "2026-12-14T05:00:00.000Z",
        "network_choice": "ppo", "selected_network": "PPO Dentist", "networks_paying": ["ppo", "premier", "oon"],
        "member_details": md,
        "maximum_and_deductible": {
            "individual_regular_deductible": {"amount": 50, "met": 0, "remaining": 50},
            "individual_regular_annual_maximum": {"amount": 2500, "used": 0, "remaining": 2500},
            "individual_orthodontic_lifetime_maximum": {"amount": None, "used": 0, "remaining": None},
            "family_regular_deductible": {"amount": 150, "met": 0, "remaining": 150},
            "individual_orthodontic_deductible": {"amount": None, "met": None, "remaining": None},
        },
        "coverage_levels": [
            {"code": code, "listed": True, "benefit_group": group, "description": code, "benefit_pct": pct,
             "deductible_applies": ded, "last_service_dates": None, "waiting_period": None,
             "frequency": freq, "age_limit": None, "other_limitations": limits, "max_advantage": "No"}
            for code, group, pct, ded, freq, limits in _ROWS
        ] + [{"code": c, "listed": False} for c in ("D8040", "D8080", "D8090", "D7960")],
        "patient_history": [],
    }


def fill(raw):
    r = build_prefill(raw, "In")
    fields = {f["name"]: f for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    questions = {q["question"]: q["value"] for q in r["questions"]}
    return r, fields, grid, questions


def row(raw, code):
    return next(x for x in raw["coverage_levels"] if x["code"] == code)


print("── INSURANCE DETAILS / BENEFIT INFO ──")
r, F, G, Q = fill(export())
check("INS PLAN NAME: the plan name as the website prints it, with the form's label",
      (F["insuranceDetails.planName"]["value"], F["insuranceDetails.planName"].get("field_labels")),
      ("TESTPLAN_00000001_1", ["INS PLAN NAME*"]))
check("FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers (No / Yes)",
      [F[f"insuranceDetails.{k}"]["value"] for k in ("individualDeductibleAppliesPrev", "familyDeductibleAppliesPrev",
                                                     "individualDeductibleAppliesDiag", "familyDeductibleAppliesDiag")],
      ["No", "No", "Yes", "Yes"])
nofam = export()
del nofam["maximum_and_deductible"]["family_regular_deductible"]
_, F2, _, _ = fill(nofam)
check("…no family deductible listed: the family answers are left blank",
      [k for k in F2 if k.startswith("insuranceDetails.familyDeductibleApplies")], [])
check("ORTHO USED AMOUNT 0, and the ortho maximum the table doesn't list 0 (user 12/28)",
      (F["benefitsInfo.orthoUsedAmount"]["value"], F["benefitsInfo.orthoMaximumAmount"]["value"]), ("0", "0"))

print("── ORTHODONTICS ──")
check("Is Orthodontics a Covered Benefit? Yes from has_ortho (this adult's D8080 is not listed)",
      Q.get("IsOrthodonticsaCoveredBenefit?"), "Yes")
# Always blank on Jefferson's form since user 12/24 (every carrier, every patient):
# D8040 / D8080 / D8090 Yes/No, Adult Ortho Coverage, If Yes Covered as Major?,
# Is Oral Surgery a Covered Benefit?.
check("…D8080 / D8090 Yes/No blank (user 12/24)",
      [G.get(("D8080", "covered")), G.get(("D8090", "covered"))], [None, None])
check("Dependents through age 18 → Adult Ortho Coverage blank, Subscriber Age Limit? No",
      [Q.get("AdultOrthoCoverage"), G.get(("SubscriberAgeLimit?", "covered"))], [None, "No"])
_, _, G3, Q3 = fill(export(ortho_age="No age limit."))
check("No age limit → Adult Ortho Coverage blank, Subscriber Age Limit? Yes",
      [Q3.get("AdultOrthoCoverage"), G3.get(("SubscriberAgeLimit?", "covered"))], [None, "Yes"])
_, _, G4, Q4 = fill(export(has_ortho="No", ortho_age=None))
check("No ortho at all → covered No, adult blank",
      [Q4.get("IsOrthodonticsaCoveredBenefit?"), Q4.get("AdultOrthoCoverage")], ["No", None])
check("D8040 covered? blank (user 12/24)", G.get(("D8040", "covered")), None)

print("── GENERAL BREAKDOWN / PERIODONTICS / ORAL SURGERY ──")
check("Pre-Molars Covered? No: sealants on permanent molars only", Q.get("Pre-MolarsCovered?"), "No")
pm = export()
row(pm, "D1351")["other_limitations"] = "On permanent molars and premolars."
check("…premolars named → Yes", fill(pm)[3].get("Pre-MolarsCovered?"), "Yes")
check("Composite downgraded to Amalgam on Bicuspids / Molars: No (posterior composites covered at 90%)",
      [Q.get("Composite/WhitefillingsdowngradedtoAmalgamonBicuspids"),
       Q.get("Composite/WhitefillingsdowngradedtoAmalgamonMolars")], ["No", "No"])
am = export()
row(am, "D2391")["other_limitations"] = "Covered as amalgam on molars."
check("…'covered as amalgam' stays the audit's Yes",
      fill(am)[3].get("Composite/WhitefillingsdowngradedtoAmalgamonBicuspids"), "Yes")
check("If Yes Covered as Major? blank (user 12/24; was Yes: perio surgery in Major)",
      Q.get("IfYesCoveredasMajor?"), None)
basic = export()
for code in ("D4240", "D4260"):
    row(basic, code)["benefit_group"] = "Basic"
check("…periodontal surgery in Basic → still blank", fill(basic)[3].get("IfYesCoveredasMajor?"), None)
check("D6100 Frequency: No Frequency (none stated)", G.get(("D6100", "frequency")), "No Frequency")
check("D4910 covered? Yes; D0140's Yes/No (ORAL SURGERY tab) Yes",
      [G.get(("D4910", "covered")), G.get(("D0140", "covered"))], ["Yes", "Yes"])
check("Is Oral Surgery a Covered Benefit? blank (user 12/24); D7140 90%; D7960 0",
      [Q.get("IsOralSurgeryaCoveredBenefit?"), G.get(("D7140", "percentage")), G.get(("D7960", "percentage"))],
      [None, "90%", "0"])
check("PAs - D0220 and D0230: 90% on D0220's row",
      G.get(("D0220", "percentage")), "90%")
check("nothing the report asked for is dropped as 'not on Jefferson's form'",
      [d["item"] for d in r["not_on_jefferson_form"]
       if "user 12/24" not in d["why"]
       and any(w in d["item"] for w in ("planName", "familyDeductible", "orthoUsed", "Molars", "Major",
                                       "IsOrthodontics", "AdultOrtho", "Subscriber", "D6100", "D4910",
                                       "D0140"))], [])

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
