"""
Dentologie (Sabrina ClientID 18), built 12/21 on Park Place's copy of Smile's
10-carrier layer (with the Aetna "does not apply" Missing Tooth fix), own
copies under sabrina/dentologie/:
  * the Fill Form prefill for every carrier, onto Dentologie's rows only, by
    the live form's input names (console list of 12/21, five tabs: General,
    Endodontics, Periodontics, Oral Surgery, Orthodontics);
  * the breakdown parsed by every folder, every label found;
  * every row reads only its own code (Mad 12/21). Since 12/24 (user): the
    rows that name several codes (D0220 and D0230 PA's) fill when the codes
    the website gives agree, the D2391-D2394 downgrades CDQ1804-CDQ1807 and
    D4910 Combined with D1110 CDQ1814 take their code's %, and the
    confirmative (C) questions and Covered cells fill from what the website
    states (tests/test_dentologie_zip_1224.py), Missing Tooth as before;
  * only the plain inputs the form has;
  * ClientID 18 routed here.
The sheet text is tests/fixtures/dentologie_metlife_1221.txt (Dentologie's
breakdown, MetLife, 12/2026), with the patient's details replaced.

Run:  python tests/test_dentologie_1221.py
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

import sabrina.dentologie.prefill as DP                                        # noqa: E402
from sabrina.dentologie.prefill import build_prefill                          # noqa: E402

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
print("── SPEC: Dentologie's rows in every folder ──")
CODES = {"D0120", "D0140", "D0150", "D0180", "D0210", "D0220", "D0274", "D0330", "D1110", "D1208",
         "D1351", "D1510", "D2391", "D2740", "D2950", "D2961", "D3110", "D3120", "D3220", "D3320", "D3330",
         "D4260", "D4266", "D4267", "D4277", "D4341", "D4346", "D4355", "D4381", "D4910", "D5110", "D5120",
         "D5511", "D5810", "D5925", "D6010", "D6057", "D6058", "D6250", "D6740", "D7140", "D7210", "D7220",
         "D7241", "D7310", "D7953", "D9223", "D9230", "D9310", "D9945"}
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    spec = import_module(f"sabrina.dentologie.{folder}.spec")._SPEC
    own = {f["portal"][1] for f in spec if isinstance(f.get("portal"), tuple) and f["portal"][0] == "code"
           and f["section"] == "Coverage by CDT Code" and f["key"] != "ortho_coverage"}
    check(f"{folder}: one row per code of the Fill Form", own, CODES)
    by_key = {f["key"]: f for f in spec}
    check(f"{folder}: multi-code rows and C questions read nothing",
          [k for k in ("d0220_d0230", "d2391_d2140", "d2392_d2150", "d2393_d2160", "d2394_d2161", "d4910_d1110",
                       "endo_covered", "perio_covered", "oral_surgery_covered", "medical_eob_oral_surgery",
                       "pre_molars_covered", "d9945_bruxism_only", "d2740_downgrade", "d8090_covered")
           if by_key[k]["portal"] is not None], [])
    check(f"{folder}: Ortho Coverage on BOT-CDQ-006, Dependent Age Limit the ortho age",
          (by_key["ortho_coverage"].get("form_row"), by_key["dep_age_limit"]["portal"]),
          ("BOT-CDQ-006", "_ortho_age"))

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Dentologie breakdown, every folder ──")
SHEET = open(os.path.join(HERE, "fixtures", "dentologie_metlife_1221.txt"), encoding="utf-8").read()
WANT = {
    "member_id": "000111222", "group_name": "TEST EMPLOYER", "group_number": "123456", "payor_id": "65978",
    "in_network": "In", "oon_benefits": "Yes", "cob": "Standard", "plan_year_start": "January",
    "yearly_max": "2000", "yearly_max_paid": None, "indiv_ded": "50", "indiv_ded_paid": None,
    "ded_prev": "No", "ded_diag": "No", "waiting_period": "No",
    "pct_prev": "100%", "pct_basic": "80%", "pct_major": "60%",
    "ortho_max": None, "ortho_max_paid": None, "ortho_ded": None, "ortho_ded_paid": None,
    "ortho_payment_timing": "M", "missing_tooth": "No", "major_paid_on": "Seat",
    "pre_molars_covered": "No", "d9945_bruxism_only": "Yes", "endo_covered": "Yes",
    "medical_eob_oral_surgery": "Yes", "d8090_covered": "Yes",
    "student_age_limit": "26", "subscriber_age_limit": "NAL", "dep_age_limit": "NAL",
    "d0220": "100%", "d0220_d0230": "100%", "d2391_d2140": "80%", "d4910_d1110": "80%",
    "d0120__freq": "2X1Year", "d0150__freq": "2X1Year", "d0210": "100%", "d0210__freq": "1X60Months",
    "d1208": "100%", "d1208__freq": "1X1Year", "d1208__age": "19", "d1351__age": "19",
    "d1510": "100%", "d1510__freq": "No Frequency", "d1510__age": "14",
    "d2391": "80%", "d2391__freq": "No Frequency", "d2740": "60%", "d2740__freq": "1X5Years",
    "d2961__freq": "1X5Years", "d3110": "60%", "d3120": "80%", "d3330": "60%", "d0180": "100%",
    "d4260": "80%", "d4341": "80%", "d4341__freq": "1X24Months", "d4346__freq": "2X1Year",
    "d4355__freq": "1XLifetime", "d4381": "80%", "d4910": "80%", "d5810": "0", "d6010": "60%",
    "d6058__freq": "1X5Years", "d7210": "80%", "d7953": "60%", "d9223": "80%", "d9230": "0",
    "d9310__freq": "2X1Year", "d9945__freq": "No Frequency", "ortho_coverage": "50%",
}
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    parsed = import_module(f"sabrina.dentologie.{folder}.parser").parse_sabrina_text(SHEET)
    f = parsed["fields"]
    want = dict(WANT)
    # Carrier folders without these top rows (as for every client): DD NJ and
    # the Toolkit read no plan percentages, UCCI no Payor ID.
    if folder in ("carriers.delta_dental_nj", "carriers.delta_toolkit"):
        want.update(pct_prev=None, pct_basic=None, pct_major=None)
    if folder == "carriers.ucci":
        want.update(payor_id=None)
    check(f"{folder}: every row as Dentologie's sheet prints it", {k: f.get(k) for k in WANT}, want)
    if folder != "carriers.delta_dental_nj":     # DD NJ's own top rows (as for every client)
        check(f"{folder}: every Dentologie label found", parsed["labels_not_found"], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Dentologie's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Dentologie's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only inputs, rows and columns Dentologie's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in DP.FORM_GRID or g["column"] not in DP.FORM_GRID[g["code"]][1]),
           sorted({x["name"] for x in r["fields"]} - DP.FORM_INPUTS)),
          ([], []))
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])

cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
# User 12/24: yes/no questions and Covered cells from what the website states
# (Madhu's 12/21 build filled only Missing Tooth).
check("12/24: questions and Covered cells only where the website states them",
      {c: sorted((q["question"], q["value"]) for q in r["questions"] if q["question"] != "BOT-CDQ-007")
       + sorted((g["code"], g["value"]) for g in r["grid"] if g["column"] == "covered")
       for c, r in results.items()
       if {q["question"] for q in r["questions"]} - {"BOT-CDQ-007"}
       or any(g["column"] == "covered" for g in r["grid"])},
      {"aetna": [("IsPeriodonticTreatmentaCoveredBenefit?", "Yes")],
       "delta_dental_nj": [("IsD2740Downgraded?andtowhatcode?", "No"),
                           ("IsPeriodonticTreatmentaCoveredBenefit?", "Yes"),
                           ("D0210", "Yes"), ("D0230", "Yes"), ("D4381", "No")],
       "delta_dental_ri": [("BOT-CDQ-001", "Seat"), ("CDQ1804", "Yes"), ("CDQ1805", "Yes"),
                           ("CDQ1806", "Yes"), ("CDQ1807", "Yes")],
       # Composites paid with no amalgam wording: not downgraded (user 12/28).
       "delta_mo": [("CDQ1804", "No"), ("CDQ1805", "No"), ("CDQ1806", "No"), ("CDQ1807", "No")],
       "delta_toolkit": [("D4910", "Yes")],
       "guardian": [("D0230", "Yes"), ("D4381", "No")],
       "metlife": [("D0210", "Yes"), ("D4910", "Yes")],
       "ucci": [("BOT-CDQ-017", "No"), ("CDQ1804", "No"), ("CDQ1805", "No"), ("CDQ1806", "No"),
                ("CDQ1807", "No"), ("D0230", "Yes"), ("D4381", "No")]})
check("DOES MISSING TOOTH CLAUSE APPLY? wherever the site states it (Mad 12/21)",
      {c: q["value"] for c, r in results.items() for q in r["questions"] if q["question"] == "BOT-CDQ-007"},
      {"aetna": "Yes", "cigna": "No", "delta_dental_nj": "No", "delta_dental_ri": "No", "guardian": "No",
       "ucci": "No"})
_no_mt = copy.deepcopy(EXPORTS["aetna"][0])
_no_mt["plan_level_remarks"] = ["MISSING TOOTH CLAUSE DOES NOT APPLY",
                                "Self Funded,CHLD TO 19 OR 25 IF FT STUDENT,Standard COB"]
check("Aetna \"MISSING TOOTH CLAUSE DOES NOT APPLY\" fills No (Park Place's fix carried over)",
      [q["value"] for q in build_prefill(_no_mt, "In")["questions"] if q["question"] == "BOT-CDQ-007"], ["No"])
# 12/24: the grouped / C rows whose input names are known are on the grid map;
# the ones still unknown (CDQ1808, BOT-CDQ-014/019-022) are not, so never filled.
check("12/24: D0230, CDQ1804-CDQ1807, CDQ1814, D8090 on the grid map",
      [r for r in ("D0230", "CDQ1804", "CDQ1805", "CDQ1806", "CDQ1807", "CDQ1814", "D8090") if r not in DP.FORM_GRID],
      [])
UNKNOWN = ("CDQ1808", "BOT-CDQ-014", "BOT-CDQ-019", "BOT-CDQ-020", "BOT-CDQ-021", "BOT-CDQ-022")
check("rows whose input names are unknown are not on the grid map, so never filled",
      ([r for r in UNKNOWN if r in DP.FORM_GRID], {c for c in cells if any(k[0] in UNKNOWN for k in cells[c])}),
      ([], set()))
check("Dependent Age Limit? (BOT-CDQ-005) is the plan's orthodontic age",
      {c: next((g["value"] for g in r["grid"] if g["code"] == "BOT-CDQ-005"), None) for c, r in results.items()},
      {"aetna": None, "cigna": "NAL", "delta_dental": None, "delta_dental_nj": "NAL", "delta_dental_ri": None,
       "delta_mo": None, "delta_toolkit": "0", "guardian": "NAL", "metlife": None, "ucci": "19"})
check("Ortho Coverage on BOT-CDQ-006",
      {c: g["value"] for c, r in results.items() for g in r["grid"] if g["code"] == "BOT-CDQ-006"},
      {"delta_toolkit": "0", "ucci": "50%"})
check("Endo / Perio / Oral Surgery tab rows fill their %",
      {(c, g["code"]): g["value"] for c, r in results.items() for g in r["grid"]
       if g["code"] in ("D0180", "D4260", "D6010", "D7140", "D3330")},
      {("delta_dental_nj", "D4260"): "50%", ("ucci", "D0180"): "100%", ("ucci", "D6010"): "50%"})
check("D0120 / D0150 / D1110 / D0274 / D0330 / D1351: no Percentage cell on the form",
      {c for c in cells for k in cells[c] if k[1] == "percentage" and k[0] in
       ("D0120", "D0140", "D0150", "D1110", "D0274", "D0330", "D1351")}, set())
check("family deductible, Calendar/Fiscal: never sent",
      {c for c, r in results.items() for f in r["fields"]
       if f["name"] in ("benefitsInfo.familyDeductibleMet", "insuranceDetails.calendarorfiscal",
                        "insuranceDetails.familyDeductible")}, set())
check("12/24: IS ORTHO A COVERED BENEFIT? from the ortho codes / maximum the website gives",
      {c: f["value"] for c, r in results.items() for f in r["fields"] if f["name"] == "benefitsInfo.orthoMaximumCovered"},
      {"aetna": "Yes", "delta_dental_nj": "Yes", "delta_toolkit": "No", "ucci": "Yes"})
check("SRP: Frequency, %, Quads, History", DP.FORM_GRID["D4341"][1],
      {"frequency", "percentage", "quads", "history"})
_tk = copy.deepcopy(EXPORTS["delta_toolkit"][0])
_tk.setdefault("more_information", {}).setdefault("age_limitations", {})["ageLimitations"] = {
    "studentMaxAgeLimit": "26"}
check("Toolkit: Full Time Student (BOT-CDQ-024) is its stated student age",
      [g["value"] for g in build_prefill(_tk, "In")["grid"] if g["code"] == "BOT-CDQ-024"], ["26"])
check("every carrier but the Delta Dental INS test export fills some of Dentologie's rows",
      sorted(c for c in cells if not cells[c]), ["delta_dental"])

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Dentologie's sheet against every carrier's export ──")
from sabrina.dentologie import compare_sabrina_to_portal  # noqa: E402
for carrier in CARRIERS:
    parsed = import_module(f"sabrina.dentologie.carriers.{carrier}.parser").parse_sabrina_text(SHEET)
    res = compare_sabrina_to_portal(parsed, EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Dentologie's {carrier} folder, over its rows",
          (res.get("carrier"), {"d0220", "d3110", "d7241", "d9945", "missing_tooth", "ortho_coverage"} <= set(by_key)),
          (carrier, True))

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Dentologie's ClientID ──")
import main  # noqa: E402
check("ClientID 18 → dentologie", main.client_for_sabrina_id(18), "dentologie")
check("Dentologie does Fill Form prefill", main.resolve_client("dentologie", "sabrina_prefill")[0], "dentologie")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7, 20, 27)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity", "chord", "park_dental"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="18"))
body = got.json()
check("Fill Form with ClientID 18 → Dentologie's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "dentologie", 18))
check("…and Missing Tooth plus the website-stated questions (12/24)",
      [(q["question"], q["value"]) for q in body.get("questions") or []],
      [("BOT-CDQ-007", "Yes"), ("IsPeriodonticTreatmentaCoveredBenefit?", "Yes")])

# ══════════════════════════════════════════════════════════════════════════════
print("── EXTENSION: Dentologie's SPECIALITIES tabs ──")
import re  # noqa: E402
_js = open(os.path.join(os.path.dirname(HERE), "Extension", "content_sabrina.js"), encoding="utf-8").read()
_walk = re.search(r'if \((\[[^\]]*\])\.includes\(String\(prefill\.sabrina_client_id\)\)', _js)
check("the panel walks the Endodontics / Periodontics / Oral Surgery / Orthodontics tabs for ClientID 18 "
      "(Mad 12/22: their % stayed blank)", bool(_walk) and '"18"' in _walk.group(1), True)

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
