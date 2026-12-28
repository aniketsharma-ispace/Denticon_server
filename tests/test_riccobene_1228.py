"""
Riccobene (ClientID 17): the 12/28 "coverage less than 80" reports.

  * "Calender/Fiscal": the form had no "Calendar" option (Cigna fill report)
    while UCCI's "Fiscal" landed; a Calendar plan also offers "Calender".
  * "IS IT A PPO/INDEMNITY/HMO PLAN?" stayed blank while the server sent PPO
    (DD INS / DD NJ reports): Plan Type is also looked for by that label.
  * Values themselves are unchanged.

Synthetic data only, plus the shared exports the 12/07 Jefferson test builds.

Run:  python tests/test_riccobene_1228.py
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

ric = import_module("sabrina.riccobene.prefill")
aff = import_module("sabrina.affinity.prefill")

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
res = {c: ric.build_prefill(e, n) for c, (e, n) in EXPORTS.items()}


def field(r, name):
    return next((f for f in r["fields"] if f["name"] == name), None)


print("── Riccobene 12/28 form ──")
cal = {c: field(r, "insuranceDetails.calendarorfiscal") for c, r in res.items()}
check("every Calendar plan offers 'Calender' as the dropdown's second choice",
      {c: f.get("option_fallback") for c, f in cal.items() if f and f["value"] == "Calendar"
       and f.get("option_fallback") != "Calender"}, {})
check("a Fiscal plan gets no second choice",
      {c: f.get("option_fallback") for c, f in cal.items() if f and f["value"] != "Calendar"
       and f.get("option_fallback")}, {})
check("the Calendar / Fiscal value itself is unchanged",
      sorted({f["value"] for f in cal.values() if f}) <= ["Calendar", "Fiscal"], True)
pt = {c: field(r, "insuranceDetails.planType") for c, r in res.items()}
check("Plan Type is also looked for as 'IS IT A PPO/INDEMNITY/HMO PLAN?'",
      {c: f.get("field_labels") for c, f in pt.items()
       if f and "IS IT A PPO/INDEMNITY/HMO PLAN?*" not in (f.get("field_labels") or [])}, {})
check("'PLAN TYPE' is still tried first",
      {c: (f.get("field_labels") or [None])[0] for c, f in pt.items()
       if f and (f.get("field_labels") or [None])[0] != "PLAN TYPE"}, {})

print("── other clients unchanged ──")
other = {c: field(aff.build_prefill(e, n), "insuranceDetails.calendarorfiscal") for c, (e, n) in EXPORTS.items()}
check("Affinity sends no 'Calender' fallback",
      {c: f.get("option_fallback") for c, f in other.items() if f and f.get("option_fallback")}, {})

print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
