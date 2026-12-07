"""
Jefferson onboarding (12/03): the sheet's schema from the live "Jefferson
Dental" tab and its Insurance Plan Breakdown, the parser on that sheet, the
Sabrina Fill Form prefill (sabrina/jefferson/prefill.py, ClientID 11) and the
audit still running on the new schema.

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
from sabrina.jefferson.prefill import (                                       # noqa: E402
    _NOT_ON_FORM_FIELDS, _covered_answers, build_prefill)

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


TEMPLATE = open(os.path.join(HERE, "fixtures", "jefferson_template_1125.txt"), encoding="utf-8").read()
FOLDERS = ["sheet"] + [f"carriers.{c}" for c in ("aetna", "cigna", "delta_dental", "delta_toolkit", "metlife")]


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
    return [(f["key"], f["label"], f.get("form_label"), f["portal"] if f["section"] == "Coverage by CDT Code" else None)
            for f in m._SPEC if f["section"] in ("Coverage by CDT Code", "Clauses") and not f.get("derived")]


check("all six copies carry the same rows and form labels",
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
print("── PREFILL: Jefferson's Fill Form ──")
_src = open(os.path.join(HERE, "test_sabrina_prefill.py"), encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _row"):_src.index("def field")], _ns)
_ml = _src.index("def _ml_proc")
exec(_src[_ml:_src.index("\n}\n", _src.index("ML = {", _ml)) + 3], _ns)
_sab = open(os.path.join(HERE, "test_sabrina.py"), encoding="utf-8").read()
exec(_sab[_sab.index("def _cigna_proc"):_sab.index("_CG = _cigna_payload()")], _ns)
exec(_sab[_sab.index("def _tk_result"):_sab.index("_tk = _tk_export()")], _ns)

EXPORTS = {
    "aetna": (_ns["EXPORT"], "In"),
    "cigna": (_ns["_cigna_payload"](), ""),
    "metlife": (_ns["ML"], "In"),
    "delta_toolkit": (_ns["_tk_export"](), "In"),
}
STAR_NAMES = ("ProphyandPeriomaintenancesharefreq?", "D0120andD0140sharefreq?", "FMXandPanosharefreq?",
              "SRPQuadsperday?", "D9944Bruxismonly?", "Aremajorpaidatpreporseatdate?",
              "AreMajorServicesPaidonPreporSeatdate?", "D0150freqperprovider?")
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = build_prefill(export, network)
    results[carrier] = r
    names = {x["name"] for x in r["fields"]}
    check(f"{carrier}: carrier read, nothing sent that Jefferson's form lacks",
          (r["carrier"], sorted(names & _NOT_ON_FORM_FIELDS)), (carrier, []))
    check(f"{carrier}: no Star question names",
          sorted({q["question"] for q in r["questions"]} & set(STAR_NAMES)
                 | {g["code"] for g in r["grid"]} & set(STAR_NAMES)), [])
    check(f"{carrier}: every grid cell and question carries the form label to find it by",
          [x.get("code") or x.get("question") for x in r["grid"] + r["questions"] if not x.get("form_labels")], [])
    check(f"{carrier}: hints use Jefferson's names",
          set(r["hints"]) <= {"Dental Exchange Payer Name", "INS E-Claim Payer ID",
                              "E Claim Mailing address (STREET1)"}, True)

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

ml = results["metlife"]
check("MetLife: the prophy / perio share question goes to D4910_Shared_Freq_Prophy when stated",
      all(q["question"] == "D4910_Shared_Freq_Prophy" for q in ml["questions"] if "4910" in q["question"]), True)

_ae2 = dict(_ns["EXPORT"])
_ae2["in_network"] = dict(_ae2["in_network"], service_level_benefits=list(_ae2["in_network"]["service_level_benefits"])
                          + [_ns["_row"]("D6056", "50% / 50%"), _ns["_row"]("D6069", "50% / 50%")])
_cells = {(g["code"], g["column"]): g["value"] for g in build_prefill(_ae2, "In")["grid"]}
check("D6056 / D6069 (on the tab and the form, not on the breakdown) are filled",
      (_cells.get(("D6056", "percentage")), _cells.get(("D6069", "percentage"))), ("50%", "50%"))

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
check("D8080 / D8090 covered column from their own %", covered, {"D8080": "Yes", "D8090": "No"})
q2, _ = _covered_answers([{"question": "IsOrthodonticsaCoveredBenefit?", "value": "No"}],
                         [{"code": "Coverage", "column": "percentage", "value": "50%"}])
check("a carrier's own answer is kept", [x["value"] for x in q2 if "Ortho" in x["question"]], ["No"])

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: the new schema against an Aetna export ──")
parsed = import_module("sabrina.jefferson.carriers.aetna.parser").parse_sabrina_text(FILLED)
res = compare_sabrina_to_portal(parsed, _ns["EXPORT"])
by_key = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
check("audit runs on the Aetna folder, sheet labels all found",
      (res.get("carrier"), res["diagnostics"]["labels_not_found"]), ("aetna", []))
check("audit rows cover the new sheet (D7960, D6250, major Prep / Seat, COB nonduplication)",
      {"d7960", "d6250", "major_paid_prep", "major_paid_seat", "cob_nondup"} <= set(by_key), True)
check("Prep No / Seat Yes match Aetna's Seat Date",
      (by_key["major_paid_prep"]["status"], by_key["major_paid_seat"]["status"]), ("match", "match"))
check("COB nonduplication: no COB on the audit side of this export → not on portal, never a mismatch",
      by_key["cob_nondup"]["status"], "not_in_portal")
for carrier in ("aetna", "cigna", "delta_dental", "delta_toolkit", "metlife"):
    portal = import_module(f"sabrina.jefferson.carriers.{carrier}.portal")
    real_cob, real_paid, real_quads = portal._portal_cob, portal._portal_major_paid_on, portal._portal_d4341_quads
    try:
        answers = []
        for cob in ("Non-Duplication", "Standard COB", None):
            portal._portal_cob = lambda *a, _c=cob: _c
            answers.append(portal._DERIVED["_cob_nondup"]({}, {}))
        for paid in ("Seat Date", "Prep Date", None):
            portal._portal_major_paid_on = lambda *a, _p=paid: _p
            answers.append((portal._DERIVED["_major_paid_prep"]({}, {}), portal._DERIVED["_major_paid_seat"]({}, {})))
        for quads in ("2", "1", "4", None):
            portal._portal_d4341_quads = lambda *a, _q=quads: _q
            answers.append(portal._DERIVED["_srp_two_quads"]({}, {}))
    finally:
        portal._portal_cob, portal._portal_major_paid_on, portal._portal_d4341_quads = real_cob, real_paid, real_quads
    check(f"{carrier}: COB nonduplication, Prep / Seat and 2-quads readers",
          answers, ["Yes", "No", None, ("No", "Yes"), ("Yes", "No"), (None, None), "Yes", "Yes", "No", None])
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

print("── PREFILL: Delta Dental scrapes (network picked before the crawl) ──")
_dd = lambda selected: {"source": "Delta Dental", "primary_patient": {"name": "X", "plan": "Delta Dental PPO"},
                        "tabs": {"benefits_search": [], "benefits_search_network": "",
                                 "benefits_search_selected": selected}}
r_dd = build_prefill(_dd("oon"), "")
check("Delta Dental OON → Out, from the scrape", (r_dd["carrier"], r_dd["network"]), ("delta_dental", "Out"))
check("Delta Dental: nothing Jefferson's form lacks",
      sorted({x["name"] for x in build_prefill(_dd("ppo"), "In")["fields"]} & _NOT_ON_FORM_FIELDS), [])

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
