"""
Riccobene Brush and Floss (ClientID 17), Fill Form fill reports of 12/15
(Cigna, DD MO, Toolkit, DD RI, DD NJ): fields left blank though the export
states them. Synthetic exports only (no patient data).

  * engine: "No Age Limit" (the form refused NAL), "Not Covered" ages, NH on
    covered codes only, Family Prev / Diag = individual, Deductible Yearly,
    If Yes Covered as Major, D8090 covered column, Pre-Molars from sealant text;
  * Toolkit: "50%" read as covered (the $/%, Subscriber age, Pre-Molars and
    share answers were all skipped), relation, Day, plan name, shares;
  * DD RI: relation, Day, Pre-Molars, shares by benefit line, ortho age 99
    only with ORTHODONTICS benefits;
  * DD NJ: relation from the stated relationship, POLICY NUMBER, Pre-Molars,
    D2391, ortho deductible 0 ("Deductible: No"), Seat from "Completion
    Date", D0140/D0160 and D0210/D0330 from the "Similar procedures" lists;
  * Cigna: Day, shares from procedure groups;
  * DD MO: Day, plan name, $/%, No Frequency, D0140 history, Pre-Molars,
    Subscriber age.

Run:  python tests/test_riccobene_1215.py
"""

import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

import sabrina.riccobene.prefill as RP                                          # noqa: E402
from sabrina.riccobene.carriers.cigna import prefill as CIGNA                   # noqa: E402
from sabrina.riccobene.carriers.delta_dental_nj import portal as NJ_PORTAL      # noqa: E402
from sabrina.riccobene.carriers.delta_dental_nj import prefill as NJ            # noqa: E402
from sabrina.riccobene.carriers.delta_dental_nj import rules as NJ_RULES        # noqa: E402
from sabrina.riccobene.carriers.delta_dental_ri import portal as RI_PORTAL      # noqa: E402
from sabrina.riccobene.carriers.delta_dental_ri import prefill as RI            # noqa: E402
from sabrina.riccobene.carriers.delta_mo import prefill as MO                   # noqa: E402
from sabrina.riccobene.carriers.delta_toolkit import prefill as TK              # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


def fields(items):
    return {x["name"]: x["value"] for x in items if "name" in x}


def questions(items):
    return {x["question"]: x["value"] for x in items if "question" in x}


def cells(items):
    return {(x["code"], x["column"]): x["value"] for x in items if "code" in x}


Q = RP.GRID_QUESTIONS

# ══════════════════════════════════════════════════════════════════════════════
print("── ENGINE ──")
check("Subscriber / Dependent age: 99, 999, NAL, none → the form's 'No Age Limit'; a stated age as it is",
      [RP._row_age(v) for v in ("99", "999", "NAL", "No age limit", "25")],
      ["No Age Limit", "No Age Limit", "No Age Limit", "No Age Limit", "25"])

SPEC = [
    {"key": "d1208", "label": "D1208", "section": "Coverage by CDT Code", "portal": ("code", "D1208")},
    {"key": "d1208__age", "label": "D1208 · Age Limit", "section": "Coverage by CDT Code",
     "portal": ("codefield", "age_limit", "D1208"), "row_key": "d1208", "aspect": "age"},
    {"key": "d0330", "label": "D0330", "section": "Coverage by CDT Code", "portal": ("code", "D0330")},
    {"key": "d0330__hist", "label": "D0330 · History", "section": "Coverage by CDT Code",
     "portal": ("codefield", "late_date_of_service", "D0330"), "row_key": "d0330", "aspect": "hist"},
    {"key": "d9310", "label": "D9310", "section": "Coverage by CDT Code", "portal": ("code", "D9310")},
    {"key": "d9310__hist", "label": "D9310 · History", "section": "Coverage by CDT Code",
     "portal": ("codefield", "late_date_of_service", "D9310"), "row_key": "d9310", "aspect": "hist"},
]
BY_KEY = {f["key"]: f for f in SPEC}
GRID = [
    {"code": "D1208", "column": "frequency", "value": "NC"},
    {"code": "D1208", "column": "ageLimit", "value": "16"},
    {"code": "D0330", "column": "frequency", "value": "1X3Years"},
    {"code": "D9310", "column": "frequency", "value": "NC"},
]
check("Not Covered code → Age Limit 'Not Covered', replacing the age printed (DD NJ: '0' stayed blank)",
      {(g["code"], g["column"]): g["value"] for g in RP._not_covered_ages(SPEC, BY_KEY, GRID)
       if g["column"] == "ageLimit"}, {("D1208", "ageLimit"): "Not Covered"})
check("NH on a covered code with no visit (D0330), none on a Not Covered one (D9310)",
      sorted((g["code"], g["value"]) for g in RP._no_history(SPEC, BY_KEY, GRID)), [("D0330", "NH")])

fam = RP._family_mirrors([
    {"name": "insuranceDetails.individualDeductibleAppliesPrev", "value": "No", "source": "ded_prev"},
    {"name": "insuranceDetails.individualDeductibleAppliesDiag", "value": "No", "source": "ded_diag"},
    {"name": "insuranceDetails.familyDeductibleAppliesDiag", "value": "Yes", "source": "carrier"},
])
check("Family Prev / Diag = the individual answer; a carrier's own family answer kept",
      (fields(fam).get("insuranceDetails.familyDeductibleAppliesPrev"),
       fields(fam).get("insuranceDetails.familyDeductibleAppliesDiag")), ("No", "Yes"))

check("Pre-Molars: bicuspids / premolars → Yes, molars only → No, Not Covered → No, nothing said → None",
      [RP.premolar_answer(t, c) for t, c in (
          ("on unrestored permanent bicuspids and molars", True),
          ("first and second permanent molars for age 15 and under", True),
          ("pre-molars and molars", True), ("anything", False), ("", True))],
      ["Yes", "No", "Yes", "No", None])

plan_fields = [{"name": "insuranceDetails.calendarorfiscal", "value": "Calendar"}]
pq = RP._plan_questions({"indiv_ded": "50", "pct_basic": "80%", "pct_major": "50%"}, plan_fields,
                        [{"code": "D4260", "column": "percentage", "value": "80%"}], [])
check("Deductible above $0 on a plan year → Yearly; D4260 at Basic (not Major) → If Yes Covered as Major No",
      (questions(pq).get(Q["ded_lifetime_yearly"]), questions(pq).get(Q["covered_as_major"])), ("Yearly", "No"))
pq = RP._plan_questions({"indiv_ded": "0", "pct_basic": "80%", "pct_major": "80%"}, plan_fields,
                        [{"code": "D4260", "column": "percentage", "value": "80%"}], [])
check("$0 deductible → no Yearly; Basic = Major → Covered as Major left blank", questions(pq), {})


def adult(pct, **ages):
    grid = [{"code": "D8090", "column": "percentage", "value": pct}]
    grid += [{"code": f"{k}AgeLimit?", "column": "ageLimit", "value": v} for k, v in ages.items()]
    return cells(RP._adult_ortho(grid)).get(("D8090", "covered"))


check("D8090 covered column: 50% → Yes; Subscriber 'Not Covered' / Dependent 18 → No; 25 → Yes; 0 → No",
      [adult("50%"), adult("50%", Subscriber="Not Covered"), adult("50%", Dependent="18"),
       adult("50%", Dependent="25"), adult("0")], ["Yes", "No", "No", "Yes", "No"])
check("POLICY NUMBER / INS PLAN NAME / $/% found by their labels",
      [RP.FIELD_LABELS.get(n) for n in (RP.POLICY_NUMBER_FIELD, "insuranceDetails.planName", RP.ORTHO_MAX_UNIT_FIELD)],
      [["POLICY NUMBER*"], ["INS PLAN NAME*"], ["$/%"]])

# ══════════════════════════════════════════════════════════════════════════════
print("── TOOLKIT ──")
check("covered: '50%' / '100%' → True (the module's _num refuses '%'), 0% / Not Covered → False, blank → None",
      [TK._covered({"x": v}, "x") for v in ("50%", "100%", "0%", "Not Covered", "")],
      [True, True, False, False, None])


def tk_result(code, *limits):
    return {"procedureCode": code, "applicable_limitations": list(limits)}


EXAMS = "Oral examinations (D0120, D0140, D0150, D0160) are payable twice per calendar year."
TK_RAW = {
    "member_details": {"selectedMember": {"relationship": "Spouse"}},
    "maximums_and_deductibles": {"rows": [
        {"type": "maximum", "category": "Orthodontic", "from": "03/01/2020", "isLifetime": "true"},
        {"type": "maximum", "category": "General", "from": "01/01/2026"}]},
    "more_information": {"client_benefit_information": {"display_fields": {"product": "Test PPO Plan"}}},
    "selected_network": "PPO",
    "ortho_information": {
        "orthoPaymentSchedule": {"initialPayType": {"value": "Percentage"}},
        "orthoAgeLimitConfig": [{"networks": ["Premier"], "subscriberMaxAge": 19},
                                {"networks": ["PPO"], "subscriberMaxAge": 26}]},
    "coverages": {"procedure_code_search": {"results": [
        tk_result("D1351", "Sealants are payable for first and second permanent molars for age 15 and under."),
        tk_result("D0140", EXAMS), tk_result("D0160", EXAMS),
        tk_result("D0210", "Full mouth x-rays or a panorex are payable once in any three year period."),
        tk_result("D0330", "Full mouth x-rays or a panorex are payable once in any three year period."),
        tk_result("D1110", "Prophylaxes (cleanings) are payable twice per calendar year."),
        tk_result("D4910", "Periodontal prophylaxes are payable twice per calendar year."),
    ]}},
}
TK_VALUES = {"ortho_coverage": "50%", "d1351": "100%", "d0140": "100%", "d1110": "100%", "d4910": "80%"}
tk = TK._fill_report_1215(TK_RAW, TK_VALUES)
check("Toolkit fields: relation, Day (general maximum, not the ortho one), plan name, $/% from initialPayType",
      fields(tk), {"demographic.relationToInsured": "Spouse", "insuranceDetails.planDay": "1",
                   "insuranceDetails.planName": "Test PPO Plan", RP.ORTHO_MAX_UNIT_FIELD: "%"})
check("Toolkit questions: Pre-Molars No (molars only), D0140/D0160 Yes, D0210/D0330 Yes, D4910/D1110 No",
      questions(tk), {Q["pre_molars_covered"]: "No", Q["d0140_d0160_share_freq"]: "Yes",
                      Q["d0210_d0330_share_freq"]: "Yes", Q["d4910_d1110_share_freq"]: "No"})
check("Toolkit Subscriber Age Limit?: the network's subscriberMaxAge less one (26 → 25)",
      cells(tk), {("SubscriberAgeLimit?", "ageLimit"): "25"})
def tk_sub_age(top):
    raw = {**TK_RAW, "ortho_information": {**TK_RAW["ortho_information"],
                                           "orthoAgeLimitConfig": [{"networks": ["PPO"], "subscriberMaxAge": top}]}}
    return cells(TK._fill_report_1215(raw, TK_VALUES)).get(("SubscriberAgeLimit?", "ageLimit"))


check("Toolkit Subscriber age on Riccobene's form: 99 → No Age Limit (Jefferson: 98), 0 → Not Covered, 19 → 18",
      [tk_sub_age(t) for t in (99, 0, 19)], ["No Age Limit", "Not Covered", "18"])
tk = TK._fill_report_1215(TK_RAW, {**TK_VALUES, "ortho_coverage": "Not Covered"})
check("Toolkit ortho Not Covered → no $/% and no Subscriber age",
      (fields(tk).get(RP.ORTHO_MAX_UNIT_FIELD), cells(tk)), (None, {}))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD RI ──")


def ri_proc(code, pct="100 %", source=None, details=None, status="COVERED"):
    p = {"procedure_code": code, "coverage_status": status, "coverage_percentage": pct}
    if source:
        p["frequency_source"] = source
    if details:
        p["frequency_details"] = details
    return p


RI_VIEW = {
    "patient": {"relationship": "Dependent"},
    "plan_details": {"calendar_year": "01/01/2026 - 12/31/2026"},
    "_raw_export": {"benefit_coverage": {"procedures": [
        ri_proc("D1351", details="For children under age 16, once every 24 months on unrestored "
                                 "permanent bicuspids and molars", source="Sealants"),
        ri_proc("D0210", source="Complete x-ray series or panoramic film"),
        ri_proc("D0330", source="Complete x-ray series or panoramic film"),
        ri_proc("D1110", source="Cleaning"),
        ri_proc("D4910", source="Periodontal maintenance following active therapy"),
        ri_proc("D0140", source="Oral exam"),
        ri_proc("D0160"),                                   # no benefit line
    ]}},
}
ri = RI._fill_report_1215(RI_VIEW, {})
check("DD RI fields: relation Dependent, Day from the benefit year",
      fields(ri), {"demographic.relationToInsured": "Dependent", "insuranceDetails.planDay": "1"})
check("DD RI questions: Pre-Molars Yes (bicuspids), D0210/D0330 Yes (one line), D4910/D1110 No (two lines); "
      "D0140/D0160 not answered (D0160 states no line)",
      questions(ri), {Q["pre_molars_covered"]: "Yes", Q["d0210_d0330_share_freq"]: "Yes",
                      Q["d4910_d1110_share_freq"]: "No"})
check("DD RI share: a code not paid settles nothing",
      RI._shares_line({"D0210": ri_proc("D0210", source="X"),
                       "D0330": ri_proc("D0330", pct="N/A", source="X", status="NOT COVERED")}, "D0210", "D0330"),
      None)
check("DD RI relation: Spouse / Self",
      [fields(RI._fill_report_1215({"patient": {"relationship": r}, "_raw_export": {}}, {}))
       .get("demographic.relationToInsured") for r in ("Spouse", "Subscriber")], ["Spouse", "Self"])


def ri_export(age, ortho_category=True):
    export = {"ddri_data": True, "patient": {}, "plan_details": {"orthodontic_age_limit": age},
              "financials": {}, "benefit_coverage": {"procedures": []}, "benefit_categories": []}
    if ortho_category:
        export["benefit_categories"].append({"category": "ORTHODONTICS", "services": [
            {"procedure": "Elective braces", "covered_at": "50%",
             "frequency_limitations": "For all covered members."}]})
    return export


check("DD RI ortho age 99: kept with ORTHODONTICS benefits listed ('For all covered members'), "
      "unknown without them; a real age as stated",
      [RI_PORTAL._field_value({"portal": "_ortho_age"}, ri_export(a, c))
       for a, c in (("99", True), ("99", False), ("19", True))], ["99", None, "19"])

# ══════════════════════════════════════════════════════════════════════════════
print("── DD NJ ──")
check("NJ relation: only as stated (Spouse / Child → Dependent / Subscriber → Self / blank → none)",
      [NJ._relation_to_insured(v) for v in ("Spouse", "Child", "Subscriber", "")],
      ["Spouse", "Dependent", "Self", None])
nj = NJ.form_only({}, {"_raw": {"patient_info": {"relationship": "Spouse", "subscriber_number": "0000000001"}}})
check("NJ form: Relation Spouse (not Self by the old name match), POLICY NUMBER = subscriber number",
      {k: v for k, v in fields(nj).items() if k in ("demographic.relationToInsured", RP.POLICY_NUMBER_FIELD)},
      {"demographic.relationToInsured": "Spouse", RP.POLICY_NUMBER_FIELD: "0000000001"})


def nj_proc(code, level, alternate=False, limitation=""):
    return {"procedure_code": code, "benefit_level": level, "alternate_benefit": alternate,
            "limitation": limitation}


def nj_view(*procs):
    return {"benefit_coverage": {"procedures": list(procs)}}


nj = NJ._fill_report_1215(nj_view(nj_proc("D1351", "Not Covered", limitation="Not covered under plan"),
                                  nj_proc("D2391", "80%"), nj_proc("D2160", "80%")), {})
check("NJ: sealants Not Covered → Pre-Molars No; amalgam and composite each paid → D2391 No",
      questions(nj), {Q["pre_molars_covered"]: "No", Q["posterior_composite_downgrade"]: "No"})
check("NJ: an alternate benefit on D2391 → Yes; D2391 not looked up → not answered",
      [questions(NJ._fill_report_1215(nj_view(*p), {})).get(Q["posterior_composite_downgrade"]) for p in (
          (nj_proc("D2391", "80%", alternate=True), nj_proc("D2160", "80%")), (nj_proc("D2160", "80%"),))],
      ["Yes", None])


def nj_meta(*rows):
    return {"_nj_meta": {"eligible_benefit_rows": list(rows)}}


ortho_row = {"benefit_class": "Orthodontics", "plan_pays": "50%", "deductible": "No"}
check("NJ ortho deductible: Orthodontics row 'Deductible: No' and paid → 0.00 / 0.00; 'Yes' or no row → nothing",
      [NJ_PORTAL._general_ortho_deductible(nj_meta(r)) for r in (
          ortho_row, {**ortho_row, "deductible": "Yes"}, {"benefit_class": "Amalgam"})],
      [("0.00", "0.00"), None, None])
check("NJ Seat: 'paid upon Completion Date' / 'based on the completion date' → Seat Date; prep → Prep Date",
      [NJ_PORTAL._stated_paid_on({"_raw_export": r}) for r in (
          {"procedure_lookup": [{"code": "D2740", "variations": ["This Service paid upon Completion Date -"]}]},
          {"procedure_notes": ["the plan will make a benefit determination based on the completion date of service."]},
          {"procedure_lookup": [{"code": "D2750", "variations": ["paid upon preparation date"]}]},
          {"procedure_notes": ["nothing"]})],
      ["Seat Date", "Seat Date", "Prep Date", None])
lists = nj_meta({"services_and_usage": "Similar procedures performed impact frequency limitations - D0210,D0330"},
                {"services_and_usage": "Similar procedures performed impact frequency limitations - "
                                       "D0120,D0130,D0140,D0145,D0150,D0160,D0170,D0180,D9310,D9450"})
check("NJ shares: D0210/D0330 and D0140/D0160 named in one list → Yes",
      [NJ_RULES._nj_shares_frequency(lists, lambda c: True, a, b) for a, b in (("D0210", "D0330"), ("D0140", "D0160"))],
      ["Yes", "Yes"])
check("NJ spec: D0140/D0160 and D0210/D0330 read by the share readers",
      {f["key"]: f["portal"] for f in __import__("sabrina.riccobene.carriers.delta_dental_nj.spec",
                                                  fromlist=["_SPEC"])._SPEC
       if f["key"] in ("d0140_d0160_share_freq", "d0210_d0330_share_freq")},
      {"d0140_d0160_share_freq": "_shares_d0140_d0160", "d0210_d0330_share_freq": "_shares_d0210_d0330"})

# ══════════════════════════════════════════════════════════════════════════════
print("── CIGNA ──")


def cigna_result(code, group=None):
    details = {"class_code": "1"}
    if group is not None:
        details["procedure_group"] = group
    return {"procedure_code": code, "api_details": details}


CIGNA_RAW = {"plan_details": {"plan_renews": "Every Calendar Year"}, "procedures": {"results": [
    cigna_result("D0140", ["D0150", "D0140", "D0120"]), cigna_result("D0160"),
    cigna_result("D0210", ["D0330", "D0210"]), cigna_result("D0330", ["D0330", "D0210"]),
    cigna_result("D1110"), cigna_result("D4910")]}}
cg = CIGNA._fill_report_1215(CIGNA_RAW, {})
check("Cigna: Every Calendar Year → Day 1", fields(cg), {"insuranceDetails.planDay": "1"})
check("Cigna shares: D0210/D0330 one group → Yes; D0160 / D1110 / D4910 outside the other's group → No",
      questions(cg), {Q["d0210_d0330_share_freq"]: "Yes", Q["d0140_d0160_share_freq"]: "No",
                      Q["d4910_d1110_share_freq"]: "No"})
check("Cigna: a policy year → no Day; no groups stated → no share answer",
      CIGNA._fill_report_1215({"plan_details": {"plan_renews": "Every Policy Year"},
                               "procedures": {"results": [cigna_result("D1110"), cigna_result("D4910")]}}, {}), [])

# ══════════════════════════════════════════════════════════════════════════════
print("── DD MO ──")
MO_RAW = {
    "member_details": {"benefit_cycle": "Calendar Year 01/01", "plan_name": "TESTPLAN_01",
                       "ortho_age": "Dependents through age 18."},
    "maximum_and_deductible": {"individual_orthodontic_lifetime_maximum": {"amount": "2,000.00"}},
    "coverage_levels": [
        {"code": "D0274", "listed": True, "benefit_pct": "100", "frequency": ""},
        {"code": "D8090", "listed": True, "benefit_pct": "50", "frequency": ""},
        {"code": "D9310", "listed": True, "benefit_pct": "0", "frequency": ""},
        {"code": "D1351", "listed": True, "benefit_pct": "100", "frequency": "1X36Months",
         "other_limitations": "On first and second permanent caries free molars only."},
    ],
}
mo = MO._fill_report_1215(MO_RAW, {"d0120__hist": "11/16/2026", "d0140__hist": "—", "d0140": "100%"})
check("DD MO fields: Day from the benefit cycle, plan name, $/% $ (a dollar ortho maximum)",
      fields(mo), {"insuranceDetails.planDay": "1", "insuranceDetails.planName": "TESTPLAN_01",
                   RP.ORTHO_MAX_UNIT_FIELD: "$"})
check("DD MO cells: No Frequency on a covered blank cell (not ortho, not 0%), D0140 history from the exam "
      "dates, Subscriber age Not Covered (dependents only)",
      cells(mo), {("D0274", "frequency"): "No Frequency", ("D0140", "history"): "11/16/2026",
                  ("SubscriberAgeLimit?", "ageLimit"): "Not Covered"})
check("DD MO Pre-Molars: molars only → No", questions(mo), {Q["pre_molars_covered"]: "No"})
mo = MO._fill_report_1215(MO_RAW, {"d0120__hist": "11/16/2026", "d0140__hist": "10/01/2026", "d0140": "100%"})
check("DD MO: D0140's own date kept", cells(mo).get(("D0140", "history")), None)

print()
print(f"{_failed} failed" if _failed else "all passed")
sys.exit(1 if _failed else 0)
