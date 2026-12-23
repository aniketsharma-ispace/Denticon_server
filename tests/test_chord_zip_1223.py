"""
Chord SDP (ClientID 20), 12/23 zip (fill reports for Aetna, Cigna, DD INS,
DD NJ, Toolkit, MetLife, UCCI). User 12/23:

  * the rows naming several codes fill when the codes agree: Diagnostic
    (D0210 / D0220 / D0272 / D0330, the Excel's), PA's (D0220, D0240), Anterior
    and Posterior composites, Cast Post Core, Pulpotomy, Pulp RCT, Frenectomy,
    Sedation, and the sealant 1st / 2nd molar ages (D1351's). A code the
    website doesn't give is passed over; codes that differ leave it blank;
    Not Covered on every code is 0;
  * the Yes/No rows fill from what the website states (as Pearl Street's
    12/22 rule): DOES MISSING TOOTH CLAUSE APPLY? on every carrier, Are Post
    Comps Downgraded to Amalgam? (CDQ2003). On which Teeth (CDQ2002) is D1516's
    question and stays blank;
  * Toolkit: PRE-AUTH REQUIRED? Suggested from "Pre-treatment Estimates are
    not required, but recommended"; the space-maintainer sentence gives D1516
    and D1575 their frequency (1X36Months) and D1516 its age (15).

Synthetic data only (helpers fed made-up portal wording, plus the shared
exports the 12/07 Jefferson test builds).

Run:  python tests/test_chord_zip_1223.py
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

chord = import_module("sabrina.chord.prefill")
toolkit_portal = import_module("sabrina.chord.portals.delta_toolkit")
toolkit_prefill = import_module("sabrina.chord.carriers.delta_toolkit.prefill")

FAILED = []
MISSING = lambda *a, **k: "<missing>"


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


def helper(module, name):
    return getattr(module, name, MISSING)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]

ROW = {"diag": "D0220", "pa": "D0240", "sed": "D9248", "s1": "CDQ0771", "s2": "CDQ0772",
       "ant": "Anteriorcompositefillings(D2330-2335)", "post": "PosteriorCompositeFillings(D2391-D2394)",
       "core": "CastPostCore(D2952-2954)CPDOONLY", "pulp": "Pulpotomy(D3220-D3240)",
       "rct": "PulpRCTPermanent(D3310-D3330)CPDOONLY", "fren": "Frenectomy(D7961-D7962)"}


def ranged(values, smile=False):
    """The engine's range step on made-up readings: {(row, column): value}."""
    run = getattr(chord, "_range_cells", None)
    if run is None:
        return {}
    return {(g["code"], g["column"]): g["value"] for g in run(dict(values), smile)}


def answers(values, fields=(), questions=()):
    run = getattr(chord, "_website_answers", None)
    if run is None:
        return {}, {}
    f, q = run(dict(values), [dict(x) for x in fields], [], [dict(x) for x in questions])
    return {x["name"]: x["value"] for x in f}, {x["question"]: x["value"] for x in q}


def fill(export, network="In"):
    r = chord.build_prefill(export, network)
    return r, ({f["name"]: f["value"] for f in r["fields"]},
               {(g["code"], g["column"]): g["value"] for g in r["grid"]},
               {q["question"]: q["value"] for q in r["questions"]})


# ══════════════════════════════════════════════════════════════════════════════
print("── Rows naming several codes: filled when the codes agree ──")
g = ranged({"rng_d2330": "80%", "rng_d2331": "80%", "rng_d2332": "80%"})
check("Anterior composites: D2330 / D2331 / D2332 all 80% → 80%", g.get((ROW["ant"], "percentage")), "80%")
g = ranged({"rng_d2391": "80%", "rng_d2392": "50%"})
check("Posterior composites: D2391 80%, D2392 50% → blank", g.get((ROW["post"], "percentage")), None)
g = ranged({"rng_d2952": "70%"})
check("Cast Post Core: only D2952 given (D2953 / D2954 not in the scrape) → 70%",
      g.get((ROW["core"], "percentage")), "70%")
g = ranged({"rng_d7961": "Not Covered", "rng_d7962": "Not Covered"})
check("Frenectomy: both Not Covered → 0", g.get((ROW["fren"], "percentage")), "0")
g = ranged({"rng_d9244": "0%", "rng_d9247": "Not Covered"})
check("Sedation: 0% and Not Covered read alike → 0", g.get((ROW["sed"], "percentage")), "0")
g = ranged({"rng_d9244": "*NOT COVERED", "rng_d9247": "80%"})
check("Sedation: D9244 Not Covered, D9247 80% (12/23 MetLife) → blank", g.get((ROW["sed"], "percentage")), None)
g = ranged({"rng_d0210": "100%", "rng_d0220": "100%", "rng_d0272": "100%", "rng_d0330": "100%"})
check("Diagnostic: D0210 / D0220 / D0272 / D0330 all 100% → 100%", g.get((ROW["diag"], "percentage")), "100%")
g = ranged({"rng_d0210": "80%", "rng_d0220": "80%", "rng_d0272": "100%", "rng_d0330": "80%"})
check("Diagnostic: x-rays 80%, bitewings 100% (12/23 MetLife) → blank", g.get((ROW["diag"], "percentage")), None)
g = ranged({"rng_d3220": "90%", "rng_d3240": "90%", "rng_d3310": "90%", "rng_d3330": "90%"})
check("Pulpotomy and Pulp RCT each from their own codes", (g.get((ROW["pulp"], "percentage")),
                                                         g.get((ROW["rct"], "percentage"))), ("90%", "90%"))
check("a row no code of which the website gives stays blank", ranged({}).get((ROW["ant"], "percentage")), None)

print("── PA's (D0220, D0240): Percentage and Frequency ──")
g = ranged({"rng_d0220": "80%", "rng_d0240": "80%", "rng_d0220__freq": "No Limitations",
            "rng_d0240__freq": "No Limitations"})
check("both 80%, both 'No Limitations' → 80% / No Frequency",
      (g.get((ROW["pa"], "percentage")), g.get((ROW["pa"], "frequency"))), ("80%", "No Frequency"))
g = ranged({"rng_d0220": "100%", "rng_d0240": "100%", "rng_d0220__freq": "Pre-D", "rng_d0240__freq": "2X1Day"})
check("frequencies that differ (12/23 DD INS: Pre-D, 2X1Day) → % only",
      (g.get((ROW["pa"], "percentage")), g.get((ROW["pa"], "frequency"))), ("100%", None))
g = ranged({"rng_d0220": "Not Covered", "rng_d0240": "0%", "rng_d0220__freq": "N/A", "rng_d0240__freq": "N/A"},
           smile=True)
check("a Smile-rule carrier: both 0% → Frequency NC, as the single-code rows",
      (g.get((ROW["pa"], "percentage")), g.get((ROW["pa"], "frequency"))), ("0", "NC"))

print("── Sealants D1351 1st / 2nd molar: D1351's age ──")
g = ranged({"rng_d1351": "100%", "rng_d1351__age": "0-19"})
check("MetLife ages 0-19 → 19 on both rows", (g.get((ROW["s1"], "ageLimit")), g.get((ROW["s2"], "ageLimit"))),
      ("19", "19"))
g = ranged({"rng_d1351": "Not Covered", "rng_d1351__age": "14"}, smile=True)
check("D1351 Not Covered on a Smile-rule carrier → 0 (the shared age rule)", g.get((ROW["s1"], "ageLimit")), "0")
g = ranged({"rng_d1351": "Not Covered", "rng_d1351__age": "14"})
check("D1351 Not Covered elsewhere → blank (Aetna's 12/22 rule)", g.get((ROW["s1"], "ageLimit")), None)

run = getattr(chord, "_range_cells", None)
cells = run({"rng_d1351": "100%", "rng_d1351__age": "16", "rng_d2330": "80%"}) if run else []
check("each range cell is flagged and carries the labels to find its row by",
      sorted((c["code"], bool(c.get("range")), c["form_labels"][0]) for c in cells),
      [("Anteriorcompositefillings(D2330-2335)", True, "Anterior composite*D2330*"),
       ("CDQ0771", True, "Sealants D1351 1st molar*"), ("CDQ0772", True, "Sealants D1351 2nd molar*")])
labels = getattr(chord, "ROW_LABELS", {})
check("Frenectomy found under either spelling (form: 'Frenectomry')", labels.get(ROW["fren"]), ["Frenect*D7961*"])

to_chord = getattr(chord, "_to_chord")
_f, grid, _q, dropped = to_chord([], [{"code": "D0220", "column": "percentage", "value": "80%"}], [])
check("a D0220 cell from anywhere else is dropped (D0220 is the Diagnostic row)",
      (grid, [d["why"] for d in dropped]), ([], ["a row naming several codes: filled only when they agree"]))

# ══════════════════════════════════════════════════════════════════════════════
print("── Yes/No rows from what the website states ──")
f, q = answers({"q_missing_tooth": "No"})
check("DOES MISSING TOOTH CLAUSE APPLY? from the carrier's clause reading", f.get("insuranceDetails.missingTooth"),
      "No")
f, q = answers({"q_missing_tooth": "Yes"},
               fields=[{"name": "insuranceDetails.missingTooth", "value": "No", "level": "plan"}])
check("Aetna's own answer (its spec row) is kept", f.get("insuranceDetails.missingTooth"), "No")
check("no clause stated → blank", answers({})[0].get("insuranceDetails.missingTooth"), None)
check("Post Comps Downgraded: the website says Yes → Yes", answers({"q_post_comp": "Yes"})[1].get("CDQ2003"), "Yes")
check("…says No and gives D2391 80% → No",
      answers({"q_post_comp": "No", "rng_d2391": "80%"})[1].get("CDQ2003"), "No")
check("…says No but gives D2391-D2394 no % (Cigna DHMO, 12/23) → blank",
      answers({"q_post_comp": "No"})[1].get("CDQ2003"), None)
check("no reading: D2391 listed 'False' (DD NJ, no downgrade wording) at 80% → No",
      answers({"q_alt_d2391": "False", "rng_d2391": "80%"})[1].get("CDQ2003"), "No")
check("no reading: D2391's limitation says 'optioned to an amalgam' → Yes",
      answers({"q_alt_d2391": "Composites are optioned to an amalgam."})[1].get("CDQ2003"), "Yes")
check("nothing stated → blank", answers({"rng_d2391": "80%"})[1].get("CDQ2003"), None)
check("CDQ2003 is a question Chord's form knows",
      "CDQ2003" in getattr(chord, "WEBSITE_QUESTION_NAMES", set()), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── Toolkit: space maintainers, PRE-AUTH REQUIRED? ──")
s = "Space maintainers are payable once per area in 36 consecutive months for age 15 and under."
check("the space-maintainer sentence governs D1516 and D1575",
      (toolkit_portal._phrase_applies("D1516", s), toolkit_portal._phrase_applies("D1575", s)), (True, True))
check("…and gives D1516 its age", toolkit_portal._age_phrase_applies("D1516", s), True)
pre = helper(toolkit_prefill, "_pre_auth_1223")
raw = {"claim_reminders": {"messages": [
    "Pre-treatment Estimates are not required, but recommended. You can create a Pre-treatment Estimate …"]}}
check("'not required, but recommended' → PRE-AUTH REQUIRED? Suggested",
      [(x["name"], x["value"]) for x in pre(raw)] if pre is not MISSING else pre,
      [("insuranceDetails.preAuthRequired", "Suggested")])
check("no such reminder → nothing", pre({"claim_reminders": {"messages": ["Other text."]}}) if pre is not MISSING
      else pre, [])
check("PRE-AUTH REQUIRED? found by its label", chord.FIELD_LABELS.get("insuranceDetails.preAuthRequired",
                                                                         [None])[0], "PRE-AUTH REQUIRED?*")

tk = copy.deepcopy(EXPORTS["delta_toolkit"][0])
tk["claim_reminders"] = raw["claim_reminders"]
child = dict(tk["member_details"]["selectedMember"], birthdate="06/13/2018")
tk["member_details"] = {"members": [child], "selectedMember": child}
results = tk["coverages"]["procedure_code_search"]["results"]
for code in ("D1516", "D1575"):
    results.append({"procedureCode": code, "status": "OK", "percentCovered": 100,
                    "procedurePath": [{"level": 1, "procedure": "Preventive"},
                                      {"level": 2, "procedure": "Space Maintenance"},
                                      {"level": 3, "procedure": code}],
                    "limitations": [{"level": "procedure", "procedure": code, "exclusionsAndLimitations": [s]}]})
for code, pct in (("D2391", 70), ("D2392", 70)):
    results.append({"procedureCode": code, "status": "OK", "percentCovered": pct,
                    "procedurePath": [{"level": 1, "procedure": "Minor Restorative"},
                                      {"level": 2, "procedure": "Minor Restorative"},
                                      {"level": 3, "procedure": code}],
                    "limitations": [{"level": "procedure", "procedure": code, "exclusionsAndLimitations": [
                        "Posterior composite resin restorations are covered services."]}]})
r, (f, grid, q) = fill(tk, "In")
check("Toolkit fill: D1516 / D1575 1X36Months, D1516 age 15",
      (grid.get(("D1516", "frequency")), grid.get(("D1575", "frequency")), grid.get(("D1516", "ageLimit"))),
      ("1X36Months", "1X36Months", "15"))
check("Toolkit fill: PRE-AUTH REQUIRED? Suggested", f.get("insuranceDetails.preAuthRequired"), "Suggested")
check("Toolkit fill: Posterior composites 70%, Post Comps Downgraded No ('covered services')",
      (grid.get((ROW["post"], "percentage")), q.get("CDQ2003")), ("70%", "No"))

# ══════════════════════════════════════════════════════════════════════════════
print("── Every carrier ──")
for carrier, (export, network) in EXPORTS.items():
    r, (f, grid, q) = fill(export, network)
    check(f"{carrier}: questions only the ones Chord's form has", sorted(set(q) - {"CDQ2003"}), [])
    check(f"{carrier}: range rows only from the range step",
          [x["code"] for x in r["grid"] if x["code"] in getattr(chord, "_RANGE_ROWS", {"D0220": 0}) and not x.get("range")], [])
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])
    check(f"{carrier}: no On which Teeth (CDQ2002): no website names D1516's teeth", q.get("CDQ2002"), None)

print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
