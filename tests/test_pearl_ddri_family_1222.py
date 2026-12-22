"""
Pearl Street (ClientID 16), DD RI: family deductible 3 x the individual one
when the portal lists only an individual deductible, as Smile's DD RI (user
12/22, Pearl Street DD RI still at 78%; Madhu's 12/15 copy left it blank).
FAMILY DEDUCTIBLE MET? follows from the amounts. (The yes/no rows the website
states, filled later the same day, are tests/test_pearl_yesno_1222.py.)

Synthetic exports only (the shared set the 12/07 Jefferson test builds).

Run:  python tests/test_pearl_ddri_family_1222.py
"""

import copy
import os
import sys
import tempfile
import warnings
from importlib import import_module

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

pearl = import_module("sabrina.pearl_street.prefill")
smile = import_module("sabrina.smile_partners.prefill")

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
FAMILY = ("insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount", "benefitsInfo.familyDeductibleMet")


def fill(module, export, network="In"):
    r = module.build_prefill(export, network)
    return ({f["name"]: f["value"] for f in r["fields"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]})


def with_deductibles(rows):
    export = copy.deepcopy(EXPORTS["delta_dental_ri"][0])
    export["financials"]["deductibles"] = rows
    return export


print("── Pearl Street DD RI: family deductible 3 x individual (user 12/22) ──")
only_ind = with_deductibles([{"category": "Individual Deductible", "total": "$50.00", "used": "$0.00"}])
f, g, q = fill(pearl, only_ind)
check("only an individual $50, $0 met: family 150, met 0, Met? No",
      tuple(f.get(n) for n in FAMILY), ("150", "0", "No"))
f, g, q = fill(pearl, with_deductibles([{"category": "Individual Deductible", "total": "$50.00", "used": "$50.00"}]))
check("individual met in full: family met mirrors it ($50), Met? No",
      tuple(f.get(n) for n in FAMILY), ("150", "50", "No"))
check("the same family figures as Smile's DD RI",
      tuple(f.get(n) for n in FAMILY),
      tuple(fill(smile, with_deductibles([{"category": "Individual Deductible", "total": "$50.00",
                                          "used": "$50.00"}]))[0].get(n) for n in FAMILY))
f, g, q = fill(pearl, with_deductibles([
    {"category": "Individual Deductible", "total": "$50.00", "used": "$0.00"},
    {"category": "Family Deductible", "total": "$100.00", "used": "$25.00"}]))
check("a stated family deductible is kept as the portal states it",
      tuple(f.get(n) for n in FAMILY), ("100", "25", "No"))
f, g, q = fill(pearl, with_deductibles([]))
check("no deductible listed at all: family left blank",
      f.get("insuranceDetails.familyDeductible"), None)

print("── Unchanged ──")
check("Guardian with no family figure: still no 3 x individual (DD RI only)",
      fill(pearl, *EXPORTS["guardian"])[0].get("insuranceDetails.familyDeductible") if "guardian" in EXPORTS else None,
      None)

print()
if FAILED:
    print(f"{len(FAILED)} FAILED")
    sys.exit(1)
print("all passed")
