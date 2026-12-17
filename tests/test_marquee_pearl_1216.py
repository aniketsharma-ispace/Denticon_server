"""
Marquee Dental (ClientID 12) and Pearl Street Dental Partners (ClientID 16):
the 12/16 fill reports (Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit,
UCCI for each), fields left blank although the export states them.

  * both: FAMILY PREVENTATIVE? / DIAGNOSTIC? = the individual answers; ortho
    Ded / Ded Met 0 on a plan with no deductible; the PAs row off D0220, else
    D0230; Subscriber Age Limit (Toolkit, UCCI, DD INS); DD NJ's Orthodontics
    "Deductible No"; DD RI's NC / 0 cells and no-ortho amounts; Toolkit NH
    from NO_HISTORY_ON_FILE; UCCI age-excluded codes 0.
  * Marquee: INS PLAN NAME, the ortho "$/%" and Amount Paid on Initial
    Install, the insured's name and DOB (DD INS).
  * Pearl Street: rows naming two codes filled from what their codes state
    alike, D4910's cells on D4910_Shared_Freq_Prophy, the SRP quadrants'
    NH, EMPLOYER NAME, the denture sentence on every denture code, D2991's
    "Ages 7 Thru 12", D4910 taking D1110's frequency only on the same dates.

Every export below is made up.

Run:  python tests/test_marquee_pearl_1216.py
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

import sabrina.marquee.prefill as MQ                                            # noqa: E402
import sabrina.pearl_street.prefill as PS                                       # noqa: E402

_failed = 0


def check(label, got, want):
    global _failed
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        _failed += 1
        print(f"         got  {got!r}\n         want {want!r}")


def carrier(client, name):
    return import_module(f"sabrina.{client}.carriers.{name}.prefill")


def cells(items):
    return {(g["code"], g["column"]): g["value"] for g in items if "code" in g}


def named(items):
    return {f["name"]: f["value"] for f in items if "name" in f}


CLIENTS = (("marquee", MQ), ("pearl_street", PS))

# ══════════════════════════════════════════════════════════════════════════════
print("── ENGINE: family answers, ortho deductible, Subscriber Age (both) ──")
for client, eng in CLIENTS:
    fields = [{"name": "insuranceDetails.individualDeductibleAppliesPrev", "value": "No", "source": "ded_prev"},
              {"name": "insuranceDetails.individualDeductibleAppliesDiag", "value": "Yes", "source": "ded_diag"}]
    check(f"{client}: FAMILY PREVENTATIVE? / DIAGNOSTIC? = the individual answers",
          named(eng._family_mirrors(fields)),
          {"insuranceDetails.individualDeductibleAppliesPrev": "No",
           "insuranceDetails.individualDeductibleAppliesDiag": "Yes",
           "insuranceDetails.familyDeductibleAppliesPrev": "No",
           "insuranceDetails.familyDeductibleAppliesDiag": "Yes"})
    own = fields + [{"name": "insuranceDetails.familyDeductibleAppliesPrev", "value": "Yes", "source": "cigna"}]
    check(f"{client}: a carrier's own family answer is kept",
          named(eng._family_mirrors(own))["insuranceDetails.familyDeductibleAppliesPrev"], "Yes")

    no_ded = {"indiv_ded": "0", "family_ded": "0"}
    covered = [{"code": "Coverage", "column": "percentage", "value": "50%"}]
    zero = [{"code": "Coverage", "column": "percentage", "value": "0"}]
    check(f"{client}: no deductible on the plan → Ortho Ded / Ded Met 0",
          named(eng._ortho_amounts([], covered, no_ded)),
          {"benefitsInfo.orthoDedAmount": "0", "benefitsInfo.orthoDedMetAmount": "0"})
    check(f"{client}: …also when ortho Coverage is 0 (UCCI age-excluded), but never Max / Used 0",
          named(eng._ortho_amounts([], zero, no_ded)),
          {"benefitsInfo.orthoDedAmount": "0", "benefitsInfo.orthoDedMetAmount": "0"})
    check(f"{client}: nothing when the export says nothing of ortho, or the plan has a deductible",
          (eng._ortho_amounts([], [], no_ded), eng._ortho_amounts([], covered, {"indiv_ded": "50"})), ([], []))
    check(f"{client}: Subscriber Age Limit: 99 → NAL, an age as stated",
          [c["value"] for v in ("99", "18") for c in eng.subscriber_age_cell(v, "x")], ["NAL", "18"])

check("Marquee: PAs row's % off D0220, else D0230 (form row D0230)",
      [(f["portal"], f.get("form_row")) for f in MQ.FORM_ONLY_SPEC if f["key"] == "pas_d0220_d0230"],
      [(("code", "D0220", "D0230"), "D0230")])
check("Marquee: the ortho $/%, Paid on Initial Install and the insured's fields have labels to be found by",
      [bool(MQ.FIELD_LABELS.get(n)) for n in (MQ.ORTHO_MAX_UNIT_FIELD, MQ.ORTHO_INITIAL_FIELD,
                                             "demographic.insuredFirstName", "demographic.insuredDob")],
      [True] * 4)

# ══════════════════════════════════════════════════════════════════════════════
print("── ENGINE: Pearl Street's two-code rows, D4910, SRP quadrants, Employer ──")
values = {"pair_d2930": "50%", "pair_d2931": "50%", "pair_d2930__freq": "1XLifetime", "pair_d2931__freq": "1X60Months",
          "pair_d5110": "60%", "pair_d5120": "60%", "pair_d9911": "0%", "pair_d9911__freq": "NC"}
got = cells(PS._pair_cells(values))
check("D2930/D2931: the % both codes state alike; Frequency left blank when they differ (DD MO)",
      (got.get(("D2930", "percentage")), got.get(("D2930", "frequency"))), ("50%", None))
check("D5110/D5120 60%, D9910/D9911 from the one code that states it (0, NC)",
      (got.get(("D5110/D5120", "percentage")), got.get(("D9910", "percentage")), got.get(("D9910", "frequency"))),
      ("60%", "0", "NC"))
fna = [{"code": "D5130", "column": "frequency", "value": "Frequency not available"},
       {"code": "D5140", "column": "frequency", "value": "Frequency not available"}]
check("a carrier's own cell for a code is its reading (DD RI's Frequency not available)",
      cells(PS._pair_cells({}, carrier_cells=fna)).get(("D5130/D5140", "frequency")), "Frequency not available")
check("D4910's Frequency / History land on D4910_Shared_Freq_Prophy (Sabrina007)",
      sorted((g["code"], g["column"]) for g in PS._to_pearl_street(
          [], [{"code": "D4910", "column": c, "value": v, "level": "plan", "source": "s", "label": "l"}
               for c, v in (("frequency", "2X1Year"), ("history", "NH"))], [])[1]),
      [("Sabrina007", "frequency"), ("Sabrina007", "history")])
check("D4341 History NH → NH on the four SRP quadrant rows; dates → nothing",
      ([g["code"] for g in PS._srp_quadrants([{"code": "D4341", "column": "history", "value": "NH"}])],
       PS._srp_quadrants([{"code": "D4341", "column": "history", "value": "01/02/2026"}])),
      (list(PS.SRP_QUADRANT_ROWS), []))
check("EMPLOYER NAME = INS GROUP NAME",
      named(PS._employer_name([{"name": "insuranceDetails.groupName", "value": "ACME CORP", "source": "g"}])),
      {PS.EMPLOYER_FIELD: "ACME CORP"})

# ══════════════════════════════════════════════════════════════════════════════
print("── TOOLKIT ──")


def tk_result(code, status="Covered", pct="100%", history=None, hstatus=None, freq=()):
    return {"procedureCode": code, "status": status, "percentCovered": pct,
            "utilization_history": list(history or []), "frequency": list(freq),
            "history_status": hstatus or ("HISTORY_RETURNED" if history else "NO_HISTORY_ON_FILE")}


TK = {
    "member_details": {"selectedMember": {"relationship": "Spouse"}},
    "more_information": {"client_benefit_information": {"display_fields": {"product": "Delta Dental PPO (Point-of-Service)"}}},
    "ortho_information": {
        "orthoAgeLimitConfig": [{"networks": ["PPO Dentist"], "subscriberMaxAge": 19}],
        "orthoPaymentSchedule": {"initialPayType": {"code": "P", "value": "Percentage"}, "initialPaymentPercent": 30,
                                 "paymentFrequencyType": {"code": "Q", "value": "Quarterly"}}},
    "coverages": {"procedure_code_search": {"results": [
        tk_result("D0330"), tk_result("D2740", pct="90%"), tk_result("D0120", history=["12/14/2026"]),
        tk_result("D9310", hstatus="NOT_RETURNED_BY_PORTAL"),
        tk_result("D1110", history=["12/14/2026", "06/17/2026"],
                  freq=["Prophylaxes (cleanings) are payable twice per calendar year."]),
        tk_result("D4910", pct="85%", history=["06/17/2026", "12/14/2026"]),
    ]}},
}
TK_VALUES = {"ortho_coverage": "50%", "d4910": "85%", "d1110__freq": "2X1Year"}
for client in ("marquee", "pearl_street"):
    tk = carrier(client, "delta_toolkit")
    got = cells(tk._no_history_on_file(TK))
    check(f"{client}: NO_HISTORY_ON_FILE → NH on rows with a History cell (D0330, D2740 on Marquee)",
          sorted(c for c, _ in got), sorted(c for c in ("D0330", "D2740")
                                            if "history" in (import_module(f"sabrina.{client}.prefill")
                                                             .FORM_GRID.get(c) or ("", set()))[1]))
    check(f"{client}: …never for NOT_RETURNED_BY_PORTAL (D9310) or a code with dates (D0120)",
          [c for c, _ in got if c in ("D9310", "D0120")], [])
    check(f"{client}: subscriberMaxAge 19 → 18; 0 → nothing; 99 → no ceiling",
          [tk._subscriber_ortho_age({"ortho_information": {"orthoAgeLimitConfig": [{"subscriberMaxAge": a}]}})
           for a in (19, 0, 99)], ["18", None, "99"])

mtk = carrier("marquee", "delta_toolkit")._fill_report_1216(TK, TK_VALUES)
check("Marquee Toolkit: Relation Spouse, INS PLAN NAME, $/% %, Paid on Initial Install 30",
      {k: v for k, v in named(mtk).items()},
      {"demographic.relationToInsured": "Spouse", "insuranceDetails.planName": "Delta Dental PPO (Point-of-Service)",
       MQ.ORTHO_MAX_UNIT_FIELD: "%", MQ.ORTHO_INITIAL_FIELD: "30"})
check("Marquee Toolkit: Subscriber Age Limit 18", cells(mtk).get(("SubscriberAgeLimit?", "ageLimit")), "18")
check("Marquee Toolkit: no ortho amounts or age when ortho is not covered",
      [x for x in carrier("marquee", "delta_toolkit")._fill_report_1216(TK, {"ortho_coverage": "Not Covered"})
       if x.get("code") == "SubscriberAgeLimit?" or x.get("name") in (MQ.ORTHO_MAX_UNIT_FIELD, MQ.ORTHO_INITIAL_FIELD)],
      [])

ptk = carrier("pearl_street", "delta_toolkit")
check("Pearl Toolkit: D4910 with D1110's very dates and no frequency → D1110's (2X1Year)",
      [(g["code"], g["value"], g.get("replace")) for g in ptk._shared_perio_frequency(TK, TK_VALUES)],
      [("D4910", "2X1Year", True)])
other = {**TK, "coverages": {"procedure_code_search": {"results": [
    tk_result("D1110", history=["12/14/2026"]), tk_result("D4910", pct="85%", history=["03/01/2026"])]}}}
check("…not when the dates differ (Jefferson's rule: D4910 keeps its own)", ptk._shared_perio_frequency(other, TK_VALUES), [])
check("Pearl Toolkit: Relation Self for the subscriber",
      named(ptk._fill_report_1216({**TK, "member_details": {"selectedMember": {"relationship": "Subscriber"}}},
                                  TK_VALUES)).get("demographic.relationToInsured"), "Self")

ptk_portal = import_module("sabrina.pearl_street.portals.delta_toolkit")
DENTURES = "Full and partial dentures are limited to once in a five year period."
check("Pearl Toolkit reader: the denture sentence governs D5120 / D5130 / D5140 / D5211 / D5225 / D5226 (1X5Years)",
      ([ptk_portal._phrase_applies(c, DENTURES) for c in ("D5120", "D5130", "D5140", "D5211", "D5225", "D5226")],
       ptk_portal._frequency_from_text(DENTURES)), ([True] * 6, "1X5Years"))
check("…not crowns", ptk_portal._phrase_applies("D2740", DENTURES), False)

# ══════════════════════════════════════════════════════════════════════════════
print("── UCCI ──")
UCCI_VIEW = {"benefit_coverage": {"procedures": [
    {"procedure_code": "D1510", "benefit_level": "", "frequency_limit": "", "_ucci_age_excluded": True},
    {"procedure_code": "D2930", "benefit_level": "", "frequency_limit": "1XLifetime", "_ucci_age_excluded": True},
    {"procedure_code": "D8080", "benefit_level": "", "frequency_limit": "", "_ucci_age_excluded": True},
    {"procedure_code": "D1110", "benefit_level": "100%", "frequency_limit": "2X1Year", "_ucci_age_excluded": False},
]}}
pu = cells(carrier("pearl_street", "ucci")._age_excluded_cells(UCCI_VIEW))
check("Pearl UCCI: age-excluded codes → 0 (D1510, D2930, D8080 on the ortho Coverage)",
      (pu.get(("D1510", "percentage")), pu.get(("D2930", "percentage")), pu.get(("Coverage", "percentage"))),
      ("0", "0", "0"))
check("…D1510 with no frequency → Frequency not available; a stated one is left alone; covered codes untouched",
      (pu.get(("D1510", "frequency")), pu.get(("D2930", "frequency")), pu.get(("D1110", "percentage"))),
      ("Frequency not available", None, None))


def d8080(*rows):
    return {"procedures": {"D8080": {"policy_details": [{"type": t, "description": d} for t, d in rows]}}}


CANCEL = "Canceled Enrollment Benefits Cease"
for client in ("marquee", "pearl_street"):
    u = carrier(client, "ucci")
    check(f"{client} UCCI: Subscriber Age from the row that takes in subscribers",
          [u._subscriber_ortho_age(d8080((CANCEL, "All Members To Any Age ~ Ortho Related"))),
           u._subscriber_ortho_age(d8080((CANCEL, "Dependent ~ Age 21 And Older ~ Ortho Related"),
                                         (CANCEL, "Student, Spouse, Selected Reserve & Irr Service Members ~ "
                                                  "Age 23 And Older ~ Month End ~ Ortho Related"))),
           u._subscriber_ortho_age(d8080((CANCEL, "Dependent ~ Age 19 And Older ~ Ortho Related")))],
          ["99", "23", None])
check("Marquee UCCI: \"25% Initial Pay ~ Quarterly Payments\" → 25",
      carrier("marquee", "ucci")._initial_pay_percent(
          d8080(("Reimbursement Method", "25% Initial Pay ~ Quarterly Payments ~ Lump Sum $1,000 Or Less"))), "25")
pu_portal = import_module("sabrina.pearl_street.portals.ucci")
check("Pearl UCCI reader: \"Ages 1 Thru 6 ~ … Ages 7 Thru 12\" → 12; \"Under 19\" still 18",
      (pu_portal._age_limit(["2 Per Tooth ~ Ages 1 Thru 6 ~ 1 Per Tooth ~ Ages 7 Thru 12 ~ Per 12 Months"]),
       pu_portal._age_limit(["1 Per Tooth ~ Per 3 Years ~ Under 19 Years Of Age"])), ("12", "18"))

# ══════════════════════════════════════════════════════════════════════════════
print("── DD INS / DD MO (Marquee) ──")
DDINS = {
    "primary_patient": {"plan": "Delta Dental PPO", "static_fields": {"Member type": "Dependent"}},
    "tabs": {
        "family_members": [
            {"name": "Pat Doe", "static_fields": {"Member type": "Dependent", "Date of birth": "06/03/2003"}},
            {"name": "Sam Doe", "static_fields": {"Member type": "Subscriber", "Date of birth": "05/05/1969"}}],
        "plan_provisions": [{"provision_name": "Orthodontic Age Limit",
                             "description": "Click here for age limits.;Child and adult ;no age limit"}]},
}
dd = carrier("marquee", "delta_dental")._fill_report_1216(DDINS, {"ortho_coverage": "50%"})
check("Marquee DD INS: INS PLAN NAME and the family list's Subscriber as the insured",
      named(dd), {"insuranceDetails.planName": "Delta Dental PPO", "demographic.insuredFirstName": "Sam",
                  "demographic.insuredLastName": "Doe", "demographic.insuredDob": "05/05/1969"})
check("Marquee DD INS: \"Child and adult ;no age limit\" → Subscriber Age NAL",
      cells(dd).get(("SubscriberAgeLimit?", "ageLimit")), "NAL")
check("…not when ortho is not covered",
      cells(carrier("marquee", "delta_dental")._fill_report_1216(DDINS, {"ortho_coverage": "0"})), {})
mo = carrier("marquee", "delta_mo").form_only(
    {}, {"_raw": {"member_details": {"plan_name": "PLAN_123", "relationship": "Spouse"}}})
check("Marquee DD MO: INS PLAN NAME = member_details.plan_name", named(mo).get("insuranceDetails.planName"), "PLAN_123")

# ══════════════════════════════════════════════════════════════════════════════
print("── DD NJ / DD RI (both) ──")


def nj(pays, ded):
    return {"eligible_benefits": [{"category": "Unknown", "rows": [
        {"benefit_class": "Orthodontics", "plan_pays": pays, "deductible": ded}]}]}


for client in ("marquee", "pearl_street"):
    n = carrier(client, "delta_dental_nj")
    check(f"{client} DD NJ: Orthodontics 50%, Deductible No → Ortho Ded / Ded Met 0; else nothing",
          (named(n._no_ortho_deductible(nj("50%", "No"))), n._no_ortho_deductible(nj("50%", "Yes")),
           n._no_ortho_deductible(nj("N/A", "No"))),
          ({"benefitsInfo.orthoDedAmount": "0", "benefitsInfo.orthoDedMetAmount": "0"}, [], []))

    ri = carrier(client, "delta_dental_ri")

    def ri_view(maximums, procs):
        return {"_raw_export": {"financials": {"maximums": maximums},
                                "benefit_coverage": {"procedures": procs}}}

    nc = [{"procedure_code": c, "coverage_status": "NOT COVERED", "frequency": "NC"} for c in ("D8010", "D8080")]
    annual = [{"category": "Annual Maximum", "total": "$1,200.00"}]
    check(f"{client} DD RI: no ortho maximum row and every ortho code NOT COVERED → Lifetime Max / Used 0",
          named(ri._no_ortho_amounts(ri_view(annual, nc), {})),
          {"benefitsInfo.orthoMaximumAmount": "0", "benefitsInfo.orthoUsedAmount": "0"})
    check(f"{client} DD RI: …nothing with an ortho maximum row, or an ortho code covered",
          (ri._no_ortho_amounts(ri_view(annual + [{"category": "Elective Orthodontic Lifetime Maximum",
                                                   "total": "$2,500.00"}], nc), {}),
           ri._no_ortho_amounts(ri_view(annual, nc + [{"procedure_code": "D8090",
                                                       "coverage_status": "COVERED"}]), {})),
          ([], []))

mri = cells(carrier("marquee", "delta_dental_ri")._not_covered_cells(
    {"_raw_export": {"benefit_coverage": {"procedures": [
        {"procedure_code": "D6058", "coverage_status": "NOT COVERED", "frequency": "Frequency not available"},
        {"procedure_code": "D9223", "coverage_status": "LOOKUP UNAVAILABLE", "frequency": "NC"},
        {"procedure_code": "D2740", "coverage_status": "COVERED", "frequency": "1X60Months"}]}}},
    {}))
check("Marquee DD RI: NOT COVERED D6058 → Frequency NC; LOOKUP UNAVAILABLE D9223 (NC) → 0; covered untouched",
      (mri.get(("D6058", "frequency")), mri.get(("D9223", "percentage")), mri.get(("D2740", "frequency"))),
      ("NC", "0", None))

print("all passed" if not _failed else f"{_failed} failed")
sys.exit(1 if _failed else 0)
