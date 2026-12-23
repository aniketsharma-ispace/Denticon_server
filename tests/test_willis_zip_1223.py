"""
Willis Dentistry (ClientID 24), fill reports of 12/23 (Aetna, Cigna, DD NJ,
DD RI, Toolkit, UCCI):

  * the Coverage-column (C) rows filled from what each carrier's website
    states (user 12/23: "All three from website"; Madhu's 12/15 build left
    them blank), as Pearl Street's 12/22 rows; a row the website doesn't
    state stays blank;
  * Ortho Coverage = D8080's %, D1110 : Min Age from a stated minimum age,
    Ortho - Age limit from "under the age of 19" / a minimum age only (NAL);
  * DD RI: family deductible 3 x individual, a $0 deductible met (user 12/23),
    unstated ortho amounts 0 (user 12/23: "0 like Smile");
  * DD NJ: Crowns Pay On from "paid upon Completion Date", Calendar / January
    from "Per Calendar Year" frequencies, prev-in-max only when stated;
  * Toolkit: D5130 / D6740 frequencies, Ortho Payment timing off D8080.

Synthetic data only (made-up portal wording, plus the shared exports the
12/07 Jefferson test builds).

Run:  python tests/test_willis_zip_1223.py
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

willis = import_module("sabrina.willis.prefill")

FAILED = []
MISSING = lambda *a, **k: "<missing>"


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


def helper(module, name):
    return getattr(module, name, MISSING)


_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]


def fill(export, network="In"):
    r = willis.build_prefill(export, network)
    return ({f["name"]: f["value"] for f in r["fields"]},
            {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]},
            r)


def answers(values, grid=()):
    """Run the engine's website-answers step on made-up readings."""
    run = getattr(willis, "_website_answers", None)
    if run is None:
        return {}, {}
    _f, g, q = run(dict(values), [], [dict(x) for x in grid], [])
    return ({(x["code"], x["column"]): x["value"] for x in g}, {x["question"]: x["value"] for x in q})


def pct(code, value):
    return {"code": code, "column": "percentage", "value": value}


PREV, CROWNS, D2740, D2391 = ("PreventativeIncludedinYearlymax?", "CrownsPayOn", "IsD2740Downgraded",
                              "D2391Downgrade")
D0120, D0140, XRAY, D4910 = ("D0120:Doessharefreqwithotherexams", "D0140:Doessharefreqwithotherexams",
                             "D0210andD0330sharesFreq?", "D1110orD4346sharefreqwithD4910?")
TEETH, TIMING, TOOTH = "D1351:Teethcovered", "OrthoPaymenttiming", "DoesMissingtoothClauseapply?"

# ══════════════════════════════════════════════════════════════════════════════
print("── Readings: teeth, minimum age, x-rays, ages ──")
teeth = helper(willis, "teeth_answer")
check("'on unrestored permanent molars' → Permanent Molars",
      teeth("For children under age 16, once every 36 months on unrestored permanent molars"), "Permanent Molars")
check("'All Teeth' → All Teeth", teeth("1 Per Tooth ~ Per 3 Years ~ All Teeth ~ Under 19 Years Of Age"), "All Teeth")
check("premolars only → Pre-Molars", teeth("Sealants on premolars"), "Pre-Molars")
check("bicuspids and molars (no such option) → blank",
      teeth("Sealants are payable for permanent bicuspids and first and second permanent molars"), None)
check("'Not covered under plan' → blank (no option)", teeth("Not covered under plan"), None)
min_age = helper(willis, "min_age")
check("'Age limitations: - From age 14' → 14", min_age(None, "Age limitations: - From age 14 | Similar"), "14")
check("a maximum age ('99', 'through age 13') is no minimum", (min_age("99"), min_age("Through age 13")), (None, None))
xray = helper(willis, "_xray_share")
check("D0210 'Frequency includes panoramic x-ray' → Yes", xray("Frequency includes panoramic x-ray -", ""), "Yes")
check("'Full mouth x-rays … or a panorex are payable once …' → Yes",
      xray("Full mouth x-rays (which include bitewing x-rays) or a panorex are payable once in any three year period.",
           None), "Yes")
check("separate limits → blank", xray("Once every 60 months", "Once every 36 months"), None)
row_age = helper(willis, "_row_age")
check("Ortho - Age limit: 'dependent children under the age of 19' → 19",
      row_age("dependent children under the age of 19"), "19")
check("Ortho - Age limit: 'Age 2 and Over' (a minimum only) → NAL", row_age("Age 2 and Over"), "NAL")
check("Ortho - Age limit: 99 → NAL, 26 → 26", (row_age("99"), row_age("26")), ("NAL", "26"))

# ══════════════════════════════════════════════════════════════════════════════
print("── The engine's website step ──")
g, q = answers({"q_major_paid_on": "Seat Date", "q_prev_in_max": "Yes", "q_missing_tooth": "No"})
check("paid on Seat → Crowns Pay On 'Seat Date'; prev in max; missing tooth",
      (q.get(CROWNS), q.get(PREV), q.get(TOOTH)), ("Seat Date", "Yes", "No"))
check("prep → 'Prep Date'", answers({"q_major_paid_on": "Prep Date"})[1].get(CROWNS), "Prep Date")
_, q = answers({"q_composites_downgraded": "No", "q_crowns_downgraded": "Yes"})
check("D2391 not downgraded → 'None' (the breakdown's option); D2740 downgraded → Yes",
      (q.get(D2391), q.get(D2740)), ("None", "Yes"))
_, q = answers({"q_alt_d2391": "* Yes", "q_alt_d2740": "No"}, [pct("D2391", "80%"), pct("D2740", "50%")])
check("from the codes' alternate benefit: D2391 Yes, D2740 No", (q.get(D2391), q.get(D2740)), ("Yes", "No"))
_, q = answers({"q_lim_d0120": "D0145,D0150,D0180", "q_lim_d0140": "D0160,D0170,D0461",
                "q_lim_d0150": "D0120,D0145,D0180"})
check("Aetna lists: D0120 names D0150 → Yes; D0140 names neither → No", (q.get(D0120), q.get(D0140)), ("Yes", "No"))
_, q = answers({"q_lim_d4910": "Benefit is limited to two of either D4910 or D4346 within a calendar year"})
check("D4910's limit names D4346 → D1110 or D4346 share freq with D4910 ? Yes", q.get(D4910), "Yes")
g, q = answers({"ortho_payment_timing": "Quarterly"}, [pct("D8080", "50%")])
check("Ortho Coverage = D8080's %; Ortho Payment timing with D8080 covered",
      (g.get(("OrthoCoverage", "percentage")), q.get(TIMING)), ("50%", "Quarterly"))
check("…no Ortho Payment timing when D8080 is Not Covered",
      answers({"ortho_payment_timing": "Quarterly"}, [pct("D8080", "0")])[1].get(TIMING), None)
check("D1110 : Min Age from 'From age 14'",
      answers({"q_lim_d1110": "Age limitations: - From age 14"})[0].get(("D1110:MinAge", "ageLimit")), "14")
check("nothing read → no row at all", answers({}), ({}, {}))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD RI (synthetic export) ──")


def _ri_proc(code, pct_, freq, source, alt="No", age="N/A", status="COVERED"):
    return {"procedure_code": code, "coverage_status": status, "coverage_percentage": pct_, "frequency": freq,
            "age_limit": age, "alternate_benefit": alt, "frequency_source": source, "history": []}


RI = {
    "ddri_data": True,
    "patient": {"name": "TEST PATIENT", "subscriber_name": "TEST PATIENT", "member_id": "0009990001",
                "dob": "01/02/1980", "relationship": "Subscriber"},
    "plan_details": {"employer_group": "TEST GROUP", "group_number": "1000 - 0100", "effective_date": "04/01/2026",
                     "network_status": "Delta Dental PPO Plus PremierTM", "major_services_paid_on": "Seat Date",
                     "calendar_year": "04/01/2026 - 03/31/2027", "posterior_composite_downgrade": "Yes",
                     "porcelain_posterior_downgrade": "No",
                     "orthodontic_age_limit": "dependent children under the age of 19"},
    "dependent_age_limit": "dependent children under the age of 19",
    "financials": {
        "maximums": [{"category": "Annual Maximum", "total": "$1,500.00", "used": "$200.00"},
                     {"category": "Elective Orthodontic Lifetime Maximum", "total": "Not Covered", "used": "N/A"}],
        "deductibles": [{"category": "Individual Deductible", "total": "$0.00", "used": "$0.00"}],
    },
    "benefit_categories": [{"category": "PREVENTIVE", "services": [
        {"procedure": "Sealants", "covered_at": "100%",
         "frequency_limitations": "For children under age 16, once every 36 months on unrestored permanent molars"}]}],
    "benefit_coverage": {"procedures": [
        _ri_proc("D0120", "100 %", "2X1Year", "Oral exam"),
        _ri_proc("D0140", "100 %", "2X1Year", "Oral exam"),
        _ri_proc("D0150", "100 %", "2X1Year", "Oral exam"),
        _ri_proc("D0210", "100 %", "1X36Months", "Complete x-ray series or panoramic film"),
        _ri_proc("D0330", "100 %", "1X36Months", "Complete x-ray series or panoramic film"),
        _ri_proc("D1110", "100 %", "2X1Year", "Cleaning"),
        _ri_proc("D4910", "50 %", "2X1Year", "Periodontal maintenance following active therapy"),
        _ri_proc("D1351", "100 %", "1X36Months", "Sealants", age="children under age 16"),
        _ri_proc("D2391", "80 %", "No Frequency", "Fillings", alt="* Yes"),
        _ri_proc("D2740", "50 %", "1X60Months", "Crowns", alt="No"),
        _ri_proc("D8080", "50 %", "N/A", "Orthodontics"),
    ]},
}
f, g, q, _ = fill(RI)
check("family deductible 3 x $0 individual → 0, met Yes; individual met Yes (user 12/23)",
      (f.get("insuranceDetails.familyDeductible"), f.get("benefitsInfo.familyDeductibleMet"),
       f.get("benefitsInfo.individualDeductibleMet")), ("0", "Yes", "Yes"))
check("ortho lifetime maximum 'Not Covered', used N/A → 0 / 0 (0 like Smile)",
      (f.get("benefitsInfo.orthoMaximumAmount"), f.get("benefitsInfo.orthoUsedAmount")), ("0", "0"))
check("Ortho - Age limit 19, Ortho Coverage 50%",
      (g.get(("Ortho-Agelimit", "ageLimit")), g.get(("OrthoCoverage", "percentage"))), ("19", "50%"))
check("exams on one benefit line → D0120 / D0140 share Yes; x-rays on one line → Yes",
      (q.get(D0120), q.get(D0140), q.get(XRAY)), ("Yes", "Yes", "Yes"))
check("D4910 on its own line → No (Riccobene / Pearl reading)", q.get(D4910), "No")
check("sealant line 'permanent molars' → Permanent Molars", q.get(TEETH), "Permanent Molars")
check("Crowns Pay On Seat Date; D2391 Yes; D2740 No", (q.get(CROWNS), q.get(D2391), q.get(D2740)),
      ("Seat Date", "Yes", "No"))
ri2 = copy.deepcopy(RI)
ri2["financials"]["deductibles"] = [{"category": "Individual Deductible", "total": "$50.00", "used": "$20.00"}]
f2 = fill(ri2)[0]
check("$50 individual, no family row → family 150, met No",
      (f2.get("insuranceDetails.familyDeductible"), f2.get("benefitsInfo.familyDeductibleMet")), ("150", "No"))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD NJ (synthetic export) ──")
nj = copy.deepcopy(EXPORTS["delta_dental_nj"][0])
nj["patient_info"] = {"subscriber_number": "900111", "date_of_birth": "Oct 13, 1986"}
_look = lambda code, freq, variations: {"code": code, "plan_pays": "100%", "coverage_type": "Covered",
                                         "frequency": freq, "treatment_history": "N/A", "variations": variations}
nj["procedure_lookup"] = [
    _look("D0120", "2x Per Calendar Year", ["Similar Procedures: - D0120-D0180, D9310"]),
    _look("D0140", "2x Per Calendar Year", ["Similar Procedures: - D0120-D0180, D9310"]),
    _look("D0210", "1x Per 60 Months", ["Similar Procedures: - D0210", "Frequency includes panoramic x-ray -"]),
    _look("D0330", "1x Per 60 Months", ["Similar Procedures: - D0330", "Frequency includes full mouth series FMX -"]),
    _look("D1110", "2x Per Calendar Year", ["Age limitations: - From age 14",
                                            "Similar Procedures: - D1110-D1120, D4346, D4910"]),
    {**_look("D2740", "1x Per 5 Years", ["Age limitations: - From age 12", "This Service paid upon Completion Date -"]),
     "plan_pays": "50%"},
]
f, g, q, _ = fill(nj, "")
check("Crowns Pay On: 'paid upon Completion Date' → Seat Date", q.get(CROWNS), "Seat Date")
check("no service year, 'Per Calendar Year' frequencies → Calendar, January",
      (f.get("insuranceDetails.calendarorfiscal"), f.get("insuranceDetails.planMonth")), ("Calendar", "January"))
check("D1110 : Min Age 14", g.get(("D1110:MinAge", "ageLimit")), "14")
check("Similar Procedures D0120-D0180 → D0120 / D0140 share Yes; FMX / pano → Yes; D1110 names D4910 → Yes",
      (q.get(D0120), q.get(D0140), q.get(XRAY), q.get(D4910)), ("Yes", "Yes", "Yes", "Yes"))
check("missing tooth from the plan note (No); no prev-in-max default Yes", (q.get(TOOTH), q.get(PREV)), ("No", None))
nj2 = copy.deepcopy(nj)
nj2["procedure_lookup"][0]["frequency"] = "2x Per Benefit Year"
check("a 'Per Benefit Year' frequency too → no Calendar guess",
      fill(nj2, "")[0].get("insuranceDetails.calendarorfiscal"), None)

# ══════════════════════════════════════════════════════════════════════════════
print("── Carrier readings ──")
aetna_q = helper(import_module("sabrina.willis.carriers.aetna.prefill"), "_website_questions_1223")
check("Aetna: D4910 / D1110 / D4346 covered, no list names D4910 → No",
      aetna_q({"d4910": "80%", "d1110": "100%", "d4346": "100%", "q_lim_d1110": "D1120,D4346",
               "q_lim_d4346": "D1110,D1120", "q_lim_d4910": ""}),
      [{"question": "d4910_share", "value": "No", "level": "plan",
        "source": "shares_frequency_with (D4910 / D1110 / D4346)"}])
check("Aetna: D4910 not covered → nothing", aetna_q({"d4910": "0%", "d1110": "100%", "d4346": "100%"}), [])
tk = import_module("sabrina.willis.carriers.delta_toolkit.prefill")
tk_q = helper(tk, "_website_questions_1223")
_hist = lambda d4910, d1110: {"coverages": {"procedure_code_search": {"results": [
    {"procedureCode": "D4910", "utilization_history": d4910}, {"procedureCode": "D1110", "utilization_history": d1110}]}}}
_tk = tk_q(_hist(["09/29/2026"], ["09/29/2026"]))
check("Toolkit: D4910's history = D1110's → share Yes",
      [x["value"] for x in _tk] if isinstance(_tk, list) else _tk, ["Yes"])
check("Toolkit: no D4910 history → nothing", tk_q(_hist([], ["09/29/2026"])), [])
timing = [x for x in tk.form_only({}, {"_raw": {"ortho_information": {"orthoPaymentSchedule": {
    "paymentFrequencyType": {"value": "Quarterly"}}}}, "d8080": "50%"}) if x.get("question") == "OrthoPaymentTiming"]
check("Toolkit: Ortho Payment timing off D8080 50% (Willis reads no ortho_coverage)",
      [x["value"] for x in timing], ["Quarterly"])
phrase = helper(import_module("sabrina.willis.portals.delta_toolkit"), "_phrase_applies")
check("Toolkit: dentures / bridgework sentences are D5130's / D6740's",
      (phrase("D5130", "Full and partial dentures are limited to once in a five year period."),
       phrase("D6740", "Bridgework is limited to once in a five year period.")), (True, True))

# ══════════════════════════════════════════════════════════════════════════════
print("── Whole fills (shared synthetic exports) ──")
_, g, q, r = fill(*EXPORTS["ucci"])
check("UCCI: D0120 shares, teeth, D2391 'None', timing",
      (q.get(D0120), q.get(TEETH), q.get(D2391), q.get(TIMING)), ("Yes", "Permanent Molars", "None", "One Time"))
check("every website row carries labels to find it by", all(x.get("form_labels") for x in r["questions"]), True)
check("no website row the website doesn't state (D0140 same day, perio billing, bruxism never sent)",
      {x["question"] for res in (willis.build_prefill(*EXPORTS[c]) for c in EXPORTS) for x in res["questions"]}
      & {"D0140:Allowssamedaytreatmentwithanyothercodes?", "Howlongcoulditbebilledafterperiomaintenance?",
         "D9944:OnlyBruxism"}, set())

print()
if FAILED:
    print(f"{len(FAILED)} FAILED")
    sys.exit(1)
print("all passed")
