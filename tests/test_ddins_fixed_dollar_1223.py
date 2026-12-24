"""
DD INS fixed-dollar ("table of allowance") plans, every Sabrina client (user 12/23).

On such a plan the website prints a dollar allowance as each code's benefit
level ("$0.00" when it doesn't print the amount), not a percentage. It was read
as 0%, so every code went Not Covered: Percentage 0, Frequency NC, Age Limit 0.
Now a dollar level reads blank, the frequency comes from the code's limitation,
and a stated "Not Covered" code still reads 0. Affinity had this since 382630c;
this checks all twelve clients. Synthetic export only.

Run: venv/Scripts/python.exe tests/test_ddins_fixed_dollar_1223.py
"""

import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

CLIENTS = ["smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "marquee",
           "pearl_street", "willis", "affinity", "chord", "dentologie", "park_dental", "henritze", "beacon", "plum"]

failures = []
passed = 0


def check(name, got, want):
    global passed
    if got == want:
        passed += 1
    else:
        failures.append(f"{name}: got {got!r}, want {want!r}")


def code(c, level, desc, limitation="None", age="None"):
    return {"code": c, "benefit_level": level, "deductible": "Applies", "applies_to_deductible": "Yes",
            "applies_to_maximum": "Yes",
            "rows": [{"description": desc, "limitation": limitation, "service_date": "None",
                      "age_limits": age, "pre_approval": "None"}]}


def export(basis):
    return {
        "source": "Delta Dental",
        "primary_patient": {"name": "TEST PATIENT", "plan": "Delta Dental PPO", "group": "TEST GROUP"},
        "eligibility": {"member_id": "000000000001", "relation_to_subscriber": "Self",
                        "subscriber_name": "TEST PATIENT", "patient_dob": "01/01/1980",
                        "subscriber_dob": "01/01/1980", "group_name": "TEST GROUP",
                        "group_number": "00000", "effective_date": "01/01/2026"},
        "tabs": {
            "overview": {},
            "plan_provisions": [{"provision_name": "Basis of Payment", "description": basis}],
            "benefits_search_selected": "PPO",
            "benefits_search": [
                code("D0120", "$0.00", "Periodic oral evaluation - established patient",
                     "Benefit is limited to two of any oral evaluation procedure within a 12 month period"),
                code("D1110", "$0.00", "Prophylaxis - adult",
                     "Benefit is limited to two of any prophylaxis procedure within a 12 month period"),
                code("D2160", "$0.00", "Amalgam - three surfaces, primary or permanent",
                     "Benefit is limited to once per tooth surface within 24 months"),
                code("D4341", "$0.00", "Periodontal scaling and root planing - four or more teeth per quadrant",
                     "Benefit is limited to once per quadrant within 24 months"),
                code("D4260", "$0.00", "Osseous surgery - four or more contiguous teeth per quadrant",
                     "Benefit is limited to once per quadrant within 36 months"),
                code("D4266", "Not Covered", "Guided tissue regeneration - resorbable barrier"),
                code("D3310", "Not Covered", "Endodontic therapy, anterior tooth"),
            ],
            "treatment_history": {"procedures": []},
        },
    }


FIXED = export("Benefits for this plan are fixed dollar amounts per dental procedure. "
               "The benefit amounts are listed in the table of allowance.")
PERCENT = export("Benefits are paid as a percentage of the allowed fee.")
PERCENT["tabs"]["benefits_search"][0]["benefit_level"] = "100%"


def grid(result):
    return {(g["code"], g["column"]): g["value"] for g in result["grid"]}


for client in CLIENTS:
    eng = import_module(f"sabrina.{client}.prefill")
    ddp = import_module(f"sabrina.{client}.carriers.delta_dental.portal")
    plan_reader = getattr(ddp, "_fixed_dollar_plan", lambda raw: None)
    check(f"{client}: the plan is read as fixed-dollar", plan_reader(FIXED), True)
    check(f"{client}: a percentage plan is not", plan_reader(PERCENT), False)
    # The reader itself: a dollar level is no percentage; Not Covered stays.
    bd = {"procs": {"D2160": {"benefit_level": "$0.00"}, "D3310": {"benefit_level": "Not Covered"}}}
    check(f"{client}: reader, $0.00 on a fixed-dollar plan → blank",
          ddp._portal_value({"key": "d2160", "portal": ("code", "D2160")}, bd, FIXED), None)
    check(f"{client}: reader, Not Covered stays",
          ddp._portal_value({"key": "d3310", "portal": ("code", "D3310")}, bd, FIXED), "Not Covered")
    check(f"{client}: reader, $0.00 on a percentage plan is untouched",
          ddp._portal_value({"key": "d2160", "portal": ("code", "D2160")}, bd, PERCENT), "$0.00")

    g = grid(eng.build_prefill(FIXED, "In"))
    for c in ("D0120", "D1110", "D2160", "D4341"):
        if (c, "percentage") in g:
            check(f"{client}: {c} % is not 0 on a fixed-dollar plan", g[(c, "percentage")] in ("0", "0%"), False)
        if (c, "frequency") in g:
            check(f"{client}: {c} frequency is not NC on a fixed-dollar plan", g[(c, "frequency")], g[(c, "frequency")]
                  if g[(c, "frequency")] != "NC" else "a stated frequency")
    if ("D3310", "percentage") in g:
        check(f"{client}: a Not Covered code still reads 0", g[("D3310", "percentage")], "0")

    q = {x["question"]: x["value"] for x in eng.build_prefill(FIXED, "In")["questions"]}
    if "IsPeriodonticTreatmentaCoveredBenefit?" in getattr(eng, "COVERED_BENEFIT_QUESTIONS", {}):
        # D4260 / D4341 have a dollar allowance, D4266 is Not Covered: no "No" from D4266 alone.
        check(f"{client}: Perio covered? is not No when SRP has a dollar allowance",
              q.get("IsPeriodonticTreatmentaCoveredBenefit?") == "No", False)

print()
if failures:
    print(f"{len(failures)} FAILED:")
    for f in failures:
        print("  " + f)
    print(f"{passed} passed, {len(failures)} failed")
    sys.exit(1)
print("all passed")
