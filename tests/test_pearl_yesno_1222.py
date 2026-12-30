"""
Pearl Street (ClientID 16): the yes/no rows filled from what the website
states, on every carrier (user 12/22: "fill what the website states for every
Pearl carrier"; Madhu's 12/15 build left them all blank). A row the website
doesn't state stays blank. Marquee keeps its yes/no rows blank (user 12/22).

Synthetic data only (helpers fed made-up portal wording, plus the shared
exports the 12/07 Jefferson test builds).

Run:  python tests/test_pearl_yesno_1222.py
"""

import os
import sys
import tempfile
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

pearl = import_module("sabrina.pearl_street.prefill")
marquee = import_module("sabrina.marquee.prefill")

FAILED = []
MISSING = lambda *a, **k: "<missing>"


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


def helper(name):
    return getattr(pearl, name, MISSING)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]


def fill(module, export, network="In"):
    r = module.build_prefill(export, network)
    return ({f["name"]: f["value"] for f in r["fields"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]},
            r["questions"])


def answers(values, grid=(), fields=()):
    """Run the engine's yes/no step on made-up readings."""
    run = getattr(pearl, "_website_answers", None)
    if run is None:
        return {}, {}, {}
    f, g, q = run(dict(values), [dict(x) for x in fields], [dict(x) for x in grid], [])
    return ({x["name"]: x["value"] for x in f},
            {(x["code"], x["column"]): x["value"] for x in g},
            {x["question"]: x["value"] for x in q})


def pct(code, value):
    return {"code": code, "column": "percentage", "value": value}


print("── Downgraded? rows: the code's own listing ──")
down = helper("_downgrade_answer")
check("DD INS 'True' (downgrade wording on the code) → Yes", down("True", "50"), "Yes")
check("DD INS 'False' on a code the website gives a % → No", down("False", "50"), "No")
check("'False' on a code the website doesn't list (failed lookup) → blank", down("False", None), None)
check("carrier with no downgrade field (Guardian / MetLife / DD MO) → blank", down(None, "50"), None)
check("UCCI 'Alternate Benefit Provision ~ … ~ Will Apply' → Yes",
      down("['Alternate Benefit Provision ~ All Except OCONUS ~ Will Apply']", "50"), "Yes")
check("UCCI limitations without downgrade wording, 50% → No (12/16 report)",
      down("['1 Per Tooth ~ Per 5 Years']", "50"), "No")
check("UCCI no limitations, Not Covered → No (12/16 report)", down("[]", "Not Covered"), "No")
check("Toolkit 'optioned to an amalgam or resin restoration' → Yes",
      down("Inlays are not covered services and will be optioned to an amalgam or resin restoration",
           "Not Covered"), "Yes")
check("Toolkit prose with no downgrade wording, covered → No (12/16 report)",
      down("Posterior porcelain or resin crowns are covered benefits.", "50"), "No")
check("DD RI Alternate Benefit column '* Yes' → Yes", down("* Yes", "50"), "Yes")
check("DD RI Alternate Benefit column 'No' → No", down("No", "50"), "No")

print("── Pre-Molars Covered? from D1351's wording only ──")
pre = helper("premolar_answer")
check("'first and second permanent caries free molars only' → No",
      pre("On first and second permanent caries free molars only."), "No")
check("'permanent molars and premolars' → Yes", pre("Sealants on permanent molars and premolars"), "Yes")
check("DD NJ 'Not covered under plan' → No", pre("Not covered under plan"), "No")
check("nothing stated → blank", pre(""), None)

print("── Shared frequency, deductible readings ──")
share = helper("_shares_answer")
check("D0150 names D0120 → Yes", share("", "Shares frequency with D0120", "D0120", "D0150"), "Yes")
check("each names other codes, not each other → No",
      share("Shares frequency with D0145", "Shares frequency with D0180", "D0120", "D0150"), "No")
check("same group limit ('two of any oral evaluation') → Yes",
      share("Two of any oral evaluation procedure per calendar year.",
            "Two of any oral evaluation procedure per calendar year.", "D0120", "D0150"), "Yes")
check("nothing stated → blank", share("", "", "D0120", "D0150"), None)
ded = helper("_deductible_answer")
check("'Does not apply' → No", ded("Does not apply"), "No")
check("'No Deductible' → No", ded("No Deductible"), "No")
check("'Applies' → Yes", ded("Applies"), "Yes")
check("'NA' → blank", ded("NA"), None)

print("── The engine's yes/no step ──")
_, _, q = answers({"q_major_paid_on": "Seat Date"})
check("paid on Seat Date → Prep No, Seat Yes",
      (q.get("AreMajorServicesPaidonPrep?"), q.get("-or-Seat?")), ("No", "Yes"))
_, _, q = answers({"q_major_paid_on": "Prep Date"})
check("paid on Prep Date → Prep Yes, Seat No",
      (q.get("AreMajorServicesPaidonPrep?"), q.get("-or-Seat?")), ("Yes", "No"))
_, _, q = answers({"pct_basic": "80", "pct_major": "50"}, [pct("D4260", "85")])
check("D4260 85%, Major 50% → If Yes Covered as Major? No", q.get("IfYesCoveredasMajor?"), "No")
_, _, q = answers({"pct_basic": "80", "pct_major": "50"}, [pct("D4260", "50")])
check("D4260 at the Major % (Basic differs) → Yes", q.get("IfYesCoveredasMajor?"), "Yes")
_, _, q = answers({"pct_basic": "50", "pct_major": "50"}, [pct("D4260", "50")])
check("Basic = Major = D4260 → blank", q.get("IfYesCoveredasMajor?"), None)
ADULT = "IsD8670Comprehensiveorthodontictreatmentoftheadultdentitionacoveredbenefit?"
_, _, q = answers({"q_d8090": "50%"})
check("D8090 covered, no ortho age → adult ortho Yes", q.get(ADULT), "Yes")
_, _, q = answers({"q_d8090": "50%"}, [{"code": "SubscriberAgeLimit?", "column": "ageLimit", "value": "0"}])
check("D8090 covered but Subscriber Age Limit 0 → adult ortho No", q.get(ADULT), "No")
f, _, q = answers({"q_d8090": "Not Covered"})
check("D8090 Not Covered → adult ortho No", q.get(ADULT), "No")
check("… and IS ORTHO A COVERED BENEFIT? No", f.get("benefitsInfo.orthoMaximumCovered"), "No")
f, _, _ = answers({}, fields=[{"name": "benefitsInfo.orthoMaximumAmount", "value": "1500"}])
check("ortho maximum $1,500 → IS ORTHO A COVERED BENEFIT? Yes", f.get("benefitsInfo.orthoMaximumCovered"), "Yes")
f, g, q = answers({})
check("nothing read → no yes/no row at all", (f, g, q), ({}, {}, {}))
_, g, _ = answers({"q_alt_d2620": "False", "q_alt_d2642": "True"}, [pct("D2620", "50"), pct("D2642", "50")])
check("DD INS D2620 listed without downgrade → its Downgraded? cell No", g.get(("D2620", "covered")), "No")
check("DD INS D2642 with downgrade wording → Yes", g.get(("D2642", "covered")), "Yes")
_, g, _ = answers({"q_alt_d2620": "False"})
check("D2620 'False' but no % on the website → blank", g.get(("D2620", "covered")), None)
_, g, _ = answers({"q_lim_d4910": "Shares frequency with D1110", "q_lim_d1110": ""})
check("D4910 names D1110 → D4910_Shared_Freq_Prophy Yes", g.get(("Sabrina007", "covered")), "Yes")

print("── Whole fills (synthetic exports) ──")
_, _, q, raw = fill(pearl, *EXPORTS["delta_dental_ri"])
check("DD RI: paid on Seat → Prep No / Seat Yes",
      (q.get("AreMajorServicesPaidonPrep?"), q.get("-or-Seat?")), ("No", "Yes"))
check("DD RI: posterior composites covered → Yes", q.get("AreCompositeFillingsCoveredonPosteriorTeeth?"), "Yes")
check("DD RI: D0210 deductible 'No' → No", q.get("DeductibleappliestoD0210?"), "No")
check("DD RI: Missing Tooth Clause No (CDQ1101)", q.get("CDQ1101"), "No")
check("every question the form's name isn't known for carries label patterns",
      all(x.get("form_labels") for x in raw), True)
f, _, q, _ = fill(pearl, *EXPORTS["aetna"])
check("Aetna: Missing Tooth Clause Yes", q.get("CDQ1101"), "Yes")
check("Aetna: Periodontic Treatment covered → Yes", q.get("IsPeriodonticTreatmentaCoveredBenefit?"), "Yes")
check("Aetna: IS ORTHO A COVERED BENEFIT? Yes", f.get("benefitsInfo.orthoMaximumCovered"), "Yes")
_, _, q, _ = fill(pearl, *EXPORTS["ucci"])
check("UCCI: D0150 and D0120 share the same Freq? Yes", q.get("D0150andD0120sharethesameFreq?"), "Yes")
check("UCCI: Pre-Molars Covered? from the sealant wording → No", q.get("Pre-MolarsCovered?"), "No")

print("── Pearl MetLife fields that must stay blank ──")
posterior_question = pearl.WEBSITE_QUESTION_NAMES["posterior_composites"]
_, _, website_yes = pearl._website_answers({"q_d2391": "50%"}, [], [], [])
inverted_yes = pearl._invert_metlife_pearl_posterior_composites("metlife", website_yes)
check("MetLife posterior composites: website Yes → form No",
      next((q["value"] for q in inverted_yes if q["question"] == posterior_question), None), "No")
_, _, website_no = pearl._website_answers({"q_d2391": "Not Covered"}, [], [], [])
inverted_no = pearl._invert_metlife_pearl_posterior_composites("metlife", website_no)
check("MetLife posterior composites: website No → form Yes",
      next((q["value"] for q in inverted_no if q["question"] == posterior_question), None), "Yes")
_, _, other_carrier_question = pearl._website_answers({"q_d2391": "50%"}, [], [], [])
unchanged_answer = pearl._invert_metlife_pearl_posterior_composites("aetna", other_carrier_question)
check("Other carriers retain the website answer",
      next((q["value"] for q in unchanged_answer if q["question"] == posterior_question), None), "Yes")

metlife_fields, metlife_grid, metlife_questions, _ = fill(pearl, *EXPORTS["metlife"])
check("MetLife Relation to Insured omitted",
      "demographic.relationToInsured" not in metlife_fields, True)
check("MetLife Plan Type omitted",
      "insuranceDetails.planType" not in metlife_fields, True)
check("MetLife D0210 deductible question omitted",
      "DeductibleappliestoD0210?" not in metlife_questions, True)
check("MetLife D0150/D0120 share with D0140 question omitted",
      pearl.WEBSITE_QUESTION_NAMES["exam_d0140_share"] not in metlife_questions, True)
metlife_frequency = import_module("sabrina.pearl_street.carriers.metlife.prefill").form_frequency
unavailable_pair_values = {
    "pair_d5730": "50%", "pair_d5731": "50%",
    "pair_d5730__freq": "Frequency not available",
    "pair_d5731__freq": "Frequency not available",
}
unavailable_pair_cells = pearl._pair_cells(unavailable_pair_values, metlife_frequency)
blank_pair_cells = pearl._blank_unavailable_metlife_pair_frequency(
    "metlife", unavailable_pair_values, unavailable_pair_cells)
check("MetLife D5730/D5731 unavailable frequency blank, percentage preserved",
      (("D5730/D5731", "frequency") not in
       {(x["code"], x["column"]) for x in blank_pair_cells},
       ("D5730/D5731", "percentage") in
       {(x["code"], x["column"]) for x in blank_pair_cells}),
      (True, True))
available_pair_values = dict(unavailable_pair_values,
                             pair_d5730__freq="1 time in 5 years",
                             pair_d5731__freq="1 time in 5 years")
available_pair_cells = pearl._pair_cells(available_pair_values, metlife_frequency)
kept_pair_cells = pearl._blank_unavailable_metlife_pair_frequency(
    "metlife", available_pair_values, available_pair_cells)
check("MetLife D5730/D5731 available frequency retained",
      next((x["value"] for x in kept_pair_cells
            if x["code"] == "D5730/D5731" and x["column"] == "frequency"), None),
      "1X5Years")
sample_fields = [{"name": "demographic.relationToInsured", "value": "Spouse"},
                 {"name": "insuranceDetails.planType", "value": "PPO"},
                 {"name": "insuranceDetails.groupName", "value": "Plan"}]
sample_grid = [{"code": "D0220", "column": "percentage", "value": "80"},
               {"code": "D0220", "column": "covered", "value": "Yes"},
               {"code": "D4341", "column": "percentage", "value": "80"},
               {"code": "D4341", "column": "frequency", "value": "2X1Year"},
               {"code": "D4341", "column": "quads", "value": "4"},
               {"code": "D4341", "column": "history", "value": "NH"}]
sample_grid.extend(
    {"code": row, "column": column, "value": value}
    for row in ("D5730/D5731", "D5750/D5751")
    for column, value in (("percentage", "50"), ("frequency", "1X5Years"))
)
sample_grid.extend(pearl._srp_quadrants(sample_grid))
sample_questions = [
    {"question": "IsthisforBruxismOnly?", "value": "Yes"},
    {"question": pearl.WEBSITE_QUESTION_NAMES["exam_d0140_share"], "value": "Yes"},
    {"question": pearl.WEBSITE_QUESTION_NAMES["crowns_downgraded"], "value": "No"},
    {"question": pearl.WEBSITE_QUESTION_NAMES["covered_as_major"], "value": "Yes"},
    {"question": pearl.WEBSITE_QUESTION_NAMES["d0210_deductible"], "value": "No"},
    {"question": "KeepThisQuestion?", "value": "Yes"},
]
blank_fields, blank_grid, blank_questions = pearl._leave_metlife_pearl_fields_blank(
    "metlife", sample_fields, sample_grid, sample_questions)
blank_grid_cells = {(x["code"], x["column"]) for x in blank_grid}
check("MetLife suppresses the specified fields and quadrant histories",
      ("demographic.relationToInsured" not in {x["name"] for x in blank_fields},
       "insuranceDetails.planType" not in {x["name"] for x in blank_fields},
       ("D0220", "covered") not in blank_grid_cells,
       ("D0220", "percentage") in blank_grid_cells,
       not any(code in pearl._METLIFE_PEARL_BLANK_GRID_ROWS for code, _ in blank_grid_cells),
       all((row, "history") not in blank_grid_cells for row in pearl.SRP_QUADRANT_ROWS),
       ("D4341", "history") not in blank_grid_cells,
       {x["question"] for x in blank_questions}),
      (True, True, True, True, True, True, True, {"KeepThisQuestion?"}))
other_fields, other_grid, other_questions = pearl._leave_metlife_pearl_fields_blank(
    "aetna", sample_fields, sample_grid, sample_questions)
check("Other carriers retain their original rows",
      (other_fields, other_grid, other_questions),
      (sample_fields, sample_grid, sample_questions))

print("── Unchanged ──")
check("Marquee DD RI: yes/no rows still blank (user 12/22)", fill(marquee, *EXPORTS["delta_dental_ri"])[2], {})
check("Marquee UCCI: yes/no rows still blank", fill(marquee, *EXPORTS["ucci"])[2], {})
check("Pearl Birthday rule only from a carrier that states it (not on DD RI)",
      fill(pearl, *EXPORTS["delta_dental_ri"])[2].get("DoestheBirthdayruleapply?"), None)

print()
if FAILED:
    print(f"{len(FAILED)} FAILED")
    sys.exit(1)
print("all passed")
