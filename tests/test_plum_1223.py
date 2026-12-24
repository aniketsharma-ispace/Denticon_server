"""
Plum Dental (Sabrina ClientID 10), built 12/23 on Henritze's copy of Smile's
10-carrier layer, own copies under sabrina/plum/:
  * the rows of the "Plum Dental" Excel tab in every folder;
  * the live Fill Form's inputs (tests/fixtures/plum_form_1223.txt: Mad's
    console list of 12/23, five tabs);
  * the audit's parser against Plum's own breakdown (Mad's PDF of 12/23,
    tests/fixtures/plum_bcbsri_1223.txt, anonymised);
  * every carrier's export filled onto Plum's form, as Henritze's reads it.

Run:  python tests/test_plum_1223.py
"""
import copy
import json
import os
import re
import sys
import tempfile
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

import sabrina.plum.prefill as PP                                              # noqa: E402
from sabrina.henritze.prefill import build_prefill as henritze_prefill         # noqa: E402
from sabrina.plum import compare_sabrina_to_portal                             # noqa: E402
from sabrina.plum.prefill import build_prefill                                 # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── SPEC: the \"Plum Dental\" tab's codes in every folder ──")
_text = open(os.path.join(ROOT, "Extension", "toolkit_requirements.generated.js"), encoding="utf-8").read()
_marker = "__DELTA_TOOLKIT_REQUIREMENTS_SPEC__ = deepFreeze("
_book, _ = json.JSONDecoder().raw_decode(_text[_text.index(_marker) + len(_marker):])
TAB = {}
for r in _book["requirements"]:
    # A code's own row: Frequency / Coverage % / Age / History ticked (a tick
    # under Age alone is a yes/no question on this tab).
    on = {k for k, v in r["field_markers"].items() if v}
    if r["sheet_name"] == "Plum Dental" and len(r["codes"]) == 1 and on & {"Frequency", "Coverage %", "History"}:
        TAB.setdefault(r["codes"][0], set()).update(on)
# D2160 / D2740 / D0230: Basic %, Major % and the PA's row.
OFF_TAB = {"D0220", "D0364", "D0367", "D1110", "D2991", "D4341", "D4346", "D4355", "D4921", "D5110", "D6240",
           "D9910", "D9932", "D9934", "D9936", "D0274", "D8080"}
for folder in FOLDERS:
    spec = import_module(f"sabrina.plum.{folder}.spec")._SPEC
    rows = {f["key"]: f["portal"][1] for f in spec
            if f["section"] == "Coverage by CDT Code" and not f.get("derived")}
    check(f"{folder}: every code of the tab has a row, and only the form's others besides",
          (set(TAB) - set(rows.values()), set(rows.values()) - set(TAB)), (set(), OFF_TAB))
    aspects = {(f["portal"][2], f["aspect"]) for f in spec if f.get("derived") and f["portal"][0] == "codefield"}
    want = {(c, a) for c, on in TAB.items() for a, col in (("freq", "Frequency"), ("hist", "History")) if col in on}
    check(f"{folder}: a Frequency / History cell wherever the tab ticks one", want - aspects, set())

FORM = [line.rstrip("\n").split("\t") for line in
        open(os.path.join(HERE, "fixtures", "plum_form_1223.txt"), encoding="utf-8")][1:]
live, labels = {}, {}
for kind, name, column, label in FORM:
    if kind == "grid":
        live.setdefault(name, set()).add(column)
        labels[name] = label
NOT_FILLED = {n for n, cols in live.items() if cols == {"covered"}} | {"Maximumteethpervisit", "Sabrina003", "Sabrina023"}
check("the grid is the live form's, row for row and column for column (but the C rows and Ded)",
      {n: cols for n, (_l, cols) in PP.FORM_GRID.items()},
      {n: cols - {"ded"} for n, cols in live.items() if n not in NOT_FILLED})
check("...under the live form's labels", {n: l for n, (l, _c) in PP.FORM_GRID.items() if labels[n] not in (l, "*")}, {})
check("Missing Tooth's row is on the live form", live.get(PP.GRID_QUESTIONS["missing_tooth"]), {"covered"})
check("every plain input is on the live form", PP.FORM_INPUTS - {r[1] for r in FORM if r[0] == "field"}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Plum breakdown, every folder ──")
SHEET = open(os.path.join(HERE, "fixtures", "plum_bcbsri_1223.txt"), encoding="utf-8").read()


def parse(folder, text):
    read = import_module(f"sabrina.plum.{folder}.parser").parse_sabrina_text
    return read(text, toolkit=True) if folder == "carriers.delta_toolkit" else read(text)


WANT = {
    "patient_name": "Alex Tester", "patient_dob": "02/03/1990", "member_id": "000111222",
    "subscriber_name": "Pat Tester", "subscriber_dob": "05/06/1988",
    "ins_name": "Blue Cross Blue Shield of Rhode Island", "group_name": "TEST EMPLOYER FOR DP-BASIC",
    "group_number": "T00012345", "ins_address": "P.O. BOX 69427, HARRISBURG, PA - 17106", "payor_id": "CB870",
    "in_network": "In", "cob": "Standard", "eff_date": None, "term_date": None, "plan_year_start": "January",
    "yearly_max": "1000", "yearly_max_paid": None, "indiv_ded": "0", "indiv_ded_paid": None,
    "family_ded": "0", "family_ded_paid": None, "carry_over_max": "0", "waiting_period": "No",
    "pct_prev": "100%", "pct_basic": "50%", "pct_major": "0%", "pre_auth": "Mandatory$300",
    "missing_tooth": "No", "major_paid_on": "Seat", "d0140_shares_freq": "Yes", "d2740_downgraded": "No",
    "alternate_benefit_composites": "No", "ortho_waiting_period": "No", "ortho_work_in_progress": "No",
    "ortho_max": None, "ortho_max_paid": None, "ortho_ded": None, "ortho_ded_paid": None,
    "ortho_coverage": "0", "subscriber_age_limit": "NC", "dep_age_limit": "NC",
    "d0272": "100%", "d0120__freq": "1X1Year", "d0140__freq": "1X1Year", "d0140_os": "100%", "d0220": "100%",
    "d0210": "100%", "d0210__freq": "1X5Years", "d0364": None, "d0364__freq": None, "d1110__freq": "2X1Year",
    "d4910": "0", "d4910__freq": "NC", "d1206__freq": "NC", "d1206__age": "NC",
    "d1351": "0", "d1351__freq": "NC", "d1351__age": "NC", "d1354__age": "NC", "d4381": "0",
    "d2160": "50%", "d2160__freq": "1X12Months", "d2740": "0", "d2740__freq": "NC",
    "d2950": "50%", "d2950__freq": "No Frequency", "d6240": "0", "d5110": "0", "d5110__freq": "NC", "d5511": "0",
    "d9944": "50%", "d9944__freq": "1X5Years", "d9936": None, "d9910": None, "d9110__freq": "2X1Year", "d9230": "0",
    "d7210": "0", "d7961": "0", "d0180": "100%", "d6010": "0", "d3332": "0", "d3348": "0",
}
for folder in FOLDERS:
    parsed = parse(folder, SHEET)
    want = dict(WANT)
    if folder in ("carriers.delta_dental_nj", "carriers.delta_toolkit"):
        want.update(pct_prev=None, pct_basic=None, pct_major=None)     # no such top rows, as for every client
    if folder == "carriers.ucci":
        want.update(payor_id=None)
    check(f"{folder}: every row as Plum's sheet prints it", {k: parsed["fields"].get(k) for k in WANT}, want)
    check(f"{folder}: every Plum label found", parsed["labels_not_found"], [])

# The cells this sheet leaves blank, with values in them.
_FILLED = SHEET
for old, new in (("Yearly Max\n1000\n", "Yearly Max\n1000\n250.50\n"),
                 ("Individual Deductible 0\n", "Individual Deductible 50\n25\n"),
                 ("Family Deductible\n0\n", "Family Deductible\n150\n75\n"),
                 ("Waiting Period\n0\n", "Waiting Period\n6\n"),
                 ("Lifetime Maximum\nPaid to Date\nCoverage\n0\nOrtho Deductible Amount\nPaid to Date\n",
                  "Lifetime Maximum\n1500\nPaid to Date\n200\nCoverage\n50%\nOrtho Deductible Amount\n60\nPaid to Date\n10\n"),
                 ("D0364 CT Capture Limited View <1 Jaw\n", "D0364 CT Capture Limited View <1 Jaw\n1X5Years\n80%\nYes\n"),
                 ("Periodic Exam D0120\n1X1Year\n", "Periodic Exam D0120\n2X1Year\n06/10/2026\n"),
                 ("D1351 Sealants\nNC\n0\nNC\nNo\n", "D1351 Sealants\n1X36Months\n80%\n15\n06/10/2026\nYes\n")):
    assert _FILLED.count(old) == 1, old
    _FILLED = _FILLED.replace(old, new)
for folder in FOLDERS:
    f = parse(folder, _FILLED)["fields"]
    check(f"{folder}: On Plan / Used, ortho amounts, a waiting period in months, and full rows",
          [f.get(k) for k in ("yearly_max", "yearly_max_paid", "indiv_ded", "indiv_ded_paid", "family_ded",
                              "family_ded_paid", "waiting_period", "ortho_max", "ortho_max_paid", "ortho_coverage",
                              "ortho_ded", "ortho_ded_paid", "d0364", "d0364__freq", "d0120__freq", "d0120__hist",
                              "d1351", "d1351__freq", "d1351__age", "d1351__hist")],
          ["1000", "250.50", "50", "25", "150", "75", "Yes", "1500", "200", "50%", "60", "10", "80%", "1X5Years",
           "2X1Year", "06/10/2026", "80%", "1X36Months", "15", "06/10/2026"])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Plum's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]


def cells(result):
    return {(g["code"], g["column"]): g["value"] for g in result["grid"]}


SAME = [(c, c) for c in ("D0120", "D0210", "D0274", "D0330", "D1110", "D1206", "D1351", "D2160", "D2950", "D3310",
                         "D4260", "D4341", "D4910", "D5110", "D6010", "D6058", "D7140", "D9110", "D9945",
                         "BOT-CDQ-005", "BOT-CDQ-006")] + [("CDQ602", "D2740")]
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = results[carrier] = build_prefill(copy.deepcopy(export), network)
    h = henritze_prefill(copy.deepcopy(export), network)
    check(f"{carrier}: read by Plum's own {carrier} folder", r["carrier"], carrier)
    got, theirs = cells(r), cells(h)
    check(f"{carrier}: only inputs, rows and columns Plum's form has",
          (sorted(c for c in got if c[0] not in PP.FORM_GRID or c[1] not in PP.FORM_GRID[c[0]][1]),
           sorted({x["name"] for x in r["fields"]} - PP.FORM_INPUTS)), ([], []))
    ours = {f["name"]: f["value"] for f in r["fields"]}
    top = {f["name"]: f["value"] for f in h["fields"]}
    for a, b in (("Prev", "preventative"), ("Diag", "major")):
        if f"insuranceDetails.individualDeductibleApplies{a}" in top:
            top[f"insuranceDetails.ded_appliesto_{b}"] = top.pop(f"insuranceDetails.individualDeductibleApplies{a}")
    check(f"{carrier}: the plain fields read as Henritze's", ours, {k: v for k, v in top.items() if k in PP.FORM_INPUTS})
    pairs = [((p, col), (h_, col)) for p, h_ in SAME for col in sorted(PP.FORM_GRID[p][1])
             if h_ in {k for k, _ in theirs} and (h_, col) in theirs]
    check(f"{carrier}: the rows both forms have read as Henritze's ({len(pairs)} cells)",
          {p: got.get(p) for p, _ in pairs}, {p: theirs[q] for p, q in pairs})
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])
check("the only question filled is Missing Tooth, wherever the site states it; no Covered or Ded cell",
      ({c: [(q["question"], q["value"]) for q in r["questions"]] for c, r in results.items() if r["questions"]},
       [g for r in results.values() for g in r["grid"] if g["column"] in ("covered", "ded")]),
      ({c: [("BOT-CDQ-007", v)] for c, v in
        {"aetna": "Yes", "cigna": "No", "delta_dental_nj": "No", "delta_dental_ri": "No", "guardian": "No",
         "ucci": "No"}.items()}, []))

_f, _g, _q, _d = PP._to_plum([], [
    {"code": "D0140", "column": "percentage", "value": "100%"}, {"code": "D0140", "column": "frequency", "value": "1X1Year"},
    {"code": "D2740", "column": "percentage", "value": "50%"}, {"code": "D9944", "column": "percentage", "value": "50%"},
    {"code": "D9936", "column": "frequency", "value": "NC"}, {"code": "D0120", "column": "percentage", "value": "100%"}], [])
check("each code goes to the input the form gives it; D0120's grid row has no Percentage",
      ([(g["code"], g["column"]) for g in _g], [d["item"] for d in _d]),
      ([("CDQ601", "percentage"), ("D0140", "frequency"), ("CDQ602", "percentage"), ("D9945", "percentage"),
        ("D9936CleaningandInspectionofOcclusalGuard", "frequency")], ["D0120 percentage"]))
check("Aetna: D1206 / D1351 blank in every cell when Not Covered (every client, 12/22)",
      sorted(c for c in cells(results["aetna"]) if c[0] in ("D1206", "D1351")), [])

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Plum's sheet against every carrier's export ──")
for carrier in CARRIERS:
    res = compare_sabrina_to_portal(parse(f"carriers.{carrier}", SHEET), EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Plum's {carrier} folder; a row with no Percentage on the sheet has no Percentage line",
          (res.get("carrier"), by_key["in_network"]["sabrina"], by_key["d2160"]["sabrina"],
           {"d9944", "missing_tooth", "ortho_coverage", "d0140_os", "d0120__freq"} <= set(by_key),
           {"d0120", "d0140", "d1110", "ded_prev", "oon_benefits", "d6100"} & set(by_key)),
          (carrier, "In", "50%", True, set()))

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Plum's ClientID ──")
import main  # noqa: E402
check("ClientID 10 → plum", main.client_for_sabrina_id(10), "plum")
check("Plum does Fill Form prefill", main.resolve_client("plum", "sabrina_prefill")[0], "plum")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7, 20, 27, 18, 21, 15)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity", "chord", "park_dental", "dentologie", "henritze", "beacon"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="10"))
body = got.json()
check("Fill Form with ClientID 10 → Plum's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "plum", 10))
_js = open(os.path.join(ROOT, "Extension", "content_sabrina.js"), encoding="utf-8").read()
_walk = re.search(r'if \((\[[^\]]*\])\.includes\(String\(prefill\.sabrina_client_id\)\)', _js)
check("the extension knows Plum and opens every SPECIALITIES tab",
      (bool(_walk) and '"10"' in _walk.group(1), '"10": "Plum Dental"' in _js, '<option value="plum">' in _js),
      (True, True, True))
_header = re.search(r"\[/(\^plum.*?)/i, \"10\"\]", _js).group(1)
check("Sabrina's header names Plum", [bool(re.search(_header, h, re.I)) for h in
      ("Plum Dental", "Plum", "Plum Dental Group", "Plum Dental-test", "Beacon Dental")],
      [True, True, True, True, False])

print(f"\n{'ALL OK' if not _failed else f'{_failed} FAILED'}")
sys.exit(1 if _failed else 0)
