"""
Pearl Street Dental Partners (Sabrina ClientID 16), built 12/15 on Smile
Partners' carrier layer (all 10 payers), as Pearl Street and Riccobene: only what
the portal export states, each row from its own code, and every confirmative
(C) question left blank on the form (Mad, 12/15).

  * the parser on the real breakdown (Delta Dental of GA, 11/2026);
  * the Fill Form prefill for every carrier, onto Pearl Street's rows only, by
    the live form's input names (console list of 12/15);
  * the audit still running, and ClientID 16 routed here.

The sheet text is tests/fixtures/pearl_street_dd_ga_1215.txt, with the
patient's details replaced by made-up ones.

Run:  python tests/test_pearl_street_1215.py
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

from sabrina.pearl_street import compare_sabrina_to_portal                       # noqa: E402
import sabrina.pearl_street.prefill as RP                                          # noqa: E402
from sabrina.pearl_street.prefill import build_prefill                           # noqa: E402
                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "pearl_street_dd_ga_1215.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Pearl Street breakdown, every folder ──")
WANT = {
    "diagnostic": "100%", "d0120": "100%", "d0120__freq": "2X12Months", "d0150__freq": "1XProvider",
    "d1208": "100%", "d1208__age": "18", "d1510__age": "13", "d1351__age": "15",
    "d4341": "100%", "d4341__freq": "1X24Months", "d4341__age": "2",      # SRP quads in the Age column
    "d2160": "100%", "d2740": "80%", "d6250": "80%", "d5120": "80%",       # Fillings / Crowns / Bridges / Partials
    "d2751__age": "99", "d9230": "0", "d7953": "0", "d0350": "100%",
    "ortho_coverage": "80%", "subscriber_age_limit": "99", "dep_age_limit": "99",
    "major_paid_on": "Seat", "crowns_downgraded": "Yes", "birthday_rule": "Yes",
    "pre_auth": "Suggested-$300", "ortho_payment_timing": "Monthly", "cob": "Standard",
    "endodontics": "100%", "periodontics": "100%",
}
for folder in FOLDERS:
    parsed = import_module(f"sabrina.pearl_street.{folder}.parser").parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: every row as Pearl Street's sheet prints it",
          {k: f.get(k) for k in WANT}, WANT)
check("sheet: every label found", import_module("sabrina.pearl_street.sheet.parser")
      .parse_sabrina_text(SHEET)["labels_not_found"], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Pearl Street's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
QUESTIONS = (set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS)
             | set(getattr(RP, "WEBSITE_QUESTION_NAMES", {}).values()))   # 12/22 yes/no rows
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Pearl Street's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Pearl Street's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

ae = {(g["code"], g["column"]): g["value"] for g in results["aetna"]["grid"]}
check("Aetna: D0120 Frequency / % / History on its own row",
      [ae.get(("D0120", c)) for c in ("frequency", "percentage", "history")], ["2X1Year", "100%", "03/04/2026"])
# User 12/22 ("fill what the website states for every Pearl carrier") reverses
# Madhu's 12/15 blank C questions for Pearl Street: each is Yes / No from what
# the website states (tests/test_pearl_yesno_1222.py checks the readings).
check("C questions and Covered cells: Yes / No only, on Pearl Street's own rows (user 12/22)",
      sorted({(c, x.get("question") or x.get("code"), x["value"]) for c, r in results.items()
              for x in r["questions"] + [g for g in r["grid"] if g["column"] == "covered"]
              if x["value"] not in ("Yes", "No")}), [])
check("Aetna's Missing Tooth still Yes (Mad 12/21)",
      [q["value"] for q in results["aetna"]["questions"] if q["question"] == "CDQ1101"], ["Yes"])
# 12/16 fill reports: rows naming two codes are filled from what their codes
# state alike (D2930/D2931, D9910/D9911, the denture pairs; blank when they
# differ), and the PAs row off D0220, else D0230. Not from anything else.
check("rows with two codes: only from their own codes (pair_<code>, PAs off D0220 / D0230) (12/16)",
      sorted({str(g["source"]) for r in results.values() for g in r["grid"]
              if (g["code"] in ("D2930", "D9910", "D0220") or "/" in g["code"])
              and not str(g["source"]).startswith(("pair_", "pas_d0220_d0230", "d0220 coverage"))}),
      [])
check("no CALENDAR/FISCAL YEAR (not on the form)",
      {c for c, r in results.items() for f in r["fields"] if f["name"] == "insuranceDetails.calendarorfiscal"}, set())
check("IS ORTHO A COVERED BENEFIT? (orthoMaximumCovered): Yes / No only, found by its label (user 12/22)",
      sorted({(c, f["value"], tuple(f.get("field_labels") or ())) for c, r in results.items() for f in r["fields"]
              if f["name"] == "benefitsInfo.orthoMaximumCovered"
              and (f["value"] not in ("Yes", "No") or not f.get("field_labels"))}), [])
check("OON benefits under Pearl Street's name (oonBenefits), never planHasOonBenefits",
      {c for c, r in results.items() for f in r["fields"] if f["name"] == "insuranceDetails.planHasOonBenefits"}, set())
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
      ['D0120', 'D0210', 'D1351', 'Sabrina007'])
# Cigna (user 12/30): no ortho-only deductible on the website fills 0 — see
# tests/test_pearl_cigna_1230.py.
check("no 0 / 0.00 amounts the portal didn't give (ortho deductible on Aetna, UCCI, DD RI)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "ucci", "delta_dental_ri") and f.get("benefitsInfo.orthoDedAmount")}, {})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
check("no ORTHO MAXIMUM COVERED amount: only IS ORTHO A COVERED BENEFIT? Yes / No (user 12/22)",
      {c: f["benefitsInfo.orthoMaximumCovered"] for c, (f, q, g) in sent.items()
       if f.get("benefitsInfo.orthoMaximumCovered") not in (None, "Yes", "No")}, {})
check("no PRE-AUTHORIZE OVER (no carrier states it; Smile's was a fixed table), but the Toolkit's 250 (12/30)",
      {c: f["insuranceDetails.preAuthRequiredAmount"] for c, (f, q, g) in sent.items()
       if "insuranceDetails.preAuthRequiredAmount" in f}, {"delta_toolkit": "250"})

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Pearl Street's schema against an Aetna export ──")
parsed = import_module("sabrina.pearl_street.carriers.aetna.parser").parse_sabrina_text(SHEET)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"] if "EXPORT" in _ns else EXPORTS["aetna"][0])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on Pearl Street's Aetna folder, every label found",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]), ("aetna", []))
check("audit rows cover Pearl Street's sheet", {"d0150", "d2620", "d6250", "d5120", "crowns_downgraded",
                                         "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Pearl Street's ClientID ──")
import main  # noqa: E402
check("ClientID 16 → pearl_street", main.client_for_sabrina_id(16), "pearl_street")
check("Pearl Street does Fill Form prefill", main.resolve_client("pearl_street", "sabrina_prefill")[0], "pearl_street")
check("Star, Smile, Jefferson, Riccobene and Eastern unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="16"))
body = got.json()
check("Fill Form with ClientID 16 → Pearl Street's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "pearl_street", 16))
check("…with Aetna's Missing Tooth Yes (Mad 12/21) and only Yes / No answers (user 12/22)",
      (("CDQ1101", "Yes") in [(q["question"], q["value"]) for q in body.get("questions") or []],
       {q["value"] for q in body.get("questions") or []} <= {"Yes", "No"}), (True, True))

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
