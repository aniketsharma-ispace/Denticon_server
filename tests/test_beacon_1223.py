"""
Beacon Dental (Sabrina ClientID 15), built 12/23 on Henritze's copy of Smile's
10-carrier layer, own copies under sabrina/beacon/:
  * the Fill Form prefill for every carrier, by the live form's input names
    (tests/fixtures/beacon_form_1223.txt: Mad's console list of 12/23, one grid);
    Covered is Yes or No from the percentage (Mad 12/23); Ded and Amount stay
    blank, and so does every C question but Missing
    Tooth (Mad 12/21: every client, every carrier, where the site states it);
  * the audit of Beacon's breakdown, an Excel worksheet and not a PDF
    (tests/fixtures/beacon_sheet_1223.xlsx and beacon_sheet_filled_1223.xlsx:
    Mad's blank and filled samples of 12/23, anonymised, fee tables removed);
  * ClientID 15 routed here, and known to the extension.

Run:  python tests/test_beacon_1223.py
"""

import copy
import datetime
import io
import json
import os
import re
import sys
import tempfile
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

import openpyxl                                                               # noqa: E402
import sabrina.beacon as beacon                                               # noqa: E402
import sabrina.beacon.prefill as BP                                           # noqa: E402
from sabrina.beacon.prefill import build_prefill                              # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


CARRIERS = ("aetna", "cigna", "delta_dental", "delta_dental_nj", "delta_dental_ri", "delta_mo",
            "delta_toolkit", "guardian", "metlife", "ucci")

# ══════════════════════════════════════════════════════════════════════════════
print("── FORM: rows, columns and inputs are the live form's ──")
FORM = [line.rstrip("\n").split("\t") for line in
        open(os.path.join(HERE, "fixtures", "beacon_form_1223.txt"), encoding="utf-8")][1:]
live = {}
for kind, name, column, _label in FORM:
    if kind == "grid":
        live.setdefault(name, set()).add(column)
CODES = {n for n in live if re.fullmatch(r"D\d{4}", n)}
check("the live grid has 26 codes", len(CODES), 26)
check("every code row reads its Frequency, Percentage and History (Covered comes from them); Ded and Amount stay blank",
      {n: cols for n, (_l, cols) in BP.FORM_GRID.items()},
      {n: live[n] - {"covered", "ded", "amount"} for n in CODES})
check("Missing Tooth's and the Waiting Period's rows are on the live form",
      [live.get(BP.GRID_QUESTIONS["missing_tooth"]), live.get(BP.WAITING_ROW)], [{"covered", "history"}, {"covered"}])
check("every plain input is on the live form", BP.FORM_INPUTS - {r[1] for r in FORM if r[0] == "field"}, set())
for folder in ["sheet"] + [f"carriers.{c}" for c in CARRIERS]:
    mod = import_module(f"sabrina.beacon.{folder}.spec")
    spec = mod._SPEC + mod._FORM_SPEC
    own = {f["portal"][1]: f["label"] for f in spec if isinstance(f.get("portal"), tuple)
           and f["portal"][0] == "code" and f["section"] == "Coverage by CDT Code"}
    freq = {f["portal"][2] for f in spec if f.get("aspect") == "freq"}
    hist = {f["portal"][2] for f in spec if f.get("aspect") == "hist"}
    check(f"{folder}: one row per code, read by its own code; Frequency on all, History on two; no key twice",
          (set(own), all(k == v for k, v in own.items()), freq, hist, len({f["key"] for f in spec}) == len(spec)),
          (CODES, True, CODES, {"D0140", "D0330"}, True))

# ══════════════════════════════════════════════════════════════════════════════
print("── PREFILL: every carrier, onto Beacon's form ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
from sabrina.henritze.prefill import build_prefill as henritze_prefill  # noqa: E402


def cells(result):
    return {(g["code"], g["column"]): g["value"] for g in result["grid"]}


# The exports are other clients' codes: the same rows under Beacon's codes.
SWAP = {"D0120": "D0140", "D0140": "D0120", "D2740": "D7240", "D7240": "D2740", "D2160": "D7953", "D7953": "D2160"}
results = {}
for carrier, (export, network) in EXPORTS.items():
    r = results[carrier] = build_prefill(copy.deepcopy(export), network)
    check(f"{carrier}: read by Beacon's own {carrier} folder", r["carrier"], carrier)
    check(f"{carrier}: only inputs, rows and columns Beacon's form has",
          (sorted(c for c in cells(r) if c[0] not in BP.FORM_GRID or c[1] not in BP.FORM_GRID[c[0]][1] | {"covered"}),
           sorted({x["name"] for x in r["fields"]} - BP.FORM_INPUTS)), ([], []))
    ours = {f["name"]: f["value"] for f in r["fields"]}
    theirs = {f["name"]: f["value"] for f in henritze_prefill(copy.deepcopy(export), network)["fields"]}
    check(f"{carrier}: the plain fields both forms have read as Henritze's",
          {k: ours.get(k) for k in theirs if k in BP.FORM_INPUTS},
          {k: v for k, v in theirs.items() if k in BP.FORM_INPUTS})
    c = cells(r)
    pct = {code: v for (code, col), v in c.items() if col == "percentage"}
    check(f"{carrier}: Covered is Yes above 0% and No at 0, on every code with a percentage and no other ({len(pct)})",
          {code: v for (code, col), v in c.items() if col == "covered"},
          {code: "No" if v == "0" else "Yes" for code, v in pct.items()})
    flag = ours.get("insuranceDetails.waitingPeriodFlag")
    check(f"{carrier}: the grid's Waiting Period row says what IS THERE A WAITING PERIOD says",
          [q["value"] for q in r["questions"] if q["question"] == BP.WAITING_ROW], [flag] if flag else [])
    fam = [ours.get(f"insuranceDetails.familyDeductibleApplies{x}") for x in ("Prev", "Diag")]
    ind = [ours.get(f"insuranceDetails.individualDeductibleApplies{x}") for x in ("Prev", "Diag")]
    check(f"{carrier}: Family Preventative / Diagnostic answer as the individual ones", fam, ind)

    text = re.sub("|".join(SWAP), lambda m: SWAP[m.group(0)], json.dumps(export))
    got, want = cells(build_prefill(json.loads(text), network)), cells(henritze_prefill(copy.deepcopy(export), network))
    pairs = [((b, col), (h, col)) for h, b in (("D0120", "D0140"), ("D2740", "D7240"), ("D2160", "D7953"))
             for col in ("percentage", "frequency") if (h, col) in want
             # The Toolkit's crown frequency is read from its crown limitation.
             and (carrier, h, col) != ("delta_toolkit", "D2740", "frequency")]
    check(f"{carrier}: Beacon's codes read as those rows read under Henritze's ({len(pairs)} cells)",
          [got.get(b) for b, _h in pairs], [want[h] for _b, h in pairs])
check("the only C question filled is Missing Tooth, wherever the site states it; no Ded or Amount",
      ({c: q["value"] for c, r in results.items() for q in r["questions"] if q["question"] != BP.WAITING_ROW},
       {q["question"] for r in results.values() for q in r["questions"]},
       [g for r in results.values() for g in r["grid"] if g["column"] in ("ded", "amount")]),
      ({"aetna": "Yes", "cigna": "No", "delta_dental_nj": "No", "delta_dental_ri": "No", "guardian": "No",
        "ucci": "No"}, {"IsthereanyMissingToothClause?", "WaitingPeriod:"}, []))

check("Covered: 80% → Yes, 0 → No, NC alone → No, a frequency alone or nothing → blank",
      [(g["code"], g["value"]) for g in BP._covered_cells([
          {"code": "D7140", "column": "percentage", "value": "80%"}, {"code": "D6010", "column": "percentage", "value": "0"},
          {"code": "D6104", "column": "frequency", "value": "NC"}, {"code": "D7210", "column": "frequency", "value": "1X1Year"}])],
      [("D6010", "No"), ("D6104", "No"), ("D7140", "Yes")])

# ══════════════════════════════════════════════════════════════════════════════
print("── EXCEL: Beacon's worksheet ──")
SHEET = open(os.path.join(HERE, "fixtures", "beacon_sheet_1223.xlsx"), "rb").read()


def filled(**values):
    """The worksheet with these cells typed in."""
    book = openpyxl.load_workbook(io.BytesIO(SHEET))
    for address, value in values.items():
        book.active[address] = value
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


blank = beacon.parse_sabrina_pdf(SHEET)
check("every label found", blank["labels_not_found"], [])
check("it is known as Beacon's worksheet", (beacon.is_sabrina_pdf(blank["text"]), blank["marker_count"]), (True, 8))
check("the blank worksheet states only the patient, ID and network: its 0% is not an answer",
      {k: v for k, v in blank["fields"].items() if v is not None},
      {"patient_name": "Test Patient", "patient_dob": "02/03/1990", "subscriber_name": "Test Patient",
       "subscriber_dob": "02/03/1990", "member_id": "111222", "in_network": "Out"})
# Mad's filled sample, Delta Dental of Georgia (names, DOB, ID, group and dates changed).
REAL = open(os.path.join(HERE, "fixtures", "beacon_sheet_filled_1223.xlsx"), "rb").read()
real = beacon.parse_sabrina_pdf(REAL)
NC = {k: v for c in ("d0380", "d9612", "d7953", "d6104", "d7922", "d7921", "d7956") for k, v in ((c, "0"), (c + "__freq", "NC"))}
ONCE = {k: v for c in ("d7140", "d7210", "d7220", "d7230", "d7240", "d7241", "d7250", "d7251", "d7952", "d7310", "d7280")
        for k, v in ((c, "80%"), (c + "__freq", "1XLifetime"))}
check("the filled sample is read whole",
      ({k: v for k, v in real["fields"].items() if v is not None}, real["labels_not_found"], real["verification_date"]),
      ({"ins_name": "Delta Dental Of Georgia", "ins_address": "P.O. Box 1809 Alpharetta GA - 30023",
        "patient_name": "Test Patient", "patient_dob": "02/03/1990", "subscriber_name": "Test Patient",
        "subscriber_dob": "02/03/1990", "member_id": "111222", "group_number": "12345-00001", "payor_id": "94276",
        "in_network": "In", "eff_date": "06/01/2026", "plan_year_start": "Calendar", "fee_schedule": "Delta Dental PPO",
        "missing_tooth": "No missing tooth clause", "indiv_ded": "50", "indiv_ded_paid": "50", "family_ded": "150",
        "family_ded_paid": "50", "ortho_max": "1500", "ortho_max_paid": "0", "yearly_max": "1500",
        "yearly_max_paid": "380", "d0140": "100%", "d0140__freq": "2X1Year", "d0140__hist": "05/14/2026 01/28/2026",
        "d0330": "100%", "d0330__freq": "1X5Years", "d0330__hist": "03/05/2024", "d0367": "60%",
        "d0367__freq": "1X12Months", "d9222": "80%", "d9222__freq": "4X1Day", "d9223": "80%", "d9223__freq": "4X1Day",
        "d6010": "60%", "d6010__freq": "1X5Years", "d7510": "80%", "d7510__freq": "1X1Day", "d7283": "50%",
        "d7283__freq": "1XLifetime", **NC, **ONCE}, [], "12/17/2026"))
for typed, want in (("NO MISSING TOOTH CLAUSE", "No missing tooth clause"), ("6 months on major", None), (None, None),
                    ("No waiting period, missing tooth clause applies", "Explained: No waiting period, missing tooth clause applies")):
    check(f"If yes, explain: {typed!r}", beacon.parse_sabrina_pdf(filled(AU7=typed))["fields"]["missing_tooth"], want)
FULL = filled(G2="METLIFE", K3="PO BOX 1, EL PASO, TX 79998", AN4="123456", BB4="65978", BM5=datetime.datetime(1988, 5, 6),
              I7="In", BK6="No", I8=datetime.datetime(2026, 1, 1), I9="January",
              K13=50, K14=25, AC13=150, AC14=0, AT13=1500, AT14=200, BL13=2000, BL14=99.5,
              M19="Yes", Y19=1, G23="2X1Year", V23="01/28/2026", M20="Yes", Y20=0.8, G24="1X60Months", V24="NH",
              M21="No", Y21=0, A27="1X1Day", O27="Yes", U27="Yes", AA27=0.5, O41="No", AA41=0, A41="NC", AA48=80)
got = beacon.parse_sabrina_pdf(FULL)["fields"]
WANT = {"ins_name": "METLIFE", "ins_address": "PO BOX 1, EL PASO, TX 79998", "group_number": "123456",
        "payor_id": "65978", "patient_dob": "02/03/1990", "subscriber_dob": "05/06/1988", "in_network": "In",
        "waiting_period": "No", "eff_date": "01/01/2026", "plan_year_start": "January", "indiv_ded": "50",
        "indiv_ded_paid": "25", "family_ded": "150", "family_ded_paid": "0", "ortho_max": "1500",
        "ortho_max_paid": "200", "yearly_max": "2000", "yearly_max_paid": "99.5", "d0140": "100%",
        "d0140__freq": "2X1Year", "d0140__hist": "01/28/2026", "d0330": "80%", "d0330__freq": "1X60Months",
        "d0330__hist": "NH", "d0367": "0", "d0380": None, "d9222": "50%", "d9222__freq": "1X1Day",
        "d6010": "0", "d6010__freq": "NC", "d7283": "80%", "d7140": None}
check("each value is read from its own cell", {k: got.get(k) for k in WANT}, WANT)
_moved = openpyxl.load_workbook(io.BytesIO(SHEET))
_moved.active["B40"], _moved.active["AA40"], _moved.active["O40"] = "D9999", 0.5, "Yes"
_out = io.BytesIO()
_moved.save(_out)
_p = beacon.parse_sabrina_pdf(_out.getvalue())
check("a code missing from the worksheet is reported, not read from another row",
      (_p["fields"]["d7922"], _p["labels_not_found"]), (None, ["D7922"]))
for name, data in (("a PDF", b"%PDF-1.7 nothing"), ("an empty file", b"")):
    try:
        beacon.parse_sabrina_pdf(data)
        said = "read"
    except ValueError as e:
        said = "Excel" in str(e)
    check(f"{name} is refused in words", said, True)

# ══════════════════════════════════════════════════════════════════════════════
print("── AUDIT: the worksheet against every carrier's export ──")
printed = {f["key"] for f in import_module("sabrina.beacon.sheet.spec")._SPEC}
for carrier in CARRIERS:
    res = beacon.compare_sabrina_to_portal(beacon.parse_sabrina_pdf(FULL), copy.deepcopy(EXPORTS[carrier][0]))
    rows = {row["key"]: row for sec in res["sections"] for row in sec["rows"]}
    check(f"audit runs on Beacon's {carrier} folder, over the worksheet's rows only",
          (res["carrier"], rows["yearly_max"]["sabrina"], rows["d0330"]["sabrina"], set(rows) - printed),
          (carrier, "2000", "80%", set()))
res = beacon.compare_sabrina_to_portal(beacon.parse_sabrina_pdf(FULL), copy.deepcopy(EXPORTS["delta_dental_nj"][0]))
rows = {row["key"]: row["status"] for sec in res["sections"] for row in sec["rows"]}
check("equal values match and different ones don't (DD NJ: maximum 2000, deductible 50, met 0)",
      [rows[k] for k in ("yearly_max", "indiv_ded", "family_ded", "indiv_ded_paid")],
      ["match", "match", "match", "mismatch"])
for carrier in CARRIERS:
    compare = import_module(f"sabrina.beacon.carriers.{carrier}.compare")._compare
    check(f"{carrier}: Calendar is a January year, Fiscal any other, and the missing tooth wording is a No only when it says so",
          [compare("month", a, b)[0] for a, b in (("Calendar", "January"), ("Calendar", "July"), ("Fiscal", "07/01/2026"),
                                                  ("Fiscal", "January"), ("Calendar", None), ("July", "July"))]
          + [compare("yesno", a, b)[0] for a, b in (("No missing tooth clause", "No"), ("No missing tooth clause", "Yes"),
                                                    ("Explained: No waiting, missing tooth clause applies", "No"))]
          + [compare("history", "05/14/2026 01/28/2026", b)[0] for b in ("01/28/2026, 05/14/2026", "03/03/2020")],
          [True, False, True, False, None, True, True, False, None, True, False])


def toolkit_rows(**cells_):
    """The Toolkit export's own patient on the worksheet."""
    export = copy.deepcopy(EXPORTS["delta_toolkit"][0])
    from sabrina.beacon.carriers.delta_toolkit.portal import _portal_normalized
    who = _portal_normalized(export, None)["patient_info"]
    data = filled(K4=who["name"], BM4=who["dob"], AN4=who["group_number"], I7="In", U11="Delta Dental PPO", **cells_)
    return beacon.compare_sabrina_to_portal(beacon.parse_sabrina_pdf(data), export)


res = toolkit_rows(Y19=1, G23="2X1Year")
rows = {row["key"]: row["status"] for sec in res["sections"] for row in sec["rows"]}
check("DD Toolkit: the worksheet has no eligibility cell, and the same patient is still compared",
      (res["diagnostics"]["toolkit"]["identity_issues"], rows["patient_name"], rows["patient_dob"]), ([], "match", "match"))

# ══════════════════════════════════════════════════════════════════════════════
print("── SERVER: Beacon's ClientID, and an Excel upload ──")
import main  # noqa: E402
check("ClientID 15 → beacon", main.client_for_sabrina_id(15), "beacon")
check("the other clients unchanged",
      tuple(main.client_for_sabrina_id(i) for i in (19, 26, 11, 17, 23, 16, 12, 24, 7, 20, 27, 18, 21)),
      ("star_dental", "smile_partners", "jefferson", "riccobene", "eastern", "pearl_street", "marquee",
       "willis", "affinity", "chord", "park_dental", "dentologie", "henritze"))
from fastapi.testclient import TestClient  # noqa: E402
api = TestClient(main.app)
sid = api.post("/api/scrapes", json={"client": "smile_partners", "portal_data": EXPORTS["aetna"][0]}).json()["id"]
r = api.get("/api/prefill", params=dict(network="In", member_id="W000111222", dob="02/03/1990", scrape_id=sid,
                                        only_own="true", client="smile_partners", sabrina_client_id="15"))
check("Fill Form with ClientID 15 → Beacon's prefill, whatever the extension's setting",
      (r.status_code, r.json().get("client"), r.json().get("sabrina_client_id")), (200, "beacon", 15))


def upload(client, name, data, url="/api/sabrina-parse", **form):
    return api.post(url, files={"file": (name, data)}, data={"client": client, **form})


r = upload("beacon", "b.xlsx", FULL)
check("the Excel is read on upload", (r.status_code, r.json().get("is_sabrina"), r.json().get("patient_name"),
                                      r.json().get("benefit_rows_read")), (200, True, "Test Patient", 26))
r = upload("beacon", "b.xlsx", FULL, "/api/sabrina-compare", portal_data=json.dumps(EXPORTS["metlife"][0]))
check("and audited", (r.status_code, r.json().get("client"), r.json().get("carrier")), (200, "beacon", "metlife"))
check("Beacon takes no PDF, and the PDF clients take no Excel",
      [(x.status_code, x.json()["detail"]) for x in (upload("beacon", "b.pdf", b"%PDF"), upload("henritze", "b.xlsx", FULL))],
      [(400, "The Sabrina breakdown for Beacon Dental must be an Excel file (.xlsx)."),
       (400, "The Sabrina breakdown for Henritze Dental Group must be a PDF.")])
r = upload("beacon", "b.xlsx", b"not excel")
check("a file that is no workbook is refused, not a server error", r.status_code, 422)

# ══════════════════════════════════════════════════════════════════════════════
print("── EXTENSION: ClientID 15 ──")
_js = open(os.path.join(ROOT, "Extension", "content_sabrina.js"), encoding="utf-8").read()
_walk = re.search(r'if \((\[[^\]]*\])\.includes\(String\(prefill\.sabrina_client_id\)\)', _js)
check("the panel walks its tabs, names the client and offers it in Settings",
      (bool(_walk) and '"15"' in _walk.group(1), '"15": "Beacon Dental"' in _js,
       '<option value="beacon">' in _js), (True, True, True))
_header = re.search(r"\[/(\^beacon.*?)/i, \"15\"\]", _js).group(1)
check("Sabrina's header names it", [bool(re.search(_header, t, re.I)) for t in
      ("Beacon Dental", "Beacon", "Beacon Dental-test", "Eastern Dental")], [True, True, True, False])
_codes = json.loads(re.search(r'\{"id": 15,.*\}', open(os.path.join(ROOT, "Extension", "client_codes.js"),
                                                       encoding="utf-8").read()).group(0))["codes"]
check("the code list holds every code of the form, the plan % codes and the ortho code",
      (CODES | {"D0120", "D2160", "D2740", "D8080"}) - set(_codes), set())

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
