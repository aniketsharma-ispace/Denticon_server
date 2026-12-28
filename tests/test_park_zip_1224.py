"""
Park Place Dental (Sabrina ClientID 27): the 12/24 fill reports (Aetna, Cigna,
DD NJ, Toolkit, UCCI). User decisions 12/24, every Park Place carrier:

  * the Covered-column (C) rows fill from what the website states, as Willis /
    Affinity (12/23): Crowns Pay On, D2391 downgraded, D4346 / D4355 / D4910 /
    D9110 share rows, Ortho Payment Timing (only when D8080 is covered);
  * ortho amounts the website doesn't give are 0, as Smile;
  * rows naming several codes ("D7310,D7311,D7320,D7321", "D7953/D6104",
    "D7961/D7962") fill when the codes the website gives agree (Chord 12/23);
    Ortho Coverage = D8080's %;
  * Toolkit implants (D6057 / D6058): the frequency from the implants line
    ("once per tooth per five-year period" → 1X5Years), Park Place only;
  * DD RI: family deductible 3 x individual, a $0 deductible reads Met? Yes.

Synthetic data only (the shared exports the 12/07 Jefferson test builds, and
hand-written values).

Run:  python tests/test_park_zip_1224.py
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

RP = import_module("sabrina.park_dental.prefill")
TK = import_module("sabrina.park_dental.portals.delta_toolkit")
NJ = import_module("sabrina.park_dental.carriers.delta_dental_nj.portal")
CIGNA = import_module("sabrina.park_dental.carriers.cigna.portal")
SMILE_TK = import_module("sabrina.smile_partners.portals.delta_toolkit")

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
Q = RP.WEBSITE_QUESTION_NAMES


def fill(export, network="In"):
    r = RP.build_prefill(export, network)
    return ({f["name"]: f["value"] for f in r["fields"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]})


RESULTS = {c: fill(e, n) for c, (e, n) in EXPORTS.items()}

# ══════════════════════════════════════════════════════════════════════════════
print("── Grouped rows: filled when the website's codes agree (user 12/24, as Chord) ──")
cells = {g["code"]: g["value"] for g in RP._range_cells({
    "rng_d7310": "80%", "rng_d7311": "80%", "rng_d7320": "", "rng_d7321": "80%",   # D7320 not given
    "rng_d7953": "50%", "rng_d6104": "80%",                                         # differ
    "rng_d7961": "0", "rng_d7962": "0",                                             # Not Covered on both
})}
check("D7310 row: the codes given agree (80%), the one not given is passed over",
      cells.get("D7310,D7311,D7320,D7321"), "80%")
check("D7953/D6104: codes that differ leave the row blank", "D7953/D6104" in cells, False)
check("D7961/D7962: Not Covered on both → 0", cells.get("D7961/D7962"), "0")
check("no code given at all: no cell", RP._range_cells({}), [])
check("each grouped row is a row of the form, percentage only",
      {row: RP.FORM_GRID[row][1] for row in RP._RANGE_ROWS},
      {row: {"percentage"} for row in RP._RANGE_ROWS})
check("Ortho Coverage is a row of the form, percentage only", RP.FORM_GRID.get("OrthoCoverage"),
      ("Ortho Coverage", {"percentage"}))
check("Ortho Coverage = D8080's % (UCCI 50%, Toolkit 0)",
      {c: g.get(("OrthoCoverage", "percentage")) for c, (f, g, q) in RESULTS.items()
       if ("OrthoCoverage", "percentage") in g},
      {"delta_toolkit": "0", "ucci": "50%"})

# ══════════════════════════════════════════════════════════════════════════════
print("── Covered-column rows from what the website states (user 12/24) ──")


def answers(values, questions=(), grid=()):
    _f, _g, qs = RP._website_answers(values, [], list(grid), [dict(q) for q in questions])
    return {q["question"]: q["value"] for q in qs}


check("Crowns Pay On: \"paid upon Completion\" → Seat",
      answers({"q_major_paid_on": "Major services are paid upon Completion"}).get(Q["crowns_pay_on"]), "Seat")
check("Crowns Pay On: \"Prep Date\" → Prep",
      answers({"q_major_paid_on": "Prep Date"}).get(Q["crowns_pay_on"]), "Prep")
check("Crowns Pay On: a carrier's own \"Seat Date\" goes under Park Place's row as Seat",
      answers({}, [{"question": "crowns_pay_on", "value": "Seat Date", "level": "plan"}]).get(Q["crowns_pay_on"]),
      "Seat")
check("Crowns Pay On: nothing stated → blank", Q["crowns_pay_on"] in answers({}), False)
check("D2391 downgraded: the posterior-composite reading (No)",
      answers({"q_composites_downgraded": "No"}).get(Q["d2391_downgrade"]), "No")
check("D2391 downgraded: D2391's alternate benefit \"will apply\" → Yes",
      answers({"q_alt_d2391": "Alternate Benefit Provision ~ Will Apply"}).get(Q["d2391_downgrade"]), "Yes")
check("D2391 downgraded: listed with a % and no downgrade wording → No",
      answers({"q_alt_d2391": "Frequency: 1 per 24 months"},
              grid=[{"code": "D2391", "column": "percentage", "value": "80%"}]).get(Q["d2391_downgrade"]), "No")
shares = answers({"q_lim_d4910": "Similar Procedures: D1110, D1120",
                  "q_lim_d1110": "2 per calendar year. Similar Procedures: D1120, D4346, D4910",
                  "q_lim_d4346": "2 per calendar year",
                  "q_lim_d9110": "Frequency: none",
                  "q_lim_d0120": "Similar Procedures: D0120-D0180"})
check("D4910 Shares frequency with Prophy?: D4910's list names D1110 → Yes", shares.get(Q["d4910_share"]), "Yes")
check("D4346 Share Freq?: D1110's list names D4346 → Yes", shares.get(Q["d4346_share"]), "Yes")
check("D9110 share freq: D0120's list names its own range only, D9110 states none → blank",
      shares.get(Q["d9110_share"]), None)
check("D4355 Share Freq: no D4355 limitation → blank", shares.get(Q["d4355_share"]), None)
check("D4355 Share Freq: each names other codes, not each other → No",
      answers({"q_lim_d4355": "Similar Procedures: D4341", "q_lim_d1110": "Similar Procedures: D1120",
               "q_lim_d1120": "Similar Procedures: D1110"}).get(Q["d4355_share"]), "No")
covered = [{"code": "D8080", "column": "percentage", "value": "50%"}]
check("Ortho Payment Timing: stated and D8080 covered → filled",
      answers({"ortho_payment_timing": "Quarterly"}, grid=covered).get(Q["ortho_payment_timing"]), "Quarterly")
check("Ortho Payment Timing: D8080 Not Covered → blank",
      Q["ortho_payment_timing"] in answers({"ortho_payment_timing": "Quarterly"},
                                           grid=[{"code": "D8080", "column": "percentage", "value": "0"}]),
      False)
kept = RP._to_park([], [], [{"question": "OrthoPaymentTiming", "value": "Quarterly", "level": "plan",
                             "label": "Ortho Payment Timing"}])
check("_to_park keeps Ortho Payment Timing (the old no-options field branch no longer drops it)",
      [q["value"] for q in kept[2] if q["question"] == "OrthoPaymentTiming"], ["Quarterly"])
check("the shared exports: DD RI Crowns Pay On Seat + D2391 Yes, DD MO D2391 No (12/28), UCCI D2391 No + timing, MetLife timing",
      {c: {k: v for k, v in q.items() if k in Q.values()} for c, (f, g, q) in RESULTS.items()
       if any(k in Q.values() for k in q)},
      {"delta_dental_ri": {"CrownsPayOn": "Seat", "D2391CompositeFillingsdowngradedtoAmalgam": "Yes"},
       "delta_mo": {"D2391CompositeFillingsdowngradedtoAmalgam": "No"},
       "metlife": {"OrthoPaymentTiming": "Quarterly"},
       "ucci": {"OrthoPaymentTiming": "One Time", "D2391CompositeFillingsdowngradedtoAmalgam": "No"}})
check("D1351 Sealants · History: a grid cell of D1351 (Cigna / MetLife / UCCI NH)",
      {c: g.get(("D1351", "history")) for c, (f, g, q) in RESULTS.items() if ("D1351", "history") in g},
      {"cigna": "NH", "metlife": "NH", "ucci": "NH"})

# ══════════════════════════════════════════════════════════════════════════════
print("── Ortho amounts the website doesn't give: 0, as Smile (user 12/24) ──")
ORTHO = ("benefitsInfo.orthoDedAmount", "benefitsInfo.orthoDedMetAmount")
check("ortho deductible / met 0 on every carrier the export reads (Guardian: as Smile, blank)",
      {c: tuple(f.get(n) for n in ORTHO) for c, (f, g, q) in RESULTS.items()},
      {c: (("0", "0") if c != "guardian" else (None, None)) for c in RESULTS})
check("Cigna: ortho maximum / used / deductible / met 0 when absent",
      CIGNA._CIGNA_ZERO_WHEN_ABSENT, {"ortho_max", "ortho_max_paid", "ortho_ded", "ortho_ded_paid"})
nj = copy.deepcopy(EXPORTS["delta_dental_nj"][0])
nj["eligible_benefits"] = [{"category": "Unknown", "rows": [
    {"benefit_class": "Orthodontics", "plan_pays": "", "deductible": "", "waiting_period": "",
     "services_and_usage": "Not A Covered Benefit"}]}]
check("DD NJ: Eligible Benefits \"Orthodontics … Not A Covered Benefit\" is read",
      NJ._ortho_not_covered_benefit({"_raw_export": nj}), True)
check("DD NJ: ... an ortho maximum / used the website leaves blank reads 0.00",
      (NJ._portal_ortho_max({}, {"_raw_export": nj}), NJ._portal_ortho_used({}, {"_raw_export": nj})),
      ("0.00", "0.00"))
check("DD NJ: ... a maximum the website states is kept",
      NJ._portal_ortho_max({"ortho_max": "1500.00"}, {"_raw_export": nj}), "1500.00")
check("DD NJ: ortho not stated as Not Covered and no maximum: blank",
      NJ._portal_ortho_max({}, {"_raw_export": EXPORTS["delta_dental_nj"][0]}), None)
check("DD NJ: the export with ortho covered keeps its maximum (2000)",
      RESULTS["delta_dental_nj"][0].get("benefitsInfo.orthoMaximumAmount"), "2000")

# ══════════════════════════════════════════════════════════════════════════════
print("── Toolkit implants: the implants line's frequency, Park Place only (user 12/24) ──")
LINE = ["Implants and/or the restorations are payable once per tooth per five-year period."]
check("D6057 / D6058 read \"Implants and/or the restorations …\" → 1X5Years",
      {code: TK._derive_frequency(code, LINE)[0] for code in ("D6057", "D6058")},
      {"D6057": "1X5Years", "D6058": "1X5Years"})
check("Smile's Toolkit is unchanged (its 12/03 rule)",
      ("D6058" in SMILE_TK._FREQUENCY_PHRASES, "D6057" in SMILE_TK._FREQUENCY_PHRASES), (False, False))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD RI: family deductible 3 x individual, a $0 deductible is met (user 12/24) ──")


def ddri(rows):
    export = copy.deepcopy(EXPORTS["delta_dental_ri"][0])
    export["financials"]["deductibles"] = rows
    return fill(export)[0]


FAMILY = ("insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount", "benefitsInfo.familyDeductibleMet")
f = ddri([{"category": "Individual Deductible", "total": "$50.00", "used": "$0.00"}])
check("only an individual $50: family 150, met 0, Met? No", tuple(f.get(n) for n in FAMILY), ("150", "0", "No"))
f = ddri([{"category": "Individual Deductible", "total": "$0.00", "used": "$0.00"}])
check("a $0 individual deductible: Individual and Family Met? Yes",
      (f.get("benefitsInfo.individualDeductibleMet"), f.get("benefitsInfo.familyDeductibleMet")), ("Yes", "Yes"))
check("DD RI is a zero-is-met carrier", "delta_dental_ri" in RP.ZERO_IS_MET_CARRIERS, True)
check("Aetna / Cigna / UCCI are not (a $0 deductible stays the user's call)",
      [c for c in ("aetna", "cigna", "ucci", "guardian", "delta_dental_nj") if c in RP.ZERO_IS_MET_CARRIERS], [])

print()
if FAILED:
    print(f"{len(FAILED)} FAILED")
    sys.exit(1)
print("all passed")
