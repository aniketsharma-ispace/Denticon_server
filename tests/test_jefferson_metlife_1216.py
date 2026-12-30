"""
Jefferson's Fill Form on MetLife: four questions no MetLife fill answered,
though the export states them on nearly every plan (user, 12/16, after the
accuracy check over the stored MetLife scrapes).

Synthetic exports only; no patient data.

  * Pre-Molars Covered?: D1351's tooth clause ("PERMANENT MOLARS ONLY" → No,
    "MOLARS AND BICUSPIDS" → Yes); no clause / Not Covered → blank.
  * Does it share Freq with Routine Exams?: D0140's footnote, "share" → Yes,
    "do not share" → No; printed on another row → still read.
  * D4910_Shared_Freq_Prophy: "The combined limit is N" → Yes above 0, No at 0.
  * Adult Ortho Coverage and the Subscriber Age Limit? row's Yes/No:
    "Employee: Not Covered" → No, "Employee: No age limit" → Yes, ortho not
    covered → No, an age stated for the employee → blank.

The rest of the 12/16 check: limits worded per quadrant / tooth / sealant;
copay plans' dollar amounts not sent as %; 0% + NA → NC; frequencies stated
per age band read for the patient's age; "PER 1 PERIOD" as a year; D0140 /
D0150 History from the footnote; ortho not covered with no ortho rows;
no deductible card → $0; waiting period class by class; ortho used capped.
"""

import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sabrina.jefferson import prefill as J  # noqa: E402
from sabrina.jefferson.prefill import GRID_QUESTIONS, build_prefill  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


def proc(code, freq, lvl="80%", age="0-99", footnote=None):
    p = {"procedure_code": code, "description": code, "frequency_limit": freq, "benefit_level": lvl,
         "age_limit": age, "deductible": "NO", "late_date_of_service": "—", "network_fee": "N/A",
         "patient_responsibility": "20%"}
    if footnote is not None:
        p["footnote"] = footnote
    return p


SHARE = "* Problem focused/limited oral exams share frequency with comprehensive oral exams."
NO_SHARE = "* Problem focused/limited oral exams do not share frequency with comprehensive oral exams."
NO_AGE_LIMIT = ("Child: 26, End Of Month Student: 26, End Of Month "
                "Employee: No age limit Spouse: No age limit")
DEPENDENTS_ONLY = ("Child: 19, End Of Month Student: 19, End Of Month "
                   "Employee: Not Covered Spouse: Not Covered")


def export(d1351="1 TIME IN 60 MONTHS, PERMANENT MOLARS ONLY, EXCLUDING WISDOM TEETH", d0140_note=SHARE,
           combined="4", ortho_covered=True, ortho_age=DEPENDENTS_ONLY, extra=(), dob="01/01/1980",
           waiting=None, ortho_rows=True, deductible=True, covered_services=(),
           ortho_used="$ 0.00 used to date", relationship="Subscriber"):
    procs = [proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
             proc("D0140", "2 TIMES IN 1 CALENDAR YEAR", "100%", footnote=d0140_note),
             proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
             proc("D4910", "4 TIMES IN 1 CALENDAR YEAR"),
             *([proc("D8080", "No Limitations", "50%" if ortho_covered else "N/A", "0-19")] if ortho_rows else []),
             *extra]
    if d1351 is not None:
        procs.append(proc("D1351", d1351, "100%", "0-19"))
    provisions = [
        {"rule": "Benefit Period", "value": "CALENDAR YEAR Start Date: 01/01/2026 End Date: 12/31/2026"},
        {"rule": "Orthodontic Coverage",
         "value": f"Orthodontics is {'' if ortho_covered else 'not '}covered under this plan "
                  "Percentage considered at initial ortho placement: 20%"},
    ]
    if combined is not None:
        provisions.append({"rule": "Cleanings and Periodontal Maintenance",
                           "value": "This plan combines the frequency limitation for cleanings and periodontal "
                                    f"maintenance visits. The combined limit is {combined}"})
    if ortho_age is not None:
        provisions.append({"rule": "Maximum age for orthodontics", "value": ortho_age})
    if waiting is not None:
        provisions.append({"rule": "Waiting Period", "value": waiting})
    no_card = {"total": "N/A", "used": "N/A", "remaining": "N/A"}
    return {
        "subscriber_info": {"name": "Test Subscriber", "dob": "01/01/1980", "relation": "Subscriber"},
        "metlife_data": {
            "patient": {"name": "Test Subscriber", "dob": dob, "relationship": relationship},
            "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "TEST CO",
                             "start_date": "01/01/2026", "end_date": "N/A", "subscriber_id": "XXXXXXX0000"},
            "provider_info": {"provider_network_status": "In-Network"},
            "financials_network": "In-Network",
            "financials": {
                "annual_max": {"total": "$ 1500.00 total", "used": "$ 0.00 used to date",
                               "remaining": "$ 1500.00 remaining"},
                "deductible_ind": {"total": "$ 50.00 total", "used": "$ 0.00 used to date",
                                   "remaining": "$ 50.00 remaining"} if deductible else dict(no_card),
                "deductible_fam": {"total": "$ 150.00 total", "used": "$ 0.00 used to date",
                                   "remaining": "$ 150.00 remaining"} if deductible else dict(no_card),
                "ortho_lifetime": {"category": "Orthodontics", "total": "$ 1500.00 total",
                                   "used": ortho_used, "remaining": "$ 0.00 remaining"},
            },
            "covered_services": list(covered_services),
            "provisions": provisions,
        },
        "benefit_coverage": {"provider_network_status": "In-Network", "procedure_categories": [],
                             "codes_not_returned": [], "procedures": procs},
    }


def answers(raw):
    r = build_prefill(raw, "In")
    q = {x["question"]: x["value"] for x in r["questions"]}
    g = {(x["code"], x["column"]): x["value"] for x in r["grid"]}
    return {
        "premolars": q.get("Pre-MolarsCovered?"),
        "d0140": q.get("DoesitshareFreqwithRoutineExams?"),
        "d4910": q.get("D4910_Shared_Freq_Prophy"),
        "adult": q.get("AdultOrthoCoverage"),
        "subscriber": g.get(("SubscriberAgeLimit?", "covered")),
    }


print("── Pre-Molars Covered? (D1351's tooth clause) ──")
check("PERMANENT MOLARS ONLY stays blank", answers(export())["premolars"], None)
check("MOLARS AND BICUSPIDS stays blank",
      answers(export(d1351="1 TIME IN 36 MONTHS, PERMANENT MOLARS AND BICUSPIDS ONLY, EXCLUDING WISDOM TEETH"))
      ["premolars"], None)
check("'1 sealant per permanent 1st & 2nd non-restored molars' stays blank",
      answers(export(d1351="1 sealant per permanent 1st & 2nd non-restored molars in 60 months"))["premolars"], None)
check("no tooth clause, Not Covered, or no D1351 → blank",
      [answers(export(d1351=v))["premolars"] for v in ("1 TIME IN 60 MONTHS", "*NOT COVERED", None)],
      [None, None, None])

print("── Does it share Freq with Routine Exams? (D0140's footnote) ──")
check("share / do not share / no footnote all stay blank",
      [answers(export(d0140_note=v))["d0140"] for v in (SHARE, NO_SHARE, None)], [None, None, None])
moved = export(d0140_note=None)
moved["benefit_coverage"]["procedures"].append(proc("D1120", "2 TIMES IN 1 CALENDAR YEAR", "100%",
                                                    footnote=NO_SHARE))
check("the footnote printed on another row stays blank", answers(moved)["d0140"], None)

print("── D4910_Shared_Freq_Prophy (combined limit) ──")
check("combined limit 4 / 1 → Yes, 0 → No, no provision → blank",
      [answers(export(combined=v))["d4910"] for v in ("4", "1", "0", None)], ["Yes", "Yes", "No", None])
not_combined = export(combined=None)
not_combined["metlife_data"]["provisions"].append(
    {"rule": "Cleanings and Periodontal Maintenance",
     "value": "This plan does not combine the frequency limitation for cleanings and periodontal maintenance visits."})
check("a plan that doesn't combine them → No", answers(not_combined)["d4910"], "No")

print("── Adult Ortho Coverage / Subscriber Age Limit? ──")
# Adult Ortho Coverage: always blank on Jefferson's form since user 12/24 (every
# carrier, every patient); the Subscriber row's Yes/No is still answered.
check("Employee: Not Covered → Adult blank, Subscriber No",
      (answers(export())["adult"], answers(export())["subscriber"]), (None, "No"))
a = answers(export(ortho_age=NO_AGE_LIMIT))
check("Employee: No age limit → Adult blank, Subscriber Yes", (a["adult"], a["subscriber"]), (None, "Yes"))
a = answers(export(ortho_covered=False, ortho_age=None))
check("orthodontics not covered → Adult blank, Subscriber No", (a["adult"], a["subscriber"]), (None, "No"))
a = answers(export(ortho_age="Child: 19, End Of Treatment Student: 19, End Of Treatment "
                             "Employee: 19, End Of Treatment Spouse: 19, End Of Treatment"))
check("an age stated for the employee → blank (neither Yes nor No)", (a["adult"], a["subscriber"]), (None, None))
a = answers(export(ortho_age="Child: 19, End Of Month Employee: Not Covered Spouse: No age limit"))
check("spouse covered without limit, employee not → Adult blank, Subscriber No",
      (a["adult"], a["subscriber"]), (None, "No"))
a = answers(export(ortho_age=None))
check("ortho covered, no age provision → blank", (a["adult"], a["subscriber"]), (None, None))

print("── Jefferson / MetLife fields marked to remain blank ──")
metlife_blanks = export(extra=[
    proc("D8080", "No Limitations", "50%"),
    proc("D8090", "No Limitations", "50%"),
    proc("D8040", "No Limitations", "50%"),
    proc("D4921", "1 TIME IN 60 MONTHS", "80%"),
    proc("D9932", "1 TIME IN 60 MONTHS", "50%"),
    proc("D9933", "1 TIME IN 60 MONTHS", "50%"),
    proc("D9934", "1 TIME IN 60 MONTHS", "50%"),
    proc("D9935", "1 TIME IN 60 MONTHS", "50%"),
])
metlife_result = build_prefill(metlife_blanks, "In")
metlife_grid = {(item["code"], item["column"]): item["value"] for item in metlife_result["grid"]}
metlife_questions = {item["question"]: item["value"] for item in metlife_result["questions"]}
metlife_question_names = {GRID_QUESTIONS[key] for key in {
    "crowns_downgraded_molars", "d0120_d0140_share_freq", "premolar_sealants",
    "posterior_composites_covered", "posterior_composite_downgrade",
    "composite_downgrade_molars", "ceramic_crowns_covered", "porcelain_posterior_downgrade",
}}
check("listed Yes/No clause questions are omitted",
      sorted(metlife_question_names.intersection(metlife_questions)), [])
check("D4910 remains omitted while ortho percentages and covered cells fill",
      (sorted(code for code, _column in metlife_grid if code in {"D4910"}),
       [(code, metlife_grid.get((code, "percentage")), metlife_grid.get((code, "covered")))
        for code in ("D8080", "D8090", "D8040")]),
      ([], [("D8080", "50%", "Yes"), ("D8090", "50%", "Yes"), ("D8040", "50%", "Yes")]))
check("D4921 Gingival Irrigation Covered cell stays blank while its percentage remains",
      (("D4921", "covered") in metlife_grid, ("D4921", "percentage") in metlife_grid),
      (False, True))
diagnostic_test_grid, _, _ = J._metlife_jefferson_blanks([
    {"code": "Diagnostic", "column": "percentage", "value": "100"},
    {"code": "D0220", "column": "percentage", "value": "80"},
    {"code": "PAs-D0220andD0230%?", "column": "percentage", "value": "80"},
    {"code": "D4921", "column": "covered", "value": "No"},
    {"code": "D4921", "column": "percentage", "value": "80"},
], [])
check("Diagnostic/D0220 cells stay blank; unrelated D4921 percentage remains",
      [(item["code"], item["column"]) for item in diagnostic_test_grid],
      [("D4921", "percentage")])
check("D9932-D9935 logical Yes/No cells stay blank while other cells fill",
      [(code, col) for code, col in sorted(metlife_grid)
       if code in {"D9932", "D9933", "D9934", "D9935"}],
      [(code, col) for code in ("D9932", "D9933", "D9934", "D9935")
       for col in ("frequency", "history", "percentage")])

print("── Jefferson / MetLife additional code frequencies ──")
code_benefits = {
    "D8040": ("50%", "No Limitations"),
    "D7220": ("80%", "No Limitations"),
    "D7250": ("80%", "No Limitations"),
    "D7510": ("80%", "No Limitations"),
    "D7960": ("80%", "No Limitations"),
    "D0180": ("100%", "2 TIMES IN 1 CALENDAR YEAR"),
    "D4240": ("80%", "1 TIME IN 36 MONTHS"),
    "D4249": ("80%", "1 TIME IN 36 MONTHS"),
    "D4261": ("80%", "1 TIME IN 36 MONTHS"),
    "D4263": ("80%", "1 TIME IN 36 MONTHS"),
    "D4264": ("80%", "1 TIME IN 36 MONTHS"),
    "D4266": ("80%", "1 TIME IN 36 MONTHS"),
    "D6069": ("50%", "1 TIME IN 60 MONTHS"),
    "D6100": ("50%", "No Limitations"),
    "D3320": ("80%", "No Limitations"),
    "D3332": ("80%", "No Limitations"),
    "D3347": ("80%", "No Limitations"),
    "D0171": ("N/A", "*NOT COVERED"),
    "D0351": ("N/A", "*NOT COVERED"),
    "D1354": ("100%", "ONCE PER LIFETIME"),
    "D2520": ("50%", "1 TIME IN 10 CALENDAR YEARS"),
    "D4267": ("80%", "1 TIME IN 36 MONTHS"),
    "D2920": ("80%", "No Limitations"),
    "D2991": ("N/A", "*NOT COVERED"),
    "D5940": ("N/A", "*NOT COVERED"),
    "D9311": ("80%", "No Limitations"),
    "D9945": ("80%", "No Limitations"),
    "D9932": ("50%", "2 TIMES IN 1 CALENDAR YEAR"),
    "D9933": ("50%", "2 TIMES IN 1 CALENDAR YEAR"),
    "D9934": ("50%", "2 TIMES IN 1 CALENDAR YEAR"),
    "D9935": ("50%", "2 TIMES IN 1 CALENDAR YEAR"),
    "D5510": ("50%", "No Limitations"),
    "D5760": ("50%", "NOT AVAILABLE"),
    "D5761": ("50%", "NOT AVAILABLE"),
}
code_result = build_prefill(export(extra=[
    proc(code, frequency, percentage)
    for code, (percentage, frequency) in code_benefits.items()
]), "In")
code_grid = {(item["code"], item["column"]): item["value"] for item in code_result["grid"]}
check("all 34 actionable code percentages are sent",
      sorted(code for code in code_benefits if (code, "percentage") in code_grid),
      sorted(code_benefits))
frequency_codes = set(code_benefits) - {"D8040", "D5760", "D5761"}
check("usable frequency values are sent; unavailable/not-on-form cells stay blank",
      sorted(code for code in code_benefits if (code, "frequency") in code_grid),
      sorted(frequency_codes))
check("not-covered codes retain explicit 0% / NC values",
      [code_grid.get((code, column)) for code in ("D0171", "D0351", "D2991", "D5940")
       for column in ("percentage", "frequency")],
      ["0", "NC"] * 4)

print("── Jefferson / MetLife Relation to Insured ──")
for relationship, expected in (("Self", None), ("Spouse", None), ("Subscriber", None),
                               ("Dependent", None), ("Child", None), ("Domestic Partner", None)):
    result = build_prefill(export(relationship=relationship), "In")
    relation = next((field["value"] for field in result["fields"]
                     if field["name"] == "demographic.relationToInsured"), None)
    check(f"{relationship} → {expected!r}", relation, expected)
    check(f"{relationship}: panel keeps blank only when no relationship is filled",
          result["keep_blank"],
          ["demographic.relationToInsured", "insuranceDetails.planType"])

check("Jefferson / MetLife Plan Type and Relation to Insured stay blank",
      [field["name"] for field in build_prefill(export(), "In")["fields"]
       if field["name"] in ("insuranceDetails.planType", "demographic.relationToInsured")],
      [])

# ══════════════════════════════════════════════════════════════════════════════
#  THE REST OF THE 12/16 ACCURACY CHECK
# ══════════════════════════════════════════════════════════════════════════════

def fill(raw):
    r = build_prefill(raw, "In")
    return ({f["name"]: f["value"] for f in r["fields"]}, {(g["code"], g["column"]): g["value"] for g in r["grid"]},
            {q["question"]: q["value"] for q in r["questions"]})


def years_ago(n):
    import datetime
    today = datetime.date.today()
    return f"{today.month:02d}/01/{today.year - n}"


print("── Frequencies worded per quadrant / tooth / sealant (Smile's reading) ──")
_f, g, _q = fill(export(extra=[proc("D4341", "1 per quadrant in any 60 month period"),
                               proc("D2950", "1 per tooth in 10 calendar years", "50%")],
                        d1351="1 sealant per permanent 1st & 2nd non-restored molars in 60 months"))
check("1X60Months / 1X10Years / 1X60Months, not the sentence",
      (g.get(("D4341", "frequency")), g.get(("D2950", "frequency")), g.get(("D1351", "frequency"))),
      ("1X60Months", "1X10Years", "1X60Months"))
_f, g, q = fill(export(d1351="PERMANENT MOLARS ONLY, EXCLUDING WISDOM TEETH"))
check("a tooth clause with no count: Frequency blank (was the sentence), Pre-Molars stays blank",
      (g.get(("D1351", "frequency")), g.get(("D1351", "percentage")), q.get("Pre-MolarsCovered?")),
      (None, "100%", None))

print("── Copay plan: dollar amounts are not a % ──")
copay = export(extra=[proc("D2160", "1 TIME IN 24 MONTHS", "$127.00"), proc("D2740", "1 TIME IN 5 CALENDAR YEARS", "$650.00"),
                      proc("D3310", "1 TIME IN 24 MONTHS", "$450.00"), proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "$82.00")])
copay["benefit_coverage"]["procedures"] = [p for p in copay["benefit_coverage"]["procedures"]
                                           if p["procedure_code"] != "D1110" or p["benefit_level"] != "100%"]
f, g, q = fill(copay)
check("$ codes: % blank (was '650%'), frequency still filled",
      (g.get(("D2740", "percentage")), g.get(("D1110", "percentage")), g.get(("D1110", "frequency"))),
      (None, None, "2X1Year"))
check("% codes on the same plan fill (D0120 100%, D8080 50%)",
      (g.get(("D0120", "percentage")), g.get(("D8080", "percentage"))), ("100%", "50%"))
check("Basic / Major blank (were 127 / 650), Preventive from D0120",
      (f.get("insuranceDetails.basic"), f.get("insuranceDetails.major"), f.get("insuranceDetails.preventive")),
      (None, None, "100"))
check("Is Endodontic Treatment a Covered Benefit? blank (user 12/24; was Yes: $450 for D3310)",
      q.get("IsEndodonticTreatmentaCoveredBenefit?"), None)

print("── A 0% code with Frequency NA is Not Covered ──")
_f, g, _q = fill(export(extra=[proc("D6010", "NA", "0%")]))
check("D6010 Frequency NC (was 'No Frequency'), % 0", (g.get(("D6010", "frequency")), g.get(("D6010", "percentage"))),
      ("NC", "0"))

print("── Frequencies stated per age band: the patient's ──")
BANDED = "2 PER 12 CONSECUTIVE MONTHS FOR CHILDREN, 1 PER 12 CONSECUTIVE MONTHS FOR ADULTS (LIBERAL INTERPRETATION)"
PERIOD = "2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1 PER 1 PERIOD FOR ADULTS (LIBERAL INTERPRETATION)"
banded = [proc("D1206", BANDED, "100%"), proc("D0274", PERIOD, "100%")]
_f, child, _q = fill(export(extra=banded, dob=years_ago(10)))
_f, adult, _q = fill(export(extra=banded, dob=years_ago(40)))
_f, unknown, _q = fill(export(extra=banded, dob=""))
check("a 10-year-old gets the children's band", (child.get(("D1206", "frequency")), child.get(("D0274", "frequency"))),
      ("2X12Months", "2X1Year"))
check("a 40-year-old gets the adults' band", (adult.get(("D1206", "frequency")), adult.get(("D0274", "frequency"))),
      ("1X12Months", "1X1Year"))
check("no date of birth: the most restrictive band, as before; 'PER 1 PERIOD' read as a year, not the sentence",
      (unknown.get(("D1206", "frequency")), unknown.get(("D0274", "frequency"))), ("1X12Months", "1X1Year"))

print("── D0140 / D0150 History shared when the footnote says so (Smile's reading) ──")
dated = [dict(proc("D0150", "2 TIMES IN 1 CALENDAR YEAR", "100%"), late_date_of_service="06/26/26")]
_f, g, _q = fill(export(extra=dated))
check("share: D0140 takes D0150's date", (g.get(("D0140", "history")), g.get(("D0150", "history"))),
      ("06/26/2026", "06/26/2026"))
_f, g, _q = fill(export(extra=dated, d0140_note=NO_SHARE))
check("do not share: D0140 keeps NH", g.get(("D0140", "history")), "NH")

print("── D4910 Shared Freq Prophy row History follows the combined limit ──")
for limit, expected in (("4", "09/25/2026"), ("0", "NH")):
    raw = export(combined=limit)
    for procedure in raw["benefit_coverage"]["procedures"]:
        if procedure["procedure_code"] == "D1110":
            procedure["late_date_of_service"] = "09/25/2026"
        elif procedure["procedure_code"] == "D4910":
            procedure["late_date_of_service"] = "—"
    _f, g, _q = fill(raw)
    row = GRID_QUESTIONS["prophy_perio_share_freq"]
    check(f"combined limit {limit}: question-row history", g.get((row, "history")), expected)

print("── Ortho not covered, no ortho rows returned (Smile's reading) ──")
_f, g, _q = fill(export(ortho_covered=False, ortho_age=None, ortho_rows=False))
check("D8080 / D8090 not-covered percentages read as 0",
      (g.get(("D8080", "percentage")), g.get(("D8090", "percentage"))), ("0", "0"))

print("── No deductible card: $0, whatever Covered Services says (Smile's reading) ──")
f, _g, _q = fill(export(deductible=False, covered_services=[
    {"category": "RESTORATIVE", "services": "Fillings",
     "in_network": "80% Deductible Applies : Yes", "out_of_network": "80% Deductible Applies : Yes"}]))
# Deductible Met? Yes for a $0 deductible: Smile's 12/07 rule, on Jefferson's
# MetLife since 12/17 (user: every MetLife of every client as Smile Partners).
check("deductibles and met amounts 0; Deductible Met? Yes (Smile's $0 rule, 12/17)",
      [f.get(k) for k in ("insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible",
                          "benefitsInfo.individualMetAmount", "benefitsInfo.familyMetAmount",
                          "benefitsInfo.individualDeductibleMet")], ["0", "0", "0", "0", "Yes"])

print("── Waiting period read class by class ──")
waits = [fill(export(waiting=w))[0].get("insuranceDetails.waitingPeriodFlag") for w in (
    "Basic and Preventive Care: Waiting period Major: No waiting period",
    "Basic and Preventive Care: No waiting period Major: No waiting period",
    "Basic and Preventive Care: No waiting period")]
check("'Basic and Preventive Care: Waiting period' → Yes (was No); none stated → No", waits, ["Yes", "No", "No"])

print("── Ortho used above the maximum: the maximum (Smile's reading) ──")
f, _g, _q = fill(export(ortho_used="$ 2000.00 used to date"))
check("$2,000 used of $1,500 → 1500", (f.get("benefitsInfo.orthoMaximumAmount"), f.get("benefitsInfo.orthoUsedAmount")),
      ("1500", "1500"))

print("── The rest of the fill is unchanged ──")
r = build_prefill(export(), "In")
check("selected MetLife questions are absent from Fill Form",
      [q["question"] for q in r["questions"]
       if q["question"] in metlife_question_names], [])
check("D4910 shared-frequency question remains available",
      any(q["question"] == "D4910_Shared_Freq_Prophy" for q in r["questions"]), True)
check("ORTHO MAXIMUM COVERED: Lifetime / Yearly only, never Yes / No (12/22)",
      all(f["value"] in ("Lifetime", "Yearly") for f in r["fields"]
          if f["name"] == "benefitsInfo.orthoMaximumCovered"), True)
smile = copy.deepcopy(export())
from sabrina.smile_partners.prefill import build_prefill as smile_prefill  # noqa: E402
check("Smile's MetLife fill doesn't get Jefferson's questions",
      [q["question"] for q in smile_prefill(smile, "In")["questions"]
       if q["question"] in ("Pre-MolarsCovered?", "AdultOrthoCoverage", "D4910_Shared_Freq_Prophy")], [])

print()
if FAILED:
    print(f"{len(FAILED)} failed:", *FAILED, sep="\n  ")
    sys.exit(1)
print("all passed")
