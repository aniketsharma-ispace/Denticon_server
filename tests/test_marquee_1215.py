"""
Marquee Dental (Sabrina ClientID 12), built 12/15 as Marquee: Smile's
10-carrier layer, only what the portal export states, each row from its own
code, two-code rows and every confirmative (C) question left blank.

  * the parser on the real breakdown (Delta Dental of GA, 11/2026), its
    two-column Speciality Benefit Details included;
  * the Fill Form prefill for every carrier, onto Marquee's rows only, by the
    live form's input names (console list of 12/15): D4910's % on Sabrina007,
    its Frequency / History on the "D4910" shared-frequency row;
  * the audit still running, and ClientID 12 routed here.

The sheet text is tests/fixtures/marquee_dd_ga_1215.txt, with the patient's
details replaced by made-up ones.

Run:  python tests/test_marquee_1215.py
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

from sabrina.marquee import compare_sabrina_to_portal                       # noqa: E402
import sabrina.marquee.prefill as RP                                          # noqa: E402
from sabrina.marquee.prefill import build_prefill                           # noqa: E402
                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "marquee_dd_ga_1215.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Marquee breakdown, every folder ──")
WANT = {
    "diagnostic": "100%", "d0120__freq": "2X1Year", "d0150__freq": "2X1Year", "d1110__freq": "2X1Year",
    "d0210": "100%", "d0210__freq": "1X5Years", "d1351__age": "16", "d1208__age": "19", "d1510__age": "14",
    "d4341": "50%", "d4341__freq": "1X24Months", "d4341__age": "4",       # SRP quads in the Age column
    "d4910": "80%", "d4910_shared__freq": "2X1Year", "d6240": "50%", "d2160": "80%", "d2920": "80%",
    "d3320": "50%", "d0180": "100%", "d4260": "50%", "d3120": "0", "d0140_os": "100%",
    "d7140": "80%", "d7210": "50%", "d7510": "50%", "d7953": "50%", "d7310": "50%",
    "ortho_coverage": "50%", "dep_age_limit": "NAL", "cob": "Standard", "payment_timing": "Y",
    "pre_auth": "$300", "ortho_ded": None, "major_paid_on": "Seat", "ortho_work_in_progress": "Yes",
}
for folder in FOLDERS:
    parsed = import_module(f"sabrina.marquee.{folder}.parser").parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: every row as Marquee's sheet prints it",
          {k: f.get(k) for k in WANT}, WANT)
# Marquee prints the two ortho Paid to Date labels blank, as "Paid to Date:".
check("sheet: every label found (but the two blank ortho Paid to Date ones)", import_module("sabrina.marquee.sheet.parser")
      .parse_sabrina_text(SHEET)["labels_not_found"], ["Orthodontics Used Amount $", "Orthodontics Deductible Met Amount $"])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Marquee's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
QUESTIONS = set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS)
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Marquee's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Marquee's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

ae = {(g["code"], g["column"]): g["value"] for g in results["aetna"]["grid"]}
check("Aetna: D0120 Frequency / History (no % on Marquee's row)",
      [ae.get(("D0120", c)) for c in ("frequency", "history", "percentage")], ["2X1Year", "03/04/2026", None])
cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
check("D4910's % only on Sabrina007, its Frequency / History only on the D4910 shared-frequency row",
      ({c for c, k in cells.items() if ("D4910", "percentage") in k or ("Sabrina007", "frequency") in k},
       any(("Sabrina007", "percentage") in k and ("D4910", "frequency") in k for k in cells.values())),
      (set(), True))
check("no C question and no Covered cell on any carrier, but Aetna's Missing Tooth (Mad 12/21)",
      {c: ([q["question"] for q in r["questions"]], [g["code"] for g in r["grid"] if g["column"] == "covered"])
       for c, r in results.items() if r["questions"] or any(g["column"] == "covered" for g in r["grid"])},
      {"aetna": (["BOT-CDQ-007"], [])})
# 12/16 fill reports: the PAs row is read off D0220, else D0230 (it was blank
# on every carrier); its % only, the row has no Frequency on Marquee's form.
check("PAs D0220 and D0230 %: read off D0220, else D0230, its % only (12/16)",
      {(g["column"], g["source"]) for r in results.values() for g in r["grid"] if g["code"] == "D0230"},
      {("percentage", "pas_d0220_d0230")})
check("no ORTHO MAXIMUM COVERED (C), PLAN TYPE or CALENDAR/FISCAL YEAR (not on the form)",
      {c for c, r in results.items() for f in r["fields"]
       if f["name"] in ("benefitsInfo.orthoMaximumCovered", "insuranceDetails.calendarorfiscal",
                        "insuranceDetails.planType")}, set())
check("each row from its own code: no D1510 on D1516-less rows, no D0272 on D0274",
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
      ['D0120', 'D0210', 'D1351', 'D2160', 'D2740', 'D4910'])
# User 12/22 (fill reports "coverage less than 80"): an ortho amount the portal
# doesn't give is 0 as on Smile, every carrier (was: left blank, Madhu 12/15).
check("ortho deductible the portal didn't give is 0, as Smile (user 12/22; Aetna, Cigna, UCCI, DD RI)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "cigna", "ucci", "delta_dental_ri")},
      {"aetna": "0", "cigna": "0", "ucci": "0", "delta_dental_ri": "0"})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
check("no ORTHO MAXIMUM COVERED (not on Marquee's form)",
      {c for c, (f, q, g) in sent.items() if "benefitsInfo.orthoMaximumCovered" in f}, set())
check("no PRE-AUTHORIZE OVER (no carrier states it; Smile's was a fixed table)",
      {c for c, (f, q, g) in sent.items() if "insuranceDetails.preAuthRequiredAmount" in f}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Marquee's schema against an Aetna export ──")
parsed = import_module("sabrina.marquee.carriers.aetna.parser").parse_sabrina_text(SHEET)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"] if "EXPORT" in _ns else EXPORTS["aetna"][0])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on Marquee's Aetna folder (labels: the two blank ortho Paid to Date ones aside)",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]),
      ("aetna", ["Orthodontics Used Amount $", "Orthodontics Deductible Met Amount $"]))
check("audit rows cover Marquee's sheet", {"d0150", "d4910_shared", "d6240", "d7510",
                                         "major_paid_on", "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Marquee's ClientID ──")
import main  # noqa: E402
check("ClientID 12 → marquee", main.client_for_sabrina_id(12), "marquee")
check("Marquee does Fill Form prefill", main.resolve_client("marquee", "sabrina_prefill")[0], "marquee")
check("Star, Smile, Jefferson, Riccobene, Eastern and Pearl Street unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="12"))
body = got.json()
check("Fill Form with ClientID 12 → Marquee's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "marquee", 12))
check("…and only Aetna's Missing Tooth among the questions (Mad 12/21)",
      [(q["question"], q["value"]) for q in body.get("questions") or []], [("BOT-CDQ-007", "Yes")])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
