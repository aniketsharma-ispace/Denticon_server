"""
Star Dental: Delta Dental of New Jersey exports are audited and fill Star's
Fill Form (12/08: the Fill Form panel said "The Sabrina audit has no rules
for this portal export" on Star's form). Synthetic data only.

Star's DD NJ folder is Star's own DD RI folder reading this portal's export.
Only what the portal states is read (user decision, 11/30: portal-reading
rules only); Smile Partners' NJ defaults (payer ID 22189 and address, Seat
Date, "Not available on website", preventive in max Yes, 4 quads from
D4341's description, family deductible 3x, team history pairs) are checked
here to stay out.

Run:  python tests/test_star_ddnj.py
"""

import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.star_dental.carriers import carrier_rules
from sabrina.star_dental.carriers.delta_dental_nj import audit
from sabrina.star_dental.carriers.delta_dental_nj import portal as nj_portal
from sabrina.star_dental.portals.delta_dental_nj import _nj_frequency, _normalize_dd_nj_portal
from sabrina.star_dental.prefill import build_prefill as star_prefill
from sabrina.smile_partners.carriers import detect_carrier as smile_detect


_COMMON = ["Waiting Period remaining: - N/A",
           "For diagnostic requirements, please refer to the Required Documentation Chart below "
           "Eligible Benefits on this page -"]


def _lookup(code, cls, pays="100%", freq="N/A", age="No age limits", similar=None, history="N/A; Related",
            coverage="Covered", extra=()):
    variations = [f"Age limitations: - {age}"]
    if similar:
        variations.append(f"Similar Procedures: - {similar}")
    variations += _COMMON + list(extra)
    return {"code": code, "benefit_class": cls, "description": code, "coverage_type": coverage,
            "plan_pays": pays, "deductible": "No Deductible", "frequency": freq,
            "variations": variations, "treatment_history": history, "tooth_type": "Tooth Type N/A"}


def _row(cls, pays="100%", usage="", wait="N/A", ded="No"):
    return {"benefit_class": cls, "plan_pays": pays, "deductible": ded, "waiting_period": wait,
            "services_and_usage": usage}


def _export():
    return {
        "source": "Delta Dental NJ",
        "state_code": "NJ",
        "selected_network": "premier",
        "scraped_at": "2026-12-08T09:15:40.057Z",
        "patient_info": {
            "patient_name": "TEST PATIENT", "request_date": "Dec 8, 2026", "subscriber_number": "0000000001",
            "age": "40", "date_of_birth": "Jan 2, 1986", "coverage_status": "Active",
            "effective_date": "Oct 10, 2022", "eligible_through": "Dec 31, 9999",
            "coverage_level": "Family", "payment_level": "Constant", "cob_coverage_type": "Standard",
            "plan_type": "PPO Plus Premier", "group_number": "00000-00001", "group_name": "TEST GROUP",
            "claim_submit_time_limit_days": "365", "relationship": "",
            "individual_deductible": "$50.00 per year, $50.00 remains to be paid",
            "family_deductible": "$150.00 per year, $150.00 remains to be paid",
            "dependent_eligibility": "Through age 26", "student_eligibility": "Through age 26",
            "service_year": "Jan 1, 2026 through Dec 31, 2026",
            "individual_annual_maximum": "$155.00 used - $1,000.00 max 16% used - 84% max",
            "orthodontic_maximum": "",
        },
        "procedure_lookup": [
            _lookup("D0120", "Preventive and Diagnostic",
                    freq="2x Per Calendar Year - 1 out of 2 remaining for covered period",
                    similar="D0120-D0180, D9310, D9450", history="N/A; Related; D0120 - - - 05/18/2026"),
            _lookup("D0140", "Preventive and Diagnostic",
                    freq="2x Per Calendar Year - 1 out of 2 remaining for covered period",
                    similar="D0120-D0180, D9310, D9450"),
            _lookup("D0150", "Preventive and Diagnostic",
                    freq="2x Per Calendar Year - 1 out of 2 remaining for covered period",
                    similar="D0120-D0180, D9310, D9450"),
            _lookup("D0210", "Preventive and Diagnostic", freq="1x Per 60 Months", similar="D0210",
                    history="04/07/2025; Related; D0210 - 04/07/2025",
                    extra=["Frequency includes panoramic x-ray -"]),
            _lookup("D0330", "Preventive and Diagnostic", freq="1x Per 60 Months", similar="D0330"),
            _lookup("D1110", "Preventive and Diagnostic",
                    freq="3x Per Calendar Year - 2 out of 3 remaining for covered period", age="From age 14",
                    similar="D1110-D1120, D1201, D1205, D4346, D4910",
                    history="05/18/2026; 11/10/2025; Related; D1110 - 05/18/2026"),
            _lookup("D4910", "Perio Maintenance",
                    freq="3x Per Calendar Year - 2 out of 3 remaining for covered period",
                    similar="D1110-D1120, D1201, D1205, D4346, D4910"),
            _lookup("D2160", "Restorative", pays="80%", freq="1x Per 2 Years -",
                    similar="D2110-D2161, D2330-D2335, D2391-D2394"),
            _lookup("D2391", "Restorative", pays="80%", freq="1x Per 2 Years",
                    similar="D2110-D2161, D2330-D2335, D2391-D2394", coverage="Alternate benefit applies",
                    extra=["Alternate benefit applies -"]),
            {"code": "D2740", "status": "Not covered under plan", "plan_pays": "",
             "selected_network": "premier", "network_data_missing": True},
            _lookup("D4341", "General Periodontics", pays="80%", freq="1x Per 2 Years -",
                    similar="D4220, D4341-D4342"),
            _lookup("D9243", "Anesthesia", pays="80%", freq="3x Per Day - 3 out of 3 remaining"),
            {"code": "D8080", "status": "Not covered under plan"},
            {"code": "D8090", "status": "Not covered under plan"},
        ],
        "eligible_benefits": [{"category": "Unknown", "rows": [
            _row("Amalgam", "80%", "Frequency: 1 per tooth every 2 Years\nAge limit: None", ded="Yes"),
            _row("Full Mouth X-Ray", "100%", "Frequency: 1 per 60 Months\nLast Service Date: 04/07/2025\n"
                 "Similar procedures performed impact frequency limitations - D0210,D0330\nAge limit: None"),
            _row("Panoramic X-Rays", "100%", "Frequency: 1 per 60 Months\n"
                 "Similar procedures performed impact frequency limitations - D0210,D0330\nAge limit: None"),
            _row("Root Plane/Scale", "80%", "Frequency: 1 per quadrant every 2 Years\n"
                 "LL - 1 Remaining, LR - 1 Remaining, UL - 1 Remaining, UR - 1 Remaining\n"
                 "4 full quads allowed per day", ded="Yes"),
            _row("Dental Crowns", "N/A", "Not A Covered Benefit", ded="N/A"),
            _row("Orthodontics", "N/A", "Not A Covered Benefit", ded="N/A"),
        ]}],
        "eligible_benefits_all_networks": [
            {"benefit_class": "Amalgam", "networks": {"ppo": "80%", "premier": "80%", "out_of_network": "80%"}},
            {"benefit_class": "Root Plane/Scale",
             "networks": {"ppo": "80%", "premier": "80%", "out_of_network": "80%"}},
            {"benefit_class": "Dental Crowns", "plan_pays": "N/A", "deductible": "N/A",
             "waiting_period": "N/A", "services_and_usage": "Not A Covered Benefit"},
        ],
        "procedure_notes": ["This plan does not include a missing tooth exclusion and the plan will make a "
                            "benefit determination based on the completion date of service."],
        "data_warnings": [],
        "procedure_lookup_errors": [],
    }


def _with_ortho(raw, usage, pays="50%"):
    """The export with orthodontics covered, its Eligible Benefits row stating `usage`."""
    raw = copy.deepcopy(raw)
    rows = raw["eligible_benefits"][0]["rows"]
    for row in rows:
        if row["benefit_class"] == "Orthodontics":
            row.update(plan_pays=pays, deductible="No", services_and_usage=usage)
    age = usage.split("Age limit:")[-1].strip()
    age = {"None": "No age limits"}.get(age, age)
    raw["procedure_lookup"] = [p for p in raw["procedure_lookup"] if p["code"] not in ("D8080", "D8090")]
    raw["procedure_lookup"] += [
        _lookup(c, "Orthodontics", pays=pays, freq="1x Per Lifetime - 1 out of 1 remaining", age=age,
                similar="D8010-D8090") for c in ("D8080", "D8090")]
    raw["patient_info"]["orthodontic_maximum"] = "$0.00 used - $1,500.00 max 0% used - 100% max"
    return raw


def _cell(result, code, column):
    return next((g["value"] for g in result["grid"] if g["code"] == code and g["column"] == column), None)


def _field(result, name):
    return next((f["value"] for f in result["fields"] if f["name"] == name), None)


def _question(result, name):
    return next((q["value"] for q in result["questions"] if q["question"] == name), None)


def _audit_rows(sheet_fields, raw):
    parsed = {"fields": sheet_fields, "benefit_rows": {}, "fee_schedule": "", "marker_count": 99}
    result = audit.compare_sabrina_to_portal(parsed, raw)
    return {row["key"]: row for s in result["sections"] for row in s["rows"]}


class RecognisedForStar(unittest.TestCase):
    def test_goes_to_star_delta_dental_nj(self):
        self.assertEqual(carrier_rules(_export())[0], "delta_dental_nj")
        self.assertEqual(carrier_rules({"portal_data": _export()})[0], "delta_dental_nj")

    def test_smile_still_reads_its_own(self):
        self.assertEqual(smile_detect(_export()), "delta_dental_nj")

    def test_fill_form_no_longer_refused(self):
        self.assertEqual(star_prefill(_export(), "In")["carrier"], "delta_dental_nj")


class PortalReading(unittest.TestCase):
    def test_lookup_frequencies(self):
        self.assertEqual([_nj_frequency(t) for t in (
            "1x Per 2 Years -", "2x Per Calendar Year - 1 out of 2 remaining for covered period",
            "3x Per Day - 3 out of 3 remaining", "1x Per 60 Months", "1x Per Lifetime -")],
            ["1X2Years", "2X1Year", "3X1Day", "1X60Months", "1XLifetime"])
        result = star_prefill(_export(), "In")
        self.assertEqual([_cell(result, c, "frequency") for c in ("D0120", "D2391", "D9243")],
                         ["2X1Year", "1X2Years", "3X1Day"])

    def test_no_end_date_is_no_term_date(self):
        norm = _normalize_dd_nj_portal(_export())
        self.assertEqual(norm["metlife_data"]["plan_details"]["end_date"], "")
        self.assertIsNone(_field(star_prefill(_export(), "In"), "benefitsInfo.expirationDate"))
        rows = _audit_rows({"in_network": "In"}, _export())
        self.assertEqual(rows["term_date"]["status"], "match")

    def test_a_real_end_date_is_kept(self):
        raw = _export()
        raw["patient_info"]["eligible_through"] = "Mar 31, 2027"
        self.assertEqual(_field(star_prefill(raw, "In"), "benefitsInfo.expirationDate"), "03/31/2027")

    def test_not_covered_crowns(self):
        result = star_prefill(_export(), "In")
        self.assertEqual((_cell(result, "D2740", "percentage"), _cell(result, "D2740", "frequency")),
                         ("0", "NC"))


class StarConventions(unittest.TestCase):
    def setUp(self):
        self.result = star_prefill(_export(), "In")

    def test_share_questions_from_similar_procedure_lists(self):
        self.assertEqual([_question(self.result, q) for q in (
            "D0120andD0140sharefreq?", "FMXandPanosharefreq?", "ProphyandPeriomaintenancesharefreq?")],
            ["Yes", "Yes", "Yes"])

    def test_share_is_no_where_each_list_leaves_the_other_out(self):
        raw = _export()
        for p in raw["procedure_lookup"]:
            if p["code"] == "D1110":
                p["variations"][1] = "Similar Procedures: - D1110-D1120, D1201, D1205"
            if p["code"] == "D4910":
                p["variations"][1] = "Similar Procedures: - D4346, D4910"
        self.assertEqual(_question(star_prefill(raw, "In"), "ProphyandPeriomaintenancesharefreq?"), "No")

    def test_srp_quads_from_the_eligible_row(self):
        self.assertEqual(_question(self.result, "SRPQuadsperday?"), "4")
        raw = _export()
        for row in raw["eligible_benefits"][0]["rows"]:
            if row["benefit_class"] == "Root Plane/Scale":
                row["services_and_usage"] = "Frequency: 1 per quadrant every 2 Years"
        self.assertIsNone(_question(star_prefill(raw, "In"), "SRPQuadsperday?"))

    def test_ortho_age_ceilings(self):
        child = star_prefill(_with_ortho(_export(), "Age limit: Thru age 18"), "In")
        self.assertEqual(_cell(child, "DependentAgeLimit?", "ageLimit"), "18")
        self.assertIsNone(_cell(child, "SubscriberAgeLimit?", "ageLimit"))
        anyone = star_prefill(_with_ortho(_export(), "Age limit: None"), "In")
        self.assertEqual([_cell(anyone, r, "ageLimit") for r in ("DependentAgeLimit?", "SubscriberAgeLimit?")],
                         ["99", "99"])
        # Not covered: nothing on the form, the sheet's 0 agrees in the audit.
        self.assertIsNone(_cell(self.result, "DependentAgeLimit?", "ageLimit"))
        rows = _audit_rows({"dep_age_limit": "0", "subscriber_age_limit": "0", "in_network": "In"}, _export())
        self.assertEqual((rows["dep_age_limit"]["status"], rows["subscriber_age_limit"]["status"]),
                         ("match", "match"))

    def test_history_window(self):
        # D0210 / D0330 share 04/07/2025 (the eligible row's list), inside 1X60Months: NH is wrong.
        rows = _audit_rows({"d0210__hist": "NH", "d0330__hist": "NH", "in_network": "In"}, _export())
        self.assertEqual((rows["d0210__hist"]["status"], rows["d0330__hist"]["status"]),
                         ("mismatch", "mismatch"))
        raw = _export()
        for p in raw["procedure_lookup"]:
            if p["code"] == "D0210":
                p["treatment_history"] = "01/15/2019; Related"
        for row in raw["eligible_benefits"][0]["rows"]:
            row["services_and_usage"] = row["services_and_usage"].replace(
                "Last Service Date: 04/07/2025", "Last Service Date: 01/15/2019")
        rows = _audit_rows({"d0210__hist": "NH", "d0330__hist": "NH", "in_network": "In"}, raw)
        self.assertEqual((rows["d0210__hist"]["status"], rows["d0330__hist"]["status"]), ("match", "match"))


class SmileDefaultsStayOut(unittest.TestCase):
    """Values Smile Partners' NJ supplies without the portal stating them."""

    def setUp(self):
        self.result = star_prefill(_export(), "In")
        self.bd = nj_portal._portal_breakdown(_export())

    def test_no_payer_id_or_address(self):
        names = {f["name"] for f in self.result["fields"]}
        self.assertFalse(names & {"insuranceDetails.payerId", "insuranceDetails.street1",
                                  "insuranceDetails.city", "insuranceDetails.zip"})
        self.assertNotIn("INS E-Claim Payer ID", self.result["hints"])

    def test_no_default_seat_date_or_preventive_in_max(self):
        # Seat only where the portal says when it pays (12/09: the fixture's
        # note "benefit determination based on the completion date of service").
        self.assertEqual(_question(self.result, "Aremajorpaidatpreporseatdate?"), "Seat")
        raw = _export()
        raw["procedure_notes"] = ["This plan does not include a missing tooth exclusion."]
        self.assertIsNone(_question(star_prefill(raw, "In"), "Aremajorpaidatpreporseatdate?"))
        self.assertNotEqual(self.bd.get("prev_in_max"), "Yes")

    def test_no_family_deductible_derived(self):
        raw = _export()
        raw["patient_info"]["family_deductible"] = ""
        self.assertIsNone(_field(star_prefill(raw, "In"), "insuranceDetails.familyDeductible"))

    def test_no_ortho_deductible_or_lifetime_wording(self):
        self.assertIsNone(_field(self.result, "benefitsInfo.orthoDedAmount"))
        result = star_prefill(_with_ortho(_export(), "Age limit: Thru age 18"), "In")
        self.assertIsNone(_field(result, "benefitsInfo.orthoMaximumCovered"))
        self.assertEqual(_field(result, "benefitsInfo.orthoMaximumAmount"), "1500")

    def test_quads_only_from_the_eligible_row(self):
        # Smile reads 4 off D4341's description; Star only from "4 full quads allowed per day".
        rows = _audit_rows({"d4341__age": "4", "in_network": "In"}, _export())
        self.assertEqual((rows["d4341__age"]["portal"], rows["d4341__age"]["status"]), ("4", "match"))
        raw = _export()
        for row in raw["eligible_benefits"][0]["rows"]:
            if row["benefit_class"] == "Root Plane/Scale":
                row["services_and_usage"] = "Frequency: 1 per quadrant every 2 Years"
        rows = _audit_rows({"d4341__age": "4", "in_network": "In"}, raw)
        self.assertEqual(rows["d4341__age"]["status"], "not_in_portal")


class FillForm(unittest.TestCase):
    def test_network_from_the_pop_up_pick(self):
        result = star_prefill(_export(), "")
        self.assertEqual((result["network"], result["network_from_scrape"]), ("In", True))
        with self.assertRaises(ValueError):
            star_prefill(_export(), "Out")
        raw = _export()
        raw["selected_network"] = "out_of_network"
        self.assertEqual(star_prefill(raw, "")["network"], "Out")
        raw["selected_network"] = ""
        with self.assertRaises(ValueError):
            star_prefill(raw, "")                     # not stated: the user picks

    def test_form_cells(self):
        result = star_prefill(_export(), "")
        self.assertEqual([_field(result, n) for n in (
            "insuranceDetails.planType", "insuranceDetails.calendarorfiscal", "insuranceDetails.planDay",
            "insuranceDetails.planMonth", "insuranceDetails.preventive", "insuranceDetails.basic",
            "insuranceDetails.major", "benefitsInfo.effectiveDate", "insuranceDetails.yearlyMaxAmount",
            "benefitsInfo.yearlyMaxUsed", "insuranceDetails.individualDeductible",
            "insuranceDetails.familyDeductible", "insuranceDetails.familyDeductibleAppliesPrev",
            "insuranceDetails.waitingPeriodFlag")],
            ["PPO", "Calendar", "1", "January", "100", "80", "0", "10/10/2022", "1000", "155", "50",
             "150", "No", "No"])

    def test_fiscal_year(self):
        raw = _export()
        raw["patient_info"]["service_year"] = "May 1, 2026 through Apr 30, 2027"
        result = star_prefill(raw, "")
        self.assertEqual((_field(result, "insuranceDetails.calendarorfiscal"),
                          _field(result, "insuranceDetails.planDay")), ("Fiscal", "1"))

    def test_relation_only_when_stated(self):
        self.assertIsNone(_field(star_prefill(_export(), ""), "demographic.relationToInsured"))
        # Since 12/17 (BPO, every Star carrier): only Self / Spouse; a child is left blank.
        for wording, expected in (("Self", "Self"), ("Spouse", "Spouse"), ("Child of Insured", None),
                                  ("Dependent Child", None)):
            raw = _export()
            raw["patient_info"]["relationship"] = wording
            with self.subTest(wording=wording):
                self.assertEqual(_field(star_prefill(raw, ""), "demographic.relationToInsured"), expected)

    def test_questions(self):
        result = star_prefill(_export(), "")
        self.assertEqual([_question(result, q) for q in (
            "DoesMissingToothClauseApply?", "Posteriorcompositedowngrade?")], ["No", "Yes"])

    def test_waiting_periods_from_the_eligible_rows(self):
        self.assertEqual(star_prefill(_export(), "")["waiting_periods"], [])
        raw = _export()
        for row in raw["eligible_benefits"][0]["rows"]:
            if row["benefit_class"] == "Amalgam":
                row["waiting_period"] = "6 Months"
        result = star_prefill(raw, "")
        self.assertEqual([(r["applies_to"], r["period"], r["unit"]) for r in result["waiting_periods"]],
                         [("Basic", "6", "Months")])
        self.assertEqual(_field(result, "insuranceDetails.waitingPeriodFlag"), "Yes")


class StarUat1209(unittest.TestCase):
    """
    Star UAT 12/09 (Paul Rigby, DD NJ Premier): cells left blank although the
    export states them. A failed lookup reads its class row; a lookup printing
    no frequency reads its class row's, else "Frequency not available"; the
    portal's "paid upon Completion Date" is Seat; the Orthodontics row's
    "Deductible: No" is a $0 orthodontic deductible.
    """

    def setUp(self):
        raw = _export()
        raw["procedure_lookup"] = [p for p in raw["procedure_lookup"] if p["code"] != "D1110"] + [
            {"code": "D1110", "status": "Portal lookup failed", "portal_error_id": "x"},
            {"code": "D1120", "status": "Portal lookup failed", "portal_error_id": "x"},
            {"code": "D1351", "status": "Portal lookup failed", "portal_error_id": "x"},
            {"code": "D0230", "status": "Portal lookup failed", "portal_error_id": "x"},
            _lookup("D5212", "Major Services", pays="50%", extra=["This Service paid upon Completion Date -"]),
            _lookup("D9110", "Restorative", pays="80%"),
            _lookup("D5810", "Major Services", pays="", coverage="Not covered under plan"),
        ]
        rows = raw["eligible_benefits"][0]["rows"]
        rows += [
            _row("Prophylaxis", "100%", "Frequency: 4 per 1 Service Year\n3 of 4 remaining this period\n"
                 "Similar procedures performed impact frequency limitations - D1110,D1120,D1201,D1205,D4346,D4910"),
            _row("Sealants", "N/A", "Not A Covered Benefit", ded="N/A"),
            _row("Dentures and Partials", "50%", "Frequency: 1 per 7 Years\nAge limit: None", ded="Yes"),
        ]
        raw["eligible_benefits_all_networks"] += [
            {"benefit_class": "Prophylaxis", "networks": {"ppo": "100%", "premier": "90%", "out_of_network": "90%"}},
            {"benefit_class": "Dentures and Partials",
             "networks": {"ppo": "50%", "premier": "50%", "out_of_network": "50%"}},
        ]
        self.raw = raw
        self.result = star_prefill(raw, "In")

    def test_failed_lookup_reads_its_class_row(self):
        self.assertEqual([_cell(self.result, "D1110", c) for c in ("percentage", "frequency")], ["90%", "4X1Year"])
        self.assertEqual(_cell(self.result, "D1120", "percentage"), "90%")

    def test_failed_lookup_of_a_class_not_covered_is_nc(self):
        self.assertEqual([_cell(self.result, "D1351", c) for c in ("percentage", "frequency", "ageLimit")],
                         ["0", "NC", "0"])

    def test_failed_lookup_without_a_class_stays_blank(self):
        self.assertEqual([_cell(self.result, "D0230", c) for c in ("percentage", "frequency")], [None, None])

    def test_no_frequency_printed_reads_the_class_row(self):
        self.assertEqual(_cell(self.result, "D5212", "frequency"), "1X7Years")

    def test_no_frequency_printed_and_no_class_row_is_not_available(self):
        self.assertEqual(_cell(self.result, "D9110", "frequency"), "Frequency not available")
        self.assertEqual(_cell(self.result, "D5810", "frequency"), "NC")

    def test_prophy_perio_share_once_d1110_is_paid(self):
        self.assertEqual(_question(self.result, "ProphyandPeriomaintenancesharefreq?"), "Yes")

    def test_paid_upon_completion_date_is_seat(self):
        raw = copy.deepcopy(self.raw)
        raw["procedure_notes"] = []
        self.assertEqual(_question(star_prefill(raw, "In"), "Aremajorpaidatpreporseatdate?"), "Seat")
        for p in raw["procedure_lookup"]:
            p["variations"] = [v for v in p.get("variations", []) if "Completion" not in v]
        self.assertIsNone(_question(star_prefill(raw, "In"), "Aremajorpaidatpreporseatdate?"))

    def test_ortho_row_without_deductible_is_zero(self):
        result = star_prefill(_with_ortho(_export(), "Age limit: None"), "In")
        self.assertEqual([_field(result, "benefitsInfo.orthoDedAmount"),
                          _field(result, "benefitsInfo.orthoDedMetAmount")], ["0", "0"])
        raw = _with_ortho(_export(), "Age limit: None")
        for row in raw["eligible_benefits"][0]["rows"]:
            if row["benefit_class"] == "Orthodontics":
                row["deductible"] = "Yes"
        self.assertIsNone(_field(star_prefill(raw, "In"), "benefitsInfo.orthoDedAmount"))
        self.assertIsNone(_field(star_prefill(_export(), "In"), "benefitsInfo.orthoDedAmount"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
