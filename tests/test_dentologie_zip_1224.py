"""
Dentologie (Sabrina ClientID 18), 12/24 fill-report zip (user 12/24), every
carrier:

  * yes/no (C) questions and Covered cells fill from what each carrier's
    website states (Affinity's 12/23 readings, onto Dentologie's rows); an
    unstated one stays blank;
  * ortho amounts the website doesn't give (LIFETIME MAXIMUM $, ORTHO USED,
    ORTHODONTICS DED AMOUNT $, ORTHO DED MET AMOUNT) are 0, as Smile;
  * the grouped row "PAs - D0220 and D0230" fills when the codes the website
    gives agree, else blank (Chord's 12/23 rule);
  * Toolkit D6057 / D6058 read the website's implants line (1X5Years), not
    Smile's 12/03 "Frequency not available" (Dentologie only), and D5120 /
    D6250 read the dentures / bridgework lines;
  * DD RI: family deductible 3 x individual when only an individual is listed;
    a $0 deductible reads Met? Yes (Dentologie's form has no family
    deductible inputs, so only the individual Met? reaches it);
  * DD NJ INS PLAN NAME stays blank, as Affinity (its plan type is the network).

Synthetic exports only (the shared test exports of test_jefferson_prefill_1207
plus hand-made ones); no patient data.

Run:  venv/Scripts/python.exe tests/test_dentologie_zip_1224.py
"""

import copy
import os
import sys
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

DP = import_module("sabrina.dentologie.prefill")
build_prefill = DP.build_prefill
failed = 0


def check(label, got, want):
    global failed
    ok = got == want
    failed += not ok
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")


def grid(r, code, column):
    return next((g["value"] for g in r["grid"] if g["code"] == code and g["column"] == column), None)


def field(r, name):
    return next((f["value"] for f in r["fields"] if f["name"] == name), None)


def question(r, name):
    return next((q["value"] for q in r["questions"] if q["question"] == name), None)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]

# ══════════════════════════════════════════════════════════════════════════════
print("── HELPERS: the website's wording → Dentologie's answers ──")
check("Prep or Seat: 'Seat Date' / 'Completion Date' → Seat, 'Prep Date' → Prep, unstated blank",
      [DP._prep_or_seat(v) for v in ("Seat Date", "prep date", "Completion Date", "Date of service", None)],
      ["Seat", "Prep", "Seat", None, None])
check("Pre-Molars Covered?: sealants on molars only → No; premolars named → Yes; unstated → blank",
      [DP.pre_molars_covered("Sealants on first and second permanent caries free molars only"),
       DP.pre_molars_covered("Sealants on permanent molars and premolars"),
       DP.pre_molars_covered(None)],
      ["No", "Yes", None])
check("D4910 Combined with D1110?: a limitation naming the other code → Yes",
      DP._shares_answer("Limited to 4 of D4910, D1110 or D4346 per year", "None", "D4910", "D1110"), "Yes")
check("…neither naming the other → No; no limitation text → blank",
      [DP._shares_answer("Two of D4910 or D4346 a year", "Two of D1110 or D1120 a year", "D4910", "D1110"),
       DP._shares_answer(None, None, "D4910", "D1110")],
      ["No", None])

# ══════════════════════════════════════════════════════════════════════════════
print("── ENGINE: grouped rows, downgrades, D4910 sharing, ortho ──")


def answers(values, grid_cells=(), fields=()):
    g = [{"code": c, "column": col, "value": v, "level": "plan", "source": "test", "label": c}
         for c, col, v in grid_cells]
    f = [dict(x) for x in fields]
    return DP._website_answers(dict(values), f, g, [], "test")


_, g, _ = answers({"q_pct_d0220": "100%", "q_pct_d0230": "100%"})
check("PAs - D0220 and D0230: both 100% → D0230 row 100%, Covered Yes",
      {(x["code"], x["column"]): x["value"] for x in g if x["code"] == "D0230"},
      {("D0230", "percentage"): "100%", ("D0230", "covered"): "Yes"})
_, g, _ = answers({"q_pct_d0220": "100%", "q_pct_d0230": "80%"})
check("…D0220 100% vs D0230 80% → blank", [x for x in g if x["code"] == "D0230"], [])
_, g, _ = answers({"q_pct_d0220": "100%"})
check("…only D0220 given → its 100% (a code the website doesn't give is ignored)",
      grid({"grid": g}, "D0230", "percentage"), "100%")
_, g, _ = answers({"q_pct_d2391": "80%", "q_composites_downgraded": "Yes"})
check("D2391 downgraded to D2140? (CDQ1804): D2391's %, Yes from the composite reading",
      (grid({"grid": g}, "CDQ1804", "percentage"), grid({"grid": g}, "CDQ1804", "covered")), ("80%", "Yes"))
_, g, _ = answers({}, [("D4910", "percentage", "80%"), ("D4910", "covered", "No")])
check("a carrier's D4910 sharing answer goes to D4910 Combined with D1110? (CDQ1814), with D4910's %",
      (grid({"grid": g}, "CDQ1814", "percentage"), grid({"grid": g}, "CDQ1814", "covered"),
       grid({"grid": g}, "D4910", "covered")), ("80%", "No", None))
f, g, _ = answers({"q_pct_d8080": "0%", "q_pct_d8090": "0%"})
check("every ortho code 0% → IS ORTHO A COVERED BENEFIT? No, D8090 Covered No",
      (field({"fields": f}, "benefitsInfo.orthoMaximumCovered"), grid({"grid": g}, "D8090", "covered")), ("No", "No"))
f, g, _ = answers({"q_pct_d8090": "50%"})
check("D8090 50% → ortho Yes, D8090 Covered Yes",
      (field({"fields": f}, "benefitsInfo.orthoMaximumCovered"), grid({"grid": g}, "D8090", "covered")), ("Yes", "Yes"))
f, g, q = answers({})
check("nothing stated → no ortho answer, no D8090 / D0230 / CDQ1814 cell, no question",
      (field({"fields": f}, "benefitsInfo.orthoMaximumCovered"), g, q), (None, [], []))

# ══════════════════════════════════════════════════════════════════════════════
print("── CARRIERS: the shared synthetic exports ──")
nj = build_prefill(EXPORTS["delta_dental_nj"][0], "In")
check("DD NJ: INS PLAN NAME blank (its 'PPO Plus Premier' is the network; Affinity's 12/23 reading)",
      field(nj, "insuranceDetails.planName"), None)
check("DD NJ: D0220 / D0230 agree → PAs row 100%, Covered Yes",
      (grid(nj, "D0230", "percentage"), grid(nj, "D0230", "covered")), ("100%", "Yes"))
check("DD NJ: Periodontic Treatment a Covered Benefit? Yes from the perio codes",
      question(nj, "IsPeriodonticTreatmentaCoveredBenefit?"), "Yes")
check("DD NJ: D4381 Covered No where D4381 is Not Covered", grid(nj, "D4381", "covered"), "No")
uc = build_prefill(EXPORTS["ucci"][0], "In")
check("UCCI: Pre-Molars Covered? from D1351's limitation", question(uc, "BOT-CDQ-017"), "No")
ri = build_prefill(EXPORTS["delta_dental_ri"][0], "In")
check("DD RI: Are major paid at prep or seat date? from the plan's Major paid on", question(ri, "BOT-CDQ-001"), "Seat")
tk = build_prefill(EXPORTS["delta_toolkit"][0], "In")
check("Toolkit: ortho not covered → ortho amounts 0 (as Smile) and IS ORTHO A COVERED BENEFIT? No",
      [field(tk, n) for n in ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount",
                              "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount",
                              "benefitsInfo.orthoMaximumCovered")],
      ["0", "0", "0", "0", "No"])

# ── Toolkit: dentures / bridgework / implants lines (Dentologie only for implants)
_tk = copy.deepcopy(EXPORTS["delta_toolkit"][0])
_lines = {"D5120": "Full and partial dentures are limited to once in a five year period.",
          "D6250": "Bridgework is limited to once in a five year period.",
          "D6057": "Implants and/or the restorations are payable once per tooth per five-year period.",
          "D6058": "Implants and/or the restorations are payable once per tooth per five-year period."}
for _code, _line in _lines.items():
    _tk["coverages"]["procedure_code_search"]["results"].append({
        "procedureCode": _code, "status": "OK", "percentCovered": 50,
        "procedurePath": [{"level": 1, "procedure": "Prosthodontics"}, {"level": 3, "procedure": _code}],
        "limitations": [{"level": "procedure", "procedure": _code, "exclusionsAndLimitations": [_line]}]})
r = build_prefill(_tk, "In")
check("Toolkit: D5120 / D6250 / D6057 / D6058 Frequency from the website's lines → 1X5Years",
      {c: grid(r, c, "frequency") for c in _lines}, {c: "1X5Years" for c in _lines})
smile = import_module("sabrina.smile_partners.prefill").build_prefill(_tk, "In")
check("…Smile keeps its 12/03 'Frequency not available' on D6057 / D6058",
      {c: next((g["value"] for g in smile["grid"] if g["code"] == c and g["column"] == "frequency"), None)
       for c in ("D6057", "D6058")},
      {"D6057": "Frequency not available", "D6058": "Frequency not available"})

# ── DD RI: only an individual deductible listed
_ri = copy.deepcopy(EXPORTS["delta_dental_ri"][0])
_ri["financials"]["deductibles"] = [{"category": "Individual Deductible", "total": "$0.00", "used": "$0.00"}]
r = build_prefill(_ri, "In")
check("DD RI: a $0 individual deductible → INDIVIDUAL DEDUCTIBLE MET? Yes",
      field(r, "benefitsInfo.individualDeductibleMet"), "Yes")
check("…no family deductible input on Dentologie's form, so none is sent",
      sorted(f["name"] for f in r["fields"] if "amily" in f["name"]), [])
_ri["financials"]["deductibles"] = [{"category": "Individual Deductible", "total": "$50", "used": "$20"}]
check("DD RI: $50 with $20 met → Met? No",
      field(build_prefill(_ri, "In"), "benefitsInfo.individualDeductibleMet"), "No")

# ══════════════════════════════════════════════════════════════════════════════
print("── DD INS: ortho amounts, plan name, fixed-dollar plans ──")


def _dd_code(c, level, desc, limitation="None"):
    return {"code": c, "benefit_level": level, "deductible": "Applies", "applies_to_deductible": "Yes",
            "applies_to_maximum": "Yes",
            "rows": [{"description": desc, "limitation": limitation, "service_date": "None",
                      "age_limits": "None", "pre_approval": "None"}]}


def dd_export(levels, basis="Percentage of maximum plan allowance"):
    return {
        "source": "Delta Dental",
        "primary_patient": {"name": "TEST PATIENT", "plan": "Delta Dental PPO", "group": "TEST GROUP"},
        "eligibility": {"member_id": "000000000001", "relation_to_subscriber": "Self",
                        "subscriber_name": "TEST PATIENT", "patient_dob": "01/01/1980",
                        "subscriber_dob": "01/01/1980", "group_name": "TEST GROUP",
                        "group_number": "00000", "effective_date": "01/01/2026"},
        "tabs": {"overview": {"maximums": [{"type": "Calendar Individual Maximum", "treatment_types": ["Diagnostic"],
                                            "networks": [], "amount": "$1,000.00", "used": "$0.00",
                                            "remaining": "$1,000.00"}],
                              "deductibles": []},
                 "benefits_search_selected": "PPO",
                 "plan_provisions": [{"provision_name": "Basis of Payment", "description": basis}],
                 "benefits_search": [_dd_code(c, lv, c) for c, lv in levels.items()]},
    }


r = build_prefill(dd_export({"D3330": "80%", "D4341": "80%", "D7140": "80%", "D8080": "Not Covered"}), "In")
check("DD INS: ortho Not Covered, no ortho maximum → LIFETIME MAXIMUM $ / ORTHO USED / DED / MET 0 (as Smile)",
      [field(r, n) for n in ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount",
                             "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount")], ["0", "0", "0", "0"])
check("…IS ORTHO A COVERED BENEFIT? No, D8090 row untouched (D8090 not given)",
      (field(r, "benefitsInfo.orthoMaximumCovered"), grid(r, "D8090", "covered")), ("No", None))
_smile_r = import_module("sabrina.smile_partners.prefill").build_prefill(
    dd_export({"D3330": "80%", "D4341": "80%", "D7140": "80%", "D8080": "Not Covered"}), "In")
check("…same ortho amounts as Smile's",
      [field(r, n) for n in ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount")],
      [field(_smile_r, n) for n in ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount")])
r = build_prefill(dd_export({"D3330": "80%", "D4341": "80%", "D7140": "80%"}), "In")
check("DD INS: INS PLAN NAME from the plan", field(r, "insuranceDetails.planName"), "Delta Dental PPO")
check("DD INS: Endo / Perio / Oral Surgery Covered Benefit? Yes from their codes",
      [question(r, q) for q in ("IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?",
                                "IsOralSurgeryaCoveredBenefit?")], ["Yes", "Yes", "Yes"])
r = build_prefill(dd_export({"D3330": "$0.00", "D4341": "$0.00", "D4260": "Not Covered", "D7140": "$0.00"},
                            basis="Benefits for this plan are fixed dollar amounts per dental procedure."), "In")
check("DD INS fixed-dollar plan: no Covered Benefit? 'No' read from a code beside dollar allowances",
      [question(r, q) for q in ("IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?",
                                "IsOralSurgeryaCoveredBenefit?")], [None, None, None])

print()
print("all passed" if not failed else f"{failed} failed")
sys.exit(1 if failed else 0)
