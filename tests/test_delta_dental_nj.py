import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.smile_partners.carriers import detect_carrier
from sabrina.smile_partners.carriers.delta_dental_nj.audit import (
    compare_sabrina_to_portal,
)
from sabrina.smile_partners.carriers.delta_dental_nj.parser import parse_sabrina_text
from sabrina.smile_partners.portals.delta_dental_nj import _normalize_dd_nj_portal
from sabrina.smile_partners.prefill import build_prefill, portal_values


def _export():
    return {
        "state_code": "NJ",
        "selected_network": "ppo",
        "patient_info": {"coverage_status": "Eligible"},
        "procedure_lookup": [
            {"code": "D7210", "plan_pays": "20%"},
            {"code": "D2980", "plan_pays": "40%"},
        ],
        "eligible_benefits_all_networks": [
            {"benefit_class": "Amalgam", "networks": {"ppo": "80%"}},
            {"benefit_class": "Dental Crowns", "networks": {"ppo": "50%"}},
        ],
    }


class DeltaDentalNjTests(unittest.TestCase):
    def test_missing_deductible_used_amounts_are_not_defaulted_to_zero(self):
        values = portal_values(_export(), "In")[1]

        self.assertNotIn("indiv_ded_paid", values)
        self.assertNotIn("family_ded_paid", values)

    def test_explicit_no_deductible_fills_used_amounts_as_zero(self):
        portal = _export()
        portal["patient_info"].update({
            "individual_deductible": "No Deductible",
            "family_deductible": "No Deductible",
        })

        values = portal_values(portal, "In")[1]
        self.assertEqual(values["indiv_ded_paid"], "0.00")
        self.assertEqual(values["family_ded_paid"], "0.00")

        fields = {field["name"]: field["value"] for field in build_prefill(portal, "In")["fields"]}
        self.assertEqual(fields["benefitsInfo.individualMetAmount"], "0")
        self.assertEqual(fields["benefitsInfo.familyMetAmount"], "0")

    def test_all_covered_benefits_without_deductible_fill_zero(self):
        portal = _export()
        portal["eligible_benefits"] = [{
            "rows": [
                {"benefit_class": "Amalgam", "plan_pays": "80%", "deductible": "No"},
                {"benefit_class": "Dental Crowns", "plan_pays": "50%", "deductible": "No"},
                {"benefit_class": "Fluoride", "plan_pays": "N/A", "deductible": "N/A"},
            ],
        }]

        values = portal_values(portal, "In")[1]

        self.assertEqual(values["indiv_ded"], "0.00")
        self.assertEqual(values["family_ded"], "0.00")
        self.assertEqual(values["indiv_ded_paid"], "0.00")
        self.assertEqual(values["family_ded_paid"], "0.00")

        fields = {field["name"]: field["value"] for field in build_prefill(portal, "In")["fields"]}
        self.assertEqual(fields["benefitsInfo.individualMetAmount"], "0")
        self.assertEqual(fields["benefitsInfo.familyMetAmount"], "0")

    def test_d2980_scraped_percentage_and_frequency_reach_fill_form(self):
        portal = _export()
        portal["procedure_lookup"] = [{
            "code": "D2980",
            "plan_pays": "60%",
            "frequency": "1x per 7 years",
        }]
        portal["eligible_benefits_all_networks"] = [
            {"benefit_class": "Dental Crowns", "networks": {"ppo": "60%"}},
        ]

        grid = {
            (field["code"], field["column"]): field["value"]
            for field in build_prefill(portal, "In")["grid"]
        }

        self.assertEqual(grid[("D2980", "percentage")], "60%")
        self.assertEqual(grid[("D2980", "frequency")], "1X7Year")

    def test_blank_or_na_frequency_maps_to_frequency_not_available(self):
        for frequency in ("N/A", ""):
            with self.subTest(frequency=frequency):
                portal = _export()
                portal["procedure_lookup"] = [{
                    "code": "D2980",
                    "plan_pays": "60%",
                    "frequency": frequency,
                }]

                grid = {
                    (field["code"], field["column"]): field["value"]
                    for field in build_prefill(portal, "In")["grid"]
                }

                self.assertEqual(grid[("D2980", "frequency")], "Frequency not available")

    def test_as_needed_frequency_maps_to_no_frequency(self):
        for phrase in ("Whenever necessary", "As often as necessary"):
            for use_variation in (False, True):
                with self.subTest(phrase=phrase, use_variation=use_variation):
                    portal = _export()
                    portal["procedure_lookup"] = [{
                        "code": "D2980",
                        "plan_pays": "60%",
                        "frequency": "" if use_variation else phrase,
                        "variations": [phrase] if use_variation else [],
                    }]

                    grid = {
                        (field["code"], field["column"]): field["value"]
                        for field in build_prefill(portal, "In")["grid"]
                    }

                    self.assertEqual(grid[("D2980", "frequency")], "No Frequency")

    def test_na_class_codes_match_ppo_value_to_first_all_network_row(self):
        all_networks = [
            {"benefit_class": "First Matching Class",
             "networks": {"ppo": "50%", "premier": "40%", "out_of_network": "30%"}},
            {"benefit_class": "Second Matching Class",
             "networks": {"ppo": "50% - allowed amount", "premier": "80%", "out_of_network": "70%"}},
        ]
        for code in ("D2950", "D2980", "D7210"):
            with self.subTest(code=code):
                portal = _export()
                portal["selected_network"] = "premier"
                portal["procedure_lookup"] = [{
                    "code": code,
                    "coverage_type": "Covered",
                    "plan_pays": "",
                    "plan_pays_default_network": "50%",
                    "selected_network": "premier",
                    "network_data_missing": True,
                }]
                portal["eligible_benefits_all_networks"] = all_networks

                grid = {
                    (field["code"], field["column"]): field["value"]
                    for field in build_prefill(portal, "In")["grid"]
                }

                self.assertEqual(grid[(code, "percentage")], "40%")

    def test_na_class_code_without_matching_ppo_value_stays_blank(self):
        portal = _export()
        portal["selected_network"] = "premier"
        portal["procedure_lookup"] = [{
            "code": "D2950",
            "coverage_type": "Covered",
            "plan_pays": "",
            "plan_pays_default_network": "60%",
            "network_data_missing": True,
        }]
        portal["eligible_benefits_all_networks"] = [{
            "benefit_class": "Dentures and Partials",
            "networks": {"ppo": "50%", "premier": "50%"},
        }]

        grid = {
            (field["code"], field["column"]): field["value"]
            for field in build_prefill(portal, "In")["grid"]
        }

        self.assertNotIn(("D2950", "percentage"), grid)

    def test_zero_individual_deductible_fills_family_used_as_zero_when_unlisted(self):
        portal = _export()
        portal["patient_info"]["individual_deductible"] = "$0.00 per year"

        values = portal_values(portal, "In")[1]

        self.assertEqual(values["indiv_ded_paid"], "0.00")
        self.assertEqual(values["family_ded_paid"], "0.00")

    def test_deductible_used_amounts_are_derived_from_plan_totals_and_remaining(self):
        portal = _export()
        portal["patient_info"].update({
            "individual_deductible": "$100.00 per year, $50.00 remains to be paid",
            "family_deductible": "$300.00 per year, $250.00 remains to be paid",
        })

        values = portal_values(portal, "In")[1]

        self.assertEqual(values["indiv_ded_paid"], "50.00")
        self.assertEqual(values["family_ded_paid"], "50.00")

    def test_plan_and_financial_details_reach_the_fill_form(self):
        portal = _export()
        portal["patient_info"].update({
            "effective_date": "Jan 1, 2026",
            "plan_type": "PPO Plus Premier",
            "group_number": "GP-42",
            "group_name": "Smile Partners",
            "cob_coverage_type": "Standard",
            "service_year": "Jan 1, 2026 through Dec 31, 2026",
            "individual_annual_maximum": "$125.00 used - $2,000.00 max",
            "orthodontic_maximum": "$100.00 used - $1,500.00 max",
            "individual_deductible": "$100.00 per year, $50.00 remains to be paid",
            "family_deductible": "$300.00 per year, $250.00 remains to be paid",
        })

        result = build_prefill(portal, "In")
        fields = {field["name"]: field["value"] for field in result["fields"]}
        fields_by_name = {field["name"]: field for field in result["fields"]}

        self.assertEqual(fields["benefitsInfo.effectiveDate"], "01/01/2026")
        self.assertEqual(fields["insuranceDetails.planType"], "PPO")
        self.assertEqual(fields["insuranceDetails.planMonth"], "January")
        self.assertEqual(fields["insuranceDetails.calendarorfiscal"], "Calendar")
        self.assertEqual(fields["insuranceDetails.groupNumber"], "GP-42")
        self.assertEqual(fields["insuranceDetails.groupName"], "Smile Partners")
        self.assertEqual(fields["insuranceDetails.coordinationOfBenefits"], "Standard")
        self.assertEqual(fields["insuranceDetails.individualDeductible"], "100")
        self.assertEqual(fields["insuranceDetails.familyDeductible"], "300")
        self.assertEqual(fields_by_name["insuranceDetails.individualDeductible"]["field_labels"],
                         ["Individual Deductible($)"])
        self.assertEqual(fields_by_name["insuranceDetails.familyDeductible"]["field_labels"],
                         ["Family Deductible($)"])
        self.assertEqual(fields["insuranceDetails.yearlyMaxAmount"], "2000")
        self.assertEqual(fields["benefitsInfo.individualMetAmount"], "50")
        self.assertEqual(fields["benefitsInfo.familyMetAmount"], "50")
        self.assertEqual(fields["benefitsInfo.yearlyMaxUsed"], "125")
        self.assertEqual(fields["benefitsInfo.orthoMaximumAmount"], "1500")
        self.assertEqual(fields["benefitsInfo.orthoUsedAmount"], "100")

    def test_yearly_max_uses_labeled_plan_max_when_dedicated_field_is_blank(self):
        portal = _export()
        portal["patient_info"].update({
            "individual_annual_maximum": "- Delta Dental PPO:",
            "orthodontic_maximum": (
                "$0.00 used - $3,000.00 max 0% used - 100% max "
                "Plan Maximum - Delta Dental PPO: $0.00 used - $2,000.00 max "
                "0% used - 100% max Unique Maximum (Call Customer Service): "
                "$110.00 used - Unlimited max"
            ),
        })

        values = portal_values(portal, "In")[1]
        fields = {field["name"]: field["value"] for field in build_prefill(portal, "In")["fields"]}

        self.assertEqual(values["yearly_max"], "2,000.00")
        self.assertEqual(values["yearly_max_paid"], "0.00")
        self.assertEqual(fields["insuranceDetails.yearlyMaxAmount"], "2000")
        self.assertEqual(fields["benefitsInfo.yearlyMaxUsed"], "0")

    def test_major_paid_question_is_blank_when_d2740_is_not_covered(self):
        portal = _export()
        portal["procedure_lookup"].append({
            "code": "D2740",
            "status": "Not Covered",
        })

        values = portal_values(portal, "In")[1]

        self.assertIsNone(values.get("major_paid_prep_or_seat"))

    def test_major_paid_question_is_blank_when_d2740_coverage_is_unknown(self):
        values = portal_values(_export(), "In")[1]

        self.assertIsNone(values.get("major_paid_prep_or_seat"))

    def test_major_paid_question_uses_crown_class_fallback_when_d2740_lookup_fails(self):
        portal = _export()
        portal["selected_network"] = "premier"
        portal["procedure_lookup"].append({
            "code": "D2740",
            "status": "Portal lookup failed",
        })
        portal["eligible_benefits_all_networks"] = [{
            "benefit_class": "Dental Crowns",
            "networks": {"premier": "50%"},
        }]

        values = portal_values(portal, "In")[1]

        self.assertEqual(values["major_paid_prep_or_seat"], "Seat Date")

    def test_downgrade_questions_stay_blank_without_explicit_alternate_benefit(self):
        portal = _export()
        portal["procedure_lookup"].extend([
            {"code": "D2160", "plan_pays": "80%"},
            {"code": "D2391", "plan_pays": "80%"},
            {"code": "D2740", "plan_pays": "50%"},
        ])

        values = portal_values(portal, "In")[1]

        self.assertIsNone(values.get("posterior_composite_downgrade"))
        self.assertIsNone(values.get("porcelain_posterior_downgrade"))

    def test_explicit_alternate_benefit_answers_downgrade_questions_yes(self):
        portal = _export()
        portal["procedure_lookup"].extend([
            {
                "code": "D2391",
                "plan_pays": "80%",
                "frequency": "Alternate benefit applies",
            },
            {
                "code": "D2740",
                "plan_pays": "50%",
                "frequency": "Alternate benefit applies",
            },
        ])

        values = portal_values(portal, "In")[1]

        self.assertEqual(values["posterior_composite_downgrade"], "Yes")
        self.assertEqual(values["porcelain_posterior_downgrade"], "Yes")

    def test_d9310_whenever_necessary_maps_to_no_frequency_on_form(self):
        portal = _export()
        portal["procedure_lookup"].append({
            "code": "D9310",
            "plan_pays": "80%",
            "frequency": "Whenever Necessary",
            "variations": ["Whenever Necessary"],
        })

        procedures = _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        d9310 = next(row for row in procedures if row["procedure_code"] == "D9310")
        values = portal_values(portal, "In")[1]
        grid = {
            (field["code"], field["column"]): field["value"]
            for field in build_prefill(portal, "In")["grid"]
        }

        self.assertEqual(d9310["frequency_limit"], "No Frequency")
        self.assertEqual(values["d9310__freq"], "No Frequency")
        self.assertEqual(grid[("D9310", "frequency")], "No Frequency")

    def test_d4910_uses_selected_premier_percentage(self):
        portal = _export()
        portal["selected_network"] = "premier"
        portal["procedure_lookup"] = [{
            "code": "D4910",
            "plan_pays": "90%",
            "frequency": "4x Per Calendar Year",
        }]
        portal["eligible_benefits_all_networks"] = [{
            "benefit_class": "Perio Maintenance",
            "networks": {"ppo": "90%", "premier": "70%"},
        }]

        grid = {
            (field["code"], field["column"]): field["value"]
            for field in build_prefill(portal, "In")["grid"]
        }

        self.assertEqual(grid[("D4910", "percentage")], "70%")

    def test_ortho_age_two_and_over_maps_to_no_upper_age_limit(self):
        for wording in ("Age limit: Age 2 and Over", "Age limit: 3 and over",
                        "Age limit: 2 years and older", "Age limit: 4 or over"):
            with self.subTest(wording=wording):
                portal = _export()
                portal["eligible_benefits"] = [{
                    "rows": [{
                        "benefit_class": "Orthodontics",
                        "plan_pays": "50%",
                        "services_and_usage": wording,
                    }],
                }]

                values = portal_values(portal, "In")[1]

                self.assertEqual(values["ortho_coverage__age"], "99")

    def test_explicit_ortho_not_covered_fills_zero_max_and_used(self):
        portal = _export()
        portal["patient_info"]["orthodontic_maximum"] = ""
        portal["eligible_benefits"] = [{
            "rows": [{
                "benefit_class": "Orthodontics",
                "plan_pays": "N/A",
                "services_and_usage": "Not A Covered Benefit",
            }],
        }]

        result = build_prefill(portal, "In")
        fields = {field["name"]: field["value"] for field in result["fields"]}

        self.assertEqual(fields["benefitsInfo.orthoMaximumAmount"], "0")
        self.assertEqual(fields["benefitsInfo.orthoUsedAmount"], "0")

    def test_dependent_only_not_covered_codes_are_left_blank(self):
        portal = _export()
        portal["procedure_lookup"] = [
            {"code": code, "status": "Not covered under plan"}
            for code in ("D1206", "D1208", "D1351")
        ]

        grid = build_prefill(portal, "In")["grid"]

        self.assertFalse(any(
            row["code"] in {"D1206", "D1208", "D1351"}
            for row in grid
        ))

    def test_nj_export_uses_nj_carrier_and_network_class_mappings(self):
        portal = _export()

        self.assertEqual(detect_carrier(portal), "delta_dental_nj")
        procedures = {
            row["procedure_code"]: row
            for row in _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        }
        self.assertEqual(procedures["D7210"]["benefit_level"], "20%")
        self.assertEqual(procedures["D2980"]["benefit_level"], "40%")

    def test_na_class_code_uses_ppo_lookup_percentage_when_ppo_selected(self):
        portal = _export()
        portal["procedure_lookup"] = [{
            "code": "D2950",
            "coverage_type": "Covered",
            "plan_pays": "",
            "plan_pays_default_network": "50%",
            "network_data_missing": True,
        }]
        portal["eligible_benefits_all_networks"] = []

        procedures = {
            row["procedure_code"]: row
            for row in _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        }

        self.assertEqual(procedures["D2950"]["benefit_level"], "50%")

    def test_explicit_relationship_is_preserved_and_mapped_to_relation_to_insured(self):
        portal = _export()
        portal["patient_info"].update({
            "patient_name": "Larry Powell",
            "relationship": "Spouse",
        })

        normalized = _normalize_dd_nj_portal(portal)
        relation_fields = [
            field for field in build_prefill(portal, "In")["fields"]
            if field["name"] == "demographic.relationToInsured"
        ]
        comparison = compare_sabrina_to_portal({"fields": {}}, portal)
        comparison_rows = {
            row["key"]: row
            for section in comparison["sections"]
            for row in section["rows"]
        }

        self.assertEqual(normalized["metlife_data"]["patient"]["relationship"], "Spouse")
        self.assertEqual(normalized["subscriber_info"]["relation"], "Spouse")
        self.assertEqual(normalized["subscriber_info"]["name"], "")
        self.assertEqual(len(relation_fields), 1)
        self.assertEqual(relation_fields[0]["value"], "Spouse")
        self.assertEqual(comparison_rows["relation_to_subscriber"]["portal"], "Spouse")

    def test_missing_relationship_is_not_guessed_as_self(self):
        portal = _export()
        portal["patient_info"]["patient_name"] = "Larry Powell"

        normalized = _normalize_dd_nj_portal(portal)
        relation_fields = [
            field for field in build_prefill(portal, "In")["fields"]
            if field["name"] == "demographic.relationToInsured"
        ]
        comparison = compare_sabrina_to_portal({"fields": {}}, portal)
        comparison_rows = {
            row["key"]: row
            for section in comparison["sections"]
            for row in section["rows"]
        }

        self.assertEqual(normalized["metlife_data"]["patient"]["relationship"], "")
        self.assertEqual(normalized["subscriber_info"]["name"], "")
        self.assertEqual(relation_fields, [])
        self.assertIsNone(comparison_rows["relation_to_subscriber"]["portal"])

    def test_patient_stated_as_subscriber_is_the_subscriber(self):
        portal = _export()
        portal["patient_info"].update({
            "patient_name": "Larry Powell",
            "date_of_birth": "Oct 13, 1986",
            "relationship": "Subscriber",
        })

        normalized = _normalize_dd_nj_portal(portal)
        relation = [
            field["value"] for field in build_prefill(portal, "In")["fields"]
            if field["name"] == "demographic.relationToInsured"
        ]

        self.assertEqual(normalized["subscriber_info"]["name"], "Larry Powell")
        self.assertEqual(normalized["subscriber_info"]["dob"], "Oct 13, 1986")
        self.assertEqual(relation, ["Self"])

    def test_relation_wording_maps_spouse_and_child_before_self(self):
        from sabrina.smile_partners.carriers.delta_dental_nj.prefill import _relation_to_insured

        for wording, expected in (
            ("Self", "Self"), ("Subscriber", "Self"), ("Spouse", "Spouse"),
            ("Dependent Child", "Dependent"), ("Child of Insured", "Dependent"),
            ("Spouse of Member", "Spouse"), ("", None), ("N/A", None),
        ):
            with self.subTest(wording=wording):
                self.assertEqual(_relation_to_insured(wording), expected)

    def test_services_and_usage_codes_share_treatment_history(self):
        portal = _export()
        portal["procedure_lookup"] = [
            {"code": "D0120", "treatment_history": "Service Date: 01/15/2025"},
            {"code": "D0140", "treatment_history": "Service Date: 03/20/2025"},
            {"code": "D0150", "treatment_history": ""},
        ]
        portal["eligible_benefits"] = [{
            "category": "Eligible Benefits",
            "rows": [{
                "benefit_class": "Comprehensive and Periodic Exams",
                "services_and_usage": (
                    "Similar procedures performed impact frequency limitations - "
                    "D0120,D0140,D0150"
                ),
            }],
        }]

        procedures = {
            row["procedure_code"]: row
            for row in _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        }

        self.assertEqual(
            {procedures[code]["late_date_of_service"]
             for code in ("D0120", "D0140", "D0150")},
            {"03/20/2025, 01/15/2025"},
        )

    def test_only_the_similar_procedures_list_shares_history(self):
        # A code named elsewhere in the cell is not part of the sharing list.
        portal = _export()
        portal["procedure_lookup"] = [
            {"code": "D4341", "treatment_history": "Service Date: 02/10/2025"},
            {"code": "D4910", "treatment_history": "Service Date: 06/01/2025"},
            {"code": "D1110", "treatment_history": ""},
        ]
        portal["eligible_benefits"] = [{
            "category": "Eligible Benefits",
            "rows": [{
                "benefit_class": "Perio Maintenance",
                "services_and_usage": (
                    "Frequency: 2 per 1 Service Year\n"
                    "Not payable within 30 days of D4341\n"
                    "Similar procedures performed impact frequency limitations - D1110,D4910"
                ),
            }],
        }]
        procedures = {
            row["procedure_code"]: row["late_date_of_service"]
            for row in _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        }
        self.assertEqual(procedures["D4341"], "02/10/2025")
        self.assertEqual(procedures["D4910"], "06/01/2025")
        self.assertEqual(procedures["D1110"], "06/01/2025")

    def test_short_label_inside_deductible_question_is_not_parsed_as_a_field(self):
        parsed = parse_sabrina_text("Deductible Applies to Preventative No")

        self.assertEqual(parsed["fields"]["ded_prev"], "No")
        self.assertIsNone(parsed["fields"]["applies_to"])

    def test_blank_comparison_fields_remain_visible_and_intentionally_omitted_fields_do_not(self):
        result = compare_sabrina_to_portal({"fields": {}}, _export())
        rows = {
            row["key"]: row
            for section in result["sections"]
            for row in section["rows"]
        }

        self.assertIn("yearly_max", rows)
        self.assertEqual(rows["yearly_max"]["status"], "not_stated")
        self.assertNotIn("ssn", rows)
        self.assertNotIn("plan_category", rows)
        self.assertNotIn("pre_authorize_over", rows)
        self.assertNotIn("eligibility_term_date", rows)

    def test_terminated_plan_keeps_eligibility_term_date(self):
        portal = _export()
        portal["patient_info"].update({
            "coverage_status": "Terminated",
            "eligible_through": "12/31/2026",
        })
        result = compare_sabrina_to_portal({"fields": {}}, portal)
        rows = {
            row["key"]: row
            for section in result["sections"]
            for row in section["rows"]
        }

        self.assertIn("eligibility_term_date", rows)
        self.assertEqual(rows["eligibility_term_date"]["portal"], "12/31/2026")

    # ── 12/02, the first real NJ export (scraped 12/01) against a sheet
    #    verified 11/12 for an 11/17 visit. Synthetic values, same shape. ──

    def _dated_export(self):
        portal = _export()
        portal["selected_network"] = "premier"
        portal["patient_info"].update({
            "individual_annual_maximum": "$400.00 used - $2,000.00 max",
            "dependent_eligibility": "Through age 26",
        })
        portal["procedure_lookup"] = [
            {"code": "D0120", "plan_pays": "100%", "coverage_type": "Covered",
             "treatment_history": "11/17/2026; 05/13/2026; Related; D0120 - 11/17/2026; D0120 - 05/13/2026"},
            {"code": "D0330", "plan_pays": "100%", "coverage_type": "Covered",
             "treatment_history": "11/17/2026 - -; Related; D0330 - - - 11/17/2026"},
            {"code": "D7210", "plan_pays": "", "plan_pays_default_network": "80%",
             "network_data_missing": True, "coverage_type": "Covered", "benefit_class": "Oral Surgery"},
        ]
        portal["eligible_benefits_all_networks"] = [
            {"benefit_class": "Amalgam", "networks": {"ppo": "80%", "premier": "80%"}},
            {"benefit_class": "Oral Surgery/Surgical Extractions", "networks": {"ppo": "50%", "premier": "50%"}},
        ]
        return portal

    def _rows(self, fields, portal, **sheet):
        result = compare_sabrina_to_portal({"fields": fields, **sheet}, portal)
        return {row["key"]: row for section in result["sections"] for row in section["rows"]}

    def test_history_after_the_sheets_as_of_day_is_left_out(self):
        rows = self._rows({"d0330__hist": "NH", "d0120__hist": "05/13/2026"}, self._dated_export(),
                          verification_date="11/12/2026", appointment_date="11/17/2026")

        self.assertEqual(rows["d0330__hist"]["status"], "match")
        self.assertEqual(rows["d0330__hist"]["portal"], "NH")
        self.assertIn("11/17/2026", rows["d0330__hist"]["note"])
        self.assertEqual(rows["d0120__hist"]["status"], "match")
        self.assertEqual(rows["d0120__hist"]["portal"], "05/13/2026")

    def test_history_the_sheet_could_have_known_still_mismatches(self):
        # Verified after the 05/13 visit: that date was there to record.
        rows = self._rows({"d0120__hist": "NH"}, self._dated_export(), verification_date="06/01/2026")
        self.assertEqual(rows["d0120__hist"]["status"], "mismatch")
        # No date on the sheet: every portal date counts, as before.
        rows = self._rows({"d0330__hist": "NH"}, self._dated_export())
        self.assertEqual(rows["d0330__hist"]["status"], "mismatch")

    def test_paid_to_date_moved_by_later_claims_is_not_comparable(self):
        rows = self._rows({"yearly_max_paid": "0"}, self._dated_export(),
                          verification_date="11/12/2026", appointment_date="11/17/2026")
        self.assertEqual(rows["yearly_max_paid"]["status"], "not_comparable")
        self.assertIn("11/17/2026", rows["yearly_max_paid"]["note"])

    def test_dependent_age_limit_from_dependent_eligibility(self):
        rows = self._rows({}, self._dated_export())
        self.assertEqual(rows["dependent_age_limit"]["portal"], "26")

    def test_d7210_pays_its_lookup_level_not_the_surgical_extractions_class(self):
        # The PPO lookup's 80% identifies the first matching All Networks row;
        # the later Oral Surgery/Surgical Extractions 50% row does not match.
        procedures = {
            row["procedure_code"]: row
            for row in _normalize_dd_nj_portal(self._dated_export())["benefit_coverage"]["procedures"]
        }
        self.assertEqual(procedures["D7210"]["benefit_level"], "80%")

    def test_manifest_routes_nj_to_its_own_content_script(self):
        with open(os.path.join(ROOT, "Extension", "manifest.json"), encoding="utf-8") as file:
            manifest = json.load(file)

        routes = {
            match: script
            for entry in manifest["content_scripts"]
            for match in entry["matches"]
            for script in entry["js"]
        }
        self.assertEqual(
            routes["https://www.deltadentalnj.com/*"],
            "content_D_NJ.js",
        )
        self.assertEqual(
            routes["https://my.deltadentalar.com/*"],
            "content_DD_AR.js",
        )


if __name__ == "__main__":
    unittest.main()
