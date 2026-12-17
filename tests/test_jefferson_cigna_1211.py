"""
Jefferson's Fill Form on Cigna: the fields the 12/11 fill report (Material/
Sabrinaa Int/Jefferson_Cigna_…_fill_report.txt) found blank or "not on this
form" although the portal states them.

Synthetic exports only (test_sabrina.py's Cigna payload, reshaped); no
patient data.

  * PLAN TYPE, FAMILY PREVENTATIVE? and FAMILY DIAGNOSTIC? are on the live
    form: sent (Family from the family deductible's classes, Star's reading).
    The plan Diagnostic % is not on it: no longer sent.
  * Plain fields and questions carry the live form's labels (`field_labels`)
    for the panel: "DOES THE PLAN HAS OON COVERAGE?", "DOES MISSING TOOTH
    CLAUSE APPLY?".
  * PAs - D0220 and D0230 Frequency and History; D4921 Frequency.
  * Scaling Root Planing: the quad count in Quads, no Yes/No cell on either
    SRP row.
  * The Yes/No cell beside D1354 / D2991 / D4921 / D9932–D9935 and the
    "covered" rows for posterior composites and ceramic crowns, from the %.
  * A Not Covered D1510: 0 / NC / NH (Fill Form only; the audit and Smile
    keep it blank).
  * Cells the live form doesn't have (D2520 / D5940 / D6250 / D9311 History,
    D9230 Frequency, D8040 Frequency / History) are no longer sent.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sabrina.jefferson import prefill as JP  # noqa: E402
from sabrina.jefferson.prefill import build_prefill  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


_src = open(os.path.join(HERE, "test_sabrina.py"), encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _cigna_proc"):_src.index("_CG = _cigna_payload()")], _ns)
proc = _ns["_cigna_proc"]


def payload(*procs, family_classes=None):
    p = _ns["_cigna_payload"]()
    p["procedures"]["results"] += list(procs)
    if family_classes is not None:
        p["financials"]["deductible_records"] = [
            {"desc": "Family Calendar Year Deductible", "amount": "$150.00", "met": "$0.00",
             "remaining": "$150.00", "covers": "FAM", "networkId": "P0010", "networkName": "TOTAL",
             "classCode": family_classes, "classDesc": ""}]
    return p


def fields(r):
    return {f["name"]: f for f in r["fields"]}


def cells(r):
    return {(g["code"], g["column"]): g["value"] for g in r["grid"]}


def qs(r):
    return {q["question"]: q for q in r["questions"]}


COVERED = (proc("D0220", True, "0%", "Not Applicable"), proc("D4341", True, "20%", "Not Applicable"),
           proc("D4342", True, "20%", "Not Applicable"), proc("D1354", True, "0%", "Twice Per 12 Consecutive Months"),
           proc("D2991", True, "20%", "Once Per 36 Consecutive Months"), proc("D2391", True, "20%", "Not Applicable"),
           proc("D2740", True, "50%", "Once Per 60 Consecutive Months"),
           proc("D4921", False, "", "No benefits for this service"),
           proc("D9932", False, "", "No benefits for this service"),
           proc("D2520", True, "50%", "Not Applicable"), proc("D9230", False, "", "No benefits for this service"),
           proc("D8040", True, "50%", "Not Applicable"))
r = build_prefill(payload(*COVERED, family_classes="2,3,9"), "")
f, c, q = fields(r), cells(r), qs(r)

print("── INSURANCE DETAILS: what the live form has ──")
check("Plan Type sent, with the form's label",
      (f["insuranceDetails.planType"]["value"], f["insuranceDetails.planType"].get("field_labels")),
      ("PPO", ["PLAN TYPE"]))
check("Family Preventative / Diagnostic? No when the family deductible's classes leave out class 1",
      (f["insuranceDetails.familyDeductibleAppliesPrev"]["value"],
       f["insuranceDetails.familyDeductibleAppliesDiag"]["value"]), ("No", "No"))
_f1 = fields(build_prefill(payload(family_classes="1,2,3"), ""))
check("… Yes when class 1 (Diagnostic and Preventive) is under it",
      (_f1["insuranceDetails.familyDeductibleAppliesPrev"]["value"],
       _f1["insuranceDetails.familyDeductibleAppliesDiag"]["value"]), ("Yes", "Yes"))
_f0 = fields(build_prefill(payload(), ""))
check("… not stated without a family deductible",
      [n for n in _f0 if n.startswith("insuranceDetails.familyDeductibleApplies")], [])
check("Family Preventative / Diagnostic? carry the form's labels",
      (f["insuranceDetails.familyDeductibleAppliesPrev"].get("field_labels"),
       f["insuranceDetails.familyDeductibleAppliesDiag"].get("field_labels")),
      (["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"], ["FAMILY DIAGNOSTIC?*"]))
check("OON benefits carry DOES THE PLAN HAS OON COVERAGE?",
      f["insuranceDetails.planHasOonBenefits"].get("field_labels"),
      ["DOES THE PLAN HAS OON COVERAGE?*", "*PLAN HAS OON COVERAGE*"])
check("no plan Diagnostic % (not on the live form): listed, not sent",
      ("insuranceDetails.diagnostic" in f,
       any(d["item"] == "insuranceDetails.diagnostic" for d in r["not_on_jefferson_form"])), (False, True))
check("Missing Tooth (a question) may be a plain field: tried by its label there too",
      q["DoesMissingToothClauseApply?"].get("field_labels"),
      ["Does Missing Tooth Clause Apply?*", "*Missing Tooth Clause*"])
check("every question carries field_labels, the same as its form_labels",
      [x["question"] for x in r["questions"] if x.get("field_labels") != x.get("form_labels")], [])

print("── GRID: columns the live form has ──")
check("PAs - D0220 and D0230: Percentage, Frequency, History",
      (c.get(("D0220", "percentage")), c.get(("D0220", "frequency")), c.get(("D0220", "history"))),
      ("100%", "No Frequency", "NH"))
check("D4921 Not Covered: Frequency NC and its Yes/No cell No",
      (c.get(("D4921", "frequency")), c.get(("D4921", "covered"))), ("NC", "No"))
# BPO 12/17: Cigna's standard 4 is not the portal's; Quads left blank.
check("Scaling Root Planing: Quads blank (Cigna's standard 4 not sent, BPO 12/17)", c.get(("D4341", "quads")), None)
check("… and no Yes/No cell on either SRP row",
      [k for k in c if k in (("D4341", "covered"), ("D4342", "covered"))], [])
check("D1354 / D2991 Coverage: Yes when the code pays",
      (c.get(("D1354", "covered")), c.get(("D2991", "covered"))), ("Yes", "Yes"))
check("D9932 Not Covered: its Yes/No cell No", c.get(("D9932", "covered")), "No")
_g = {(g["code"], g["column"]): g for g in r["grid"]}
check("D1354 Coverage is tried by its own row first",
      _g[("D1354", "covered")]["form_labels"][:2], ["D1354 Coverage*", "*D1354"])
check("cells the live form doesn't have are not sent",
      sorted(k for k in c if k in JP._NOT_ON_FORM), [])
check("… and listed instead",
      sorted(d["item"] for d in r["not_on_jefferson_form"] if d["item"] in
             ("D2520 history", "D9230 frequency", "D8040 frequency", "D8040 history")),
      ["D2520 history", "D8040 frequency", "D8040 history", "D9230 frequency"])
check("every cell sent is a Jefferson cell",
      sorted(k for k in c if k not in JP._JEFFERSON_CELLS), [])

print("── QUESTIONS: covered rows read off coverage ──")
check("Composite Fillings Covered on Posterior Teeth? Yes (D2391 pays 80%)",
      q["AreCompositeFillingsCoveredonPosteriorTeeth?"]["value"], "Yes")
check("Ceramic / Porcelain Crowns Covered? Yes (D2740 pays 50%)",
      q["Ceramic/PorcelainCrownsCovered?"]["value"], "Yes")
_q0 = qs(build_prefill(payload(proc("D2391", False, "", "No benefits for this service"),
                               proc("D2740", False, "", "No benefits for this service")), ""))
check("… No when the code is Not Covered",
      (_q0["AreCompositeFillingsCoveredonPosteriorTeeth?"]["value"], _q0["Ceramic/PorcelainCrownsCovered?"]["value"]),
      ("No", "No"))
_qn = qs(build_prefill(payload(), ""))
check("… not stated when the portal gave no such code",
      [n for n in ("AreCompositeFillingsCoveredonPosteriorTeeth?", "Ceramic/PorcelainCrownsCovered?") if n in _qn], [])

print("── D1510 NOT COVERED: 0 / NC / NH on the Fill Form ──")
check("the base payload's D1510 is Not a covered service: 0, NC, NH",
      (c.get(("D1510", "percentage")), c.get(("D1510", "frequency")), c.get(("D1510", "history"))),
      ("0", "NC", "NH"))
_fail = _ns["_cigna_payload"]()
_fail["procedures"]["results"] = [dict(proc("D1510", False), benefit_status="Benefit lookup failed",
                                       frequency_limit="N/A", history_date="N/A")]
check("a failed lookup says nothing: blank",
      [k for k in cells(build_prefill(_fail, "")) if k[0] == "D1510"], [])
_dated = _ns["_cigna_payload"]()
_dated["procedures"]["results"] = [dict(proc("D1510", False, "", "No benefits for this service"),
                                        api_details={"history_dates": ["03/04/2025"]})]
check("a service date on file is its History", cells(build_prefill(_dated, "")).get(("D1510", "history")),
      "03/04/2025")
_sp = __import__("importlib").import_module("sabrina.smile_partners.prefill")
_smile = _sp.build_prefill(payload(*COVERED), "")
check("Smile's Fill Form unchanged: D1510 blank, no field_labels",
      ([k for k in ((g["code"], g["column"]) for g in _smile["grid"]) if k[0] == "D1510"],
       [x for x in _smile["fields"] + _smile["questions"] if "field_labels" in x]), ([], []))
_audit = JP.portal_values(payload(), "In")[1]
check("Jefferson's audit reading of D1510 unchanged (nothing to compare)", _audit.get("d1510"), None)

print()
if FAILED:
    print(f"{len(FAILED)} FAILED:", *FAILED, sep="\n  ")
    sys.exit(1)
print("all passed")
