"""
Marquee Dental (ClientID 12): the "coverage less than 80" fill reports (Aetna and
DD MO, 12/21). User decisions 12/22:

  * ortho amounts the website doesn't give are 0, as on Smile, every carrier:
    LIFETIME MAXIMUM $, ORTHO USED AMOUNT, ORTHODONTICS DED AMOUNT $ and
    ORTHO DED MET AMOUNT ("0 like Smile");
  * every yes/no (C) question and Covered column stays blank ("Keep blank",
    Madhu 12/15). Aetna's Missing Tooth (Madhu 12/21) is the one exception.

Cigna's class "4,7" ortho record (Smile BPO 12/09) is read as the plan's ortho
maximum, so the 0 never replaces a real amount.

Synthetic exports only (the shared set the 12/07 Jefferson test builds).

Run:  python tests/test_marquee_cov80_1222.py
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

marquee = import_module("sabrina.marquee.prefill")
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

ORTHO = ("benefitsInfo.orthoMaximumAmount", "benefitsInfo.orthoUsedAmount",
         "benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount")


def ortho(engine, export, network):
    r = engine.build_prefill(export, network)
    f = {x["name"]: x["value"] for x in r["fields"]}
    return {name.split(".")[1]: f.get(name) for name in ORTHO}, r


print("── Ortho amounts: Marquee = Smile on every carrier (user 12/22) ──")
for carrier, (export, network) in EXPORTS.items():
    got, _ = ortho(marquee, export, network)
    want, _ = ortho(smile, export, network)
    check(f"{carrier}: ortho max / used / deductible / met as Smile's {want}", got, want)

print("── The two reports' shapes ──")
# Aetna 12/21: D8080 / D8090 "Not Covered", no Orthodontics maximum row.
aetna = copy.deepcopy(EXPORTS["aetna"][0])
for net in ("in_network", "out_of_network"):
    block = aetna.get(net) or {}
    block["maximums"] = [m for m in block.get("maximums") or [] if "ortho" not in str(m.get("type") or "").lower()]
    rows = block.get("service_level_benefits") or []
    rows[:] = [r for r in rows if r.get("procedure_code") not in ("D8080", "D8090")]
    rows += [{"procedure_code": c, "percentage_copay": "", "frequency": "N/A", "history": "N/A",
              "age_limit": "N/A", "shares_frequency_with": "", "message": "Not Covered", "source": "in"}
             for c in ("D8080", "D8090")]
got, r = ortho(marquee, aetna, "In")
check("Aetna, ortho Not Covered and no ortho maximum: all four 0",
      got, {"orthoMaximumAmount": "0", "orthoUsedAmount": "0", "orthoDedAmount": "0", "orthoDedMetAmount": "0"})
check("Aetna: no yes/no question but Missing Tooth (user 12/22: keep blank)",
      sorted(q["question"] for q in r["questions"] if q["question"] != "BOT-CDQ-007"), [])
check("Aetna: ORTHO MAXIMUM COVERED still not sent (a C question on Marquee)",
      any(f["name"] == "benefitsInfo.orthoMaximumCovered" for f in r["fields"]), False)

print("── Cigna: a class \"4,7\" record is the ortho maximum, not 0 ──")
cigna = copy.deepcopy(EXPORTS["cigna"][0])
cigna["financials"]["maximum_records"].append(
    {"desc": "Individual Lifetime Maximum", "amount": "$1,500.00", "met": "$300.00", "remaining": "$1,200.00",
     "covers": "IND", "networkId": "P0010", "networkName": "TOTAL", "classCode": "4,7",
     "classDesc": "Orthodontics,Class 7"})
got, _ = ortho(marquee, cigna, EXPORTS["cigna"][1])
want, _ = ortho(smile, cigna, EXPORTS["cigna"][1])
check("Cigna 4,7: Marquee reads Smile's maximum and used", got, want)
check("Cigna 4,7: the maximum is 1500, not 0", got["orthoMaximumAmount"], "1500")

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
