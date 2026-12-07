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
from sabrina.smile_partners.prefill import build_prefill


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
    def test_nj_export_uses_nj_carrier_and_network_class_mappings(self):
        portal = _export()

        self.assertEqual(detect_carrier(portal), "delta_dental_nj")
        procedures = {
            row["procedure_code"]: row
            for row in _normalize_dd_nj_portal(portal)["benefit_coverage"]["procedures"]
        }
        self.assertEqual(procedures["D7210"]["benefit_level"], "80%")
        self.assertEqual(procedures["D2980"]["benefit_level"], "50%")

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
