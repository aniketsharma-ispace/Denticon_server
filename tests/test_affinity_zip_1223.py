"""
Affinity Dental (ClientID 7): the 12/23 fill-report zip.

User 12/23:
  * yes/no rows and Covered cells fill from what each carrier's website
    states, as Pearl Street since 12/22 (Madhu's 12/16 build left them blank);
    a row the website doesn't state stays blank;
  * unstated ortho amounts are 0 like Smile (as Marquee / Eastern);
  * DD RI family deductible = 3 x individual when there is no family row,
    Met? from the amounts ($0 reads Yes);
  * every portal-reading item the reports list where the export states it
    (plan name, rollover, pre-auth, ortho initial %, plan ages, frequencies …).

Synthetic data only: made-up portal wording fed to the readers, plus the
shared exports the 12/07 Jefferson test builds.

Run:  python tests/test_affinity_zip_1223.py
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
marquee = import_module("sabrina.marquee.prefill")

FAILED = []


def MISSING(*a, **k):
    return "<missing>"


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


def helper(module, name):
    return getattr(module, name, MISSING)


def carrier(name):
    return import_module(f"sabrina.affinity.carriers.{name}.prefill")


def report(name, raw, values=None, view=None):
    """A carrier's 12/23 reader on a made-up export, as {(kind, key): value}."""
    fn = getattr(carrier(name), "_fill_report_1223", None)
    if fn is None:
        return {}
    vals = dict(values or {})
    vals["_raw"] = raw
    out = {}
    for item in fn(view if view is not None else {}, vals):
        if item.get("question"):
            out[("Q", item["question"])] = item["value"]
        elif item.get("code"):
            out[(item["code"], item["column"])] = item["value"]
        else:
            out[("F", item["name"])] = item["value"]
    return out


def answers(values, grid=(), fields=()):
    """The engine's yes/no step on made-up readings."""
    run = getattr(aff, "_website_answers", None)
    if run is None:
        return {}, {}, {}
    f, g, q = run(dict(values), [dict(x) for x in fields], [dict(x) for x in grid], [])
    return ({x["name"]: x["value"] for x in f},
            {(x["code"], x["column"]): x["value"] for x in g},
            {x["question"]: x["value"] for x in q})


def pct(code, value):
    return {"code": code, "column": "percentage", "value": value}


# ══════════════════════════════════════════════════════════════════════════════
print("── Engine readings (Pearl Street's, onto Affinity's rows) ──")
down = helper(aff, "_downgrade_answer")
check("downgrade wording on the code → Yes", down("Alternate Benefit Will Apply", "50"), "Yes")
check("code listed with a %, no downgrade wording → No", down("False", "50"), "No")
check("no downgrade field (DD MO / MetLife / Guardian) → blank", down(None, "50"), None)
alt = helper(aff, "_alternate_answer")
check("composite paid 'only the amount … for an amalgam' → Yes (Toolkit wording)",
      alt("Composite resin restorations on a posterior tooth is not covered and the Plan will pay only the "
          "applicable amount that it would have paid for an amalgam restoration."), "Yes")
check("'Covered as amalgam on molars.' → Yes (DD MO wording)", alt("Covered as amalgam on molars."), "Yes")
premolar = helper(aff, "sealant_premolar_only")
wisdom = helper(aff, "sealant_exclude_wisdom")
check("sealants 'first and second permanent molars' → Pre Molar Only No, Exclude Wisdom Yes",
      (premolar("Sealants are payable for first and second permanent molars"),
       wisdom("Sealants are payable for first and second permanent molars")), ("No", "Yes"))
check("sealants on premolars / bicuspids only → Pre Molar Only Yes", premolar("Sealants on bicuspids only"), "Yes")
check("nothing stated → both blank", (premolar(""), wisdom("")), (None, None))
shares = helper(aff, "_shares_answer")
check("D0140's limitation names D0120 → shared Yes",
      shares("Limited to two of D0120, D0140, D0150 per year", "", "D0140", "D0120"), "Yes")
check("each names only other codes → No",
      shares("Shares with D9310", "Shares with D0180", "D0140", "D0120"), "No")
NO_CELLS = lambda *a, **k: [{"code": "<missing>", "value": "<missing>"}]
sub = getattr(aff, "subscriber_age_cell", NO_CELLS)
check("Subscriber Age Limit? on the Orthodontics tab row (BOT-CDQ-004): 99 → NAL, 18 as stated",
      ([(c["code"], c["value"]) for c in sub("99", "x")], [c["value"] for c in sub("18", "x")]),
      ([("BOT-CDQ-004", "NAL")], ["18"]))
ages = getattr(aff, "plan_age_cells", NO_CELLS)
check("plan ages → Full Time Student (BOT-CDQ-024) / Dependent Age Limit (BOT-CDQ-005); 99 / none → blank",
      ([(c["code"], c["value"]) for c in ages("Through age 26", "19", "x")], ages("99", None, "x")),
      ([("BOT-CDQ-024", "26"), ("BOT-CDQ-005", "19")], []))

# ══════════════════════════════════════════════════════════════════════════════
print("── Engine: yes/no rows and fields from the readings ──")
f, g, q = answers({"q_missing_tooth": "No", "q_major_paid_on": "Seat Date", "q_crowns_downgraded": "No",
                   "q_hist_d2740": "01/22/2024", "q_hist_d2752": "04/14/2026", "q_d2391": "80%",
                   "q_d8080": "50%", "q_d8060": "Not Covered", "q_lim_d1351": "first and second molars only",
                   "q_d4260_freq": "1X36Months"},
                  grid=[pct("BOT-CDQ-006", "50%")],
                  fields=[{"name": "benefitsInfo.orthoMaximumCovered", "value": "Lifetime"},
                          {"name": "benefitsInfo.orthoMaximumAmount", "value": "1500"}])
check("Missing Tooth from the clause reading", f.get("insuranceDetails.missingTooth"), "No")
check("Seat Date → Prep No / Seat Yes", (q.get("AreMajorServicesPaidonPrep?"), q.get("-or-Seat?")), ("No", "Yes"))
check("IS ORTHODONTICS A COVERED BENEFIT? Yes / No only (a carrier's 'Lifetime' is never sent)",
      f.get("benefitsInfo.orthoMaximumCovered"), "Yes")
check("Is D8080 … covered? Yes, D8060 (Not Covered) No",
      (q.get("IsD8080Comprehensiveorthodontictreatmentoftheadolescentdentitionacoveredbenefit?"),
       q.get("IsD8060Interceptiveorthodontictreatmentofthetransitionaldentitionacoveredbenefit?")), ("Yes", "No"))
check("crown downgrade row: the posterior-crown reading, History = both codes' dates, latest first",
      (g.get(("IsD2752/D2740isdowngradedforposteriorteeth?", "covered")),
       g.get(("IsD2752/D2740isdowngradedforposteriorteeth?", "history"))), ("No", "04/14/2026, 01/22/2024"))
check("posterior composites 80% → Yes; sealants; D4260 how often",
      (q.get("Composite(resin)Fillings_posteriorTeeth?"), q.get("SealantsPreMolarOnly"),
       q.get("SealantsExcludeWisdom"), q.get("D4260HOWOFTENCANBEDONE?")), ("Yes", "No", "Yes", "1X36Months"))
f, g, q = answers({"q_lim_d2391": "Composite resin (white) restorations on a posterior tooth is not covered",
                   "q_d2391": "80%"})
check("'posterior … not covered' wording wins over the class % → No",
      q.get("Composite(resin)Fillings_posteriorTeeth?"), "No")
f, g, q = answers({})
check("nothing stated → no yes/no row at all", (f, g, q), ({}, {}, {}))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD INS ──")
ddp = import_module("sabrina.affinity.carriers.delta_dental.portal")
fixed = {"_raw_export": {"tabs": {"plan_provisions": [
    {"provision_name": "Basis of Payment",
     "description": "Benefits for this plan are fixed dollar amounts per dental procedure."}]}}}
plain = {"_raw_export": {"tabs": {"plan_provisions": []}}}
bd = {"procs": {"D3310": {"benefit_level": "$0.00"}, "D6010": {"benefit_level": "Not Covered"}}}
field = {"key": "d3310", "kind": "pct", "portal": ("code", "D3310")}
check("fixed-dollar plan: a '$0.00' allowance is no percentage (was read as 0% → NC)",
      ddp._portal_value(field, bd, fixed), None)
check("…a code the plan doesn't pay keeps its Not Covered",
      ddp._portal_value({"key": "d6010", "portal": ("code", "D6010")}, bd, fixed), "Not Covered")
check("…and a percentage plan is untouched", ddp._portal_value(field, bd, plain), "$0.00")
r = report("delta_dental", {"primary_patient": {"plan": "Delta Dental PPO"}, "tabs": {"plan_provisions": [
    {"provision_name": "Child Covered to Age",
     "description": "Children are eligible to receive coverage until the day they turn 19."},
    {"provision_name": "Student Covered to Age",
     "description": "Students are eligible to receive coverage until the day they turn 25."}]}})
check("INS PLAN NAME, Full Time Student 25, Dependent 19",
      (r.get(("F", "insuranceDetails.planName")), r.get(("BOT-CDQ-024", "ageLimit")), r.get(("BOT-CDQ-005", "ageLimit"))),
      ("Delta Dental PPO", "25", "19"))

# ══════════════════════════════════════════════════════════════════════════════
print("── Toolkit ──")
tk_raw = {
    "selected_network": "PPO Dentist",
    "more_information": {"client_benefit_information": {"display_fields": {"product": "Delta Dental PPO (POS)"}},
                         "age_limitations": {"ageLimitations": {"childMaxAgeLimit": "26", "studentMaxAgeLimit": "26"}}},
    "maximums_and_deductibles": {"rows": [{"type": "Maximum (Carryover)", "individual": {"amount": 1000}}]},
    "claim_reminders": {"messages": ["Pre-treatment Estimates are not required, but recommended."]},
    "ortho_information": {
        "orthoAgeLimitConfig": [{"networks": ["PPO Dentist"], "subscriberMaxAge": 19}],
        "orthoPaymentSchedule": {"initialPayType": {"value": "Percentage"}, "initialPaymentPercent": 30}},
    "coverages": {"procedure_code_search": {"results": [
        {"procedureCode": "D8080", "percentCovered": "50%", "waitingPeriod": "N/A"},
        {"procedureCode": "D4910", "percentCovered": "80%", "related_limitations": [
            "Prophylaxes are payable twice per calendar year. Two additional periodontal prophylaxes are payable."]}]}},
    "exclusions_and_limitations": {"records": [{"exclusionsAndLimitations": [
        "Composite resin (white) restorations on a posterior tooth is not covered and the Plan will pay only "
        "the applicable amount that it would have paid for an amalgam restoration.",
        "Full and partial dentures are limited to once in a ten year period."]}]},
}
r = report("delta_toolkit", tk_raw, {"ortho_coverage": "50%"})
check("plan name, rollover 1000, pre-auth Suggested",
      (r.get(("F", "insuranceDetails.planName")), r.get(("F", "insuranceDetails.rolloverMax")),
       r.get(("F", "insuranceDetails.preAuthRequired"))), ("Delta Dental PPO (POS)", "1000", "Suggested"))
check("ortho: $/% '%', paid on initial install 30, Subscriber Age 18 (subscriberMaxAge 19 less one), Waiting No",
      (r.get(("F", "benefitsInfo.orthoMaximumUnit")), r.get(("F", "insuranceDetails.orthoInitialPayment")),
       r.get(("BOT-CDQ-004", "ageLimit")), r.get(("Q", "ortho_waiting"))), ("%", "30", "18", "No"))
check("Full Time Student 26, Dependent 26",
      (r.get(("BOT-CDQ-024", "ageLimit")), r.get(("BOT-CDQ-005", "ageLimit"))), ("26", "26"))
check("D4910 'two additional periodontal prophylaxes' → shared No; posterior composites not covered → No",
      (r.get(("D4910", "covered")), r.get(("Q", "composite_posterior"))), ("No", "No"))
check("Dentures/Partial Dentures 1X10Years from the plan's denture sentence", r.get(("D5110", "frequency")),
      "1X10Years")
tk_portal = import_module("sabrina.affinity.portals.delta_toolkit")
check("Bridges (D6240) read like D6750 / D6245 ('Bridgework is limited to …')",
      "bridgework" in tk_portal._FREQUENCY_PHRASES.get("D6240", ()), True)

# ══════════════════════════════════════════════════════════════════════════════
print("── DD MO / MetLife / DD NJ / UCCI / Aetna ──")
r = report("delta_mo", {"member_details": {
    "plan_name": "MC2TEST_123", "ortho_treatment_rule": "Ongoing orthodontic treatment considered for eligible members.",
    "waiting_period": "No", "full_time_student_covered": "26", "dependent_age_cutoff": "26",
    "ortho_age": "No age limit."}}, {"ortho_coverage": "50%"})
check("DD MO: plan name, WIP Yes, Waiting No, ages 26 / 26, Subscriber NAL",
      (r.get(("F", "insuranceDetails.planName")), r.get(("F", "insuranceDetails.orthoWorkInProgress")),
       r.get(("Q", "ortho_waiting")), r.get(("BOT-CDQ-024", "ageLimit")), r.get(("BOT-CDQ-005", "ageLimit")),
       r.get(("BOT-CDQ-004", "ageLimit"))), ("MC2TEST_123", "Yes", "No", "26", "26", "NAL"))
r = report("metlife", {"metlife_data": {"provisions": [
    {"rule": "Maximum child age", "value": "Maximum age for non-orthodontic services for a child: 19, End Of Month"},
    {"rule": "Maximum student age", "value": "Maximum age for non-orthodontic services for a student: 25, End Of Month"},
    {"rule": "Orthodontics", "value": "Orthodontics is covered under this plan Percentage considered at initial "
                                      "ortho placement: 20%"}]}}, {"ortho_coverage": "50%"})
check("MetLife: Student 25, Dependent 19, initial install 20 with '%'",
      (r.get(("BOT-CDQ-024", "ageLimit")), r.get(("BOT-CDQ-005", "ageLimit")),
       r.get(("F", "insuranceDetails.orthoInitialPayment")), r.get(("F", "benefitsInfo.orthoMaximumUnit"))),
      ("25", "19", "20", "%"))
r = report("delta_dental_nj", {
    "patient_info": {"student_eligibility": "Through age 26", "dependent_eligibility": "Through age 26"},
    "procedure_lookup": [{"code": "D0274", "frequency": "0x Per Calendar Year - 0 out of 0 remaining",
                          "coverage_type": "Alternate benefit applies"}],
    "eligible_benefits": [{"rows": [{"benefit_class": "Bitewing X-Rays",
                                     "services_and_usage": "Frequency: 1 per 1 Service Year\nAge limit: None"}]}]})
check("DD NJ: ages 26 / 26; bitewings 1X1Year from the class (D0274 '0x' alternate benefit)",
      (r.get(("BOT-CDQ-024", "ageLimit")), r.get(("BOT-CDQ-005", "ageLimit")), r.get(("D0274", "frequency"))),
      ("26", "26", "1X1Year"))
view = {"benefit_coverage": {"procedures": [
    {"procedure_code": "D0140", "frequency_limit": "1X12Months", "_ucci_history_codes": ["D0170"]},
    {"procedure_code": "D4910", "_ucci_limitations": ["Perio Maintenance ~ In Addition To Routine Prophylaxis"]}]}}
uc = carrier("ucci")
fn = getattr(uc, "_fill_report_1223", None)
got = {}
if fn:
    orig = uc._export_and_meta
    uc._export_and_meta = lambda raw, v: ({"procedures": {"D8080": {"policy_details": [
        {"type": "Reimbursement Method", "description": "25% Initial Pay ~ Quarterly Payments"}]}}}, {})
    try:
        for item in fn(view, {"group_name": "TEST GROUP", "_raw": {}}):
            got[item.get("question") or item.get("name") or (item.get("code"), item.get("column"))] = item["value"]
    finally:
        uc._export_and_meta = orig
check("UCCI: D0140's group leaves out D0120 / D0150 → No; D4910 'In Addition To Routine Prophylaxis' → No",
      (got.get("d0140_shared"), got.get(("D4910", "covered"))), ("No", "No"))
check("UCCI: plan name = group, initial install 25",
      (got.get("insuranceDetails.planName"), got.get("insuranceDetails.orthoInitialPayment")), ("TEST GROUP", "25"))
r = report("aetna", {"in_network": {"service_level_benefits": [
    {"procedure_code": "D0140", "frequency": "4 Units", "shares_frequency_with": "D0120,D0150"},
    {"procedure_code": "D0120", "frequency": "4 Units", "shares_frequency_with": "D0140,D0150"},
    {"procedure_code": "D1110", "frequency": "2 Visits", "shares_frequency_with": "D1120,D4346"},
    {"procedure_code": "D4910", "frequency": "2 Units", "shares_frequency_with": ""}]}})
check("Aetna: D0140 lists D0120 → Yes; D4910 / D1110 each their own counter → No",
      (r.get(("Q", "d0140_shared")), r.get(("D4910", "covered"))), ("Yes", "No"))

# ══════════════════════════════════════════════════════════════════════════════
print("── Whole fill on the shared exports ──")
_src = open(os.path.join(HERE, "test_jefferson_prefill_1207.py"), encoding="utf-8").read()
_ns = {"os": os, "HERE": HERE, "sys": sys, "import_module": import_module}
exec(_src[_src.index("_src = open("):_src.index("# Names other clients' forms")], _ns)
EXPORTS = _ns["EXPORTS"]
known = (set(aff.GRID_QUESTIONS.values()) | set(aff.COVERED_BENEFIT_QUESTIONS)
         | set(getattr(aff, "WEBSITE_QUESTION_NAMES", {}).values()))
res = {c: aff.build_prefill(e, n) for c, (e, n) in EXPORTS.items()}
check("yes/no rows fill where the shared export states them (DD RI, DD MO, DD NJ, Toolkit, UCCI; blank before 12/23)",
      sorted(c for c in ("delta_dental_ri", "delta_mo", "delta_dental_nj", "delta_toolkit", "ucci")
             if not res[c]["questions"]), [])
check("every question is one of Affinity's form rows",
      sorted({(c, q["question"]) for c, r in res.items() for q in r["questions"] if q["question"] not in known}), [])
check("IS ORTHODONTICS A COVERED BENEFIT? is Yes / No wherever sent (never Lifetime / Yearly)",
      {c: f["value"] for c, r in res.items() for f in r["fields"]
       if f["name"] == "benefitsInfo.orthoMaximumCovered" and f["value"] not in ("Yes", "No")}, {})
ri = {f["name"]: f["value"] for f in res["delta_dental_ri"]["fields"]}
ind = ri.get("insuranceDetails.individualDeductible")
check("DD RI: family deductible 3 x individual when DD RI lists no family one",
      ri.get("insuranceDetails.familyDeductible") not in (None, "") and ind not in (None, "")
      and float(ri["insuranceDetails.familyDeductible"]) == 3 * float(ind), True)
check("Marquee unchanged: its DD RI yes/no rows still blank (user 12/22)",
      marquee.build_prefill(*EXPORTS["delta_dental_ri"])["questions"], [])

print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
