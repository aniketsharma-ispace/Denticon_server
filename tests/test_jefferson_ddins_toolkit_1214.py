"""
Jefferson's Fill Form on Delta Dental Insurance (DD INS) and the Delta Dental
Office Toolkit: the fields the 12/14 fill reports
(Material/Sabrinaa Int/jefferson_ddins_prefill_unfilled_fields.txt,
appointment 427495; jefferson_toolkit_prefill_unfilled_fields.txt,
appointment 429001) found blank although the export states them.

Synthetic exports only (the reports' plan shapes, made-up members); no patient
data.

DD INS
  * "N/A" codes never paid on their own (D0171 included in the fee, D9311
    included in patient management, D9932–D9935 not separately payable, D2520
    not a benefit, amalgam applied) → Not Covered: 0, NC, NH, Covered No.
    D2391's amalgam-applied wording keeps the amalgam's %; a row stating a
    limit is never recast.
  * INS PLAN NAME, FAMILY PREVENTATIVE? / DIAGNOSTIC?, $/% (ortho).
  * D0140 shares exams ("any oral evaluation") or not ("problem focused");
    D4910 and the prophy code list; Pre-Molars; D4266 / D4267 same day as
    extractions; Medical EOB required? from the impacted-teeth provision;
    Adult Ortho Coverage from D8090.

Toolkit
  * RELATION TO INSURED, INS PLAN NAME, FAMILY PREVENTATIVE? / DIAGNOSTIC?,
    $/%, D7960 (retired: D7961 / D7962, else 0).
  * D0140 under D0120's limitation; Pre-Molars from the sealant limitation;
    partial dentures under the dentures' limit; If Yes Covered as Major? from
    the perio surgery %; ortho Waiting Period: No; Adult Ortho Coverage, the
    Subscriber Age Limit? row and the D8090 / D8040 Age Limit from the
    subscriber's ortho age.

Run:  python tests/test_jefferson_ddins_toolkit_1214.py
"""

import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sabrina.jefferson.prefill import build_prefill  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


def fill(raw):
    r = build_prefill(raw, "In")
    fields = {f["name"]: f["value"] for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    questions = {q["question"]: q["value"] for q in r["questions"]}
    return r, fields, grid, questions


# ══════════════════════════════════════════════════════════════════════════════
#  DD INS
# ══════════════════════════════════════════════════════════════════════════════

EXAMS = "Benefit is limited to two of any oral evaluation procedure within a calendar year"
PROBLEM = "Benefit is limited to two problem focused evaluations within a calendar year"
PROPHY = ("Benefit is limited to two of any prophylaxis procedures within a calendar year for codes "
          "D1110, D1120, D4346, and D4355.")
GTR = ("Benefit is limited to once per tooth within a 3 year period. Benefit available only when performed "
       "on natural teeth; not a benefit in conjunction with extractions, extraction sites or implant procedures.")
NOT_DISPLAYED = ("When this procedure does not display in Benefit Details, it is not a benefit of the member's "
                 "plan. When amalgam restorations are a benefit, the applicable amalgam benefit will be applied.")
APPLIANCE = ("The fee for cleaning and inspection of a removable appliance is not separately payable when "
             "provided in conjunction with denture reline or denture rebase procedures.")
PRO = "Benefit is based on professional determination"

# (code, benefit level, limitation, age limits)
_INS_CODES = [
    ("D0120", "100%", EXAMS, "None"),
    ("D0140", "100%", PROBLEM, "None"),
    ("D0150", "100%", EXAMS, "None"),
    ("D0171", "N/A", "The post-operative visit is included in the fee for the completed service.", "None"),
    ("D0220", "100%", PRO, "None"),
    ("D1110", "100%", PROPHY, "None"),
    ("D1351", "100%", "Benefit is limited to once per tooth within a 5 year period for teeth without caries",
     "Child up to and not including age 15"),
    # "Included in the fee" only on the same tooth and date as a restoration: a
    # condition, not a refusal (6 stored scrapes): never recast.
    ("D1354", "N/A", "The fee for procedure D1354 performed on the same tooth on the same date of service as a "
                     "restoration is included in the fee for the restoration. A separate fee may not be charged "
                     "to the patient.", "None"),
    ("D2140", "80%", "Benefit is limited to once per surface, per tooth within a 24 month period", "None"),
    ("D2160", "80%", "Benefit is limited to once per surface, per tooth within a 24 month period", "None"),
    ("D2391", "N/A", NOT_DISPLAYED, "None"),
    ("D2520", "N/A", NOT_DISPLAYED, "None"),
    ("D2740", "80%", "Benefit is limited to one crown procedure per tooth within a 5 year period.", "None"),
    ("D4210", "N/A", "Benefit is limited to once within a 3 year period. Gingivectomy provided in association "
                     "with the preparation of a crown or other restoration is included in the fee for the "
                     "restoration.", "None"),
    ("D4260", "80%", "Benefit is limited to once per quadrant within a 3 year period", "None"),
    ("D4266", "80%", GTR, "None"),
    ("D4267", "80%", GTR, "None"),
    ("D4910", "80%", PRO, "None"),
    ("D6100", "80%", "Benefit is limited to once per tooth per lifetime", "None"),
    ("D7140", "80%", "Benefit is limited to once per tooth per lifetime", "None"),
    ("D7210", "80%", "Benefit is limited to once per tooth per lifetime", "None"),
    ("D8040", "80%", PRO, "None"),
    ("D8080", "80%", PRO, "None"),
    ("D8090", "80%", PRO, "None"),
    ("D9311", "N/A", "The fees for the consultation with a health care professional concerning medical issues "
                     "are considered included in overall patient management. A separate fee may not be charged "
                     "to the patient.", "None"),
    *[(c, "N/A", APPLIANCE, "None") for c in ("D9932", "D9933", "D9934", "D9935")],
]

IMPACTED = {"provision_name": "Removal of Impacted Teeth",
            "description": "If the removal of impacted teeth with procedure codes D7220, D7230, D7240 or D7241 "
                           "is covered under your plan, claims should first be submitted to your dental plan."}


def ins_export(member_type="Dependent", provisions=(IMPACTED,), codes=None):
    patient = {"name": "Test Member", "plan": "Delta Dental PPO", "group": "Test Group",
               "static_fields": {"Member type": member_type, "Date of birth": "01/01/1990",
                                 "Member ID": "1234567890", "Group number": "11111-00001",
                                 "Member eligibility": "01/01/2020 - present"}}
    rows = [{"code": c, "benefit_level": level, "deductible": "Does not apply",
             "applies_to_deductible": "No", "applies_to_maximum": "Yes",
             "rows": [{"description": c, "limitation": lim, "service_date": "None",
                       "age_limits": age, "pre_approval": "None"}]}
            for c, level, lim, age in (codes or _INS_CODES)]
    return {
        "source": "Delta Dental",
        "timestamp": "2026-12-14T09:00:00.000Z",
        "scraped_for_client": {"id": 11, "name": "Jefferson Dental & Orthodontics"},
        "primary_patient": patient,
        "eligibility": {"member_id": "1234567890", "all_fields": dict(patient["static_fields"])},
        "tabs": {
            "overview": {
                "benefits_overview": [],
                "maximums": [
                    {"type": "Calendar Individual Maximum Accumulation period for this program "
                             "(1/1/2026 - 12/31/2026)", "treatment_types": ["Diagnostic", "Restorative"],
                     "networks": [], "amount": "$2,000.00", "used": "$0.00", "remaining": "$2,000.00"},
                    {"type": "Lifetime Individual Maximum", "treatment_types": ["Orthodontics"],
                     "networks": [], "amount": "$2,000.00", "used": "$0.00", "remaining": "$2,000.00"}],
                "deductibles": [
                    {"type": "Calendar Individual Deductible Accumulation period for this program "
                             "(1/1/2026 - 12/31/2026)", "treatment_types": ["Restorative"],
                     "networks": [], "amount": "$50.00", "used": "$0.00", "remaining": "$50.00"},
                    {"type": "Calendar Family Deductible Accumulation period for this program "
                             "(1/1/2026 - 12/31/2026)", "treatment_types": ["Restorative"],
                     "networks": [], "amount": "$150.00", "used": "$0.00", "remaining": "$150.00"}],
                "deductible_applicability": {},
            },
            "plan_provisions": [copy.deepcopy(p) for p in provisions],
            "waiting_periods": {"rows": []},
            "benefits_search": rows,
            "benefits_search_network": "Delta Dental PPO Dentist",
            "benefits_search_selected": "ppo",
            "treatment_history": {"procedures": []},
            "family_members": [patient],
        },
    }


def ins_with(code, level=None, limitation=None):
    codes = []
    for c, lv, lim, age in _INS_CODES:
        if c == code:
            lv, lim = (level or lv), (limitation if limitation is not None else lim)
        codes.append((c, lv, lim, age))
    return ins_export(codes=codes)


print("DD INS")
r, F, G, Q = fill(ins_export())
check("carrier", r["carrier"], "delta_dental")
check("D0171 Not Covered: 0 / NC / NH",
      [G.get(("D0171", c)) for c in ("percentage", "frequency", "history")], ["0", "NC", "NH"])
check("D9311 Not Covered: 0 / NC", [G.get(("D9311", c)) for c in ("percentage", "frequency")], ["0", "NC"])
check("D9932–D9935 Not Covered: 0 / NC / Covered No",
      [[G.get((c, k)) for k in ("percentage", "frequency", "covered")] for c in ("D9932", "D9933", "D9934", "D9935")],
      [["0", "NC", "No"]] * 4)
check("Inlay D2520 % 0, Frequency NC", [G.get(("D2520", "percentage")), G.get(("D2520", "frequency"))], ["0", "NC"])
# N/A / not displayed uses the amalgam percentage; history is unavailable.
check("D2391 N/A uses the amalgam percentage and unavailable history",
      [G.get(("D2391", c)) for c in ("percentage", "history")], ["80%", "NH"])
_, _, G_WITH_D2391, _ = fill(ins_with(
    "D2391", "80%", "Benefit is limited to once per surface, per tooth within a 24 month period"))
check("stated D2391 benefit fills 80% and 1X24Months",
      [G_WITH_D2391.get(("D2391", c)) for c in ("percentage", "frequency")], ["80%", "1X24Months"])
check("INS PLAN NAME left blank (tracker 12/17)", F.get("insuranceDetails.planName"), None)
check("FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers (No / No)",
      [F.get("insuranceDetails.familyDeductibleAppliesPrev"), F.get("insuranceDetails.familyDeductibleAppliesDiag")],
      [F.get("insuranceDetails.individualDeductibleAppliesPrev"),
       F.get("insuranceDetails.individualDeductibleAppliesDiag")])
check("…and they are answered", F.get("insuranceDetails.familyDeductibleAppliesPrev") in ("Yes", "No"), True)
check("$/% (ortho) %: the default (tracker 12/17)", F.get("benefitsInfo.orthoMaximumUnit"), "%")
check("D0140 'two problem focused evaluations' → share Freq with Routine Exams? No",
      Q.get("DoesitshareFreqwithRoutineExams?"), "No")
check("…D0140 'two of any oral evaluation procedure' → Yes",
      fill(ins_with("D0140", limitation=EXAMS))[3].get("DoesitshareFreqwithRoutineExams?"), "Yes")
check("D4910 shared freq with Prophy? No (prophy codes D1110, D1120, D4346, D4355)",
      Q.get("D4910_Shared_Freq_Prophy"), "No")
check("…D4910 in the prophy code list → Yes",
      fill(ins_with("D1110", limitation=PROPHY.replace("and D4355.", "D4355, and D4910.")))[3]
      .get("D4910_Shared_Freq_Prophy"), "Yes")
check("Pre-Molars Covered? left blank (tracker 12/17)", Q.get("Pre-MolarsCovered?"), None)
# D4266's: always blank on Jefferson's form since user 12/24; D4267's still No.
check("D4266 same day as extractions? blank (user 12/24); D4267's No",
      [Q.get("D4266bedoneonthesamedayasextractions"), Q.get("D4267bedoneonthesamedayasextractions")], [None, "No"])
check("Medical EOB required? No: impacted-teeth claims go to the dental plan first",
      Q.get("MedicalEOBrequired?"), "No")
check("…'submitted to your medical plan' → Yes",
      fill(ins_export(provisions=[dict(IMPACTED, description=IMPACTED["description"].replace(
          "your dental plan", "your medical plan"))]))[3].get("MedicalEOBrequired?"), "Yes")
check("…no such provision → left blank", "MedicalEOBrequired?" in fill(ins_export(provisions=()))[3], False)
# Always blank on Jefferson's form since user 12/24 (every carrier, every patient).
check("Adult Ortho Coverage blank (user 12/24; was Yes from D8090 80%)", Q.get("AdultOrthoCoverage"), None)
check("…D8090 not a benefit → still blank",
      fill(ins_with("D8090", level="N/A", limitation="This procedure is not a benefit of most Delta Dental "
                                                      "plans. The fee is the patient's responsibility."))[3]
      .get("AdultOrthoCoverage"), None)
check("D4910 covered? Yes; D8040's blank (user 12/24)",
      [G.get(("D4910", "covered")), G.get(("D8040", "covered"))], ["Yes", None])
check("D6100 Frequency 1XLifetime", G.get(("D6100", "frequency")), "1XLifetime")
check("Is Oral Surgery a Covered Benefit? blank (user 12/24)", Q.get("IsOralSurgeryaCoveredBenefit?"), None)
check("nothing the report asked for is dropped as 'not on Jefferson's form'",
      [d["item"] for d in r["not_on_jefferson_form"]
       if "user 12/24" not in d["why"] and any(w in d["item"] for w in ("planName", "familyDeductible", "orthoMaximumUnit", "D0171", "D2520 perc",
                                       "D9311 perc", "D9311 freq", "D993", "share", "Shared", "Molars",
                                       "sameday", "MedicalEOB", "AdultOrtho"))], [])

# The audit is not touched: the recast is the Fill Form's only.
from sabrina.jefferson.carriers.delta_dental import prefill as ins_pf  # noqa: E402
raw = ins_export()
recast = ins_pf.prefill_export(raw)
check("prefill_export leaves the export it was given as it was",
      next(e["benefit_level"] for e in raw["tabs"]["benefits_search"] if e["code"] == "D0171"), "N/A")
check("…and recasts only the never-paid-on-its-own rows (not D2391, not D4210 with its stated limit, "
      "not D1354's same-date condition)",
      sorted(e["code"] for e in recast["tabs"]["benefits_search"] if e.get("fill_form_not_payable")),
      ["D0171", "D2520", "D9311", "D9932", "D9933", "D9934", "D9935"])


# ══════════════════════════════════════════════════════════════════════════════
#  TOOLKIT
# ══════════════════════════════════════════════════════════════════════════════

EXAM_TK = "Oral examinations (including examinations by a specialist) are payable twice per calendar year."
SEAL_TK = ("Sealants are payable for the first permanent molars for age 8 and under; second permanent molars "
           "for age 13 and under; limited to once per tooth per three-year period.")
DENT_TK = "Full and partial dentures are limited to once in a five year period."

# (code, percent covered, path category, limitations)
_TK_CODES = [
    ("D0120", "100%", "Diagnostic", [EXAM_TK]),
    ("D0140", "100%", "Diagnostic", [EXAM_TK]),
    ("D0220", "100%", "Diagnostic", []),
    ("D1110", "100%", "Preventive", ["Prophylaxes (cleanings) are payable twice per calendar year."]),
    ("D1351", "100%", "Sealants", [SEAL_TK]),
    ("D2160", "80%", "Minor Restorative", []),
    ("D2740", "50%", "Major Restorative", []),
    ("D4240", "80%", "Periodontics", []),
    ("D4260", "80%", "Periodontics", []),
    ("D4266", "80%", "Periodontics", []),
    ("D4910", "80%", "Periodontics", []),
    ("D5110", "50%", "Prosthodontics", [DENT_TK]),
    ("D5120", "50%", "Prosthodontics", [DENT_TK]),
    ("D5211", "50%", "Prosthodontics", [DENT_TK]),
    ("D5213", "50%", "Prosthodontics", [DENT_TK]),
    ("D6100", "50%", "Implant Services", []),
    ("D7140", "80%", "Simple Extractions", []),
    ("D7961", "Not Covered", "Other Oral Surgery", []),
    ("D7962", "Not Covered", "Other Oral Surgery", []),
    ("D8040", "50%", "Orthodontic Services", []),
    ("D8080", "50%", "Orthodontic Services", []),
    ("D8090", "50%", "Orthodontic Services", []),
]


def tk_result(code, pct, category, limits, waiting="N/A"):
    covered = pct != "Not Covered"
    return {"procedureCode": code, "status": "Covered" if covered else "Not Covered",
            "procedurePath": [{"procedure": category, "procedureId": "1"},
                              {"procedure": category, "procedureId": "2"},
                              {"procedure": code, "procedureId": code}],
            "percentCovered": pct, "waitingPeriod": waiting, "waitingPeriodMetDate": None,
            "medicallyNecessary": False, "limitations": [], "radioGraphsRequired": False,
            "remarksRequired": False, "applicable_limitations": list(limits),
            "utilization_history": [], "utilization_source_present": True, "error": None,
            "description": code, "history_status": "HISTORY_RETURNED", "frequency": list(limits),
            "age_limits": [], "deductible_applies": "No" if code < "D2000" else "Yes",
            "deductible_basis": "test"}


def tk_export(relationship="Spouse", subscriber_max=99, codes=None, waiting="N/A", family_deductible=150):
    member = {"patientName": "Test Member", "birthdate": "01/01/1985", "relationship": relationship,
              "eligibility": "Active", "effectiveDate": "01/01/2025", "selected": True, "currentlyEligible": "Yes"}
    results = [tk_result(c, p, cat, lim, waiting if c.startswith("D80") else "N/A")
               for c, p, cat, lim in (codes or _TK_CODES)]
    requested = [c for c, *_ in (codes or _TK_CODES)] + ["D7960"]
    return {
        "source": "Delta Dental Office Toolkit", "portal": "www.dentalofficetoolkit.com",
        "page": "Member Details & Benefits", "captured_at": "2026-12-14T06:00:00.000Z",
        "selected_network": "PPO Dentist", "network_choice": "ppo", "plan_network": "PPO Dentist",
        "scraped_for_client": {"id": 11, "name": "Jefferson Dental & Orthodontics"},
        "member_details": {"section_title": "All Family Members", "memberAlternateId": "900000001",
                           "columns": ["Patient Name", "Birthdate", "Relationship", "Eligibility", "Effective Date"],
                           "members": [member], "selectedMember": member},
        "networks": {"selected": "PPO Dentist", "offered_by_plan": ["PPO Dentist"]},
        "routine_procedures": {"rows": []},
        "coverages": {
            "coverage_rows": [{"procedure": "Diagnostic", "percentCovered": "100"},
                              {"procedure": "Preventive", "percentCovered": "100"},
                              {"procedure": "Minor Restorative", "percentCovered": "80"},
                              {"procedure": "Major Restorative", "percentCovered": "50"},
                              {"procedure": "Periodontics", "percentCovered": "80"},
                              {"procedure": "Orthodontic Services", "percentCovered": "50"}],
            "procedure_code_search": {"codes_requested": ", ".join(requested), "failed_codes": "",
                                      "codes_not_in_portal": "D7960", "results": results}},
        "exclusions_and_limitations": {"records": []},
        "maximums_and_deductibles": {"accumulationPeriodType": "Calendar Year", "rows": [
            {"type": "Maximum", "category": "Orthodontic", "name": "orthodontics",
             "individual": {"amount": 2000, "used": 0, "remaining": 2000},
             "family": {"amount": 0, "used": 0, "remaining": 0},
             "from": "01/01/2026", "to": "12/31/2026", "isLifetime": True, "isMaximum": True,
             "description": "on orthodontic services."},
            {"type": "Maximum", "category": "General", "name": "All, except orthodontics",
             "individual": {"amount": 2000, "used": 100, "remaining": 1900},
             "family": {"amount": 0, "used": 0, "remaining": 0},
             "from": "01/01/2026", "to": "12/31/2026", "isLifetime": False, "isMaximum": True,
             "description": "on all services, except orthodontic services."},
            {"type": "Deductible", "category": "General",
             "name": "All, except exams, preventive, X-rays, sealants, and orthodontics",
             "individual": {"amount": 50, "used": 0, "remaining": 50},
             "family": {"amount": family_deductible, "used": 0, "remaining": family_deductible},
             "from": "01/01/2026", "to": "12/31/2026", "isLifetime": False, "isMaximum": False,
             "description": "The Deductible does not apply to oral exams, preventive services, X-rays, "
                            "brush biopsy, sealants, and orthodontic services."}]},
        "ortho_information": {
            "network": "PPO Dentist", "ortho_age_limit_under": subscriber_max - 1 if subscriber_max else None,
            "ortho_age_limit_note": f"Orthodontic age limit for this patient is covered for age "
                                    f"{subscriber_max - 1} and under for the following networks: PPO Dentist",
            "orthoAgeLimitConfig": [{"networks": ["PPO Dentist"], "subscriberMaxAge": subscriber_max,
                                     "subscriberMinAge": 0, "subscriberRule": "Birth Day",
                                     "spouseMaxAge": subscriber_max, "minorMaxAge": subscriber_max}],
            "orthoPaymentSchedule": {}, "notes": []},
        "more_information": {"client_benefit_information": {"display_fields": {
            "plan": "TESTP", "payor_id": "TESTP", "clientName": "Test Group", "clientNumber": "11111-0001",
            "product": "Delta Dental PPO (Point-of-Service)"}}},
        "crawl_statistics": {"status": "COMPLETE"},
    }


def tk_with(code, pct=None, limits=None):
    codes = []
    for c, p, cat, lim in _TK_CODES:
        if c == code:
            p, lim = (pct or p), (limits if limits is not None else lim)
        codes.append((c, p, cat, lim))
    return tk_export(codes=codes)


print()
print("Toolkit")
r, F, G, Q = fill(tk_export())
check("carrier", r["carrier"], "delta_toolkit")
# BPO 12/17: RELATION TO INSURED is left blank on Jefferson's form, every relationship.
check("RELATION TO INSURED left blank (BPO 12/17), and kept blank by the panel",
      (F.get("demographic.relationToInsured"), r["keep_blank"]), (None, ["demographic.relationToInsured"]))
check("…Subscriber / Dependent: blank too",
      [fill(tk_export(relationship=rel))[1].get("demographic.relationToInsured") for rel in ("Subscriber", "Dependent")],
      [None, None])
check("INS PLAN NAME left blank (tracker 12/17)", F.get("insuranceDetails.planName"), None)
check("FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers",
      [F.get("insuranceDetails.familyDeductibleAppliesPrev"), F.get("insuranceDetails.familyDeductibleAppliesDiag")],
      [F.get("insuranceDetails.individualDeductibleAppliesPrev"),
       F.get("insuranceDetails.individualDeductibleAppliesDiag")])
check("…and they are answered (No / No)",
      [F.get("insuranceDetails.familyDeductibleAppliesPrev"), F.get("insuranceDetails.familyDeductibleAppliesDiag")],
      ["No", "No"])
_f0 = fill(tk_export(family_deductible=0))[1]
check("…family deductible $0 under an individual one: three times it (user 12/16), so answered",
      (_f0.get("insuranceDetails.familyDeductible"), _f0.get("insuranceDetails.familyDeductibleAppliesPrev")),
      ("150", "No"))
_none = tk_export(family_deductible=0)
for _row in _none["maximums_and_deductibles"]["rows"]:
    if _row["type"] == "Deductible":
        _row["individual"] = {"amount": 0, "used": 0, "remaining": 0}
check("…no deductible at all: left blank",
      "insuranceDetails.familyDeductibleAppliesPrev" in fill(_none)[1], False)
check("$/% (ortho) $", F.get("benefitsInfo.orthoMaximumUnit"), "$")
check("D7960 0: retired, not in the Toolkit; D7961 / D7962 Not Covered", G.get(("D7960", "percentage")), "0")
check("…D7961 covered 80% → D7960 80%", fill(tk_with("D7961", pct="80%"))[2].get(("D7960", "percentage")), "80%")
check("share Freq with Routine Exams? left blank until operations confirm (tracker 12/17)",
      Q.get("DoesitshareFreqwithRoutineExams?"), None)
check("Pre-Molars Covered? No: sealants on first / second permanent molars", Q.get("Pre-MolarsCovered?"), "No")
check("…bicuspids named → Yes",
      fill(tk_with("D1351", limits=["Sealants are payable for permanent bicuspids and molars for age 13 and under."]))[3]
      .get("Pre-MolarsCovered?"), "Yes")
check("Do Partial Dentures share frequency with Dentures? Yes: one limit for full and partial",
      Q.get("DoPartialDenturessharefrequencywithDentures?"), "Yes")
check("…partials limited on their own → left blank",
      "DoPartialDenturessharefrequencywithDentures?" in fill(tk_export(codes=[
          (c, p, cat, ["Partial dentures are limited to once in a seven year period."] if c in ("D5211", "D5213")
           else lim) for c, p, cat, lim in _TK_CODES]))[3], False)
# Always blank on Jefferson's form since user 12/24 (every carrier, every patient).
check("If Yes Covered as Major? blank (user 12/24; was No from perio surgery 80%)",
      Q.get("IfYesCoveredasMajor?"), None)
check("…perio surgery at the Major % → still blank",
      fill(tk_export(codes=[(c, "50%" if c in ("D4240", "D4260", "D4266") else p, cat, lim)
                            for c, p, cat, lim in _TK_CODES]))[3].get("IfYesCoveredasMajor?"), None)
check("Ortho Waiting Period: No (no waiting period on the ortho codes)", Q.get("WaitingPeriod:"), "No")
check("…a waiting period stated → left blank", "WaitingPeriod:" in fill(tk_export(waiting="12 Months"))[3], False)
check("Adult Ortho Coverage blank (user 12/24); Subscriber row Yes: ortho to age 98",
      [Q.get("AdultOrthoCoverage"), G.get(("SubscriberAgeLimit?", "covered"))], [None, "Yes"])
check("Subscriber Age Limit? 98; D8090 / D8040 Age Limit 98",
      [G.get(("SubscriberAgeLimit?", "ageLimit")), G.get(("D8090", "ageLimit")), G.get(("D8040", "ageLimit"))],
      ["98", "98", "98"])
_, _, g18, q18 = fill(tk_export(subscriber_max=19))
check("…subscriber's ortho ends at 18 → Adult blank, Subscriber row No, no adult ages",
      [q18.get("AdultOrthoCoverage"), g18.get(("SubscriberAgeLimit?", "covered")),
       g18.get(("SubscriberAgeLimit?", "ageLimit")), g18.get(("D8090", "ageLimit"))], [None, "No", "19", None])
check("…D8090 Not Covered → Adult still blank",
      fill(tk_with("D8090", pct="Not Covered"))[3].get("AdultOrthoCoverage"), None)
check("D4910 covered? Yes; D8040's left blank (tracker 12/17)",
      [G.get(("D4910", "covered")), G.get(("D8040", "covered"))], ["Yes", None])
check("Is Oral Surgery a Covered Benefit? blank (user 12/24)", Q.get("IsOralSurgeryaCoveredBenefit?"), None)
check("nothing the report asked for is dropped as 'not on Jefferson's form'",
      [d["item"] for d in r["not_on_jefferson_form"]
       if "BPO 12/17" not in d["why"] and "user 12/24" not in d["why"]
       and any(w in d["item"] for w in ("relation", "planName", "familyDeductible", "orthoMaximumUnit", "D7960",
                                       "share", "Molars", "Partial", "Major", "WaitingPeriod", "AdultOrtho",
                                       "Subscriber", "D8090", "D8040 age"))], [])

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
if __name__ == "__main__":
    sys.exit(1 if FAILED else 0)
