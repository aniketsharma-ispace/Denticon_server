"""
Jefferson's Fill Form: what the BPO leaves blank by default (12/17, "Client :
Jefferson Dental only"), on every carrier except explicit MetLife Self/Spouse.

  * RELATION TO INSURED: blank by default and in `keep_blank`; Jefferson
    MetLife may send explicit Self or Spouse.
  * D2391 – D2394 – Composite / Resin Fillings: no cell sent ("Fillings" stays
    D2160's row).
  * Scaling Root Planing Quads: only the Toolkit's page-stated same-day limit;
    every other carrier's 4 is a standard.

Diagnostic (no plan Diagnostic % box on the form) and Full time student
required (General) stay as they were: the user, 12/17.
Synthetic values only.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from sabrina.jefferson import prefill as J  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"      got:  {got!r}\n      want: {want!r}")
        FAILED.append(label)


def cell(code, column, value, source):
    return {"code": code, "column": column, "value": value, "level": "plan", "source": source}


FIELDS = [{"name": "demographic.relationToInsured", "value": "Self", "level": "appointment"},
          {"name": "insuranceDetails.groupName", "value": "ACME", "level": "plan"}]
GRID = [cell("D2391", "percentage", "80%", "d2391"), cell("D2391", "frequency", "1X24Months", "d2391__freq"),
        cell("D2391", "history", "NH", "no history"), cell("D2160", "percentage", "80%", "d2160"),
        cell("D2160", "frequency", "1X24Months", "d2160__freq"), cell("D4341", "percentage", "80%", "d4341"),
        cell("D4341", "quads", "4", "d4341__quads")]

print("── RELATION TO INSURED / D2391 row / SRP Quads ──")
for carrier in ("cigna", "aetna", "ucci", "guardian", "delta_dental_nj", "delta_dental_ri", "delta_mo"):
    f, g, dropped = J._bpo_blanks(FIELDS, GRID, carrier)
    check(f"{carrier}: Relation, D2391 cells and the standard Quads 4 dropped; Fillings (D2160) kept",
          ([x["name"] for x in f], sorted((x["code"], x["column"]) for x in g)),
          (["insuranceDetails.groupName"],
           [("D2160", "frequency"), ("D2160", "percentage"), ("D4341", "percentage")]))
    check(f"{carrier}: each listed with its reason", len(dropped), 5)

f, g, dropped = J._bpo_blanks(FIELDS, GRID, "metlife")
check("metlife: explicit Self is kept; other BPO blanks remain",
      ([x["name"] for x in f], sorted((x["code"], x["column"]) for x in g), len(dropped)),
      (["demographic.relationToInsured", "insuranceDetails.groupName"],
       [("D2160", "frequency"), ("D2160", "percentage"), ("D4341", "percentage")], 4))

# DD INS and the Toolkit fill the D2391 row and SRP Quads since the tracker of
# 12/17 (user: "Yes", "Use 2"; tests/test_jefferson_star_dd_1217.py).
for carrier in ("delta_dental", "delta_toolkit"):
    f, g, _ = J._bpo_blanks(FIELDS, GRID, carrier)
    check(f"{carrier}: only Relation dropped", ([x["name"] for x in f], g), (["insuranceDetails.groupName"], GRID))
check("the panel is told to keep Relation blank", J.KEEP_BLANK_FIELDS, ("demographic.relationToInsured",))

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
