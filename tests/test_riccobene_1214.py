"""
Riccobene Brush and Floss (Sabrina ClientID 17), built 12/14 on Smile
Partners' carrier layer (all 10 payers) with Riccobene's own schema and
Fill Form:

  * the parser on the real breakdown (Aetna KY, 12/14/2026);
  * the Fill Form prefill for every carrier, onto Riccobene's rows only, by
    the live form's input names (console list of 12/14: CDQ1811, BOT-CDQ-007…);
  * the audit still running, and ClientID 17 routed here.

The sheet text is tests/fixtures/riccobene_aetna_1214.txt: the breakdown as
the server extracts it, with the patient's details replaced by made-up ones.

Run:  python tests/test_riccobene_1214.py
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

from sabrina.riccobene import compare_sabrina_to_portal                       # noqa: E402
import sabrina.riccobene.prefill as RP                                          # noqa: E402
from sabrina.riccobene.prefill import build_prefill                           # noqa: E402
from sabrina.riccobene.transforms import riccobene_value                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "riccobene_aetna_1214.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Riccobene breakdown, every folder ──")
WANT = {
    "d0120": None, "d0120__freq": "2X1Year", "d0120__hist": "05/28/2026",   # date split over two lines
    "d0140__hist": "NH", "d0330__hist": "NH",                               # History with no %
    "d1351": None, "d1351__age": "16", "d1351__hist": "NH",                 # 16 is the Age Limit
    "d1208": "100%", "d1208__age": "16",
    "d1110": "100%", "d1110__age": None, "d1110__hist": "05/28/2026",
    "d0210": "100%", "d0210__freq": "1X36Months", "diagnostic": "0",
    "pre_auth": "123",                                                      # not the blank rows after it
    "medical_eob_oral_surgery": None,                                       # wrapped label, blank cell
    "major_paid_on": "Seat", "missing_tooth": "Yes",
    "ortho_coverage": "60%", "dep_age_limit": "26", "ortho_max": "1500",
}
for folder in FOLDERS:
    parsed = import_module(f"sabrina.riccobene.{folder}.parser").parse_sabrina_text(SHEET)
    f = parsed["fields"]
    check(f"{folder}: split dates, NH, age-not-%, stop labels",
          {k: f.get(k) for k in WANT}, WANT)
check("sheet: every label found", import_module("sabrina.riccobene.sheet.parser")
      .parse_sabrina_text(SHEET)["labels_not_found"], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Riccobene's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
metlife_export = dict(EXPORTS["metlife"][0])
metlife_prefill = import_module("sabrina.riccobene.carriers.metlife.prefill")


def metlife_network(status, changed=False):
    export = dict(metlife_export)
    export["benefit_coverage"] = {
        "source": "MetLife Portal",
        "provider_network_status": status,
        "provider_changed_during_crawl": changed,
        "procedures": [],
    }
    return RP.scrape_network(export)


check("MetLife provider network lets Riccobene fill without a form network field",
      [metlife_network("IN"), metlife_network("OUT"), metlife_network("IN", changed=True)],
      ["In", "Out", None])
networked_metlife = dict(metlife_export)
networked_metlife["benefit_coverage"] = {
    "source": "MetLife Portal",
    "provider_network_status": "IN",
    "provider_changed_during_crawl": False,
    "procedures": [],
}
networked_prefill = build_prefill(networked_metlife, "")
check("MetLife's provider status supplies the no-field prefill network",
      (networked_prefill["network"], networked_prefill["network_from_scrape"]), ("In", True))
QUESTIONS = set(RP.GRID_QUESTIONS.values()) | set(RP.COVERED_BENEFIT_QUESTIONS)
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Riccobene's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns / questions Riccobene's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({q["question"] for q in r["questions"]} - QUESTIONS),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

ae = {(g["code"], g["column"]): g for g in results["aetna"]["grid"]}
check("Aetna: D0120 Frequency / History, no % (the form has none)",
      (ae[("D0120", "frequency")]["value"], ae[("D0120", "history")]["value"], ("D0120", "percentage") in ae),
      ("2X1Year", "03/04/2026", False))
# 12/15: the live form has an SRP Frequency cell (DD RI fill report): sent as read.
check("Aetna: SRP % / History / Frequency as the page states them; no Quads (Smile's standard 4)",
      [ae.get(("D4341", c), {}).get("value") for c in ("percentage", "quads", "history", "frequency")],
      ["80%", None, "NH", "No Frequency"])
check("Aetna: Missing Tooth → BOT-CDQ-007 (stated); Prep or Seat not stated → not sent (Smile: always Seat)",
      {q["question"]: q["value"] for q in results["aetna"]["questions"]},
      {"BOT-CDQ-007": "Yes"})
nj = {(g["code"], g["column"]): g["value"] for g in results["delta_dental_nj"]["grid"]}
check("DD NJ: Full-Mouth Xray D0210 → CDQ1811, Diagnostic its own row (% only)",
      (nj.get(("CDQ1811", "frequency")), nj.get(("CDQ1811", "percentage")), nj.get(("Diagnostic", "percentage")),
       ("D0210", "frequency") in nj, ("Diagnostic", "frequency") in nj),
      ("1X60Months", "100%", "100%", False, False))
tk = results["delta_toolkit"]
check("Toolkit: ortho Coverage row, Is Orthodontics a Covered Benefit from it, D4910 covered",
      ({(g["code"], g["column"]): g["value"] for g in tk["grid"]}.get(("Coverage", "percentage")),
       {q["question"]: q["value"] for q in tk["questions"]}.get("IsOrthodonticsaCoveredBenefit?"),
       {(g["code"], g["column"]): g["value"] for g in tk["grid"]}.get(("D4910", "covered"))),
      ("0", "No", "Yes"))
check("what the form has no row for is listed, not sent",
      any(d["item"] == "WhenIsFirstPerioMaintenanceAllowedAfterSRP?" for d in tk["not_on_riccobene_form"]), True)
check("Prep / Seat transform", [riccobene_value({"riccobene": "prep_or_seat"}, v)
                                for v in ("Seat Date", "Prep Date", "", "Yes")], ["Seat", "Prep", None, None])

# ══════════════════════════════════════════════════════════════════════════════
print("── ONLY WHAT THE PORTAL STATES (Mad, 12/14): Smile's defaults not filled ──")
sent = {c: ({f["name"]: f["value"] for f in r["fields"]},
            {q["question"]: q["value"] for q in r["questions"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]}) for c, r in results.items()}
check("Prep / Seat only where the export states it (DD RI: major_services_paid_on; Smile: Seat for the rest)",
      {c: q.get("CDQ1101") for c, (f, q, g) in sent.items() if q.get("CDQ1101")}, {"delta_dental_ri": "Seat"})
check("no SRP Quads 4 (Smile's standard answer for Aetna, Cigna, UCCI, DD RI)",
      {c: g[("D4341", "quads")] for c, (f, q, g) in sent.items() if ("D4341", "quads") in g}, {})
check("no COB Standard where the portal names no COB rule (Smile: Cigna, DD RI)",
      {c: f.get("insuranceDetails.coordinationOfBenefits") for c in ("cigna", "delta_dental_ri")
       for f in [sent[c][0]]}, {"cigna": None, "delta_dental_ri": None})
# NH stays where the portal itself shows no history: Cigna "No history on file",
# UCCI's empty history list, DD NJ's empty Treatment History cell, Aetna NH.
# 12/15 (DD NJ fill report): a Not Covered code's Age Limit is the form's
# "Not Covered" (Smile's BPO rule writes 0, which the form left blank).
check("no Age Limit 0 (Smile's BPO answer for a Not Covered code)",
      [(c, k) for c, (f, q, g) in sent.items() for k, v in g.items() if k[1] == "ageLimit" and v == "0"], [])
# D1208 isn't in the Aetna export: with its own-code row (PR #134) it states nothing.
# 12/22 (Aetna, every client): a Not Covered D1351 / D1206 / D1208 is left blank.
check("Aetna: Not Covered D1206 left blank (12/22); D1208, not looked up, sends nothing",
      (sent["aetna"][2].get(("D1206", "frequency")), sent["aetna"][2].get(("D1206", "ageLimit")),
       sent["aetna"][2].get(("D1208", "ageLimit"))), (None, None, None))
# 12/15: Riccobene's sheet writes NH on a covered code with no visit (DD MO /
# Toolkit fill reports), not on a Not Covered one ("Consultation D9310 NC 0").
check("NH on covered codes with no visit, every carrier",
      sorted(c for c, (f, q, g) in sent.items() if any(k[1] == "history" and v == "NH" for k, v in g.items())),
      ["aetna", "cigna", "delta_dental_nj", "delta_dental_ri", "delta_mo", "delta_toolkit", "guardian",
       "metlife", "ucci"])
check("no 0 / 0.00 amounts the portal didn't give (ortho deductible on Aetna, Cigna, UCCI, DD RI)",
      {c: f.get("benefitsInfo.orthoDedAmount") for c, (f, q, g) in sent.items()
       if c in ("aetna", "cigna", "ucci", "delta_dental_ri") and f.get("benefitsInfo.orthoDedAmount")}, {})
check("no family deductible 3 x individual (DD NJ / Delta / Guardian with no family figure)",
      sent["guardian"][0].get("insuranceDetails.familyDeductible"), None)
# 12/16 (DD INS fill report): the form offers Yes / No there, never
# Lifetime / Yearly (the 12/15 reports' "Lifetime" could not be entered).
check("Ortho Maximum Covered is Yes / No",
      {c: f.get("benefitsInfo.orthoMaximumCovered") for c, (f, q, g) in sent.items()
       if f.get("benefitsInfo.orthoMaximumCovered") not in (None, "Yes", "No")}, {})

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Riccobene's schema against an Aetna export ──")
parsed = import_module("sabrina.riccobene.carriers.aetna.parser").parse_sabrina_text(SHEET)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"] if "EXPORT" in _ns else EXPORTS["aetna"][0])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on Riccobene's Aetna folder, sheet labels all found",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]), ("aetna", []))
check("audit rows cover Riccobene's sheet", {"d0210", "d4381", "major_paid_on", "ortho_coverage"} <= set(by_key),
      True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Riccobene's ClientID ──")
import main  # noqa: E402
check("ClientID 17 → riccobene", main.client_for_sabrina_id(17), "riccobene")
check("Riccobene does Fill Form prefill", main.resolve_client("riccobene", "sabrina_prefill")[0], "riccobene")
check("Star, Smile and Jefferson unchanged",
      (main.client_for_sabrina_id(19), main.client_for_sabrina_id(26), main.client_for_sabrina_id(11)),
      ("star_dental", "smile_partners", "jefferson"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="17"))
body = got.json()
check("Fill Form with ClientID 17 → Riccobene's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "riccobene", 17))
check("…with Riccobene's own question names", "BOT-CDQ-007" in {q["question"] for q in body.get("questions", [])}, True)

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
