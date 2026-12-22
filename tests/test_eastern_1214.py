"""
Eastern Dental (Sabrina ClientID 23), built 12/14 on Smile Partners' carrier
layer (all 10 payers) with Eastern's own schema and Fill Form, filling only
what the portal export states (as Riccobene does):

  * the parser on the real breakdown (Aetna KY DHMO, 11/2026);
  * the Fill Form prefill for every carrier, onto Eastern's rows only, by the
    live form's input names (console list of 12/14: CDQPCD, BOT-CDQ-006…);
  * the audit still running, and ClientID 23 routed here.

The sheet text is tests/fixtures/eastern_aetna_1214.txt: the breakdown as the
server extracts it, with the patient's details replaced by made-up ones.

Run:  python tests/test_eastern_1214.py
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

from sabrina.eastern import compare_sabrina_to_portal                       # noqa: E402
import sabrina.eastern.prefill as RP                                          # noqa: E402
from sabrina.eastern.prefill import build_prefill                           # noqa: E402
from sabrina.eastern.transforms import eastern_value                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "eastern_aetna_1214.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Eastern breakdown, every folder ──")
WANT = {
    "d0120": "100%", "d0120__freq": "2X1Year", "d0210": "100%", "d0210__freq": "1X36Months",
    "d0220__freq": "No Frequency", "d0364": "0", "d0364__freq": "NC",
    "d1206": "0", "d1206__freq": "NC", "d1206__age": "0",              # "D1206 NC 0 0"
    "d4341": "100%", "d4341__freq": "1X12Months", "d4341__age": "4",   # SRP quads in the Age column
    "d3221": "0", "d7953": "100%", "ortho_coverage": "50%", "d8090": "50%",
    "subscriber_age_limit": "99", "dep_age_limit": "99",
    "posterior_composite_downgrade": "No", "premolar_composite_downgrade": "No",
    "missing_tooth": "No", "major_paid_on": "Seat", "pre_molars_covered": "No",
    "cob": "Standard", "yearly_max": "99999", "pre_auth": "350",
    "ortho_ded": None, "term_date": None,                               # blank, not the next label
    "calendar_fiscal": "Calendar", "plan_type": "Managed Care",
}
for folder in FOLDERS:
    parsed = import_module(f"sabrina.eastern.{folder}.parser").parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: every row as Eastern's sheet prints it",
          {k: f.get(k) for k in WANT}, WANT)
# Eastern prints the two ortho Paid to Date labels on the ortho line, blank.
check("sheet: every label found (but the two blank ortho Paid to Date ones)", import_module("sabrina.eastern.sheet.parser")
      .parse_sabrina_text(SHEET)["labels_not_found"], ["Orthodontics Used Amount $", "Orthodontics Deductible Met Amount $"])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Eastern's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
QUESTIONS = set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS)
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Eastern's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Eastern's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

ae = {(g["code"], g["column"]): g for g in results["aetna"]["grid"]}
check("Aetna: D0120 Frequency / % / History on its own row",
      [ae.get(("D0120", c), {}).get("value") for c in ("frequency", "percentage", "history")],
      ["2X1Year", "100%", "03/04/2026"])
# SRP Quads 4 when not stated, as Smile (user 12/22, Eastern's 12/16-17 fill reports).
check("Aetna: SRP Frequency / % / History; Quads 4 (not stated: Smile's 4, user 12/22)",
      [ae.get(("D4341", c), {}).get("value") for c in ("frequency", "percentage", "history", "quads")],
      ["No Frequency", "80%", "NH", "4"])
check("Aetna: Missing Tooth → BOT-CDQ-007", {q["question"]: q["value"] for q in results["aetna"]["questions"]},
      {"BOT-CDQ-007": "Yes"})
ri = {q["question"]: q["value"] for q in results["delta_dental_ri"]["questions"]}
check("DD RI: Posterior composites → CDQPCD, Prep / Seat → CDQ1101 (both stated)",
      (ri.get("CDQPCD"), ri.get("CDQ1101")), ("Yes", "Seat"))
uc = {(g["code"], g["column"]): g["value"] for g in results["ucci"]["grid"]}
check("UCCI: Ortho Coverage → BOT-CDQ-006, Dependent Age Limit → BOT-CDQ-005",
      (uc.get(("BOT-CDQ-006", "percentage")), uc.get(("BOT-CDQ-005", "ageLimit"))), ("50%", "19"))
check("Prep / Seat transform", [eastern_value({"eastern": "prep_or_seat"}, v)
                                for v in ("Seat Date", "Prep Date", "", "Yes")], ["Seat", "Prep", None, None])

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
check("Prep / Seat only where the export states it (DD RI: major_services_paid_on; Smile: Seat for the rest)",
      {c: q.get("CDQ1101") for c, (f, q, g) in sent.items() if q.get("CDQ1101")}, {"delta_dental_ri": "Seat"})
# User 12/22: SRP Quads 4 when the portal states none, as Smile, on every carrier;
# the Toolkit keeps Smile's own reading (2 when D4341 is covered).
check("SRP Quads 4 where not stated, as Smile (user 12/22); the Toolkit by its own reading",
      {c: g.get(("D4341", "quads")) for c, (f, q, g) in sent.items()},
      {c: (None if c == "delta_toolkit" else "4") for c in sent})
check("no COB Standard where the portal names no COB rule (Smile: Cigna, DD RI)",
      {c: f.get("insuranceDetails.coordinationOfBenefits") for c in ("cigna", "delta_dental_ri")
       for f in [sent[c][0]]}, {"cigna": None, "delta_dental_ri": None})
# NH stays where the portal itself shows no history: Cigna "No history on file",
# UCCI's empty history list, DD NJ's empty Treatment History cell, Aetna NH.
check("no Age Limit 0 the portal didn't give, but on Delta, DD NJ (12/22) and MetLife (Smile's BPO rule: 0 for any Not Covered code)",
      [(c, k) for c, (f, q, g) in sent.items() for k, v in g.items()
       if k[1] == "ageLimit" and v == "0" and c not in SMILE_RULES | {"delta_dental_nj"}], [])
check("NH only from the portal's own no-history, but on Delta and MetLife (Smile's rule for every answered code)",
      sorted(c for c, (f, q, g) in sent.items() if c not in SMILE_RULES
             and any(k[1] == "history" and v == "NH" for k, v in g.items())),
      ["aetna", "cigna", "delta_dental_nj", "delta_dental_ri", "ucci"])
# MetLife (user 12/17, afternoon): every Smile rule, so NH on every answered
# code MetLife gives no date for (that morning: on its 0% codes only).
check("MetLife: NH wherever MetLife gives no date (Smile's rule, 12/17)",
      sorted(k[0] for k, v in sent["metlife"][2].items() if k[1] == "history" and v == "NH"),
      ['D0120', 'D0210', 'D1351', 'D4910'])
# User 12/22 (Eastern's fill reports, as Marquee): an ortho deductible the portal
# doesn't give is 0, as Smile.
check("ortho deductible the portal didn't give is 0, as Smile (user 12/22; Aetna, Cigna, UCCI, DD RI)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "cigna", "ucci", "delta_dental_ri") and f.get("benefitsInfo.orthoDedAmount")},
      {"aetna": "0", "cigna": "0", "ucci": "0", "delta_dental_ri": "0"})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
check("no ORTHO MAXIMUM COVERED (not on Eastern's form)",
      {c for c, (f, q, g) in sent.items() if "benefitsInfo.orthoMaximumCovered" in f}, set())
check("no PRE-AUTHORIZE OVER (no carrier states it; Smile's was a fixed table)",
      {c for c, (f, q, g) in sent.items() if "insuranceDetails.preAuthRequiredAmount" in f}, set())

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Eastern's schema against an Aetna export ──")
parsed = import_module("sabrina.eastern.carriers.aetna.parser").parse_sabrina_text(SHEET)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"] if "EXPORT" in _ns else EXPORTS["aetna"][0])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on Eastern's Aetna folder (labels: the two blank ortho Paid to Date ones aside)",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]),
      ("aetna", ["Orthodontics Used Amount $", "Orthodontics Deductible Met Amount $"]))
check("audit rows cover Eastern's sheet", {"d0210", "d0801", "d6104", "posterior_composite_downgrade",
                                         "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Eastern's ClientID ──")
import main  # noqa: E402
check("ClientID 23 → eastern", main.client_for_sabrina_id(23), "eastern")
check("Eastern does Fill Form prefill", main.resolve_client("eastern", "sabrina_prefill")[0], "eastern")
check("Star, Smile, Jefferson and Riccobene unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17)),
      ("star_dental", "smile_partners", "jefferson", "riccobene"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="23"))
body = got.json()
check("Fill Form with ClientID 23 → Eastern's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "eastern", 23))
check("…with Eastern's own question names", "BOT-CDQ-007" in {q["question"] for q in body.get("questions", [])}, True)

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
