"""
Affinity Dental (Sabrina ClientID 7), built 12/16 as Affinity: Smile's
10-carrier layer, own copies under sabrina/affinity/, read by Affinity's
breakdown PDF (Healthplex / UHC, 12/2026):
  * the breakdown parsed by every folder: General Breakdown, Endodontics,
    Periodontics, Oral Surgery and Orthodontics, wrapped labels included, and
    the OON Yes/No and the OON assignment question each from its own row;
  * the Fill Form prefill for every carrier, onto Affinity's rows only, by the
    live form's input names (console lists of 12/16, every tab): D9944 on the "D9945"
    input, D0150 on "CompExamD0150", the plan's starting month on CALENDAR /
    FISCAL YEAR;
  * every confirmative (C) question blank, and the rows nothing reads blank;
  * the audit still running, and ClientID 7 routed here.
The sheet text is tests/fixtures/affinity_healthplex_1216.txt, with the
patient's details replaced.

Run:  python tests/test_affinity_1216.py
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

from sabrina.affinity import compare_sabrina_to_portal                        # noqa: E402
import sabrina.affinity.prefill as RP                                           # noqa: E402
from sabrina.affinity.prefill import build_prefill                            # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "affinity_healthplex_1216.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Affinity breakdown, every folder ──")
WANT = {
    "ins_name": "HEALTHPLEX INC / UHC", "group_number": "1786486", "in_network": "In",
    "oon_benefits": "Yes", "oon_assignment": "Yes", "plan_year_start": "January", "yearly_max": "2000",
    "indiv_ded": "50", "family_ded": "150", "cob": "Standard", "waiting_period": "No", "rollover_max": "0",
    "pre_auth": "Suggested-$500", "ortho_payment_timing": "Monthly", "ortho_initial_install": "25",
    "term_date": None, "ortho_ded_paid": None, "waiting_applies_to": None,         # blank on the PDF
    "dep_age_limit": "26", "student_age": "26", "major_prep": "Yes", "major_seat": "No",
    "d4381": "100%", "d4381__freq": "Pre-D", "d9230": "100%", "d4355__freq": "1X36Months",
    "d0140": "100%", "d0140__freq": "2X12Months", "d9944": "100%", "d9944__freq": "1X36Months",
    "d0120__freq": "2X12Months", "d1110__freq": "2X12Months", "d0150__freq": "2X12Months",
    "d0210__freq": "1X36Months", "d0274__freq": "1X1Year", "d1351__freq": "1X36Months", "d1351__age": "16",
    "d1208__age": "16", "d4341__freq": "1X24Months", "d4341__age": "2",   # SRP quads in the Age column
    "d4910": "100%", "d4910__freq": "2X12Months", "d9310__freq": "4X12Months",
    "crown_freq__freq": "1X60Months", "d6240__freq": "1X60Months", "d5110__freq": "1X60Months",
    "d2160__freq": "No Frequency",                                         # wrapped "No" / "Frequency"
    "srp_first_service": None, "srp_first_cleaning": "76 DAYS",
    "bridge_downgrade": "Yes", "alt_benefit_composites": "Yes", "separate_max": "0",
    "d6010": "50%", "d6065": "50%", "d3346": "100%", "d3347": "100%", "d3348": "100%", "d0460": "100%",
    "d4240": "100%", "d4921": "0", "d4260_how_often": "1X36MONTHS", "d7951": "0", "d9243": "100%",
    "d7140": "100%", "ortho_coverage": "50%", "ortho_wip": "Yes", "ortho_dependent_age": "18",
    "ortho_student_age": "18", "d8060_covered": "No", "d8090_covered": "Yes",
}
for folder in FOLDERS:
    mod = import_module(f"sabrina.affinity.{folder}.parser")
    parsed = mod.parse_sabrina_text(SHEET, toolkit=True) if folder == "carriers.delta_toolkit" \
        else mod.parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: every row as Affinity's sheet prints it",
          {k: f.get(k) for k in WANT}, WANT)
    if folder != "carriers.delta_dental_nj":     # DD NJ's own top rows (as for every client)
        check(f"{folder}: every label found", parsed["labels_not_found"], [])
_t = SHEET.replace("Does Plan has OON Benefits? \nYes", "Does Plan has OON Benefits? \nNo", 1)
check("OON Yes/No and the OON assignment question each from its own row, every folder",
      {fo for fo in FOLDERS if (lambda f: (f.get("oon_benefits"), f.get("oon_assignment")))(
          import_module(f"sabrina.affinity.{fo}.parser").parse_sabrina_text(_t)["fields"]) != ("No", "Yes")}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Affinity's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
# 12/23 (user: yes/no rows fill from what the website states, as Pearl Street):
# the website questions are Affinity's form rows too.
QUESTIONS = (set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS)
             | set(RP.WEBSITE_QUESTION_NAMES.values()))
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Affinity's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Affinity's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    # CDQD774 (the ortho tab's "Dependent Age Limit?") is found by its name
    # only since 12/28: its label matched GENERAL BREAKDOWN's Dependent Age
    # Limit row (tests/test_affinity_1228.py).
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"]
           if not x.get("form_labels") and x.get("code") != "CDQD774"], [])

cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
# 12/23 (user): C questions and Covered cells fill from what the website
# states (Madhu's 12/16 build left them all blank); tests/test_affinity_zip_1223.py.
check("C questions and Covered cells only from the website's own answers (Yes / No, D4260 a frequency)",
      sorted({(c, q["question"]) for c, r in results.items() for q in r["questions"]
              if q["value"] not in ("Yes", "No") and q["question"] != "D4260HOWOFTENCANBEDONE?"}), [])
check("no SEPARATE Max (what it holds is not settled); Crown / Dentures frequency and plan ages since 12/23",
      {c for c, k in cells.items() if any(code == "Sabrina044" for code, _ in k)}, set())
check("speciality tabs: Endodontics / Periodontics / Oral Surgery rows by code, ortho Coverage from D8080",
      ({c: sorted(k for k in cells[c] if k[0] in ("D4260", "D9243", "BOT-CDQ-006")) for c in ("delta_dental_nj", "ucci")},
       all(cols == {"percentage"} for r, (l, cols) in RP.FORM_GRID.items()
           if r in ("D3310", "D3220", "D0460", "D4240", "D4921", "D7210", "D7951", "D9223", "BOT-CDQ-006"))),
      ({"delta_dental_nj": [("D4260", "percentage"), ("D9243", "percentage")],
        "ucci": [("BOT-CDQ-006", "percentage")]}, True))
check("Occlusal Guard D9944 on the D9945 input (MetLife states it)",
      sorted(k for k in cells["metlife"] if k[0] in ("D9944", "D9945")),
      [("D9945", "frequency"), ("D9945", "percentage")])
check("CALENDAR/FISCAL YEAR is the plan's starting month (never Calendar / Fiscal)",
      {c: f["value"] for c, r in results.items() for f in r["fields"]
       if f["name"] == "insuranceDetails.calendarorfiscal"},
      {"aetna": "January", "delta_dental_nj": "May", "delta_mo": "January", "delta_toolkit": "January",
       "guardian": "January", "metlife": "July", "ucci": "January"})
check("no PLAN MONTH (CALENDAR/FISCAL YEAR holds the month); IS ORTHODONTICS A COVERED BENEFIT? only Yes / No",
      ({c for c, r in results.items() for f in r["fields"] if f["name"] == "insuranceDetails.planMonth"},
       {c: f["value"] for c, r in results.items() for f in r["fields"]
        if f["name"] == "benefitsInfo.orthoMaximumCovered" and f["value"] not in ("Yes", "No")}), (set(), {}))
check("BASIC(D2160)% from D2160 only (no D2140 in its place)",
      all("D2140" not in str(f.get("source", "")) for r in results.values() for f in r["fields"]
          if f["name"] == "insuranceDetails.basic"), True)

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
      ['D0120', 'D0210', 'D1351', 'D4910', 'IsD2752/D2740isdowngradedforposteriorteeth?'])
# 12/23 (user): unstated ortho amounts are 0 like Smile (Marquee cbb1272,
# Eastern 66090bc).
check("unstated ortho deductible 0 like Smile (Aetna, Cigna, UCCI, DD RI; user 12/23)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "cigna", "ucci", "delta_dental_ri")},
      {"aetna": "0", "cigna": "0", "ucci": "0", "delta_dental_ri": "0"})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
check("no PRE-AUTHORIZE OVER (no carrier states it; Smile's was a fixed table)",
      {c for c, (f, q, g) in sent.items() if "insuranceDetails.preAuthRequiredAmount" in f}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Affinity's schema against the Aetna and UCCI exports ──")
for carrier in ("aetna", "ucci"):
    parsed = import_module(f"sabrina.affinity.carriers.{carrier}.parser").parse_sabrina_text(SHEET)
    res = compare_sabrina_to_portal(parsed, EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Affinity's {carrier} folder, every label found",
          (res.get("carrier"), res["diagnostics"]["labels_not_found"]), (carrier, []))
    check(f"{carrier}: audit rows cover Affinity's sheet", {"d9944", "d6065", "d3348", "d4921", "d7951",
                                                            "crown_freq", "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Affinity's ClientID ──")
import main  # noqa: E402
check("ClientID 7 → affinity", main.client_for_sabrina_id(7), "affinity")
check("Affinity does Fill Form prefill", main.resolve_client("affinity", "sabrina_prefill")[0], "affinity")
check("Star, Smile, Jefferson, Riccobene, Eastern, Pearl Street, Marquee and Affinity unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee", "willis"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="7"))
body = got.json()
check("Fill Form with ClientID 7 → Affinity's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "affinity", 7))
check("…and only questions Affinity's form has (yes/no from the website since 12/23)",
      sorted({q["question"] for q in body.get("questions") or []} - QUESTIONS), [])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
