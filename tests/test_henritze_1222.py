"""
Henritze Dental Group (Sabrina ClientID 21), built 12/22 on Dentologie's copy
of Smile's 10-carrier layer, own copies under sabrina/henritze/:
  * the rows of the "Henritze Dental" Excel tab in every folder;
  * the Fill Form prefill for every carrier, by the live form's input names
    (tests/fixtures/henritze_form_1222.txt: Mad's console list of 12/22, one
    grid), D9944 on the input the form names D9945, and the plan's start Day;
  * every row reads only its own code; no confirmative (C) question is filled
    but Missing Tooth (Mad 12/21: every client, every carrier, where the site
    states it);
  * ClientID 21 routed here, and known to the extension (its name, header,
    SPECIALITIES tabs, code list).
  * the audit's parser against Henritze's own breakdown (Mad's PDF of 12/23,
    tests/fixtures/henritze_delta_va_1223.txt, anonymised).

Run:  python tests/test_henritze_1222.py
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

import sabrina.henritze.prefill as HP                                          # noqa: E402
from sabrina.henritze.prefill import build_prefill                            # noqa: E402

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

# ══════════════════════════════════════════════════════════════════════════════
print("── SPEC: the \"Henritze Dental\" tab's rows and columns in every folder ──")
_text = open(os.path.join(ROOT, "Extension", "toolkit_requirements.generated.js"), encoding="utf-8").read()
_marker = "__DELTA_TOOLKIT_REQUIREMENTS_SPEC__ = deepFreeze("
_book, _ = json.JSONDecoder().raw_decode(_text[_text.index(_marker) + len(_marker):])
TAB = {}
for r in _book["requirements"]:
    # Rows 34-80: one code each. Rows 29-31 are the plan's Preventative /
    # Basic / Major %, plain fields of the form.
    if r["sheet_name"] == "Henritze Dental" and r["excel_row"] >= 34 and r["codes"]:
        code, = r["codes"]
        TAB[code] = {k for k, on in r["field_markers"].items() if on}
check("the tab has one row per code", len(TAB), 41)
TAB["D2160"] = {"Frequency", "Coverage %"}      # a row of the live form; Basic % on the tab
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    spec = import_module(f"sabrina.henritze.{folder}.spec")._SPEC
    own = {f["portal"][1]: f["key"] for f in spec
           if isinstance(f.get("portal"), tuple) and f["portal"][0] == "code"
           and f["section"] == "Coverage by CDT Code" and f["key"] != "ortho_coverage"}
    check(f"{folder}: one row per code of the tab, and D2160", set(own), set(TAB))
    aspects = {}
    for f in spec:
        if f.get("derived"):
            aspects.setdefault(f["row_key"], set()).add(f["aspect"])
    want = {c: {a for a, col in (("freq", "Frequency"), ("age", "Age Restriction"), ("hist", "History"))
                if col in TAB[c]} for c in TAB}
    check(f"{folder}: Frequency / Age / History exactly where the tab ticks them",
          {c: aspects.get(k, set()) for c, k in own.items()}, want)
    by_key = {f["key"]: f for f in spec}
    check(f"{folder}: Pre-Molars and Pre-Authorize (C) read nothing; ortho rows",
          (by_key["pre_molars_covered"]["portal"], by_key["pre_auth"]["portal"],
           by_key["ortho_coverage"]["portal"], by_key["ortho_coverage"].get("form_row"),
           by_key["dep_age_limit"]["portal"]),
          (None, None, ("code", "D8080"), "BOT-CDQ-006", "_ortho_age"))
FORM = [line.rstrip("\n").split("\t") for line in
        open(os.path.join(HERE, "fixtures", "henritze_form_1222.txt"), encoding="utf-8")][1:]
live, labels = {}, {}
for kind, name, column, label in FORM:
    if kind == "grid":
        live.setdefault(name, set()).add(column)
        labels[name] = label.rstrip(":")
C_ROWS = {"BOT-CDQ-001", "BOT-CDQ-017"}         # Prep or Seat, Pre-Molars: stay blank
check("the grid is the live form's, row for row and column for column (but the C rows)",
      {n: cols for n, (_l, cols) in HP.FORM_GRID.items()},
      {n: cols for n, cols in live.items() if n not in C_ROWS | {"BOT-CDQ-007"}})
check("...under the live form's labels", {n: l for n, (l, _c) in HP.FORM_GRID.items() if labels[n] != l}, {})
check("Missing Tooth's row is on the live form", live.get(HP.GRID_QUESTIONS["missing_tooth"]), {"covered"})
check("every plain input is on the live form", HP.FORM_INPUTS - {r[1] for r in FORM if r[0] == "field"}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Henritze breakdown, every folder ──")
SHEET = open(os.path.join(HERE, "fixtures", "henritze_delta_va_1223.txt"), encoding="utf-8").read()


def parse(folder, text):
    """As the audit reads it: the Toolkit's folder parses in its own mode."""
    read = import_module(f"sabrina.henritze.{folder}.parser").parse_sabrina_text
    return read(text, toolkit=True) if folder == "carriers.delta_toolkit" else read(text)


WANT = {
    "member_id": "000111222", "ins_name": "DELTA DENTAL PLAN (VA)", "group_name": "TEST EMPLOYER",
    "group_number": "1234-0000000001-0000000001", "payor_id": "54084", "in_network": "In",
    "oon_benefits": "Yes", "cob": "Standard", "eff_date": None, "calendar_fiscal": "Calendar",
    "plan_year_start": "January", "yearly_max": "1000", "yearly_max_paid": None,
    "indiv_ded": "25", "indiv_ded_paid": None, "family_ded": "75", "family_ded_paid": None,
    "ded_prev": "No", "ded_diag": "No", "waiting_period": "No", "pre_auth": "250",
    "pct_prev": "100%", "pct_basic": "80%", "pct_major": "50%",
    "ortho_max": None, "ortho_max_paid": None, "ortho_ded": None, "ortho_ded_paid": None,
    "missing_tooth": "No", "major_paid_on": "Seat", "pre_molars_covered": "No",
    "subscriber_age_limit": "NC", "dep_age_limit": "18", "ortho_coverage": "0", "d8090": "0",
    "d0120": "100%", "d0120__freq": "2X12Months", "d0210__freq": "1X36Months",
    "d0220": "100%", "d0220__freq": "No Frequency", "d0274": "100%", "d0274__freq": "1X12Months",
    "d0364": "0", "d0364__freq": "NC", "d1206": "100%", "d1206__freq": "1X12Months", "d1206__age": "18",
    "d1351": "50%", "d1351__freq": "1XLifetime", "d1351__age": "15", "d1352__age": "15",
    "d1516": "100%", "d1516__freq": "1XLifetime", "d2160": "80%", "d2160__freq": "Frequency not available",
    "d2740": "50%", "d2740__freq": "1X60Months", "d3348": "80%", "d3425": "80%", "d4266": "0",
    "d4341": "80%", "d4341__freq": "1X24Months", "d4346": "100%", "d4346__freq": "2X12Months",
    "d4381": "0", "d4910__freq": "2X12Months", "d6010": "0", "d6058": "50%", "d6058__freq": "1XLifetime",
    "d9110": "80%", "d9110__freq": "2X12Months", "d9944": "0", "d9944__freq": "NC",
}
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    parsed = parse(folder, SHEET)
    want = dict(WANT)
    # Carrier folders without these top rows (as for every client): DD NJ and
    # the Toolkit read no plan percentages, UCCI no Payor ID.
    if folder in ("carriers.delta_dental_nj", "carriers.delta_toolkit"):
        want.update(pct_prev=None, pct_basic=None, pct_major=None)
    if folder == "carriers.ucci":
        want.update(payor_id=None)
    check(f"{folder}: every row as Henritze's sheet prints it", {k: parsed["fields"].get(k) for k in WANT}, want)
    if folder != "carriers.delta_dental_nj":     # DD NJ's own top rows (as for every client)
        check(f"{folder}: every Henritze label found", parsed["labels_not_found"], [])

# The rows this sheet leaves blank or happens to wrap, with values in them.
_FILLED = (SHEET.replace("Ortho Lifetime Maximum $ \nPaid to Date \nOrtho Deductible Amount \nPaid to Date \n",
                         "Ortho Lifetime Maximum $ \n1500\nPaid to Date \n200\n"
                         "Ortho Deductible Amount \n60\nPaid to Date \n10\n")
           .replace("DELTA DENTAL PLAN (VA) \nPremier In Network\n", "DELTA DENTAL PLAN (VA) Premier \nIn Network\n")
           .replace("In Network \nIn\nDoes", "In Network \nOut\nDoes"))
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    f = parse(folder, _FILLED)["fields"]
    check(f"{folder}: each ortho Paid to Date is its own row's; In Network is the row, not the plan's name",
          [f.get(k) for k in ("ortho_max", "ortho_max_paid", "ortho_ded", "ortho_ded_paid", "yearly_max_paid",
                              "family_ded_paid", "in_network")],
          ["1500", "200", "60", "10", None, None, "Out"])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Henritze's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = results[carrier] = build_prefill(export, network)
    check(f"{carrier}: read by Henritze's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only inputs, rows and columns Henritze's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in HP.FORM_GRID or g["column"] not in HP.FORM_GRID[g["code"]][1]),
           sorted({x["name"] for x in r["fields"]} - HP.FORM_INPUTS)),
          ([], []))
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])
check("the only question filled is Missing Tooth, wherever the site states it; no Covered cell",
      ({c: [(q["question"], q["value"]) for q in r["questions"]] for c, r in results.items() if r["questions"]},
       [g for r in results.values() for g in r["grid"] if g["column"] == "covered"]),
      ({c: [("BOT-CDQ-007", v)] for c, v in
        {"aetna": "Yes", "cigna": "No", "delta_dental_nj": "No", "delta_dental_ri": "No", "guardian": "No",
         "ucci": "No"}.items()}, []))
_no_mt = copy.deepcopy(EXPORTS["aetna"][0])
_no_mt["plan_level_remarks"] = ["MISSING TOOTH CLAUSE DOES NOT APPLY",
                                "Self Funded,CHLD TO 19 OR 25 IF FT STUDENT,Standard COB"]
check("Aetna \"MISSING TOOTH CLAUSE DOES NOT APPLY\" fills No",
      [q["value"] for q in build_prefill(_no_mt, "In")["questions"]], ["No"])

_f, _g, _q, _d = HP._to_henritze([], [
    {"code": "D9944", "column": "percentage", "value": "50%"}, {"code": "D1206", "column": "history", "value": "NH"}], [])
check("D9944 fills the input the form names D9945; D1206 History has no cell",
      ([(g["code"], g["value"]) for g in _g], [d["item"] for d in _d]), ([("D9945", "50%")], ["D1206 history"]))

print("── DAY: the plan year's first day ──")
from sabrina.henritze.plan_day import plan_day  # noqa: E402


def _day(*args):
    return (plan_day(*args) or {}).get("value")


check("the benefit period's start, for each carrier that states one",
      [_day("delta_dental", {"tabs": {"overview": {"maximums": [
          {"type": "Contract Year (4/15/2026 - 4/14/2027)"}]}}}, {}, "Fiscal"),
       _day("delta_mo", {"member_details": {"benefit_cycle": "Benefit Year 07/02"}}, {}, "Fiscal"),
       _day("delta_toolkit", {"maximums_and_deductibles": {"rows": [
           {"type": "Maximum", "category": "General", "from": "04/03/2026"}]}}, {}, "Fiscal"),
       _day("delta_dental_ri", {"plan_details": {"calendar_year": "06/15/2026 - 06/14/2027"}}, {}, "Fiscal"),
       _day("delta_dental_nj", {}, {"_nj_meta": {"benefit_period_start": "05/04/2026"}}, "Fiscal"),
       _day("metlife", {"metlife_data": {"provisions": [
           {"rule": "Benefit Period", "value": "FISCAL YEAR Start Date: 07/05/2026"}]}}, {}, "Fiscal")],
      ["15", "2", "3", "15", "4", "5"])
check("a Calendar Year starts on the 1st; a Fiscal one with no date stays blank",
      [_day("aetna", {}, {}, "Calendar"), _day("cigna", {}, {}, "Fiscal"), _day("aetna", {}, {}, None),
       _day("delta_dental_ri", {}, {}, "Calendar")], ["1", None, None, None])

_cells = {(g["code"], g["column"]) for g in build_prefill(copy.deepcopy(EXPORTS["aetna"][0]), "In")["grid"]}
check("Aetna: D1206 / D1208 / D1351 blank in every cell when Not Covered (every client, 12/22)",
      sorted(c for c in _cells if c[0] in ("D1206", "D1208", "D1351")), [])
from sabrina.henritze.carriers.aetna.prefill import adjust_grid  # noqa: E402
_cov = [{"code": "D1351", "column": "percentage", "value": "80%"},
        {"code": "D1351", "column": "frequency", "value": "1XLifetime"}]
check("Aetna: a covered D1351 still fills", adjust_grid(list(_cov)), _cov)

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Henritze's sheet against every carrier's export ──")
from sabrina.henritze import compare_sabrina_to_portal  # noqa: E402
for carrier in CARRIERS:
    res = compare_sabrina_to_portal(parse(f"carriers.{carrier}", SHEET), EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Henritze's {carrier} folder, over its rows",
          (res.get("carrier"), by_key["in_network"]["sabrina"], by_key["d0274"]["sabrina"], by_key["d2160"]["sabrina"],
           {"d3348", "d3425", "d9944", "missing_tooth", "ortho_coverage"} <= set(by_key)),
          (carrier, "In", "100%", "80%", True))

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Henritze's ClientID ──")
import main  # noqa: E402
check("ClientID 21 → henritze", main.client_for_sabrina_id(21), "henritze")
check("Henritze does Fill Form prefill", main.resolve_client("henritze", "sabrina_prefill")[0], "henritze")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7, 20, 27, 18)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity", "chord", "park_dental", "dentologie"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="21"))
body = got.json()
check("Fill Form with ClientID 21 → Henritze's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "henritze", 21))

# ══════════════════════════════════════════════════════════════════════════════
print("── EXTENSION: ClientID 21 ──")
_js = open(os.path.join(ROOT, "Extension", "content_sabrina.js"), encoding="utf-8").read()
_walk = re.search(r'if \((\[[^\]]*\])\.includes\(String\(prefill\.sabrina_client_id\)\)', _js)
check("the panel walks the SPECIALITIES tabs, names the client and offers it in Settings",
      (bool(_walk) and '"21"' in _walk.group(1), '"21": "Henritze Dental Group"' in _js,
       '<option value="henritze">' in _js), (True, True, True))
_header = re.search(r"\[/(\^henritze.*?)/i, \"21\"\]", _js).group(1)
check("Sabrina's header names it", [bool(re.search(_header, t, re.I)) for t in
      ("Henritze Dental Group", "Henritze Dental", "Henritze", "Henritze Dental Group-test", "Eastern Dental")],
      [True, True, True, True, False])
_codes = json.loads(re.search(r'\{"id": 21,.*\}', open(os.path.join(ROOT, "Extension", "client_codes.js"),
                                                       encoding="utf-8").read()).group(0))["codes"]
check("the code list holds every code of the tab, and the ortho code", (set(TAB) | {"D8080", "D2160"}) - set(_codes), set())

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
