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
