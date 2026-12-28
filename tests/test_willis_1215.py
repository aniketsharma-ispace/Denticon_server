"""
Willis Dentistry (Sabrina ClientID 24), built 12/15 as Marquee: Smile's
10-carrier layer, own copies under sabrina/willis/, read by Willis's
breakdown PDF (United Concordia, 12/2026; Willis has no tab in the Excel):
  * the breakdown parsed by every folder, "Frequency not available" read whole
    though the PDF wraps it over two lines;
  * the Fill Form prefill for every carrier, onto Willis's rows only, by the
    live form's input names (console list of 12/15): one grid, each row named
    by its code, Ortho - Age limit on "Ortho-Agelimit";
  * PAs D0220 and D0230 each from its own code; every confirmative (C)
    question blank until 12/23 (user: "All three from website": filled where
    the website states it, tests/test_willis_zip_1223.py), Ortho Coverage =
    D8080's % since 12/23;
  * the audit still running, and ClientID 24 routed here.
The sheet text is tests/fixtures/willis_ucci_1215.txt, with the patient's
details replaced.

Run:  python tests/test_willis_1215.py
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

from sabrina.willis import compare_sabrina_to_portal                        # noqa: E402
import sabrina.willis.prefill as RP                                           # noqa: E402
from sabrina.willis.prefill import build_prefill                            # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "willis_ucci_1215.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Willis breakdown, every folder ──")
WANT = {
    "ins_name": "United Concordia", "group_number": "652210001", "yearly_max": "2000", "indiv_ded": "50",
    "family_ded": "150", "cob": "Standard", "oon_benefits": "Yes", "plan_year_start": "January",
    "dep_age_limit": "NAL",
    "d0120__freq": "2X1Year", "d0210__freq": "1X36Months", "d0220__freq": "No Frequency",
    "d1120__age": "11", "d1208__age": "18", "d1351__freq": "1X3Years", "d1351__age": "18",
    "d1354": "100%", "d1354__freq": "Frequency not available",    # wrapped over two lines in the PDF
    "d2740": "60%", "d2740__freq": "Frequency not available",
    "d4341": "100%", "d4341__freq": "1X24Months", "d4341__age": "4",  # SRP quads in the Age column
    "d4381__freq": "6X1Year", "d5520__freq": "1X36Months", "d9230": "0", "d9230__freq": "NC",
    "d0364__freq": "NC", "d6057": "60%", "d8080": "50%", "ortho_coverage": "50%",
    "d1110_min_age": "13", "ortho_payment_timing": "Quarterly", "missing_tooth": "No",
}
for folder in FOLDERS:
    mod = import_module(f"sabrina.willis.{folder}.parser")
    parsed = mod.parse_sabrina_text(SHEET, toolkit=True) if folder == "carriers.delta_toolkit" \
        else mod.parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: every row as Willis's sheet prints it",
          {k: f.get(k) for k in WANT}, WANT)
check("sheet: every label found", import_module("sabrina.willis.sheet.parser")
      .parse_sabrina_text(SHEET)["labels_not_found"], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Willis's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
QUESTIONS = set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS) | set(RP.WEBSITE_QUESTION_NAMES.values())
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Willis's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Willis's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
# Until 12/23 only Aetna's Missing Tooth (Mad 12/21); since 12/23 (user: "All
# three from website") each C row the website states. No Covered cell: Willis's
# form has none.
check("C questions only where the website states them (12/23); no Covered cell",
      {c: sorted((q["question"], q["value"]) for q in r["questions"])
       for c, r in results.items() if r["questions"] or any(g["column"] == "covered" for g in r["grid"])},
      {"aetna": [("DoesMissingtoothClauseapply?", "Yes")],
       "cigna": [("DoesMissingtoothClauseapply?", "No"), ("PreventativeIncludedinYearlymax?", "No")],
       "delta_dental_nj": [("DoesMissingtoothClauseapply?", "No"), ("IsD2740Downgraded", "No")],
       "delta_dental_ri": [("CrownsPayOn", "Seat Date"), ("D2391Downgrade", "Yes"),
                           ("DoesMissingtoothClauseapply?", "No")],
       "delta_mo": [("D2391Downgrade", "None")],       # no amalgam wording: not downgraded (user 12/28)
       "delta_toolkit": [("IsD2740Downgraded", "No"), ("PreventativeIncludedinYearlymax?", "Yes")],
       "guardian": [("DoesMissingtoothClauseapply?", "No")],
       "metlife": [("D1351:Teethcovered", "Permanent Molars"), ("OrthoPaymenttiming", "Quarterly"),
                   ("PreventativeIncludedinYearlymax?", "Yes")],
       "ucci": [("D0120:Doessharefreqwithotherexams", "Yes"), ("D1351:Teethcovered", "Permanent Molars"),
                ("D2391Downgrade", "None"), ("DoesMissingtoothClauseapply?", "No"),
                ("OrthoPaymenttiming", "One Time"), ("PreventativeIncludedinYearlymax?", "No")]})
check("Ortho Coverage = D8080's % where D8080 is read (12/23); no D1110 : Min Age (none stated)",
      ({c: (g.get(("OrthoCoverage", "percentage")), g.get(("D8080", "percentage")))
        for c, r in results.items() for g in [{(x["code"], x["column"]): x["value"] for x in r["grid"]}]
        if ("OrthoCoverage", "percentage") in g or ("D8080", "percentage") in g},
       {c for c, k in cells.items() if ("D1110:MinAge", "ageLimit") in k}),
      ({"delta_toolkit": ("0", "0"), "ucci": ("50%", "50%")}, set()))
check("Ortho - Age limit on Ortho-Agelimit where the portal states it (the Toolkit's 0: ortho not covered)",
      sorted(c for c, k in cells.items() if ("Ortho-Agelimit", "ageLimit") in k),
      ["cigna", "delta_dental_nj", "delta_toolkit", "guardian", "ucci"])
check("ORTHO MAXIMUM COVERED only Lifetime / Yearly (Willis's options)",
      {f["value"] for r in results.values() for f in r["fields"]
       if f["name"] == "benefitsInfo.orthoMaximumCovered"} <= {"Lifetime", "Yearly"}, True)
check("no ORTHO-PAYMENT TIMING field (a C row: a question), PLAN DAY or family deductible applies",
      {c for c, r in results.items() for f in r["fields"]
       if f["name"] in ("insuranceDetails.orthoPaymentTiming", "insuranceDetails.planDay",
                        "insuranceDetails.familyDeductibleAppliesPrev",
                        "insuranceDetails.familyDeductibleAppliesDiag")}, set())
check("each row from its own code (D0274 never from D0272)",
      all(g["code"] != "D0274" or "D0272" not in str(g.get("source", "")) for r in results.values() for g in r["grid"]),
      True)

# ══════════════════════════════════════════════════════════════════════════════
print("── ONLY WHAT THE PORTAL STATES (Mad, 12/14): Smile's defaults not filled ──")
# The three Delta carriers follow Smile since 12/16 (user): tests/test_smile_dd_port_1216.py.
DELTA = {"delta_dental", "delta_toolkit", "delta_mo"}
# MetLife fills by Smile's rules too since 12/17 (user: "make every MetLife of
# every client as Smile Partners").
SMILE_RULES = DELTA | {"metlife"}
sent = {c: ({f["name"]: f["value"] for f in r["fields"]},
            {q["question"]: q["value"] for q in r["questions"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]}) for c, r in results.items()}
check("no SRP Quads 4 (Smile's standard answer for Aetna, Cigna, UCCI, DD RI)",
      {c: g[("D4341", "quads")] for c, (f, q, g) in sent.items() if ("D4341", "quads") in g}, {})
check("no COB Standard where the portal names no COB rule (Smile: Cigna, DD RI)",
      {c: f.get("insuranceDetails.coordinationOfBenefits") for c in ("cigna", "delta_dental_ri")
       for f in [sent[c][0]]}, {"cigna": None, "delta_dental_ri": None})
# NH stays where the portal itself shows no history: Cigna "No history on file",
# UCCI's empty history list, DD NJ's empty Treatment History cell, Aetna NH.
check("no Age Limit 0 the portal didn't give, but on Delta and MetLife (Smile's BPO rule: 0 for any Not Covered code)",
      [(c, k) for c, (f, q, g) in sent.items() for k, v in g.items()
       if k[1] == "ageLimit" and v == "0" and c not in SMILE_RULES], [])
check("NH only from the portal's own no-history, but on Delta and MetLife (Smile's rule for every answered code)",
      sorted(c for c, (f, q, g) in sent.items() if c not in SMILE_RULES
             and any(k[1] == "history" and v == "NH" for k, v in g.items())),
      ["aetna", "cigna", "delta_dental_nj", "delta_dental_ri", "ucci"])
# MetLife (user 12/17, afternoon): every Smile rule, so NH on every answered
# code MetLife gives no date for (that morning: on its 0% codes only).
check("MetLife: NH wherever MetLife gives no date (Smile's rule, 12/17)",
      sorted(k[0] for k, v in sent["metlife"][2].items() if k[1] == "history" and v == "NH"),
      ['D0120', 'D0210', 'D1351'])
# Until 12/23 left blank; since then (user: "0 like Smile") 0 on every carrier.
check("ortho deductible 0 where the portal gives none (user 12/23: 0 like Smile)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "cigna", "ucci", "delta_dental_ri")},
      {"aetna": "0", "cigna": "0", "ucci": "0", "delta_dental_ri": "0"})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
check("no PRE-AUTHORIZE OVER (no carrier states it; Smile's was a fixed table)",
      {c for c, (f, q, g) in sent.items() if "insuranceDetails.preAuthRequiredAmount" in f}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Willis's schema against the UCCI and Aetna exports ──")
for carrier in ("ucci", "aetna"):
    parsed = import_module(f"sabrina.willis.carriers.{carrier}.parser").parse_sabrina_text(SHEET)
    res = compare_sabrina_to_portal(parsed, EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Willis's {carrier} folder, every label found",
          (res.get("carrier"), res["diagnostics"]["labels_not_found"]), (carrier, []))
    check(f"{carrier}: audit rows cover Willis's sheet", {"d1354", "d5520", "d6057", "d8080", "d0364",
                                                          "d1110_min_age", "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Willis's ClientID ──")
import main  # noqa: E402
check("ClientID 24 → willis", main.client_for_sabrina_id(24), "willis")
check("Willis does Fill Form prefill", main.resolve_client("willis", "sabrina_prefill")[0], "willis")
check("Star, Smile, Jefferson, Riccobene, Eastern, Pearl Street and Willis unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="24"))
body = got.json()
check("Fill Form with ClientID 24 → Willis's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "willis", 24))
check("…and Aetna's Missing Tooth the only question this export states (Mad 12/21; website rows 12/23)",
      [(q["question"], q["value"]) for q in body.get("questions") or []], [("DoesMissingtoothClauseapply?", "Yes")])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
