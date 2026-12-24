"""
Chord SDP (Sabrina ClientID 20), built 12/21 as Affinity was: Smile's
10-carrier layer, own copies under sabrina/chord/, read by Chord's breakdown
PDF (Delta Dental PA, 12/2026) and the "Chord Dental" tab of the All Clients
Excel:
  * the breakdown parsed by every folder, the wrapped "Starting Month of Plan /
    Year" label included;
  * the Fill Form prefill for every carrier, onto Chord's rows only, by the
    live form's input names (console list of 12/21: one grid, rows by code);
  * every row reads only its own code: rows that name a range or several codes
    (PA's, composites, Cast Post Core, Pulpotomy, Pulp RCT, Frenectomy,
    Sedation) and rows with none (Diagnostic, the sealant molar ages) are never
    filled, nor is any confirmative (C) question;
  * the audit still running, and ClientID 20 routed here.
The sheet text is tests/fixtures/chord_ddpa_1221.txt, with the patient's
details replaced.

Run:  python tests/test_chord_1221.py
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

from sabrina.chord import compare_sabrina_to_portal                          # noqa: E402
import sabrina.chord.prefill as RP                                             # noqa: E402
from sabrina.chord.prefill import build_prefill                               # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "chord_ddpa_1221.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]
# Smile's top rows Chord's PDF doesn't print (no OON or ortho section): still
# read for the form, never found on the sheet.
NOT_ON_PDF = ["OON Benefits", "Ortho Maximum", "Orthodontics Used Amount $",
              "Orthodontics Deductible Amount", "Orthodontics Deductible Met Amount $"]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Chord breakdown, every folder ──")
WANT = {
    "ins_name": "DELTA DENTAL PLAN (PA)", "group_number": "21012-00001", "payor_id": "23166",
    "in_network": "In", "cob": "Standard", "missing_tooth": "No", "calendar_fiscal": "Calendar",
    "plan_year_start": "January", "yearly_max": "2000", "indiv_ded": "0", "family_ded": "0",
    "ded_prev": "No", "ded_diag": "No", "waiting_period": "No", "pre_auth": "Suggested-$300",
    "pct_prev": "100%", "pct_basic": "80%", "pct_major": "70%",
    "diagnostic": "100%", "d0120": "100%", "d0120__freq": "2X1Year", "d0210__freq": "1X5Years",
    "pa": "100%", "d0272__freq": "2X1Year", "d0330__freq": "1X5Years", "d0603__freq": "2X1Year",
    "d1110__freq": "2X1Year", "d1206__age": "18", "d1208__age": "18", "d1330": "0", "d1330__freq": "NC",
    "d1351__freq": "1X24Months", "d1351_first__age": "15", "d1351_second__age": "15",
    "d1354__freq": "2X1Year", "d1516__freq": "1XLifetime", "d1516__age": "13", "d1516_teeth": "Both",
    "d1575__freq": "1XLifetime", "d2160__freq": "1X24Months", "d2330": "80%", "d2391": "80%",
    "post_comp_downgrade": "Yes", "d2991": "0", "crown_freq": "70%", "crown_freq__freq": "1X5Years",
    "d2929": "80%", "d2930__freq": "1X24Months", "d2933__freq": "1X24Months", "d2934": "80%",
    "d2952": "70%", "d3220": "80%", "d3310": "80%",
    "d4341": "80%", "d4341__freq": "1X24Months", "d4341__age": "4",       # SRP quads in the Age column
    "d4355": "80%", "d7140": "80%", "d7240": "80%", "d7961": "80%", "d9110": "80%",
    "d9230": "0", "d9230__freq": "NC", "sedation": "0", "d9420__freq": "NC", "d9612__freq": "NC",
    "d9920": "0", "d9920__freq": "NC",
}
for folder in FOLDERS:
    mod = import_module(f"sabrina.chord.{folder}.parser")
    parsed = mod.parse_sabrina_text(SHEET, toolkit=True) if folder == "carriers.delta_toolkit" \
        else mod.parse_sabrina_text(SHEET)
    f = parsed["fields"]
    want = dict(WANT)
    # Carrier folders without these top rows (as for every client): DD NJ and
    # the Toolkit print no plan percentages, UCCI no Payor ID.
    if folder in ("carriers.delta_dental_nj", "carriers.delta_toolkit"):
        want.update(pct_prev=None, pct_basic=None, pct_major=None)
    if folder == "carriers.ucci":
        want.update(payor_id=None)
    check(f"{folder}: every row as Chord's sheet prints it", {k: f.get(k) for k in WANT}, want)
    if folder != "carriers.delta_dental_nj":     # DD NJ's own top rows (as for every client)
        check(f"{folder}: every Chord label found",
              [x for x in parsed["labels_not_found"] if x not in NOT_ON_PDF + ["Ortho Payment Timing"]], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Chord's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Chord's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns Chord's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], []))
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])

cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
check("no C question and no Covered cell on any carrier (every C question blank)",
      {c: ([q["question"] for q in r["questions"]], [g["code"] for g in r["grid"] if g["column"] == "covered"])
       for c, r in results.items() if r["questions"] or any(g["column"] == "covered" for g in r["grid"])}, {})
RANGE_CODES = ("D0220", "D0240", "D2330", "D2391", "D2394", "D2952", "D2954", "D3220", "D3240",
               "D3310", "D3330", "D7961", "D7962", "D9244", "D9247")
check("rows naming a range or several codes stay blank (PA's, composites, Post Core, Pulp, Frenectomy, Sedation)",
      {c: sorted(k for k in cells[c] if k[0] in RANGE_CODES) for c in cells if any(k[0] in RANGE_CODES for k in cells[c])},
      {})
check("form plans fields only: no OON Yes/No, plan type or ortho amounts (not on Chord's form)",
      {c: sorted(n for n in (f["name"] for f in r["fields"]) if n in (
          "insuranceDetails.planHasOonBenefits", "insuranceDetails.planType", "benefitsInfo.orthoMaximumAmount",
          "benefitsInfo.orthoUsedAmount", "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount"))
       for c, r in results.items() if any(f["name"].startswith(("insuranceDetails.planHas", "insuranceDetails.planType",
                                                               "benefitsInfo.ortho")) for f in r["fields"])}, {})
check("Diagnostic (input D0220), PA's (D0240), Sedation (D9248) and the sealant ages (CDQ0771/2) never filled",
      {c: sorted(k for k in cells[c] if k[0] in ("D0220", "D0240", "D9248", "CDQ0771", "CDQ0772"))
       for c in cells if any(k[0] in ("D0220", "D0240", "D9248", "CDQ0771", "CDQ0772") for k in cells[c])}, {})
check("DOES MISSING TOOTH CLAUSE APPLY? from Aetna's plan remarks only (Mad 12/21: every client, Aetna)",
      {c: [f["value"] for f in r["fields"] if f["name"] == "insuranceDetails.missingTooth"]
       for c, r in results.items() if any(f["name"] == "insuranceDetails.missingTooth" for f in r["fields"])},
      {"aetna": ["Yes"]})
check("SRP fills its History cell (on the live form)", "history" in RP.FORM_GRID["D4341"][1], True)
check("no Diagnostic %, no sealant molar ages",
      ({c for c, r in results.items() for f in r["fields"] if f["name"] == "insuranceDetails.diagnostic"},
       {c for c in cells if ("D1351", "ageLimit") in cells[c]}), (set(), set()))
check("the code-less rows read the agreed code: Exam D0120, Prophy D1110, Fillings D2160, SRP D4341, Crown D2740",
      {RP.FORM_GRID[c][0] for c in ("D0120", "D1110", "D2160", "D4341", "D2740")},
      {"Exam", "Prophy", "Fillings", "Scaling & Root Planing", "Replacement Frequency:Crown"})
# The Delta Dental INS test export fills no grid row for any client (Affinity's too).
check("every carrier but the Delta Dental INS test export fills some of Chord's rows",
      sorted(c for c in cells if not cells[c]), ["delta_dental"])

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Chord's schema against the Aetna and UCCI exports ──")
for carrier in ("aetna", "ucci"):
    parsed = import_module(f"sabrina.chord.carriers.{carrier}.parser").parse_sabrina_text(SHEET)
    res = compare_sabrina_to_portal(parsed, EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Chord's {carrier} folder", res.get("carrier"), carrier)
    check(f"{carrier}: audit rows cover Chord's sheet",
          {"d0603", "d1575", "d2929", "d9920", "crown_freq", "d1516"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Chord's ClientID ──")
import main  # noqa: E402
check("ClientID 20 → chord", main.client_for_sabrina_id(20), "chord")
check("Chord does Fill Form prefill", main.resolve_client("chord", "sabrina_prefill")[0], "chord")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="20"))
body = got.json()
check("Fill Form with ClientID 20 → Chord's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "chord", 20))
check("…and no question (every C question blank)", body.get("questions"), [])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
