"""
Star Dental: Delta Dental of Rhode Island exports are audited and fill Star's
Fill Form (11/30, Michael Durand). Synthetic data only.

Star's DD RI folder is Star's own Delta Dental folder reading this portal's
export. Only what the portal states is read (user decision, 11/30: portal-
reading rules only); the scraper's own defaults (preventive in max "Yes",
D4341 quads "4", ortho deductible "0") and Smile Partners' DD RI defaults
(family deductible 3×, COB Standard, LOOKUP UNAVAILABLE as Not Covered) are
checked here to stay out.

Run:  python tests/test_star_ddri.py
"""

import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.star_dental.carriers import carrier_rules
from sabrina.star_dental.carriers.delta_dental_ri import audit
from sabrina.star_dental.carriers.delta_dental_ri import portal as ri_portal
from sabrina.star_dental.portals.delta_dental_ri import _normalize_ddri_portal
from sabrina.star_dental.prefill import build_prefill as star_prefill
from sabrina.smile_partners.prefill import build_prefill as smile_prefill


def _proc(code, status="COVERED", pct="100 %", freq="N/A", age="N/A", line=None, details=None,
          history=(), waiting="None", alt="No"):
    row = {"procedure_code": code, "description": code, "coverage_status": status,
           "coverage_percentage": pct, "deductible_applies": "No", "waiting_period": waiting,
           "alternate_benefit": alt, "frequency": freq, "age_limit": age,
           "history": [{"service_date": d} for d in history]}
    if line:
        row["frequency_source"] = line
        row["frequency_details"] = details or ""
    return row


def _export():
    return {
        "ddri_data": True,
        "patient": {"name": "TEST PATIENT", "subscriber_name": "TEST PATIENT", "member_id": "0001234500",
                    "dob": "N/A", "relationship": "N/A"},
        "plan_details": {
            "insurance_name": "Delta Dental of Rhode Island", "payor_id": "05029",
            "insurance_address": "P.O. Box 1517, Providence, RI 02901-1517",
            "insurance_phone": "N/A", "fee_schedule": "N/A",
            "employer_group": "TEST GROUP", "group_number": "1234 - 0001", "effective_date": "N/A",
            "termination_date": "N/A", "network_status": "Delta Dental PPO Plus PremierTM",
            "benefit_network_scope": "In Network", "plan_type": "National Coverage",
            "calendar_year": "01/01/2026 - 12/31/2026", "plan_year_start": "January",
            "orthodontic_deductible_amount": "0", "orthodontic_deductible_met_amount": "0",
            "coordination_of_benefits": "N/A", "preventive_in_yearly_max": "Yes",
            "major_services_paid_on": "Seat Date", "perio_maintenance_after_srp": "N/A",
            "d4341_quadrants": "4", "deductible_applies_to_preventive": "No",
            "deductible_applies_to_diagnostic": "No", "waiting_period": "No",
            "orthodontic_age_limit": "dependent children under the age of 19",
            "posterior_composite_downgrade": "Yes", "porcelain_posterior_downgrade": "No",
        },
        "financials": {"maximums": [], "deductibles": [
            {"category": "Individual Deductible", "total": "$50.00", "used": "N/A", "remaining": "N/A"}]},
        "missing_tooth_clause": "No",
        "dependent_age_limit": "Dependent children are covered under these benefits up until the end of "
                               "the month that they turn 26.",
        "benefit_categories": [{"category": "ORTHODONTICS", "services": [
            {"procedure": "Elective braces and related services", "covered_at": "50%", "waiting_period": "None",
             "frequency_limitations": "For dependent children under the age of 19. Subject to a lifetime "
                                      "maximum. No pre-approval required.", "deductible_applies": "No"}]}],
        "benefit_coverage": {"procedures": [
            _proc("D0120", freq="2X1Year", line="Oral exam", details="Twice per calendar year"),
            _proc("D0140", freq="2X1Year", line="Oral exam", details="Twice per calendar year"),
            _proc("D0150", freq="2X1Year", line="Oral exam", details="Twice per calendar year"),
            _proc("D0210", freq="1X60Months", line="Complete x-ray series or panoramic film",
                  history=("05/11/2026",)),
            _proc("D0330", freq="1X60Months", line="Complete x-ray series or panoramic film"),
            _proc("D1110", freq="2X1Year", line="Cleaning", history=("05/11/2026",)),
            _proc("D4910", pct="80 %", freq="2X1Year", line="Periodontal maintenance following active therapy"),
            _proc("D1206", freq="2X1Year", age="children under age 19", line="Fluoride treatment"),
            _proc("D2391", pct="80 %", freq="No Frequency", alt="* Yes", waiting="6 Months"),
            _proc("D2740", pct="50 %", freq="1X60Months", waiting="12 Months"),
            _proc("D4341", pct="80 %", freq="1X24Months"),
            _proc("D8080", pct="50 %", age="dependent children under the age of 19"),
            _proc("D8090", pct="50 %", age="dependent children under the age of 19"),
            _proc("D9944", status="NOT COVERED", pct="N/A", freq="NC"),
            _proc("D9946", pct="50 %", freq="N/A"),
            _proc("D9230", status="LOOKUP UNAVAILABLE", pct="N/A", freq="NC"),
        ]},
    }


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
    def test_goes_to_star_delta_dental_ri(self):
        self.assertEqual(carrier_rules(_export())[0], "delta_dental_ri")
        self.assertEqual(carrier_rules({"portal_data": _export()})[0], "delta_dental_ri")


class PortalReading(unittest.TestCase):
    def setUp(self):
        self.procs = {p["procedure_code"]: p for p in
                      _normalize_ddri_portal(_export())["benefit_coverage"]["procedures"]}

    def test_frequency_percent_and_age(self):
        p = self.procs
        self.assertEqual((p["D0120"]["frequency_limit"], p["D0120"]["benefit_level"]), ("2X1Year", "100%"))
        self.assertEqual(p["D1206"]["age_limit"], "19")

    def test_not_covered_is_nc(self):
        self.assertEqual((self.procs["D9944"]["benefit_level"], self.procs["D9944"]["frequency_limit"]),
                         ("Not Covered", "NC"))

    def test_lookup_unavailable_states_nothing(self):
        # The scraper writes NC on a code it could not look up; that is not the plan's answer.
        self.assertEqual((self.procs["D9230"]["benefit_level"], self.procs["D9230"]["frequency_limit"]), ("", ""))
        self.assertIsNone(_cell(star_prefill(_export(), "In"), "D9230", "frequency"))


class DefaultsStayOut(unittest.TestCase):
    """Values the scraper or Smile's DD RI supply without the portal stating them."""

    def setUp(self):
        self.result = star_prefill(_export(), "In")
        self.bd = ri_portal._portal_breakdown(_export())

    def test_no_four_quads_and_no_preventive_in_max(self):
        self.assertIsNone(_question(self.result, "SRPQuadsperday?"))
        self.assertNotEqual(self.bd.get("prev_in_max"), "Yes")

    def test_ddri_prefill_uses_code_search_preventive_answer_and_d4346_percentage(self):
        raw = _export()
        raw["plan_details"]["deductible_applies_to_preventive"] = "Yes"
        next(
            row for row in raw["benefit_coverage"]["procedures"]
            if row["procedure_code"] == "D1110"
        )["deductible_applies"] = "Yes"
        raw["benefit_categories"].append({
            "category": "PREVENTIVE",
            "services": [{
                "procedure": "Cleaning",
                "deductible_applies": "No",
            }],
        })
        raw["benefit_coverage"]["procedures"].append(
            _proc("D4346", pct="100 %", freq="N/A")
        )
        raw["benefit_categories"].append({
            "category": "OTHER SERVICES",
            "services": [{
                "procedure": "Gingivectomies",
                "covered_at": "80%",
                "frequency_limitations": "Once per site every 36 months",
            }],
        })

        result = star_prefill(raw, "In")

        self.assertEqual(
            _field(result, "insuranceDetails.individualDeductibleAppliesPrev"),
            "Yes",
        )
        percentage = next(
            g for g in result["grid"]
            if g["code"] == "D4346" and g["column"] == "percentage"
        )
        self.assertEqual(percentage["value"], "100%")
        self.assertEqual(percentage["level"], "plan")
        self.assertEqual(_cell(result, "D4346", "frequency"), "Frequency not available")
        quads = next(
            g for g in result["grid"]
            if g["code"] == "D4341" and g["column"] == "quads"
        )
        self.assertEqual(quads["value"], "--Select--")
        self.assertEqual(quads["level"], "plan")

    def test_explicit_code_search_na_does_not_use_preventive_category(self):
        raw = _export()
        raw["plan_details"]["deductible_applies_to_preventive"] = "N/A"
        raw["benefit_categories"].append({
            "category": "PREVENTIVE",
            "services": [{"procedure": "Cleaning", "deductible_applies": "Yes"}],
        })

        result = star_prefill(raw, "In")

        self.assertIsNone(
            _field(result, "insuranceDetails.individualDeductibleAppliesPrev"),
        )

    def test_no_ortho_deductible_zero_without_a_listed_one(self):
        self.assertIsNone(_field(self.result, "benefitsInfo.orthoDedAmount"))

    def test_no_family_deductible_derived(self):
        self.assertIsNone(_field(self.result, "insuranceDetails.familyDeductible"))

    def test_no_cob_default(self):
        self.assertIsNone(_field(self.result, "insuranceDetails.coordinationOfBenefits"))

    def test_deductible_used_na_is_unknown(self):
        self.assertIsNone(_field(self.result, "benefitsInfo.individualMetAmount"))
        self.assertIsNone(_field(self.result, "benefitsInfo.individualDeductibleMet"))
        self.assertEqual(_field(self.result, "insuranceDetails.individualDeductible"), "50")

    def test_smile_still_reads_its_own_way(self):
        self.assertEqual(smile_prefill(_export(), "In")["carrier"], "delta_dental_ri")


class StarConventions(unittest.TestCase):
    def setUp(self):
        self.result = star_prefill(_export(), "In")

    def test_share_questions_from_the_benefit_line(self):
        self.assertEqual([_question(self.result, q) for q in (
            "D0120andD0140sharefreq?", "FMXandPanosharefreq?", "ProphyandPeriomaintenancesharefreq?")],
            ["Yes", "Yes", "No"])

    def test_ortho_age_ceilings(self):
        self.assertEqual(_cell(self.result, "DependentAgeLimit?", "ageLimit"), "19")
        self.assertIsNone(_cell(self.result, "SubscriberAgeLimit?", "ageLimit"))

    def test_history_window(self):
        # D0330 shares D0210's 05/11/2026 (12/03), inside 1X60Months: NH is wrong on both.
        rows = _audit_rows({"d0210__hist": "NH", "d0330__hist": "NH", "in_network": "In"}, _export())
        self.assertEqual((rows["d0210__hist"]["status"], rows["d0330__hist"]["status"]), ("mismatch", "mismatch"))
        # A shared date outside the window still lets NH stand.
        raw = _export()
        for row in raw["benefit_coverage"]["procedures"]:
            if row["procedure_code"] == "D0210":
                row["history"] = [{"service_date": "01/15/2019"}]
        rows = _audit_rows({"d0210__hist": "NH", "d0330__hist": "NH", "in_network": "In"}, raw)
        self.assertEqual((rows["d0210__hist"]["status"], rows["d0330__hist"]["status"]), ("match", "match"))

    def test_xray_history_shared_newest_first(self):
        # Scrape 449 (BPO 11/30): each code dated; both keep both dates, newest first.
        raw = _export()
        for row in raw["benefit_coverage"]["procedures"]:
            if row["procedure_code"] == "D0210":
                row["history"] = [{"service_date": "02/19/2025"}]
            if row["procedure_code"] == "D0330":
                row["history"] = [{"service_date": "11/19/2026"}]
        procs = {p["procedure_code"]: p for p in _normalize_ddri_portal(raw)["benefit_coverage"]["procedures"]}
        self.assertEqual([procs[c]["late_date_of_service"] for c in ("D0210", "D0330")],
                         ["11/19/2026, 02/19/2025"] * 2)
        self.assertEqual(procs["D1110"]["late_date_of_service"], "05/11/2026")   # others keep their own
        result = star_prefill(raw, "In")
        self.assertEqual([_cell(result, c, "history") for c in ("D0210", "D0330")],
                         ["11/19/2026, 02/19/2025"] * 2)
        # Neither dated: both stay "—".
        for row in raw["benefit_coverage"]["procedures"]:
            if row["procedure_code"] in ("D0210", "D0330"):
                row["history"] = []
        procs = {p["procedure_code"]: p for p in _normalize_ddri_portal(raw)["benefit_coverage"]["procedures"]}
        self.assertEqual([procs[c]["late_date_of_service"] for c in ("D0210", "D0330")], ["—", "—"])

    def test_d0150_per_provider_frequency_stays_blank_without_a_provider_limit(self):
        self.assertIsNone(_cell(self.result, "D0150freqperprovider?", "frequency"))


class FillForm(unittest.TestCase):
    def test_network_from_the_benefit_scope(self):
        result = star_prefill(_export(), "")
        self.assertEqual((result["network"], result["network_from_scrape"]), ("In", True))
        with self.assertRaises(ValueError):
            star_prefill(_export(), "Out")
        raw = _export()
        raw["plan_details"]["benefit_network_scope"] = "N/A"
        with self.assertRaises(ValueError):
            star_prefill(raw, "")                     # not stated: the user picks

    def test_form_cells(self):
        result = star_prefill(_export(), "")
        self.assertEqual([_field(result, n) for n in (
            "insuranceDetails.planType", "insuranceDetails.calendarorfiscal", "insuranceDetails.planDay",
            "benefitsInfo.orthoMaximumCovered", "insuranceDetails.individualDeductibleAppliesPrev",
            "insuranceDetails.waitingPeriodFlag", "insuranceDetails.preventive", "insuranceDetails.basic",
            "insuranceDetails.major", "insuranceDetails.planMonth")],
            ["PPO", "Calendar", "1", "Lifetime", "No", "Yes", "100", "80", "50", "January"])

    def test_payer_and_claims_address_fields(self):
        raw = _export()
        raw["plan_details"]["insurance_address"] = "P.O. Box 1517, Providence, RI 02901-1517"
        result = star_prefill(raw, "")
        self.assertEqual([_field(result, n) for n in (
            "PMSPayerName", "DentalExchangePayerName", "insuranceDetails.payerId",
            "insuranceDetails.street1",
            "insuranceDetails.city", "insuranceDetails.state", "insuranceDetails.zip")],
            ["Delta Dental of Rhode Island", "Delta Dental of Rhode Island", "05029",
             "P.O. Box 1517", "Providence", "RI", "02901-1517"])
        self.assertFalse(any(f["label"] in ("Insurance Phone", "Fee Schedule")
                             for f in result["fields"]))

    def test_frequency_not_available_only_for_covered_codes(self):
        result = star_prefill(_export(), "")
        self.assertEqual(_cell(result, "D9946", "frequency"), "Frequency not available")
        self.assertEqual(_cell(result, "D9944", "frequency"), "NC")
        self.assertIsNone(_cell(result, "D9230", "frequency"))
        raw = _export()
        d9944 = next(p for p in raw["benefit_coverage"]["procedures"]
                     if p["procedure_code"] == "D9944")
        d9944.update(coverage_status="COVERED", coverage_percentage="50 %",
                     frequency="N/A", frequency_details="N/A")
        self.assertEqual(_cell(star_prefill(raw, ""), "D9944", "frequency"),
                         "Frequency not available")

    def test_questions(self):
        result = star_prefill(_export(), "")
        self.assertEqual([_question(result, q) for q in (
            "DoesMissingToothClauseApply?", "Aremajorpaidatpreporseatdate?",
            "Posteriorcompositedowngrade?", "CrownDowngradebasedonmaterial?")], ["No", "Seat", "Yes", "No"])

    def test_waiting_periods_per_code(self):
        rows = star_prefill(_export(), "")["waiting_periods"]
        self.assertEqual([(r["applies_to"], r["period"], r["unit"]) for r in rows],
                         [("Basic", "6", "Months"), ("Major", "12", "Months")])

    def test_family_answers_only_with_a_family_deductible(self):
        self.assertIsNone(_field(star_prefill(_export(), ""), "insuranceDetails.familyDeductibleAppliesPrev"))
        raw = _export()
        raw["financials"]["deductibles"].append(
            {"category": "Family Deductible", "total": "$150.00", "used": "$0.00", "remaining": "$150.00"})
        result = star_prefill(raw, "")
        self.assertEqual((_field(result, "insuranceDetails.familyDeductible"),
                          _field(result, "insuranceDetails.familyDeductibleAppliesPrev")), ("150", "No"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
