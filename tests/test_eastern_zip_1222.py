"""
Eastern Dental (ClientID 23): the fill reports of the "EASTERN DENTAL PREFILL
UNFILLED FIELDS" zip (Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit, UCCI,
MetLife; 12/16-17, zip of 12/22). User decisions 12/22:

  * SRP Quads per day? 4 when the portal states no count, as Smile ("4 like
    Smile"); the Toolkit keeps Smile's own reading, DD NJ its stated 4;
  * DD RI: family deductible 3 x individual when only an individual one is
    listed, as Smile;
  * MetLife ortho stays as Smile reads it (codes Not Covered → age 0), so no
    Subscriber Age from the provisions.

From the reports: Day 1 on a Calendar plan; ortho amounts 0 as Smile (as
Marquee, 12/22); Subscriber Age Limit? on DD MO / DD RI / Toolkit / UCCI;
"Are composites downgraded on premolars?" No when posterior composites aren't;
Pre-Molars Covered? from the sealant text (Toolkit, UCCI); UCCI Expiration
Date; DD RI D1352 NC; MetLife Major 0 for a Not Covered D2740; DD NJ with PPO
picked and the All Networks table unread reads the lookup's own (PPO) value,
and a Not Covered code's Age Limit is 0.

Synthetic exports only (the shared set the 12/07 Jefferson test builds).

Run:  python tests/test_eastern_zip_1222.py
"""

import copy
import os
import sys
import tempfile
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

east = import_module("sabrina.eastern.prefill")
smile = import_module("sabrina.smile_partners.prefill")
tk_prefill = import_module("sabrina.eastern.carriers.delta_toolkit.prefill")
ml_prefill = import_module("sabrina.eastern.carriers.metlife.prefill")

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]


def fill(export, network):
    r = east.build_prefill(export, network)
    return ({f["name"]: f["value"] for f in r["fields"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]})


SENT = {c: fill(x, n) for c, (x, n) in EXPORTS.items()}
ORTHO = ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount",
         "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount")

print("── Day: 1 on a Calendar plan ──")
check("Day 1 wherever Calendar/Fiscal is Calendar",
      {c: f.get("insuranceDetails.planDay") for c, (f, g, q) in SENT.items()
       if f.get("insuranceDetails.calendarorfiscal") == "Calendar"},
      {c: "1" for c, (f, g, q) in SENT.items() if f.get("insuranceDetails.calendarorfiscal") == "Calendar"})
check("no Day on a Fiscal plan or one with no Calendar/Fiscal",
      {c: f.get("insuranceDetails.planDay") for c, (f, g, q) in SENT.items()
       if f.get("insuranceDetails.calendarorfiscal") != "Calendar" and f.get("insuranceDetails.planDay")}, {})
check("Day carries the form's label", east.FIELD_LABELS.get("insuranceDetails.planDay"), ["Day*", "Day"])

print("── Ortho amounts: Eastern = Smile on every carrier ──")
for carrier, (export, network) in EXPORTS.items():
    s = {x["name"]: x["value"] for x in smile.build_prefill(export, network)["fields"]}
    check(f"{carrier}: ortho max / used / deductible / met as Smile's",
          [SENT[carrier][0].get(n) for n in ORTHO], [s.get(n) for n in ORTHO])

print("── SRP Quads per day? 4 when not stated (user 12/22) ──")
check("4 on every carrier but the Toolkit (its own reading)",
      {c: g.get(("D4341", "quads")) for c, (f, g, q) in SENT.items()},
      {c: (None if c == "delta_toolkit" else "4") for c in SENT})
aetna = copy.deepcopy(EXPORTS["aetna"][0])
for block in (aetna.get("in_network") or {}, aetna.get("out_of_network") or {}):
    for row in block.get("service_level_benefits") or []:
        if row.get("procedure_code") == "D4341":
            row.update(percentage_copay="", frequency="N/A", message="Not Covered")
f, g, q = fill(aetna, "In")
check("no Quads when D4341 is Not Covered", g.get(("D4341", "quads")), None)
toolkit_quads = import_module("sabrina.eastern.carriers.delta_toolkit.portal")._DERIVED.get("_d4341_quads")
check("Toolkit: Quads read by Smile's Toolkit rule (2 when D4341 covered)",
      toolkit_quads({"procs": {"D4341": {"benefit_level": "80%"}}}, {"_toolkit": True}),
      "2" if import_module("sabrina.eastern.carriers.delta_toolkit.rules")._toolkit_d4341_covered(
          {"procs": {"D4341": {"benefit_level": "80%"}}}) else None)

print("── Premolar questions ──")
check("UCCI: posterior composites No → premolars No", SENT["ucci"][2].get("D2391"), "No")
check("DD RI: posterior composites Yes → premolars left to the user", SENT["delta_dental_ri"][2].get("D2391"), None)
check("Pre-Molars Covered? from the sealant text",
      [east.premolar_answer(t, c) for t, c in (
          ("Sealants are payable for permanent bicuspids and molars for age 18 and under.", True),
          ("1 Per Tooth ~ Per 3 Years ~ Under 19 Years Of Age ~ Permanent Molars", None),
          ("Sealants are payable on all permanent teeth for age 15 and under.", True),
          ("", False), ("", True))],
      ["Yes", "No", "Yes", "No", None])

print("── DD MO: Subscriber Age Limit? ──")
for text, want in (("No age limit.", "NAL"), ("Dependents through age 18.", "0"), ("Through age 19.", None)):
    mo = copy.deepcopy(EXPORTS["delta_mo"][0])
    mo["member_details"].update(has_ortho="Yes", ortho_age=text)
    check(f"ortho age {text!r} → {want}", fill(mo, EXPORTS["delta_mo"][1])[1].get(("BOT-CDQ-004", "ageLimit")), want)
mo = copy.deepcopy(EXPORTS["delta_mo"][0])
mo["member_details"].update(has_ortho="No", ortho_age="No age limit.")
check("no ortho on the plan → none", fill(mo, EXPORTS["delta_mo"][1])[1].get(("BOT-CDQ-004", "ageLimit")), None)

print("── Toolkit ──")
check("subscriber ortho age: subscriberMaxAge less one; 99 NAL; 0/1 → 0",
      [tk_prefill._subscriber_ortho_age({"selected_network": "PPO Dentist", "ortho_information": {
          "orthoAgeLimitConfig": [{"networks": ["PPO Dentist"], "subscriberMaxAge": n}]}}) for n in (19, 99, 1)],
      ["18", "NAL", "0"])
tk = copy.deepcopy(EXPORTS["delta_toolkit"][0])
tk["more_information"]["client_benefit_information"]["display_fields"]["product"] = "Delta Dental PPO (Point-of-Service)"
tk["ortho_information"] = {"orthoAgeLimitConfig": [{"networks": ["PPO Dentist"], "subscriberMaxAge": 19}]}
f, g, q = fill(tk, "In")
check("INS PLAN NAME from the product", f.get("insuranceDetails.planName"), "Delta Dental PPO (Point-of-Service)")
check("INS PLAN NAME carries the form's label", east.FIELD_LABELS.get("insuranceDetails.planName"), ["INS PLAN NAME*"])
check("Subscriber Age only when the plan covers ortho (this one doesn't)",
      (SENT["delta_toolkit"][1].get(("BOT-CDQ-005", "ageLimit")), g.get(("BOT-CDQ-004", "ageLimit"))), ("0", None))

print("── UCCI ──")
uc = copy.deepcopy(EXPORTS["ucci"][0])
uc["patient_info"]["coverage_effective"] = "08/11/2024 - 01/01/2027"
d8080 = uc["procedures"]["D8080"].setdefault("details", {})
d8080["limitations"] = ["No Coverage Due to Limitation", "Dependent ~ Age 19 And Older ~ Ortho Related", "In Network"]
f, g, q = fill(uc, EXPORTS["ucci"][1])
check("Expiration Date: the coverage's end date", f.get("benefitsInfo.expirationDate"), "01/01/2027")
check("no Expiration Date on an open coverage (\"- Present\")",
      SENT["ucci"][0].get("benefitsInfo.expirationDate"), None)
check("Subscriber Age 0 when ortho is for dependents only", g.get(("BOT-CDQ-004", "ageLimit")), "0")
check("Pre-Molars Covered? from D1351's limitation", q.get("BOT-CDQ-017"), "No")

print("── DD RI ──")
ri = copy.deepcopy(EXPORTS["delta_dental_ri"][0])
ri["financials"]["deductibles"] = [{"category": "Individual Deductible", "total": "$50.00", "used": "$50.00"}]
ri["plan_details"]["orthodontic_age_limit"] = "99"
ri["benefit_coverage"]["procedures"] += [
    {"procedure_code": "D8090", "coverage_status": "COVERED", "coverage_percentage": "50 %", "frequency": "N/A"},
    {"procedure_code": "D1352", "coverage_status": "NOT COVERED", "coverage_percentage": "N/A", "frequency": "N/A"}]
f, g, q = fill(ri, "In")
check("only an individual deductible: family 3 x individual, met as the individual's (user 12/22)",
      (f.get("insuranceDetails.familyDeductible"), f.get("benefitsInfo.familyMetAmount"),
       f.get("benefitsInfo.familyDeductibleMet")), ("150", "50", "No"))
check("a stated family deductible stays", SENT["delta_dental_ri"][0].get("insuranceDetails.familyDeductible"), "150")
check("no ortho age stated and D8090 paid: Subscriber Age NAL", g.get(("BOT-CDQ-004", "ageLimit")), "NAL")
check("D1352 NOT COVERED: Frequency NC", g.get(("D1352", "frequency")), "NC")
check("SRP Quads: the export's count, else 4", SENT["delta_dental_ri"][1].get(("D4341", "quads")), "4")

print("── MetLife: BASIC / MAJOR 0 for a Not Covered code the class % missed ──")
check("D2740 Not Covered, Major unread → 0; a covered or read one untouched",
      [ml_prefill._class_pct_from_code(v) for v in (
          {"d2740": "0%"}, {"d2740": "Not Covered"}, {"d2740": "50%"}, {"pct_major": "50", "d2740": "0%"})],
      [[{"name": "insuranceDetails.major", "value": "0", "level": "plan", "source": "D2740 Not Covered",
         "label": "MAJOR(D2740)%"}]] * 2 + [[], []])

print("── DD NJ ──")
nj = copy.deepcopy(EXPORTS["delta_dental_nj"][0])
nj["selected_network"] = "ppo"
nj["eligible_benefits_all_networks"] = []
for row in nj["procedure_lookup"]:
    if row.get("code") in ("D2160", "D2740", "D4260"):
        row.update(plan_pays_default_network=row.get("plan_pays"), plan_pays="", selected_network="ppo",
                   network_data_missing=True)
f, g, q = fill(nj, EXPORTS["delta_dental_nj"][1])
check("PPO picked, All Networks unread: the lookup's own (PPO) value",
      (f.get("insuranceDetails.basic"), f.get("insuranceDetails.major"), g.get(("D2740", "percentage"))),
      ("80", "50", "50%"))
premier = copy.deepcopy(nj)
premier["selected_network"] = "premier"
f, g, q = fill(premier, EXPORTS["delta_dental_nj"][1])
check("Premier picked: still blank without the All Networks table",
      (f.get("insuranceDetails.basic"), f.get("insuranceDetails.major"), g.get(("D2740", "percentage"))),
      (None, None, None))
nj = copy.deepcopy(EXPORTS["delta_dental_nj"][0])
nj["procedure_lookup"].append({"code": "D1351", "status": "Not covered under plan"})
f, g, q = fill(nj, EXPORTS["delta_dental_nj"][1])
check("a Not Covered code's Age Limit is 0", (g.get(("D1351", "frequency")), g.get(("D1351", "ageLimit"))),
      ("NC", "0"))

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
