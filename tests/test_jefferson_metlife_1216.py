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
           combined="4", ortho_covered=True, ortho_age=DEPENDENTS_ONLY):
    procs = [proc("D0120", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
             proc("D0140", "2 TIMES IN 1 CALENDAR YEAR", "100%", footnote=d0140_note),
             proc("D1110", "2 TIMES IN 1 CALENDAR YEAR", "100%"),
             proc("D4910", "4 TIMES IN 1 CALENDAR YEAR"),
             proc("D8080", "No Limitations", "50%" if ortho_covered else "N/A", "0-19")]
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
    return {
        "subscriber_info": {"name": "Test Subscriber", "dob": "01/01/1980", "relation": "Subscriber"},
        "metlife_data": {
            "patient": {"name": "Test Subscriber", "dob": "01/01/1980", "relationship": "Subscriber"},
            "plan_details": {"network": "PDP PLUS", "group_number": "123456", "employer_group": "TEST CO",
                             "start_date": "01/01/2026", "end_date": "N/A", "subscriber_id": "XXXXXXX0000"},
            "provider_info": {"provider_network_status": "In-Network"},
            "financials_network": "In-Network",
            "financials": {
                "annual_max": {"total": "$ 1500.00 total", "used": "$ 0.00 used to date",
                               "remaining": "$ 1500.00 remaining"},
                "deductible_ind": {"total": "$ 50.00 total", "used": "$ 0.00 used to date",
                                   "remaining": "$ 50.00 remaining"},
                "deductible_fam": {"total": "$ 150.00 total", "used": "$ 0.00 used to date",
                                   "remaining": "$ 150.00 remaining"},
                "ortho_lifetime": {"category": "Orthodontics", "total": "$ 1500.00 total",
                                   "used": "$ 0.00 used to date", "remaining": "$ 1500.00 remaining"},
            },
            "covered_services": [],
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
check("PERMANENT MOLARS ONLY → No", answers(export())["premolars"], "No")
check("MOLARS AND BICUSPIDS → Yes",
      answers(export(d1351="1 TIME IN 36 MONTHS, PERMANENT MOLARS AND BICUSPIDS ONLY, EXCLUDING WISDOM TEETH"))
      ["premolars"], "Yes")
check("'1 sealant per permanent 1st & 2nd non-restored molars' → No",
      answers(export(d1351="1 sealant per permanent 1st & 2nd non-restored molars in 60 months"))["premolars"], "No")
check("no tooth clause, Not Covered, or no D1351 → blank",
      [answers(export(d1351=v))["premolars"] for v in ("1 TIME IN 60 MONTHS", "*NOT COVERED", None)],
      [None, None, None])

print("── Does it share Freq with Routine Exams? (D0140's footnote) ──")
check("share → Yes, do not share → No, no footnote → blank",
      [answers(export(d0140_note=v))["d0140"] for v in (SHARE, NO_SHARE, None)], ["Yes", "No", None])
moved = export(d0140_note=None)
moved["benefit_coverage"]["procedures"].append(proc("D1120", "2 TIMES IN 1 CALENDAR YEAR", "100%",
                                                    footnote=NO_SHARE))
check("the footnote printed on another row is still read", answers(moved)["d0140"], "No")

print("── D4910_Shared_Freq_Prophy (combined limit) ──")
check("combined limit 4 / 1 → Yes, 0 → No, no provision → blank",
      [answers(export(combined=v))["d4910"] for v in ("4", "1", "0", None)], ["Yes", "Yes", "No", None])
not_combined = export(combined=None)
not_combined["metlife_data"]["provisions"].append(
    {"rule": "Cleanings and Periodontal Maintenance",
     "value": "This plan does not combine the frequency limitation for cleanings and periodontal maintenance visits."})
check("a plan that doesn't combine them → No", answers(not_combined)["d4910"], "No")

print("── Adult Ortho Coverage / Subscriber Age Limit? ──")
check("Employee: Not Covered → No (both)",
      (answers(export())["adult"], answers(export())["subscriber"]), ("No", "No"))
a = answers(export(ortho_age=NO_AGE_LIMIT))
check("Employee: No age limit → Yes (both)", (a["adult"], a["subscriber"]), ("Yes", "Yes"))
a = answers(export(ortho_covered=False, ortho_age=None))
check("orthodontics not covered → No (both)", (a["adult"], a["subscriber"]), ("No", "No"))
a = answers(export(ortho_age="Child: 19, End Of Treatment Student: 19, End Of Treatment "
                             "Employee: 19, End Of Treatment Spouse: 19, End Of Treatment"))
check("an age stated for the employee → blank (neither Yes nor No)", (a["adult"], a["subscriber"]), (None, None))
a = answers(export(ortho_age="Child: 19, End Of Month Employee: Not Covered Spouse: No age limit"))
check("spouse covered without limit, employee not → Adult Yes, Subscriber No",
      (a["adult"], a["subscriber"]), ("Yes", "No"))
a = answers(export(ortho_age=None))
check("ortho covered, no age provision → blank", (a["adult"], a["subscriber"]), (None, None))

print("── The rest of the fill is unchanged ──")
r = build_prefill(export(), "In")
check("the questions are on Jefferson's form (none listed as not on it)",
      [d["item"] for d in r["not_on_jefferson_form"]
       if d["item"] in ("Pre-MolarsCovered?", "DoesitshareFreqwithRoutineExams?", "D4910_Shared_Freq_Prophy",
                        "AdultOrthoCoverage", "SubscriberAgeLimit? covered")], [])
check("Ortho Covered stays Yes / No", [f["value"] for f in r["fields"]
                                       if f["name"] == "benefitsInfo.orthoMaximumCovered"], ["Yes"])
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
