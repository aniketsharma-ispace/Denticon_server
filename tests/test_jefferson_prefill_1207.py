"""
Jefferson (Sabrina ClientID 11), rebuilt 12/07 on Smile Partners' carrier
layer (all 10 payers) with Jefferson's own schema and Fill Form:

  * the schema from the live "Jefferson Dental" tab and its Insurance Plan
    Breakdown, on every carrier folder;
  * the parser on the real sheet;
  * the Fill Form prefill for every carrier, onto Jefferson's rows only;
  * Smile's own business decisions left out (RULES.md, "Jefferson");
  * the audit still running, and ClientID 11 routed here.

The sheet text is tests/fixtures/jefferson_template_1125.txt: the Austin
breakdown of 11/25/2026 as the server extracts it, with the patient's details
replaced by made-up ones. Its benefits are blank, so values are written into
it the way Sabrina prints them (one cell per line after the label).

Run:  python tests/test_jefferson_prefill_1203.py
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

from sabrina.jefferson import compare_sabrina_to_portal                       # noqa: E402
import sabrina.jefferson.prefill as JP                                          # noqa: E402
from sabrina.jefferson.prefill import (                                       # noqa: E402
    _NOT_ON_FORM_FIELDS, _covered_answers, build_prefill)
from sabrina.jefferson.transforms import jefferson_value                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


TEMPLATE = open(os.path.join(HERE, "fixtures", "jefferson_template_1125.txt"), encoding="utf-8").read()
CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in CARRIERS]


def fill(text: str, cells: list[tuple[str, str, list[str]]]) -> str:
    """Write cells after the first line that starts with each label, after the anchor's line."""
    lines = text.splitlines()
    for label, anchor, values in cells:
        start = 0
        if anchor:
            start = next(i for i, line in enumerate(lines) if line.strip().startswith(anchor)) + 1
        for i in range(start, len(lines)):
            if lines[i].strip().startswith(label) and not (
                    i + 1 < len(lines) and lines[i + 1].strip() == "Frequency"):   # a section title
                j = i
                while j + 1 < len(lines) and lines[j + 1].strip() and lines[j + 1][0].islower():
                    j += 1                                  # a wrapped label: after its last line
                lines[j + 1:j + 1] = values
                break
        else:
            raise AssertionError(f"label not in template: {label} after {anchor}")
    return "\n".join(lines)


# ══════════════════════════════════════════════════════════════════════════════
print("── SCHEMA: the live Jefferson Dental tab ──")
specs = {f: import_module(f"sabrina.jefferson.{f}.spec") for f in FOLDERS}


def _shape(m):
    # Where a value is read from differs by carrier on purpose (Smile's readers).
    return [(f["key"], f["label"], f.get("form_label")) for f in m._SPEC if not f.get("derived")]


check("all eleven copies carry the same rows, sheet labels and form labels",
      len({repr(_shape(m)) for m in specs.values()}), 1)
spec = specs["sheet"]
rows = {f["key"]: f for f in spec._SPEC if not f.get("derived")}
codes = {f["portal"][1] for f in rows.values() if f["section"] == "Coverage by CDT Code"}
check("new rows on the live sheet are read (D0171, D0351, D1354, D1526, D2991, D4342, D6250, D7960, D9945)",
      {"D0171", "D0351", "D1354", "D1526", "D2991", "D4342", "D6250", "D7960", "D9945"} <= codes, True)
check("old-tab rows that don't fit the live form are gone (D2140, D2331, D9222, D9243, D6190)",
      codes & {"D2140", "D2331", "D9222", "D9243", "D6190"}, set())
check("no ortho deductible rows (Jefferson prints none; not on the form)",
      {"ortho_ded", "ortho_ded_paid"} & set(rows), set())
check("Aniket's renames are the form labels",
      [rows[k]["form_label"] for k in ("d0140", "d0274", "d1206", "d2740", "d6250", "ortho_coverage",
                                       "prophy_perio_share_freq", "d4910")],
      ["Limited Exam D0140", "Xray_Bitewings", "Fluoride D1206", "Replacement Frequency:Crown", "Bridges",
       "Coverage", "D4910_Shared_Freq_Prophy",
       "D4910 - Perio Maintenance - must be at least 90 days after SRP"])
check("Age Limit column: D1206, D1208, D1351, D1354, D2991, D8090",
      sorted(spec._AGE_LIMIT_CODES), ["D1206", "D1208", "D1351", "D1354", "D2991", "D8090"])
check("Fillings (D2160) has Frequency but no History; Endo rows have neither",
      ("D2160" in spec._FREQUENCY_CODES, "D2160" in spec._HISTORY_CODES,
       "D3310" in spec._FREQUENCY_CODES, "D3310" in spec._HISTORY_CODES), (True, False, False, False))

# ══════════════════════════════════════════════════════════════════════════════
print("── PARSER: every label on the Jefferson sheet ──")
for folder in FOLDERS:
    parser = import_module(f"sabrina.jefferson.{folder}.parser")
    parsed = parser.parse_sabrina_text(TEMPLATE)
    check(f"{folder}: all labels found, no benefit value invented on a blank sheet",
          (parsed["labels_not_found"],
           sorted(k for k, v in parsed["fields"].items() if v and k not in (
               "patient_name", "patient_dob", "member_id", "subscriber_name", "subscriber_dob", "ins_name",
               "group_name", "group_number", "fee_schedule", "ins_address", "ins_phone", "payor_id",
               "in_network", "srp_two_quads", "d4342_two_quads", "ortho_lifetime_or_yearly"))),
          ([], []))
    check(f"{folder}: recognised as a Sabrina sheet", parser.is_sabrina_pdf(TEMPLATE), True)

FILLED = fill(TEMPLATE, [
    ("Yearly Maximum($)", None, ["$1,500.00"]),
    ("Amount used to date ($)", None, ["$300.00"]),
    ("Individual Deductible ($)", None, ["$50.00"]),
    ("Paid to Date ($)", "Individual Deductible", ["$50.00"]),
    ("Family Deductible ($)", None, ["$150.00"]),
    ("Paid to Date ($)", "Family Deductible", ["$100.00"]),
    ("Is Coordination of Benefits Nonduplication", None, ["Yes"]),
    ("Are Major Services Paid on Prep", None, ["No"]),
    ("Or Seat", None, ["Yes"]),
    ("Does Missing Tooth Clause Apply?", None, ["Yes"]),
    ("D0140 – Limited Oral Exam", None, ["1X1Year", "100%", "NH"]),
    ("Does D0140 share Freq with Routine Exams?", None, ["Yes"]),
    ("D0120 – Periodic Oral Exam", None, ["2X1Year", "100%", "03/04/2026"]),
    ("D1206 – Fluoride Varnish", None, ["1X1Year", "100%", "14", "NH"]),
    ("Fillings", None, ["No Frequency", "80%"]),
    ("Dentures", "Dentures", ["1X5Years", "50%", "NH"]),   # the row, not the section title
    ("Partial Dentures", None, ["1X5Years", "50%", "NH"]),
    ("Bridges", None, ["1X5Years", "50%", "NH"]),
    ("D4341 – Scaling & Root Planing", None, ["1X24Months", "80%", "NH"]),
    ("Is Bonegraft covered on same day as extraction", "D6104", ["No"]),
    ("Is Bonegraft covered on same day as extraction", "D7953", ["Yes"]),
    ("D7960 – Frenulectomy", None, ["80%"]),
    ("Lifetime Maximum", None, ["$2,000.00"]),
    ("Paid to Date", "Lifetime Maximum", ["$0.00"]),
    ("Coverage", "Lifetime Maximum", ["50%"]),
    ("Is this for Bruxism Only?", None, ["No"]),
])
f = import_module("sabrina.jefferson.sheet.parser").parse_sabrina_text(FILLED)["fields"]
check("money: yearly max, used, deductibles and their paid-to-date",
      [f[k] for k in ("yearly_max", "yearly_max_paid", "indiv_ded", "indiv_ded_paid", "family_ded", "family_ded_paid")],
      ["$1,500.00", "$300.00", "$50.00", "$50.00", "$150.00", "$100.00"])
check("COB nonduplication, Prep, Seat, Missing tooth", [f[k] for k in
      ("cob_nondup", "major_paid_prep", "major_paid_seat", "missing_tooth")], ["Yes", "No", "Yes", "Yes"])
check("D0140 row and its share question read apart",
      (f["d0140"], f["d0140__freq"], f["d0140__hist"], f["d0120_d0140_share_freq"]),
      ("100%", "1X1Year", "NH", "Yes"))
check("D1206: %, frequency, age, history", (f["d1206"], f["d1206__freq"], f["d1206__age"], f["d1206__hist"]),
      ("100%", "1X1Year", "14", "NH"))
check("'Fillings' is its own row, not the composite questions above it",
      (f["d2160"], f["d2160__freq"], f["posterior_composites_covered"]), ("80%", "No Frequency", None))
check("'Dentures' row, not the section title; Partial Dentures and Bridges apart",
      (f["d5110"], f["d5110__freq"], f["d5211"], f["d6250"]), ("50%", "1X5Years", "50%", "50%"))
check("D6104's and D7953's same-day questions read apart",
      (f["d6104_same_day_ext"], f["d7953_same_day_ext"]), ("No", "Yes"))
check("D7960 (label ends in a dash on the sheet)", f["d7960"], "80%")
check("ortho: Lifetime Maximum, its Paid to Date, and the Coverage row (not the column header)",
      (f["ortho_max"], f["ortho_max_paid"], f["ortho_coverage"]), ("$2,000.00", "$0.00", "50%"))
check("D4341 history read, quads question keeps the sheet's NO",
      (f["d4341"], f["d4341__hist"], f["srp_two_quads"]), ("80%", "NH", "NO"))

# ══════════════════════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Jefferson's form ──")
_src = open(os.path.join(HERE, "test_sabrina_prefill.py"), encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _row"):_src.index("def field")], _ns)
_ml = _src.index("def _ml_proc")
exec(_src[_ml:_src.index("\n}\n", _src.index("ML = {", _ml)) + 3], _ns)
_gd = _src.index("def _gd_row")
exec(_src[_gd:_src.index("\n}\n", _src.index("GD = {", _gd)) + 3], _ns)
exec(_src[_src.index("def _dd(selected)"):_src.index("\n\n\n", _src.index("def _dd(selected)"))], _ns)
_nj = _src.index("def _nj_export")
exec(_src[_nj:_src.index("\n\n\n", _nj)], _ns)
_sab = open(os.path.join(HERE, "test_sabrina.py"), encoding="utf-8").read()
exec(_sab[_sab.index("def _cigna_proc"):_sab.index("_CG = _cigna_payload()")], _ns)
exec(_sab[_sab.index("def _tk_result"):_sab.index("_tk = _tk_export()")], _ns)
_uc = _sab.index("def _ucci_proc")
exec(_sab[_uc:_sab.index("\n}\n", _sab.index("_UC = {", _uc)) + 3], _ns)
sys.path.insert(0, HERE)
_mo = import_module("test_ddmo_prefill_1130")
_ri = import_module("test_ddri_sabrina")

EXPORTS = {
    "aetna": (_ns["EXPORT"], "In"),
    "cigna": (_ns["_cigna_payload"](), ""),
    "delta_dental": (_ns["_dd"]("ppo"), ""),
    "delta_dental_nj": (_ns["_nj_export"](), ""),
    "delta_dental_ri": (_ri._portal(), "In"),
    "delta_mo": (_mo._export(), ""),
    "delta_toolkit": (_ns["_tk_export"](), "In"),
    "guardian": (_ns["GD"], "In"),
    "metlife": (_ns["ML"], "In"),
    "ucci": (_ns["_UC"], "In"),
}
# Names other clients' forms use that Jefferson's does not.
OTHER_NAMES = {"PreventativeIncludedinYearlymax?", "AreMajorServicesPaidonPreporSeatdate?",
               "ArePosteriorCompositesDowngradedToAmalgam?", "ArePosteriorCrownsDowngraded?",
               "WhenIsFirstPerioMaintenanceAllowedAfterSRP?", "OrthoPaymentTiming",
               "ProphyandPeriomaintenancesharefreq?", "D0120andD0140sharefreq?", "FMXandPanosharefreq?"}
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    check(f"{carrier}: read by Jefferson's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: nothing sent that Jefferson's form lacks",
          (sorted({x["name"] for x in r["fields"]} & _NOT_ON_FORM_FIELDS),
           sorted({q["question"] for q in r["questions"]} & OTHER_NAMES),
           sorted({(g["code"], g["column"]) for g in r["grid"]} - JP._JEFFERSON_CELLS),
           sorted({q["question"] for q in r["questions"]} - JP._JEFFERSON_QUESTIONS)),
          ([], [], [], []))
    check(f"{carrier}: every cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])

ae = results["aetna"]
fields = {x["name"]: x["value"] for x in ae["fields"]}
check("Aetna: plan percentages (code first, then the class) and the COB dropdown",
      [fields.get(n) for n in ("insuranceDetails.preventive", "insuranceDetails.basic", "insuranceDetails.major",
                               "insuranceDetails.coordinationOfBenefits")], ["100", "80", "50", "Standard"])
qs = {q["question"]: q["value"] for q in ae["questions"]}
check("Aetna: Prep / Seat are two Yes/No rows", (qs.get("AreMajorServicesPaidonPrep?"), qs.get("-or-Seat?")),
      ("No", "Yes"))
cells = {(g["code"], g["column"]): g for g in ae["grid"]}
check("Aetna: D0274 found by Xray_Bitewings, D2160 by Fillings",
      (cells[("D0274", "frequency")]["form_labels"][0], cells[("D2160", "percentage")]["form_labels"][0],
       cells[("D0274", "frequency")].get("aliases")), ("Xray_Bitewings", "Fillings", ["Xray_Bitewings"]))
ri = {q["question"]: q["value"] for q in results["delta_dental_ri"]["questions"]}
check("DD RI: Seat Date → Prep No / Seat Yes (its readers pass a value through twice)",
      (ri.get("AreMajorServicesPaidonPrep?"), ri.get("-or-Seat?")), ("No", "Yes"))
check("what Jefferson's form has no row for is listed, not sent (Toolkit: Ortho Payment Timing)",
      any(d["item"] == "OrthoPaymentTiming" for d in results["delta_toolkit"]["not_on_jefferson_form"])
      or "OrthoPaymentTiming" not in str(results["delta_toolkit"]), True)

print("── TRANSFORMS: Jefferson's Yes/No from a carrier's reading ──")
check("COB nonduplication", [jefferson_value({"jefferson": "cob_nondup"}, v) for v in
                            ("Non-Duplication", "Standard COB", None, "Yes")], ["Yes", "No", None, "Yes"])
check("Prep / Seat", [(jefferson_value({"jefferson": "prep"}, v), jefferson_value({"jefferson": "seat"}, v))
                      for v in ("Seat Date", "Prep Date", "")], [("No", "Yes"), ("Yes", "No"), (None, None)])
check("2 quads per day", [jefferson_value({"jefferson": "quads_le2"}, v) for v in ("2", "1", "4", "", "No")],
      ["Yes", "Yes", "No", None, "No"])

print("── SMILE'S OWN DECISIONS: not applied to Jefferson ──")
_tkr = import_module("sabrina.jefferson.carriers.delta_toolkit.rules")
_tk_bd = {"procs": {"D4341": {"benefit_level": "80%", "toolkit_status": "COVERED"}}}
check("Toolkit: no same-day cap stated → no quad count (Smile defaults 2)",
      _tkr._toolkit_srp_quads_per_day(_tk_bd, {"_toolkit": True, "_raw_export": {}}), None)
_ml7 = __import__("copy").deepcopy(_ns["ML"])
_ml7["metlife_data"]["financials"]["annual_max"] = dict(_ns["_NO_CARD"], description="")
_ml7["metlife_data"]["financials"]["deductible_ind"] = {
    "total": "$ 50.00 total", "used": "$ 0.00 used to date", "remaining": "$ 50.00 remaining"}
# Superseded 12/17 (user: every MetLife of every client as Smile Partners): 99999.
check("MetLife: no annual maximum → Yearly Max 99999, as Smile (12/17; blank until then)",
      [f["value"] for f in build_prefill(_ml7, "In")["fields"] if f["name"] == "insuranceDetails.yearlyMaxAmount"],
      ["99999"])
check("Aetna: Not Covered D1206 / D1208 / D1351 / D1510 fill like every code (Smile blanks them)",
      import_module("sabrina.jefferson.carriers.aetna.prefill").BLANK_WHEN_NOT_COVERED, ())
_mop = import_module("sabrina.jefferson.portals.delta_mo")
check("DD MO: Smile's history groups (user 12/16; the sheet's three pairs until then)",
      (_mop._MO_SHARED_HISTORY, _mop._MO_HISTORY_FROM),
      ((("D0120", "D0150"), ("D0210", "D0330"), ("D1110", "D4910", "D1120"), ("D1206", "D1208")),
       (("D0274", ("D0272",)),)))
_mo_carrier = build_prefill(_mo._export(), "")
check("DD MO: no payer ID 43090 / Missouri address hint (Smile's team records them)",
      {k: v for k, v in _mo_carrier["hints"].items() if "43090" in str(v) or "8690" in str(v)}, {})

print("── PREFILL: covered Yes/No read off coverage ──")
q, g = _covered_answers([], [
    {"code": "Coverage", "column": "percentage", "value": "50%"},
    {"code": "D8080", "column": "percentage", "value": "50%"},
    {"code": "D8090", "column": "percentage", "value": "0"},
    {"code": "D3310", "column": "percentage", "value": "0"},
    {"code": "D3330", "column": "percentage", "value": "NC"},
    {"code": "D7140", "column": "percentage", "value": "80%"},
])
answers = {x["question"]: x["value"] for x in q}
check("ortho covered (Coverage 50%), endo not (all 0 / NC), oral surgery covered, perio not stated",
      (answers.get("IsOrthodonticsaCoveredBenefit?"), answers.get("IsEndodonticTreatmentaCoveredBenefit?"),
       answers.get("IsOralSurgeryaCoveredBenefit?"), "IsPeriodonticTreatmentaCoveredBenefit?" in answers),
      ("Yes", "No", "Yes", False))
covered = {x["code"]: x["value"] for x in g if x["column"] == "covered"}
check("D8080 / D8090 covered column from their own %; since 12/23 the speciality rows too (endo 0 / NC → No, D7140 Yes)",
      covered, {"D8080": "Yes", "D8090": "No", "D3310": "No", "D3330": "No", "D7140": "Yes"})

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: the new schema against an Aetna export ──")
parsed = import_module("sabrina.jefferson.carriers.aetna.parser").parse_sabrina_text(FILLED)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on Jefferson's Aetna folder, sheet labels all found",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]), ("aetna", []))
check("audit rows cover the new sheet (D7960, D6250, major Prep / Seat, COB nonduplication)",
      {"d7960", "d6250", "major_paid_prep", "major_paid_seat", "cob_nondup"} <= set(by_key), True)
check("Prep No / Seat Yes match Aetna's Seat Date",
      (by_key["major_paid_prep"]["status"], by_key["major_paid_seat"]["status"]), ("match", "match"))
check("Fillings 80% and D0120 100% / 2X1Year / 03/04/2026 match",
      [by_key[k]["status"] for k in ("d2160", "d0120", "d0120__freq", "d0120__hist")], ["match"] * 4)

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Jefferson's ClientID ──")
import main  # noqa: E402
check("ClientID 11 → jefferson", main.client_for_sabrina_id(11), "jefferson")
check("Jefferson does Fill Form prefill", main.resolve_client("jefferson", "sabrina_prefill")[0], "jefferson")
check("Star and Smile unchanged", (main.client_for_sabrina_id(19), main.client_for_sabrina_id(26)),
      ("star_dental", "smile_partners"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": _ns["EXPORT"]}).json()["id"]
got = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                          only_own="true", client="smile_partners", sabrina_client_id="11"))
body = got.json()
check("Fill Form with ClientID 11 → Jefferson's prefill, whatever the extension's setting",
      (got.status_code, body.get("client"), body.get("sabrina_client_id")), (200, "jefferson", 11))
check("…with Jefferson's own questions",
      {"AreMajorServicesPaidonPrep?", "-or-Seat?"} <= {q["question"] for q in body.get("questions", [])}, True)

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
