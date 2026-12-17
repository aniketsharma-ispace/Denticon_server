"""
Jefferson's Fill Form: what the BPO leaves blank by default (12/17, "Client :
Jefferson Dental only"), on every carrier.

  * RELATION TO INSURED: not sent, and in `keep_blank` so the panel doesn't
    fill its own "Self" either.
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
for carrier in ("cigna", "aetna", "metlife", "ucci", "guardian", "delta_dental", "delta_dental_nj",
                "delta_dental_ri", "delta_mo"):
    f, g, dropped = J._bpo_blanks(FIELDS, GRID, carrier)
    check(f"{carrier}: Relation, D2391 cells and the standard Quads 4 dropped; Fillings (D2160) kept",
          ([x["name"] for x in f], sorted((x["code"], x["column"]) for x in g)),
          (["insuranceDetails.groupName"],
           [("D2160", "frequency"), ("D2160", "percentage"), ("D4341", "percentage")]))
    check(f"{carrier}: each listed with its reason", len(dropped), 5)

f, g, _ = J._bpo_blanks(FIELDS, GRID, "delta_toolkit")
check("Toolkit: the page-stated same-day quad limit stays", [x["value"] for x in g if x["column"] == "quads"], ["4"])
f, g, _ = J._bpo_blanks(FIELDS, [cell("D4341", "quads", "4", "default (D4341 covered)")], "delta_toolkit")
check("Toolkit: a quad count from anything else is dropped", g, [])
check("the panel is told to keep Relation blank", J.KEEP_BLANK_FIELDS, ("demographic.relationToInsured",))

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
