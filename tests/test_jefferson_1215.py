"""
Jefferson's Fill Form: the fields the 12/15 fill reports (Material/Sabrinaa
Int: DD RI, UCCI) found blank although the export states them.

Synthetic exports only (the reports' plan shapes, made-up members); no
patient data.

Every carrier (sabrina/jefferson/prefill.py):
  * Sabrina's Ortho Maximum Covered input is "IS ORTHODONTICS A COVERED
    BENEFIT?" on Jefferson's form: it gets Yes / No, never Lifetime / Yearly.
  * The question rows' own cells: "Is Arestin Covered Same Day as SRPs?"
    History (D4381), "D4910_Shared_Freq_Prophy" History (D4910 + D1110),
    "Do Partial Dentures share frequency with Dentures?" Percentage (D5211).
  * The PAs - D0220 and D0230 row's Percentage, also sent by its label.
DD RI: FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers,
  NC on a NOT COVERED code with frequency N/A, 0 on LOOKUP UNAVAILABLE.
UCCI: FAMILY answers, Pre-Molars Covered?, and the shared-frequency questions
  from each code's Related Procedures group.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

from sabrina.jefferson.prefill import (  # noqa: E402
    build_prefill, _question_row_cells, _ortho_covered_field, PAS_ROW,
)

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


def grid(r):
    return {(g["code"], g["column"]): g["value"] for g in r["grid"]}


def qs(r):
    return {q["question"]: q["value"] for q in r["questions"]}


def fields(r):
    return {f["name"]: f["value"] for f in r["fields"]}


ARESTIN, PROPHY, PARTIALS = ("IsArestinCoveredSameDayasSRPs?", "D4910_Shared_Freq_Prophy",
                             "DoPartialDenturessharefrequencywithDentures?")

print("── Every carrier: the engine ──")
g = [{"code": "D4381", "column": "percentage", "value": "0"},
     {"code": "D4910", "column": "percentage", "value": "80%"},
     {"code": "D4910", "column": "history", "value": "03/02/2026"},
     {"code": "D1110", "column": "percentage", "value": "100%"},
     {"code": "D1110", "column": "history", "value": "11/20/2026, 01/05/2025"},
     {"code": "D5211", "column": "percentage", "value": "60%"},
     {"code": "D0220", "column": "percentage", "value": "100%"}]
cells = {(c["code"], c["column"]): c["value"] for c in _question_row_cells({}, g)}
check("Arestin same day as SRPs? History: NH (D4381 answered, no date)", cells.get((ARESTIN, "history")), "NH")
check("D4910_Shared_Freq_Prophy History: D4910's and D1110's dates, newest first",
      cells.get((PROPHY, "history")), "11/20/2026, 03/02/2026, 01/05/2025")
check("Partial Dentures share frequency? Percentage: D5211's %", cells.get((PARTIALS, "percentage")), "60%")
check("PAs row Percentage: D0220's %, by the row's label", cells.get((PAS_ROW, "percentage")), "100%")
check("…D4381's dates from its own reading when the row has no History cell",
      {(c["code"], c["column"]): c["value"]
       for c in _question_row_cells({"qrow__d4381_hist": "07/09/2026"}, g)}.get((ARESTIN, "history")),
      "07/09/2026")
check("…nothing for a code the portal did not answer",
      _question_row_cells({}, [{"code": "D0120", "column": "percentage", "value": "100%"}]), [])

f, dropped = _ortho_covered_field(
    [{"name": "benefitsInfo.orthoMaximumCovered", "value": "Lifetime", "level": "appointment"}],
    [{"question": "IsOrthodonticsaCoveredBenefit?", "value": "Yes"}])
# 12/22 (Jefferson Cigna fill): benefitsInfo.orthoMaximumCovered is the ORTHO MAXIMUM
# COVERED dropdown; it gets Lifetime / Yearly by name, never the Yes / No.
check("ORTHO MAXIMUM COVERED: Lifetime by name, no Yes sent to it (12/22)",
      [(x["name"], x["value"]) for x in f], [("benefitsInfo.orthoMaximumCovered", "Lifetime")])
check("…nothing listed as not sent", [d["value"] for d in dropped], [])
f, dropped = _ortho_covered_field(
    [{"name": "benefitsInfo.orthoMaximumCovered", "value": "Yearly", "level": "appointment"}], [])
check("…Yearly the same way",
      [(x["name"], x["value"]) for x in f], [("benefitsInfo.orthoMaximumCovered", "Yearly")])
f, dropped = _ortho_covered_field([], [{"question": "IsOrthodonticsaCoveredBenefit?", "value": "Yes"}])
check("…no Lifetime / Yearly: the field stays blank (the Yes keeps its own row)", f, [])


print("── DD RI ──")


def _ri(code, status, pct, freq="N/A", history=(), description=""):
    return {"procedure_code": code, "description": description, "coverage_status": status,
            "coverage_percentage": pct, "deductible_applies": "N/A", "waiting_period": "N/A",
            "alternate_benefit": "N/A", "frequency": freq, "age_limit": "N/A",
            "history": [{"service_date": d} for d in history]}


def ri_export():
    return {
        "ddri_data": True,
        "patient": {"name": "TEST MEMBER", "subscriber_name": "TEST MEMBER", "member_id": "0000000001",
                    "dob": "01/01/1970", "relationship": "Subscriber"},
        "plan_details": {"employer_group": "TEST GROUP", "group_number": "0000 - 0000",
                         "effective_date": "01/01/2020", "network_status": "Delta Dental PPO Plus PremierTM",
                         "major_services_paid_on": "Seat Date"},
        "financials": {
            "maximums": [{"category": "Annual Maximum", "total": "$2,000.00", "used": "$400.00"},
                         {"category": "Orthodontic Lifetime Maximum", "total": "$2,000.00", "used": "$0.00"}],
            "deductibles": [{"category": "Individual Deductible", "total": "$50.00", "used": "$50.00"},
                            {"category": "Family Deductible", "total": "$150.00", "used": "$50.00"}],
        },
        "benefit_coverage": {"procedures": [
            _ri("D0120", "COVERED", "100%", "Twice per calendar year"),
            _ri("D0220", "COVERED", "100%"),
            _ri("D1110", "COVERED", "100%", "Twice per calendar year"),
            _ri("D0351", "NOT COVERED", "N/A"),
            _ri("D2194", "NOT COVERED", "N/A"),
            _ri("D4381", "NOT COVERED", "0%", "NC"),
            _ri("D4910", "COVERED", "80%", "Twice per calendar year", ["05/01/2026"]),
            _ri("D5211", "COVERED", "60%", "Once every 60 months"),
            _ri("D8080", "COVERED", "50%"),
            _ri("D9311", "LOOKUP UNAVAILABLE", "N/A", "NC", description="LOOKUP UNAVAILABLE"),
        ]},
        "benefit_categories": [
            {"category": "PREVENTIVE", "services": [
                {"procedure": "Cleaning", "deductible_applies": "No", "frequency_limitations": "Twice per calendar year"},
                {"procedure": "Space maintainers", "deductible_applies": "Yes", "frequency_limitations": "N/A"}]},
            {"category": "DIAGNOSTIC", "services": [
                {"procedure": "Oral exam", "deductible_applies": "No", "frequency_limitations": "Twice per calendar year"},
                {"procedure": "Bitewings", "deductible_applies": "No", "frequency_limitations": "N/A"}]},
        ],
        "missing_tooth_clause": "No",
    }


r = build_prefill(ri_export(), "In")
G, Q, F = grid(r), qs(r), fields(r)
check("FAMILY DIAGNOSTIC? = the individual answer (No), a family deductible being listed",
      [F.get("insuranceDetails.individualDeductibleAppliesDiag"), F.get("insuranceDetails.familyDeductibleAppliesDiag")],
      ["No", "No"])
check("…preventive Varies (Cleaning No, Space maintainers Yes): neither IND nor FAMILY sent",
      [F.get("insuranceDetails.individualDeductibleAppliesPrev"), F.get("insuranceDetails.familyDeductibleAppliesPrev")],
      [None, None])
nofam = ri_export()
nofam["financials"]["deductibles"] = nofam["financials"]["deductibles"][:1]
check("…no family deductible listed: FAMILY DIAGNOSTIC? left blank",
      fields(build_prefill(nofam, "In")).get("insuranceDetails.familyDeductibleAppliesDiag"), None)
check("D0351 / D2194 NOT COVERED, frequency N/A → 0 / NC / NH",
      [G.get((c, col)) for c in ("D0351", "D2194") for col in ("percentage", "frequency", "history")],
      ["0", "NC", "NH"] * 2)
check("D9311 LOOKUP UNAVAILABLE (frequency NC) → % 0", [G.get(("D9311", "percentage")), G.get(("D9311", "frequency"))],
      ["0", "NC"])
check("Arestin same day as SRPs? History NH; D4910_Shared_Freq_Prophy History = D4910's date",
      [G.get((ARESTIN, "history")), G.get((PROPHY, "history"))], ["NH", "05/01/2026"])
check("Partial Dentures share frequency? Percentage 60% (D5211)", G.get((PARTIALS, "percentage")), "60%")
check("PAs row Percentage 100% by its label, beside D0220's own cell",
      [G.get((PAS_ROW, "percentage")), G.get(("D0220", "percentage"))], ["100%", "100%"])
check("PAs row is found by its label", next(g["form_labels"] for g in r["grid"] if g["code"] == PAS_ROW),
      ["PAs - D0220 and D0230 %*", "PAs*D0220*D0230*"])
check("ORTHO MAXIMUM COVERED Lifetime; Is Orthodontics a Covered Benefit? Yes on its own row (12/22)",
      [F.get("benefitsInfo.orthoMaximumCovered"), Q.get("IsOrthodonticsaCoveredBenefit?")], ["Lifetime", "Yes"])


print("── UCCI ──")


def _uc(covered, pct, limitations, groups=(), history=()):
    return {"procedure_name": "",
            "details": {"covered": covered, "coverage_or_copay": pct, "coverage_lines": [pct],
                        "limitations": list(limitations), "applies_to_deductible": "No",
                        "applies_to_maximum": "Yes"},
            "related_groups": [{"limitation": lim, "codes": [{"code": c} for c in codes]} for lim, codes in groups],
            "history": [{"date": d, "procedure_code": c} for d, c in history]}


_PARTIALS = ["D5110", "D5120", "D5211", "D5212", "D5213", "D5214"]


def uc_export():
    return {
        "source": "UCCI",
        "scraped_at": "2026-12-15T10:00:00.000Z",
        "patient_info": {"patient_name": "TEST MEMBER", "dob": "01/01/1980", "age": "46", "member_id": "000000001",
                         "relationship": "SPOUSE", "network_status": "In",
                         "policyholder": "TEST SUBSCRIBER", "subscriber_name": "TEST SUBSCRIBER"},
        "deductibles_and_maximums": [
            {"benefit": "Family Deductible", "coverage": "$150 Per Calendar Year"},
            {"benefit": "Individual Deductible", "coverage": "$50 Per Calendar Year"},
            {"benefit": "Individual Maximum", "coverage": "$1,000 Per Lifetime ~ Ortho related"},
            {"benefit": "Individual Maximum", "coverage": "$1,500 Per Calendar Year"},
        ],
        "financial_accumulators": [],
        "coordination_and_other_benefits": ["Missing Tooth Clause - will not apply"],
        "procedures": {
            "D0120": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D0120", "D0145", "D0150", "D0180"])]),
            "D0140": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D0140", "D0160"])]),
            "D0220": _uc("Yes", "80%", ["No Frequency Limitation"]),
            "D1110": _uc("Yes", "100%", ["2 Per 12 Months"], [("2 Per 12 Months", ["D1110", "D1120"])]),
            "D1351": _uc("No", "0%", ["No Coverage Due to Age Limitation",
                                      "1 Per Tooth ~ Per 36 Months ~ Under 15 Years Of Age ~ Permanent Molars"],
                         [("1 Per Tooth ~ Per 36 Months ~ Under 15 Years Of Age ~ Permanent Molars", ["D1351"])]),
            "D2740": _uc("Yes", "50%", ["1 Per Tooth ~ Per 60 Months", "Alternate Benefit Provision ~ Will Apply"]),
            "D2791": _uc("Yes", "50%", ["1 Per Tooth ~ Per 60 Months", "Alternate Benefit Provision ~ Will Apply"]),
            "D4381": _uc("Yes", "80%", ["8 Per Lifetime"], [("8 Per Lifetime", ["D4381"])]),
            "D4910": _uc("Yes", "80%", ["4 Per 12 Months ~ In Addition To Routine Prophylaxis"],
                         [("4 Per 12 Months ~ In Addition To Routine Prophylaxis", ["D4910"])]),
            "D5211": _uc("Yes", "50%", ["1 Per 60 Months"], [("1 Per 60 Months", _PARTIALS)]),
            "D8080": _uc("Yes", "50%", ["--"]),
        },
    }


r = build_prefill(uc_export(), "In")
G, Q, F = grid(r), qs(r), fields(r)
check("FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? = the individual answers (No / No)",
      [F.get("insuranceDetails.familyDeductibleAppliesPrev"), F.get("insuranceDetails.familyDeductibleAppliesDiag")],
      ["No", "No"])
nf = uc_export()
nf["deductibles_and_maximums"] = nf["deductibles_and_maximums"][1:]
check("…no Family Deductible row: the family answers are left blank",
      [fields(build_prefill(nf, "In")).get(f"insuranceDetails.familyDeductibleApplies{x}") for x in ("Prev", "Diag")],
      [None, None])
check("Pre-Molars Covered? No: 'Permanent Molars' (read past the sealant age too)", Q.get("Pre-MolarsCovered?"), "No")
pm = uc_export()
pm["procedures"]["D1351"]["details"]["limitations"][1] = "1 Per Tooth ~ Per 36 Months ~ Permanent Molars and Premolars"
check("…premolars named → Yes", qs(build_prefill(pm, "In")).get("Pre-MolarsCovered?"), "Yes")
check("Does it share Freq with Routine Exams? No (D0140's group: D0140, D0160)",
      Q.get("DoesitshareFreqwithRoutineExams?"), "No")
ex = uc_export()
ex["procedures"]["D0140"]["related_groups"][0]["codes"].append({"code": "D0120"})
check("…D0120 in D0140's group → Yes", qs(build_prefill(ex, "In")).get("DoesitshareFreqwithRoutineExams?"), "Yes")
check("D4910_Shared_Freq_Prophy No ('In Addition To Routine Prophylaxis')", Q.get(PROPHY), "No")
pp = uc_export()
pp["procedures"]["D4910"] = _uc("Yes", "80%", ["4 Per 12 Months"], [("4 Per 12 Months", ["D4910", "D1110"])])
check("…D1110 in D4910's group → Yes", qs(build_prefill(pp, "In")).get(PROPHY), "Yes")
check("Do Partial Dentures share frequency with Dentures? Yes (D5110 / D5120 in the partials' group)",
      Q.get(PARTIALS), "Yes")
check("…and its Percentage 50% (D5211)", G.get((PARTIALS, "percentage")), "50%")
check("crown downgrade rows not answered (D2791 carries the same alternate-benefit line)",
      [Q.get("IsD2740(AllCeramic/PorcelainCrown)DowngradedToD2791(BaseMetalCrown)orsimilar?"),
       Q.get("Ceramic/PorcelainCrownsdowngraded?")], [None, None])
check("ORTHO MAXIMUM COVERED: never the Yes / No (12/22)",
      F.get("benefitsInfo.orthoMaximumCovered") in (None, "Lifetime", "Yearly"), True)
check("Arestin same day as SRPs? History NH (D4381 covered, no date)", G.get((ARESTIN, "history")), "NH")
check("PAs row Percentage 80% by its label", G.get((PAS_ROW, "percentage")), "80%")
check("nothing asked for is dropped as 'not on Jefferson's form'",
      [d["item"] for d in r["not_on_jefferson_form"]
       if any(w in d["item"] for w in ("family", "Molars", "share", "Shared", "Partial", "Arestin", "PAs"))], [])

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
