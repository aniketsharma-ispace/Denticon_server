"""
Park Place Dental (Sabrina ClientID 27), rebuilt 12/21 as Chord was: Smile's
10-carrier layer, own copies under sabrina/park_dental/, read by Park Place's
breakdown PDF (United Concordia, 12/2026) and the "Park Dental" tab of the All
Clients Excel:
  * the breakdown parsed by every folder;
  * the Fill Form prefill for every carrier, onto Park Place's rows only, by
    the live form's input names (console list of 12/21: one grid, rows by
    code, the Yes/No questions in its Covered column);
  * every row reads only its own code; since 12/24 (user, fill reports) the
    rows that name several codes ("D7310,D7311,D7320,D7321", "D7953/D6104",
    "D7961/D7962") fill only when their codes agree, Ortho Coverage from
    D8080's %, and the confirmative (C) questions from what the website
    states (Missing Tooth and Preventative Included in Yearly Max since Mad
    12/21; the rest tests/test_park_zip_1224.py);
  * the audit still running, and ClientID 27 routed here.
The sheet text is tests/fixtures/park_place_ucci_1221.txt, with the patient's
details replaced.

Run:  python tests/test_park_place_1221.py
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

from sabrina.park_dental import compare_sabrina_to_portal                    # noqa: E402
import sabrina.park_dental.prefill as RP                                       # noqa: E402
from sabrina.park_dental.prefill import build_prefill                         # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


SHEET = open(os.path.join(HERE, "fixtures", "park_place_ucci_1221.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: the real Park Place breakdown, every folder ──")
WANT = {
    "group_name": "FEDVIP HIGH OPTION", "group_number": "777777011", "payor_id": "89070",
    "in_network": "In", "oon_benefits": "No", "cob": "Standard", "plan_year_start": "January",
    "yearly_max": "99999", "yearly_max_paid": "0", "indiv_ded": "0", "family_ded": "0",
    "ded_prev": "Yes", "ded_diag": "Yes", "waiting_period": "No",
    "pct_prev": "100%", "pct_basic": "80%", "pct_major": "50%",
    "ortho_max": "0", "ortho_max_paid": "0", "ortho_ded": "0", "ortho_ded_paid": "0",
    "missing_tooth": "No", "prev_in_max": "No", "major_paid_on": "Seat",
    "posterior_composite_downgrade": "No", "prophy_perio_share_freq": "Yes",
    "d4346_share_freq": "Yes", "d4355_share_freq": "No", "d9110_share_freq": "No",
    "d0120": "100%", "d0120__freq": "2X1Year", "d0140__freq": "1X12Months", "d0150__freq": "2X1Year",
    "d0220": "100%", "d0220__freq": "No Frequency", "d0364": "0", "d0364__freq": "NC",
    "d1110__freq": "3X1Year", "d1208__freq": "2X1Year", "d1208__age": "99",
    "d1351": "0", "d1351__freq": "1X3Years", "d1351__age": "18", "d1510__freq": "1X3Years",
    "d2331": "80%", "d2331__freq": "1X24Months", "d2391": "80%", "d2391__freq": "1X24Months",
    "d2740": "50%", "d2740__freq": "1X5Years", "d5110": "50%", "d2950__freq": "1X5Years",
    "d3310": "50%", "d3330": "50%", "d4260": "50%", "d4266": "0",
    "d4341": "80%", "d4341__freq": "1X24Months", "d4346": "80%", "d4346__freq": "1X24Months",
    "d4355": "50%", "d4355__freq": "1XLifetime", "d4381__freq": "No Frequency",
    "d4910": "80%", "d4910__freq": "4X1Year", "d5510__freq": "NC", "d5911": "0",
    "d6010__freq": "1X5Years", "d6058": "50%", "d6190": "0", "d7140": "80%", "d7220": "80%",
    "d7283": "0", "d7310": "80%", "d7953": "0", "d7961_d7962": "0", "d7971": "80%",
    "d9110": "100%", "d9110__freq": "No Frequency", "d9222": "80%", "d9944__freq": "1X12Months",
    "ortho_coverage": "50%", "ortho_coverage__age": "22",
}
for folder in FOLDERS:
    mod = import_module(f"sabrina.park_dental.{folder}.parser")
    parsed = mod.parse_sabrina_text(SHEET, toolkit=True) if folder == "carriers.delta_toolkit" \
        else mod.parse_sabrina_text(SHEET)
    f = parsed["fields"]
    want = dict(WANT)
    # Carrier folders without these top rows (as for every client): DD NJ and
    # the Toolkit read no plan percentages, UCCI no Payor ID.
    if folder in ("carriers.delta_dental_nj", "carriers.delta_toolkit"):
        want.update(pct_prev=None, pct_basic=None, pct_major=None)
    if folder == "carriers.ucci":
        want.update(payor_id=None)
    check(f"{folder}: every row as Park Place's sheet prints it", {k: f.get(k) for k in WANT}, want)
    if folder != "carriers.delta_dental_nj":     # DD NJ's own top rows (as for every client)
        check(f"{folder}: every Park Place label found", parsed["labels_not_found"], [])

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Park Place's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Park Place's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only rows / columns Park Place's form has",
          (sorted((g["code"], g["column"]) for g in r["grid"]
                  if g["code"] not in RP.FORM_GRID or g["column"] not in RP.FORM_GRID[g["code"]][1]),
           sorted({x["name"] for x in r["fields"]} & RP._NOT_ON_FORM_FIELDS)),
          ([], []))
    check(f"{carrier}: every cell carries the form label to find it by",
          [x.get("code") for x in r["grid"] if not x.get("form_labels")], [])

cells = {c: {(g["code"], g["column"]) for g in r["grid"]} for c, r in results.items()}
# 12/24 (user, Park Place fill reports: "Both from website"): the other
# Covered-column rows fill from what the website states (WEBSITE_QUESTIONS);
# still no Covered cell of a code row.
FILLED_Q = {"DoesMissingToothClauseApply?", "PreventativeIncludedinYearlyMax?",
            *RP.WEBSITE_QUESTION_NAMES.values()}
check("questions filled: Missing Tooth, Preventative in Yearly Max and the website rows (12/24); no Covered cell",
      {c: sorted({q["question"] for q in r["questions"]} - FILLED_Q)
       + [g["code"] for g in r["grid"] if g["column"] == "covered"]
       for c, r in results.items()
       if {q["question"] for q in r["questions"]} - FILLED_Q
       or any(g["column"] == "covered" for g in r["grid"])}, {})
check("PREVENTATIVE INCLUDED IN YEARLY MAX? wherever the carrier's reader states it (Mad 12/21)",
      {c: q["value"] for c, r in results.items() for q in r["questions"]
       if q["question"] == "PreventativeIncludedinYearlyMax?"},
      {"cigna": "No", "delta_dental_nj": "Yes", "delta_toolkit": "Yes", "metlife": "Yes", "ucci": "No"})
check("DOES MISSING TOOTH CLAUSE APPLY? wherever the site states it, as Jefferson and Chord (Mad 12/21)",
      {c: q["value"] for c, r in results.items() for q in r["questions"]
       if q["question"] == "DoesMissingToothClauseApply?"},
      {"aetna": "Yes", "cigna": "No", "delta_dental_nj": "No", "delta_dental_ri": "No", "guardian": "No",
       "ucci": "No"})
import copy  # noqa: E402
_no_mt = copy.deepcopy(EXPORTS["aetna"][0])
_no_mt["plan_level_remarks"] = ["MISSING TOOTH CLAUSE DOES NOT APPLY",
                                "Self Funded,CHLD TO 19 OR 25 IF FT STUDENT,Standard COB"]
check("Aetna \"MISSING TOOTH CLAUSE DOES NOT APPLY\" fills No (Mad 12/21: it was left blank)",
      [q["value"] for q in build_prefill(_no_mt, "In")["questions"]
       if q["question"] == "DoesMissingToothClauseApply?"], ["No"])
MULTI_ROWS = ("D7310,D7311,D7320,D7321", "D7953/D6104", "D7961/D7962")
# 12/24 (user: "When codes agree"): the rows naming several codes fill only
# from what their codes agree on (`range` cells), Ortho Coverage from D8080's
# %; a single code's own cell (D7310, D8080, ...) is still never sent.
check("rows naming several codes fill only when their codes agree; Ortho Coverage = D8080 % (12/24)",
      ({c: sorted(g["code"] for g in r["grid"] if g["code"] in MULTI_ROWS and not g.get("range"))
        for c, r in results.items() if any(g["code"] in MULTI_ROWS and not g.get("range") for g in r["grid"])},
       {c: sorted(k for k in cells[c] if k[0] in ("D7310", "D7953", "D7961", "D7962", "D8080"))
        for c in cells if any(k[0] in ("D7310", "D7953", "D7961", "D7962", "D8080") for k in cells[c])},
       {c: sorted(g["column"] for g in r["grid"] if g["code"] in MULTI_ROWS + ("OrthoCoverage",)
                  and g["column"] != "percentage")
        for c, r in results.items() if any(g["code"] in MULTI_ROWS + ("OrthoCoverage",)
                                           and g["column"] != "percentage" for g in r["grid"])}),
      ({}, {}, {}))
check("Ortho - Age limit is the plan's orthodontic age, on its own grid row",
      {c: next((g["value"] for g in r["grid"] if g["code"] == "Ortho-Agelimit"), None)
       for c, r in results.items()},
      {"aetna": None, "cigna": "NAL", "delta_dental": None, "delta_dental_nj": "NAL", "delta_dental_ri": None,
       "delta_mo": None, "delta_toolkit": "0", "guardian": "NAL", "metlife": None, "ucci": "19"})
check("ortho amounts and OON Yes/No go to Park Place's form (it has them)",
      sorted({f["name"] for r in results.values() for f in r["fields"]
              if f["name"] in ("insuranceDetails.planHasOonBenefits", "benefitsInfo.orthoMaximumAmount",
                               "benefitsInfo.orthoUsedAmount", "benefitsInfo.orthoDedAmount",
                               "benefitsInfo.orthoDedMetAmount")}),
      ["benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount", "benefitsInfo.orthoMaximumAmount",
       "benefitsInfo.orthoUsedAmount", "insuranceDetails.planHasOonBenefits"])
check("ORTHO MAXIMUM COVERED, a Diagnostic % and Missing Tooth as a field: never",
      {c for c, r in results.items() for f in r["fields"]
       if f["name"] in ("benefitsInfo.orthoMaximumCovered", "insuranceDetails.diagnostic",
                        "insuranceDetails.missingTooth")}, set())
check("SRP fills its Quads column, never a History (not on Park Place's row)",
      (RP.FORM_GRID["D4341"][1], {c for c in cells if ("D4341", "history") in cells[c]}),
      ({"frequency", "percentage", "quads"}, set()))
# The Delta Dental INS test export fills no grid row for any client.
check("every carrier but the Delta Dental INS test export fills some of Park Place's rows",
      sorted(c for c in cells if not cells[c]), ["delta_dental"])

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: Park Place's schema against the Aetna and UCCI exports ──")
for carrier in ("aetna", "ucci"):
    parsed = import_module(f"sabrina.park_dental.carriers.{carrier}.parser").parse_sabrina_text(SHEET)
    res = compare_sabrina_to_portal(parsed, EXPORTS[carrier][0])
    by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Park Place's {carrier} folder", res.get("carrier"), carrier)
    check(f"{carrier}: audit rows cover Park Place's sheet",
          {"d0364", "d2331", "d5911", "d7971", "d9222", "missing_tooth", "ortho_coverage"} <= set(by_key), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Park Place's ClientID ──")
import main  # noqa: E402
check("ClientID 27 → park_dental", main.client_for_sabrina_id(27), "park_dental")
check("Park Place does Fill Form prefill", main.resolve_client("park_dental", "sabrina_prefill")[0], "park_dental")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7, 20)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity", "chord"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="27"))
body = got.json()
check("Fill Form with ClientID 27 → Park Place's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "park_dental", 27))
check("…and only Missing Tooth among the questions (Aetna's export states no Preventative in Max)",
      [(q["question"], q["value"]) for q in body.get("questions") or []],
      [("DoesMissingToothClauseApply?", "Yes")])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
