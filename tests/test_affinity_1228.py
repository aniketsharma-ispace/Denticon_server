"""
Affinity Dental (ClientID 7): the 12/28 "coverage less than 80" reports.

  * The ortho tab's "Dependent Age Limit?" (CDQD774) goes out by its name
    only. By its label it matched GENERAL BREAKDOWN's "Dependent Age Limit"
    row (BOT-CDQ-005): its NAL landed there and the plan's 26 was then "kept
    as entered" (DD RI Emma Suneby, DD MO Caroline Ho).
  * DD MO: the crown / bridge downgrade rows read No when every one of the
    row's codes the website lists has a % above 0 and no limitation wording
    (DD MO prints a downgrade there when there is one, as D2391's "Covered as
    amalgam on molars."). Any wording, no code listed, or a code the plan
    doesn't cover (as Smile's DD MO reading): blank.

Synthetic data only, plus the shared exports the 12/07 Jefferson test builds.

Run:  python tests/test_affinity_1228.py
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

aff = import_module("sabrina.affinity.prefill")
mo = import_module("sabrina.affinity.carriers.delta_mo.prefill")

FAILED = []
CROWN, BRIDGE = aff.CROWN_DOWNGRADE_ROW, aff.BRIDGE_DOWNGRADE_ROW


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


def row(code, pct=50, limits=None, listed=True, column="benefit_pct"):
    return {"code": code, "listed": listed, column: pct, "frequency": "1 every 60 Months",
            "other_limitations": limits}


def downgrades(levels, nested=False):
    raw = {"portal_data": {"coverage_levels": levels}} if nested else {"coverage_levels": levels}
    fn = getattr(mo, "_downgrade_rows_1228", None)
    if fn is None:
        return "<missing>"
    return {g["code"]: g["value"] for g in fn({"_raw": raw}) if g["column"] == "covered"}


CROWN_CODES = ("D2740", "D2752")
BRIDGE_CODES = ("D6740", "D6752", "D6242", "D6245")

# ══════════════════════════════════════════════════════════════════════════════
print("── DD MO crown / bridge downgrade rows ──")
check("all listed at 50%, no wording → both rows No",
      downgrades([row(c) for c in CROWN_CODES + BRIDGE_CODES]), {CROWN: "No", BRIDGE: "No"})
check("only some of the row's codes listed (D2740, D6740) → still No",
      downgrades([row("D2740"), row("D6740")]), {CROWN: "No", BRIDGE: "No"})
check("D2752 with alternate-benefit wording → crown row blank, bridge row still No",
      downgrades([row("D2740"), row("D2752", limits="Alternate benefit of a metal crown on molars."),
                  *[row(c) for c in BRIDGE_CODES]]), {BRIDGE: "No"})
check("D6245 with any wording → bridge row blank",
      downgrades([*[row(c) for c in CROWN_CODES], row("D6245", limits="Covered as D6240 on molars.")]),
      {CROWN: "No"})
check("Not Covered (0%) → blank: nothing to downgrade (as Smile's DD MO reading)",
      downgrades([row("D2740", pct=0), row("D2752", pct=0)]), {})
check("one of the row's codes Not Covered → that row blank",
      downgrades([row("D2740"), row("D2752", pct="0%"), *[row(c) for c in BRIDGE_CODES]]), {BRIDGE: "No"})
check("a '%' string reads the same as a number",
      downgrades([row("D2740", pct="50%"), row("D2752", pct="50 %")]), {CROWN: "No"})
check("codes the website doesn't list → blank",
      downgrades([row(c, listed=False) for c in CROWN_CODES + BRIDGE_CODES]), {})
check("listed without any % → blank",
      downgrades([row("D2740", pct=None), row("D6740", pct="")]), {})
check("older three-column export (ppo_pct) reads the same",
      downgrades([row(c, column="ppo_pct") for c in CROWN_CODES + BRIDGE_CODES]), {CROWN: "No", BRIDGE: "No"})
check("coverage_levels under portal_data reads the same",
      downgrades([row("D2740"), row("D6740")], nested=True), {CROWN: "No", BRIDGE: "No"})
check("no coverage_levels at all → nothing",
      downgrades([]), {})

# ══════════════════════════════════════════════════════════════════════════════
print("── Whole fill on the shared exports ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
res = {c: aff.build_prefill(e, n) for c, (e, n) in EXPORTS.items()}

check("CDQD774 (ortho Dependent Age Limit?) has no row label on any carrier",
      {c: g.get("form_labels") for c, r in res.items() for g in r["grid"]
       if g["code"] == "CDQD774" and g.get("form_labels")}, {})
check("CDQD774 still sent wherever it was (by name)",
      sorted(c for c, r in res.items() if any(g["code"] == "CDQD774" for g in r["grid"])) != [], True)
check("GENERAL BREAKDOWN Dependent Age Limit (BOT-CDQ-005) keeps its row label",
      {g.get("form_labels") and g["form_labels"][0] for r in res.values() for g in r["grid"]
       if g["code"] == "BOT-CDQ-005"} <= {"Dependent Age Limit*"}, True)
mo_grid = {(g["code"], g["column"]): g["value"] for g in res["delta_mo"]["grid"]}
check("DD MO shared export: crown / bridge downgrade rows answered (blank before 12/28)",
      (mo_grid.get((CROWN, "covered")), mo_grid.get((BRIDGE, "covered"))) != (None, None), True)
other = {c: [(g["code"], g["value"]) for g in r["grid"] if g["code"] in (CROWN, BRIDGE)
             and g["column"] == "covered" and "coverage_levels" in str(g.get("source"))]
         for c, r in res.items() if c != "delta_mo"}
check("the DD MO reading stays on DD MO", {c: v for c, v in other.items() if v}, {})

print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
