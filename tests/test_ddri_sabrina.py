import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.smile_partners.carriers import carrier_rules, detect_carrier
from sabrina.smile_partners.carriers.delta_dental_ri import compare_sabrina_to_portal
from sabrina.smile_partners.carriers.delta_dental_ri.compare import _compare
from sabrina.smile_partners.carriers.delta_dental_ri.portal import (
    portal_value,
    procedure_value,
)
from sabrina.smile_partners.carriers.delta_dental_ri.vocabulary import (
    _num_agelimit,
    _num_frequency,
)
from sabrina.smile_partners.portals.delta_dental_ri import (
    _is_ddri_portal,
    _normalize_ddri_portal,
)
from sabrina.smile_partners.breakdown import _extract


def _portal():
    return {
        "ddri_data": True,
        "patient": {
            "name": "QURRAM FAROOQI",
            "subscriber_name": "QURRAM FAROOQI",
            "member_id": "0003268280",
            "dob": "03/22/1997",
            "relationship": "Subscriber",
        },
        "plan_details": {
            "employer_group": "CFG- STANDARD PLAN- FT",
            "group_number": "5673 - 0101",
            "effective_date": "11/01/2025",
            "network_status": "Delta Dental PPO Plus PremierTM",
            "preventive_in_yearly_max": "Yes",
            "major_services_paid_on": "Seat Date",
        },
        "financials": {
            "maximums": [{"category": "Annual Maximum", "total": "$1,000", "used": "$100"}],
            "deductibles": [
                {"category": "Individual Deductible", "total": "$50", "used": "$20"},
                {"category": "Family Deductible", "total": "$150", "used": "$40"},
            ],
        },
        "benefit_coverage": {
            "procedures": [
                {
                    "procedure_code": "D0120",
                    "coverage_status": "COVERED",
                    "coverage_percentage": "100 %",
                    "frequency": "Twice per calendar year",
                    "waiting_period": "None",
                    "deductible_applies": "No",
                    "history": [],
                },
                {
                    "procedure_code": "D2391",
                    "coverage_status": "COVERED",
                    "coverage_percentage": "80 %",
                    "frequency": "N/A",
                    "age_limit": "N/A",
                    "alternate_benefit": "* Yes",
                    "history": [],
                },
                {
                    "procedure_code": "D2160",
                    "coverage_status": "COVERED",
                    "coverage_percentage": "80%",
                    "frequency": "N/A",
                    "age_limit": "N/A",
                    "history": [],
                },
                {
                    "procedure_code": "D9230",
                    "coverage_status": "NOT COVERED",
                    "coverage_percentage": "N/A",
                    "history": [],
                },
            ],
        },
        "benefit_categories": [
            {"category": "PREVENTIVE", "services": [
                {
                    "procedure": "Cleaning",
                    "deductible_applies": "No",
                    "waiting_period": "None",
                    "frequency_limitations": "Twice per calendar year",
                },
            ]},
            {"category": "DIAGNOSTIC", "services": [
                {
                    "procedure": "Oral exam",
                    "deductible_applies": "No",
                    "waiting_period": "None",
                    "frequency_limitations": "Twice per calendar year",
                },
            ]},
        ],
        "missing_tooth_clause": "No",
    }


class DeltaDentalRiSabrinaTests(unittest.TestCase):
    def test_ddri_marker_selects_its_own_model(self):
        portal = _portal()
        self.assertEqual(detect_carrier(portal), "delta_dental_ri")
        key, module = carrier_rules(portal)
        self.assertEqual(key, "delta_dental_ri")
        self.assertEqual(module.__name__, "sabrina.smile_partners.carriers.delta_dental_ri")

    def test_normalizer_exposes_shared_shape_and_preserves_source(self):
        portal = _portal()
        normalized = _normalize_ddri_portal(portal)
        self.assertTrue(_is_ddri_portal(portal))
        self.assertTrue(_is_ddri_portal({"portal_data": portal}))
        self.assertFalse(_is_ddri_portal({"source": "Delta Dental", "tabs": {}}))
        self.assertEqual(normalized["_source_insurer"], "delta dental of rhode island")
        self.assertIs(normalized["_raw_export"], portal)
        self.assertEqual(normalized["patient"]["name"], "QURRAM FAROOQI")
        self.assertEqual(normalized["metlife_data"]["financials"]["annual_max"]["total"], "1,000.00")
        breakdown = _extract(portal, {})
        self.assertEqual(breakdown["patient_name"], "QURRAM FAROOQI")
        self.assertEqual(breakdown["yearly_max"], "1,000.00")
        procedure = next(
            p for p in normalized["benefit_coverage"]["procedures"]
            if p["procedure_code"] == "D0120"
        )
        self.assertEqual(procedure["frequency_limit"], "Twice per calendar year")

    def test_maps_ddri_fields_and_network_rule(self):
        portal = _portal()
        self.assertEqual(portal_value({"portal": "_in_network"}, portal), "In")
        portal["plan_details"]["network_status"] = "Delta Dental Premier"
        self.assertEqual(portal_value({"portal": "_in_network"}, portal), "In")
        portal["plan_details"]["network_status"] = "Dental Access Product"
        self.assertEqual(portal_value({"portal": "_in_network"}, portal), "Out")
        portal["plan_details"]["network_status"] = "Delta Dental PPO Plus PremierTM"
        self.assertIsNone(portal_value({"portal": "_oon_benefits"}, portal))
        portal["plan_details"]["posterior_composite_downgrade"] = "No"
        self.assertEqual(portal_value({"portal": "_cob"}, portal), "Standard")
        self.assertIsNone(portal_value({"portal": "_d4341_quads"}, portal))
        self.assertEqual(portal_value({"portal": "yearly_max"}, portal), "1,000.00")
        self.assertEqual(portal_value({"portal": "indiv_ded_paid"}, portal), "20.00")
        self.assertEqual(portal_value({"portal": "posterior_composite_downgrade"}, portal), "Yes")
        self.assertEqual(portal_value({"portal": ("code", "D9230")}, portal), "0%")
        self.assertIsNone(portal_value({"portal": ("code", "D4346")}, portal))
        self.assertEqual(
            portal_value({"portal": ("codefield", "frequency_limit", "D0120")}, portal),
            "2X1Year",
        )

    def test_ddri_prefill_uses_d4346_code_search_not_generic_category(self):
        portal = _portal()
        portal["plan_details"]["d4341_quadrants"] = "2"
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D4346",
            "coverage_status": "COVERED",
            "coverage_percentage": "100%",
            "frequency": "N/A",
        })
        portal["benefit_categories"][0]["services"].append({
            "procedure": "Gingivectomies",
            "covered_at": "80%",
            "frequency_limitations": "Once per site every 36 months",
        })

        self.assertIsNone(portal_value({"portal": "_d4341_quads"}, portal))
        self.assertEqual(portal_value({"portal": ("code", "D4346")}, portal), "100%")
        self.assertEqual(
            portal_value({
                "portal": ("codefield", "frequency_limit", "D4346"),
            }, portal),
            "N/A",
        )

    def test_code_search_na_does_not_fall_back_to_benefit_categories(self):
        portal = _portal()
        portal["plan_details"]["deductible_applies_to_preventive"] = "N/A"

        self.assertEqual(portal_value({"portal": "ded_prev"}, portal), "N/A")

    def test_code_search_deductible_answers_override_category_answers(self):
        portal = _portal()
        portal["plan_details"].update(
            deductible_applies_to_preventive="Yes",
            deductible_applies_to_diagnostic="Yes",
        )

        self.assertEqual(portal_value({"portal": "ded_prev"}, portal), "Yes")
        self.assertEqual(portal_value({"portal": "ded_diag"}, portal), "Yes")

    def test_jefferson_code_search_na_does_not_fall_back_to_categories(self):
        from sabrina.jefferson.carriers.delta_dental_ri.portal import portal_value as jefferson_portal_value

        portal = _portal()
        portal["plan_details"]["deductible_applies_to_diagnostic"] = "N/A"

        self.assertEqual(jefferson_portal_value({"portal": "ded_diag"}, portal), "N/A")

    def test_preventive_deductible_is_yes_when_any_service_says_yes(self):
        portal = _portal()
        portal["plan_details"]["deductible_applies_to_preventive"] = "Varies"
        portal["benefit_categories"][0]["services"].append({
            "procedure": "Additional preventive service",
            "deductible_applies": "Yes",
        })

        self.assertEqual(portal_value({"portal": "ded_prev"}, portal), "Yes")

    def test_space_maintainer_deductible_counts_as_preventive(self):
        portal = _portal()
        portal["benefit_categories"].append({
            "category": "OTHER SERVICES",
            "services": [{
                "procedure": "Space maintainers",
                "deductible_applies": "Yes",
            }],
        })

        self.assertEqual(portal_value({"portal": "ded_prev"}, portal), "Yes")

    def test_other_service_deductible_does_not_count_as_preventive(self):
        portal = _portal()
        portal["benefit_categories"].append({
            "category": "OTHER SERVICES",
            "services": [{
                "procedure": "Consultation",
                "deductible_applies": "Yes",
            }],
        })

        self.assertEqual(portal_value({"portal": "ded_prev"}, portal), "No")

    def test_ddri_frequency_and_age_phrasing_normalizes_without_hiding_differences(self):
        equivalent_frequency_pairs = [
            ("1X36Months", "Replacement limited to once every 36 months"),
            ("1X60Months", "Replacement limited to once every 60 months"),
            ("1X60Months", "Once per site every 60 months"),
            ("1X36Months", "Once per quadrant every 36 months"),
            ("1X24Months", "Once per quadrant every 24 months"),
            ("2X1Year", "Two sets per calendar year"),
            ("Frequency not available", "As required"),
            (
                "1X24Months",
                "For children under age 16, once every 24 months on unrestored permanent bicuspids and molars",
            ),
        ]
        for sabrina, portal in equivalent_frequency_pairs:
            with self.subTest(sabrina=sabrina, portal=portal):
                self.assertEqual(_num_frequency(sabrina), _num_frequency(portal))
                self.assertEqual(_compare("frequency", sabrina, portal)[0], True)

        self.assertEqual(_num_agelimit("16"), _num_agelimit("children under age 16"))
        self.assertEqual(_compare("agelimit", "16", "children under age 16")[0], True)

        # "Frequency not available" is an uncapped benefit in Sabrina, while
        # the portal's once-per-site limit is a real restriction.
        self.assertEqual(
            _compare(
                "frequency",
                "Frequency not available",
                "Once per site every 60 months",
            )[0],
            False,
        )

    def test_code_mappings_recover_verified_benefits_without_cross_code_fallback(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].extend([
            {
                "procedure_code": "D2950",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D5212",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D4910",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D6058",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D6065",
                "coverage_status": "COVERED",
                "frequency": "Once every 12 months",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D2980",
                "coverage_status": "COVERED",
                "frequency": "Once per site every 60 months",
                "age_limit": "Under age 18",
            },
            {
                "procedure_code": "D1206",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D4341",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D4342",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D1510",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D1516",
                "coverage_status": "COVERED",
                "frequency": "1XLifetime",
                "frequency_details": (
                    "Unilateral space maintainers once per lifetime for lost "
                    "deciduous (baby) teeth. Bilateral space maintainers once "
                    "every 60 months for lost deciduous (baby) teeth"
                ),
                "frequency_source": "Space maintainers",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D2740",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "frequency_details": "N/A",
                "frequency_source": "Crowns and onlays over natural teeth",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D9944",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D9110",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D9310",
                "coverage_status": "COVERED",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D6750",
                "coverage_status": "COVERED",
                "coverage_percentage": "50%",
                "frequency": "N/A",
                "age_limit": "N/A",
            },
            {
                "procedure_code": "D9243",
                "coverage_status": "COVERED",
                "coverage_percentage": "0%",
            },
            {
                "procedure_code": "D4346",
                "coverage_status": "COVERED",
                "coverage_percentage": "100%",
            },
            {
                "procedure_code": "D0210",
                "coverage_status": "COVERED",
                "history": [{"service_date": "09/10/2026"}],
            },
            {
                "procedure_code": "D0330",
                "coverage_status": "COVERED",
                "history": [],
            },
        ])
        portal["benefit_categories"].append({
            "category": "RESTORATIVE",
            "services": [
                {
                    "procedure": "Amalgam (silver) fillings and composite (white) fillings",
                    "covered_at": "80%",
                    "frequency_limitations": "",
                },
                {
                    "procedure": (
                        "Crowns and onlays over natural teeth that are not part "
                        "of a bridge, build ups, posts and cores"
                    ),
                    "frequency_limitations": "Replacement limited to once every 60 months",
                },
                {
                    "procedure": "Partial and complete dentures",
                    "frequency_limitations": "Replacement limited to once every 60 months",
                },
                {
                    "procedure": "Periodontal maintenance following active therapy",
                    "frequency_limitations": (
                        "Once every 3 months; if alternating with routine cleanings, "
                        "there should be 3 months between a cleaning and the next maintenance procedure"
                    ),
                },
                {
                    "procedure": "Bridges and crowns over implants",
                    "frequency_limitations": "Replacement limited to once every 60 months",
                },
                {
                    "procedure": "Fluoride treatment",
                    "frequency_limitations": "For children under age 19 twice per calendar year",
                },
                {
                    "procedure": "Root planing and scaling",
                    "frequency_limitations": "Once per quadrant every 24 months",
                },
                {
                    "procedure": "Space maintainers",
                    "frequency_limitations": (
                        "Unilateral space maintainers once per lifetime for lost "
                        "deciduous (baby) teeth. Bilateral space maintainers once "
                        "every 60 months for lost deciduous (baby) teeth"
                    ),
                },
                {
                    "procedure": "Occlusal guards",
                    "frequency_limitations": "Replacement limited to once every 36 months",
                },
                {
                    "procedure": "Surgical placement of endosteal implant and abutment",
                    "frequency_limitations": "Replacement limited to once every 60 months",
                },
                {
                    "procedure": "Consultation",
                    "frequency_limitations": "",
                },
                {
                    "procedure": "Palliative treatment (minor procedures necessary to relieve acute pain)",
                    "frequency_limitations": "",
                },
                {
                    "procedure": "Gingivectomies",
                    "covered_at": "80%",
                    "frequency_limitations": "Once per site every 36 months",
                },
                {
                    "procedure": "General anesthesia or intravenous (I.V.) sedation for certain complex surgical procedures",
                    "covered_at": "80%",
                    "frequency_limitations": "None",
                },
            ],
        })

        self.assertEqual(procedure_value(portal, "D2950", "frequency_limit"), "1X60Months")
        self.assertEqual(procedure_value(portal, "D5212", "frequency_limit"), "1X60Months")
        self.assertEqual(procedure_value(portal, "D4910", "frequency_limit"), "1X3Months")
        self.assertIsNone(procedure_value(portal, "D6058", "frequency_limit"))
        self.assertEqual(procedure_value(portal, "D1206", "frequency_limit"), "2X1Year")
        self.assertEqual(procedure_value(portal, "D2160", "frequency_limit"), "No Frequency")
        self.assertEqual(procedure_value(portal, "D2391", "frequency_limit"), "No Frequency")
        for code in ("D2160", "D2391"):
            self.assertTrue(
                _compare(
                    "frequency",
                    "Frequency not available",
                    procedure_value(portal, code, "frequency_limit"),
                )[0],
                code,
            )
        self.assertEqual(procedure_value(portal, "D1206", "age_limit"), "19")
        self.assertEqual(procedure_value(portal, "D1510", "age_limit"), "99")
        self.assertEqual(procedure_value(portal, "D4341", "frequency_limit"), "1X24Months")
        self.assertEqual(procedure_value(portal, "D4342", "frequency_limit"), "1X24Months")
        self.assertEqual(procedure_value(portal, "D4346", "frequency_limit"), "N/A")
        self.assertEqual(procedure_value(portal, "D1510", "frequency_limit"), "1XLifetime")
        self.assertEqual(procedure_value(portal, "D1516", "frequency_limit"), "1X60Months")
        # The extension maps D6010 to this implant row (BENEFIT_SERVICES_BY_CODE),
        # so the server's fallback must read the same row.
        self.assertEqual(procedure_value(portal, "D6010", "frequency_limit"), "1X60Months")
        self.assertEqual(procedure_value(portal, "D2740", "frequency_limit"), "1X60Months")
        self.assertEqual(procedure_value(portal, "D9944", "frequency_limit"), "1X36Months")
        self.assertEqual(procedure_value(portal, "D9243", "frequency_limit"), "No Frequency")
        self.assertEqual(procedure_value(portal, "D9110", "frequency_limit"), "No Frequency")
        self.assertEqual(procedure_value(portal, "D9310", "frequency_limit"), "No Frequency")
        self.assertEqual(procedure_value(portal, "D6750", "frequency_limit"), "1X60Months")
        self.assertEqual(procedure_value(portal, "D6750", "coverage_percentage"), "50%")
        self.assertEqual(
            portal_value({"portal": ("code", "D9243", "D9223", "D9222")}, portal),
            "80%",
        )
        self.assertEqual(portal_value({"portal": ("code", "D4346")}, portal), "100%")
        self.assertEqual(
            portal_value({"portal": ("codefield", "history", "D0330")}, portal),
            "09/10/2026",
        )
        self.assertIsNone(procedure_value(portal, "D2980", "frequency_limit"))
        self.assertIsNone(procedure_value(portal, "D2980", "age_limit"))
        self.assertIsNone(portal_value({"portal": "_d4341_quads"}, portal))

        parsed = {"fields": {"d4910__freq": "1X3Years"}}
        result = compare_sabrina_to_portal(parsed, portal)
        d4910 = next(
            row for section in result["sections"] for row in section["rows"]
            if row["key"] == "d4910__freq"
        )
        self.assertEqual(d4910["portal"], "1X3Months")
        self.assertEqual(d4910["status"], "mismatch")

        parsed = {
            "fields": {
                "d1510__freq": "1XLifetime",
                "d9110__freq": "Frequency not available",
                "d9310__freq": "Frequency not available",
                "d2980__freq": "Frequency not available",
                "d4355__freq": "Frequency not available",
                "d6750__freq": "1X60Months",
            }
        }
        result = compare_sabrina_to_portal(parsed, portal)
        rows = {
            row["key"]: row
            for section in result["sections"]
            for row in section["rows"]
        }
        for key in (
            "d1510__freq", "d9110__freq", "d9310__freq", "d6750__freq",
        ):
            with self.subTest(key=key):
                self.assertEqual(rows[key]["status"], "match")
        for key in ("d2980__freq", "d4355__freq"):
            with self.subTest(key=key):
                self.assertEqual(rows[key]["status"], "not_in_portal")
                self.assertIsNone(rows[key]["portal"])

    def test_not_covered_code_lookup_maps_frequency_to_nc_only_for_explicit_status(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].extend([
            {
                "procedure_code": "D6010",
                "coverage_status": "NOT COVERED",
                "coverage_percentage": "N/A",
                "frequency": "NC",
            },
            {
                "procedure_code": "D6100",
                "coverage_status": "NOT COVERED",
                "coverage_percentage": "N/A",
                "frequency": "N/A",
            },
            {
                "procedure_code": "D6057",
                "coverage_status": "SCRAPE ERROR",
                "coverage_percentage": "N/A",
                "frequency": "N/A",
            },
            {
                "procedure_code": "D6058",
                "coverage_status": "COVERED",
                "coverage_percentage": "50%",
                "frequency": "N/A",
            },
            {
                "procedure_code": "D5899",
                "coverage_status": "LOOKUP UNAVAILABLE",
                "coverage_percentage": "N/A",
                "frequency": "NC",
            },
            {
                "procedure_code": "D4381",
                "coverage_status": "LOOKUP UNAVAILABLE",
                "coverage_percentage": "N/A",
            },
            {
                "procedure_code": "D9230",
                "coverage_status": "LOOKUP UNAVAILABLE",
                "coverage_percentage": "N/A",
            },
        ])
        self.assertEqual(procedure_value(portal, "D6010", "frequency_limit"), "NC")
        self.assertEqual(procedure_value(portal, "D5899", "frequency_limit"), "NC")
        for code in ("D4381", "D5899", "D9230"):
            self.assertEqual(portal_value({"portal": ("code", code)}, portal), "0%")
        self.assertIsNone(procedure_value(portal, "D6100", "frequency_limit"))
        self.assertIsNone(procedure_value(portal, "D6057", "frequency_limit"))
        self.assertEqual(
            _compare(
                "frequency",
                "NC",
                procedure_value(portal, "D6010", "frequency_limit"),
            )[0],
            True,
        )
        self.assertIsNone(procedure_value(portal, "D6058", "frequency_limit"))
        d6058 = next(
            row for row in portal["benefit_coverage"]["procedures"]
            if row["procedure_code"] == "D6058"
        )
        d6058.update({
            "coverage_status": "NOT COVERED",
            "frequency": "Frequency not available",
        })
        self.assertEqual(procedure_value(portal, "D6058", "frequency_limit"), "NC")

    def test_ddri_orthodontic_and_family_defaults_use_available_values(self):
        portal = _portal()
        portal["financials"]["deductibles"] = [
            item for item in portal["financials"]["deductibles"]
            if item["category"] != "Family Deductible"
        ]
        # No family row: the derived family deductible's met mirrors the
        # individual's ($20), as the extension's own derivation did.
        self.assertEqual(portal_value({"portal": "family_ded_paid"}, portal), "20.00")
        portal["plan_details"].update({
            "orthodontic_deductible_amount": "0",
            "orthodontic_deductible_met_amount": "0",
        })
        # The scraper's "0" with no orthodontic row: a deductibles table that
        # was read and lists none is $0; no table read at all is unknown.
        self.assertEqual(portal_value({"portal": "_ortho_ded"}, portal), "0")
        self.assertEqual(portal_value({"portal": "_ortho_ded_met"}, portal), "0")
        no_table = _portal()
        no_table["financials"]["deductibles"] = []
        no_table["plan_details"].update({
            "orthodontic_deductible_amount": "0",
            "orthodontic_deductible_met_amount": "0",
        })
        self.assertIsNone(portal_value({"portal": "_ortho_ded"}, no_table))
        self.assertIsNone(portal_value({"portal": "_ortho_ded_met"}, no_table))
        self.assertIsNone(portal_value({"portal": "_ortho_age"}, portal))
        self.assertEqual(portal_value({"portal": "_prev_in_max"}, portal), "Yes")
        portal["financials"]["deductibles"].append({
            "category": "Orthodontic Deductible",
            "total": "$0.00",
            "used": "$0.00",
        })
        self.assertEqual(portal_value({"portal": "_ortho_ded"}, portal), "0")
        self.assertEqual(portal_value({"portal": "_ortho_ded_met"}, portal), "0")
        portal["plan_details"]["preventive_in_yearly_max"] = "No"
        self.assertEqual(portal_value({"portal": "_prev_in_max"}, portal), "Yes")
        self.assertEqual(portal_value({"portal": "family_ded"}, portal), "150.00")
        portal["financials"]["deductibles"].append({
            "category": "Family Deductible",
            "total": "$0.00",
            "used": "$0.00",
        })
        self.assertEqual(portal_value({"portal": "family_ded"}, portal), "150.00")
        self.assertEqual(portal_value({"portal": "family_ded_paid"}, portal), "20.00")
        result = compare_sabrina_to_portal(
            {"fields": {"family_ded": "150"}},
            portal,
        )
        family_row = next(
            row for section in result["sections"] for row in section["rows"]
            if row["key"] == "family_ded"
        )
        self.assertEqual(family_row["portal"], "150.00")
        self.assertEqual(family_row["status"], "match")

        portal["plan_details"]["orthodontic_deductible_amount"] = "$100.00"
        portal["plan_details"]["orthodontic_deductible_met_amount"] = "$25.00"
        portal["plan_details"]["orthodontic_age_limit"] = "Under age 18"
        self.assertEqual(portal_value({"portal": "_ortho_ded"}, portal), "$100.00")
        self.assertEqual(portal_value({"portal": "_ortho_ded_met"}, portal), "$25.00")
        self.assertEqual(portal_value({"portal": "_ortho_age"}, portal), "Under age 18")
        family_entry = next(
            item for item in portal["financials"]["deductibles"]
            if item["category"] == "Family Deductible"
        )
        family_entry.update({"total": "$200.00", "used": "$15.00"})
        self.assertEqual(portal_value({"portal": "family_ded"}, portal), "200.00")
        self.assertEqual(portal_value({"portal": "family_ded_paid"}, portal), "15.00")

    def test_missing_oon_data_is_reviewed_in_comparison(self):
        portal = _portal()
        parsed = {
            "fields": {
                "patient_name": "Qurram Farooqi",
                "in_network": "In",
                "oon_benefits": "Yes",
                "cob": "Standard",
                "yearly_max": "1000",
                "indiv_ded": "50",
            },
            "labels_not_found": [],
            "marker_count": 20,
            "line_count": 100,
        }
        result = compare_sabrina_to_portal(parsed, portal)
        rows = {
            row["key"]: row
            for section in result["sections"]
            for row in section["rows"]
        }
        self.assertEqual(rows["in_network"]["status"], "match")
        self.assertEqual(rows["oon_benefits"]["status"], "not_in_portal")
        self.assertIsNone(rows["oon_benefits"]["portal"])
        self.assertEqual(rows["cob"]["status"], "match")
        self.assertEqual(rows["yearly_max"]["status"], "match")
        self.assertEqual(rows["indiv_ded"]["status"], "match")
        self.assertNotIn(rows["oon_benefits"], result["mismatches"])
        self.assertEqual(result["summary"]["not_in_portal"], 1)
        self.assertEqual(
            result["summary"]["not_stated"],
            sum(row["status"] == "not_stated" for row in rows.values()),
        )

    def test_oon_remains_unavailable_even_if_legacy_national_search_data_exists(self):
        portal = _portal()
        field = {"portal": "_oon_benefits"}
        self.assertIsNone(portal_value(field, portal))

        portal["national_search"] = {"identity_verified": True, "oon_benefits": "Yes"}
        self.assertIsNone(portal_value(field, portal))

        parsed = {
            "fields": {"oon_benefits": "Yes"},
            "labels_not_found": [],
            "marker_count": 20,
            "line_count": 100,
        }
        result = compare_sabrina_to_portal(parsed, portal)
        oon_row = next(
            row for section in result["sections"] for row in section["rows"]
            if row["key"] == "oon_benefits"
        )
        self.assertEqual(oon_row["status"], "not_in_portal")
        self.assertIsNone(oon_row["portal"])

    def test_stated_family_deductible_is_never_replaced(self):
        # The fixture states Family $150 / met $40 beside Individual $50 / met $20.
        portal = _portal()
        portal["financials"]["deductibles"][1].update({"total": "$100", "used": "$40"})
        self.assertEqual(portal_value({"portal": "family_ded"}, portal), "100.00")
        self.assertEqual(portal_value({"portal": "family_ded_paid"}, portal), "40.00")

    def test_no_deductible_rows_leave_family_deductible_unstated(self):
        # The extension once wrote "Family Deductible 0.00" for a page with no
        # deductible rows at all; nothing is derived without an individual amount.
        portal = _portal()
        portal["financials"]["deductibles"] = []
        self.assertIsNone(portal_value({"portal": "family_ded"}, portal))
        self.assertEqual(portal_value({"portal": "family_ded_paid"}, portal), "0")

    def test_implant_codes_read_their_benefit_row(self):
        # D6010 and D6057 share one benefit row; its frequency is used when the
        # export carries no frequency of its own for the code.
        portal = _portal()
        portal["benefit_categories"].append({
            "category": "IMPLANTS",
            "services": [{
                "procedure": "Surgical placement of endosteal implant and abutment",
                "covered_at": "50%",
                "deductible_applies": "Yes",
                "waiting_period": "None",
                "frequency_limitations": "Once per tooth every 5 years",
            }],
        })
        for code in ("D6010", "D6057"):
            self.assertEqual(procedure_value(portal, code, "frequency_limit"), "1X5Year")

    def test_fill_form_prefills_ddri_fields_and_unavailable_frequencies(self):
        from sabrina.smile_partners.prefill import build_prefill

        portal = _portal()
        portal["plan_details"].update({
            "plan_type": "National Coverage",
            "calendar_year": "01/01/2026 - 12/31/2026",
            "plan_year_start": "January",
        })
        portal["financials"]["maximums"].append({
            "category": "Elective Orthodontic Lifetime Maximum",
            "total": "$1,000",
            "used": "$0",
        })
        for code in ("D6010", "D6057", "D9944"):
            procedure = {
                "procedure_code": code,
                "coverage_status": "COVERED",
                "coverage_percentage": "50%",
                "frequency": "N/A",
            }
            if code == "D9944":
                procedure.update({
                    "frequency_details": "N/A",
                    "frequency_source": "Occlusal guards",
                })
            portal["benefit_coverage"]["procedures"].append(procedure)

        result = build_prefill(portal, "In")
        fields = {field["name"]: field["value"] for field in result["fields"]}
        frequencies = {
            row["code"]: row["value"]
            for row in result["grid"]
            if row["column"] == "frequency"
            and row["code"] in {"D6010", "D6057", "D9944", "D2160"}
        }

        self.assertEqual(result["carrier"], "delta_dental_ri")
        self.assertEqual(fields["insuranceDetails.planType"], "PPO")
        self.assertEqual(fields["insuranceDetails.calendarorfiscal"], "Calendar")
        self.assertEqual(fields["benefitsInfo.orthoMaximumCovered"], "Lifetime")
        self.assertEqual(
            frequencies,
            {
                "D6010": "Frequency not available",
                "D6057": "Frequency not available",
                "D9944": "Frequency not available",
                "D2160": "Frequency not available",
            },
        )
        self.assertNotIn("D6058", frequencies)
        # One frequency cell per code: "Frequency not available" replaces the
        # spec's "No Frequency" instead of being sent beside it (review, 12/01).
        cells = [(row["code"], row["column"]) for row in result["grid"]]
        self.assertEqual(
            sorted(cell for cell in set(cells) if cells.count(cell) > 1), [],
        )
        self.assertEqual(
            [row["value"] for row in result["grid"]
             if (row["code"], row["column"]) == ("D2160", "frequency")],
            ["Frequency not available"],
        )
        self.assertTrue(all("replace" not in row for row in result["grid"]))
        questions = {question["question"]: question["value"] for question in result["questions"]}
        self.assertEqual(
            questions["WhenIsFirstPerioMaintenanceAllowedAfterSRP?"],
            "Not available in Website",
        )

        portal["plan_details"]["perio_maintenance_after_srp"] = "30 Days"
        stated = build_prefill(portal, "In")
        questions = {question["question"]: question["value"] for question in stated["questions"]}
        self.assertEqual(questions["WhenIsFirstPerioMaintenanceAllowedAfterSRP?"], "30 Days")

    def test_calendar_end_date_and_ortho_maximum_covered(self):
        from sabrina.smile_partners.carriers.delta_dental_ri.prefill import form_only

        def form_value(plan, procedures=None, maximums=None, benefits=None):
            fields = form_only({
                "ddri_data": True,
                "plan_details": plan,
                "financials": {"maximums": maximums or []},
                "benefit_coverage": {"procedures": procedures or []},
                "benefit_categories": benefits or [],
            }, {})
            return {field["name"]: field["value"] for field in fields if "name" in field}

        calendar_fields = form_value({"calendar_year": "07/01/2025 - 12/31/2026"})
        fiscal_fields = form_value({"calendar_year": "07/01/2025 - 06/30/2026"})
        self.assertEqual(calendar_fields["insuranceDetails.calendarorfiscal"], "Calendar")
        self.assertEqual(fiscal_fields["insuranceDetails.calendarorfiscal"], "Fiscal")

        ortho = "benefitsInfo.orthoMaximumCovered"
        covered_codes = [{"procedure_code": "D8080", "coverage_status": "COVERED"}]
        # This is a dropdown without a zero option; only stated periods are sent.
        self.assertNotIn(ortho, form_value({}, covered_codes))
        self.assertNotIn(ortho, form_value({}, None))
        self.assertNotIn(ortho, form_value({}, covered_codes, [{
            "category": "Elective Orthodontic Lifetime Maximum",
            "total": "Not Covered", "used": "N/A",
        }]))
        self.assertNotIn(ortho, form_value({}, covered_codes, [{
            "category": "Elective Orthodontic Lifetime Maximum", "total": "0.00",
        }]))
        self.assertEqual(form_value({}, None, [{
            "category": "Elective Orthodontic Lifetime Maximum",
            "total": "2,500.00", "used": "2,500.00",
        }])[ortho], "Lifetime")
        self.assertEqual(form_value({}, None, [{
            "category": "Orthodontic Annual Maximum", "total": "$1,000",
        }])[ortho], "Yearly")
        ortho_benefits = [{
            "category": "ORTHODONTICS",
            "services": [{
                "procedure": "Elective braces and related services",
                "frequency_limitations": (
                    "For dependent children under the age of 19. "
                    "Subject to a lifetime maximum. No pre-approval required."
                ),
            }],
        }]
        self.assertEqual(
            form_value({}, covered_codes, benefits=ortho_benefits)[ortho],
            "Lifetime",
        )
        self.assertEqual(
            form_value(
                {}, covered_codes, [{
                    "category": "Elective Orthodontic Lifetime Maximum",
                    "total": "Not Covered",
                }], ortho_benefits,
            )[ortho],
            "Lifetime",
        )

    def test_fill_form_prefill_reads_ddri_through_the_audit_resolver(self):
        # The prefill reads carriers through _portal_breakdown / _portal_value;
        # DD RI implements them over portal_value (11/25), so the Fill Form
        # gets the values the audit compares instead of a refusal.
        from sabrina.smile_partners import prefill
        carrier, values, _spec = prefill.portal_values(_portal(), "In")
        self.assertEqual(carrier, "delta_dental_ri")
        self.assertEqual(values.get("member_id"), "0003268280")



class DdriSabrinaPrefillTests(unittest.TestCase):
    """The Fill Form prefill reads DD RI through the same resolver the audit uses."""

    def _prefill(self, portal=None):
        from sabrina.smile_partners.prefill import build_prefill
        return build_prefill(portal or _portal(), "In")

    @staticmethod
    def _field(result, name):
        return next((f["value"] for f in result["fields"] if f["name"] == name), None)

    @staticmethod
    def _cell(result, code, column):
        return next((g["value"] for g in result["grid"]
                     if g["code"] == code and g["column"] == column), None)

    def test_prefill_is_no_longer_refused(self):
        self.assertEqual(self._prefill()["carrier"], "delta_dental_ri")

    def test_member_key_matches_scrape_to_form(self):
        from sabrina.smile_partners.prefill import member_key
        self.assertEqual(member_key(_portal()), ("0003268280", "03/22/1997"))

    def test_plan_amounts_as_the_audit_reads_them(self):
        result = self._prefill()
        self.assertEqual(self._field(result, "insuranceDetails.yearlyMaxAmount"), "1000")
        self.assertEqual(self._field(result, "benefitsInfo.yearlyMaxUsed"), "100")
        self.assertEqual(self._field(result, "insuranceDetails.individualDeductible"), "50")
        self.assertEqual(self._field(result, "insuranceDetails.basic"), "80")

    def test_grid_and_team_answers(self):
        result = self._prefill()
        self.assertEqual(self._cell(result, "D0120", "frequency"), "2X1Year")
        quads = next(
            g for g in result["grid"]
            if g["code"] == "D4341" and g["column"] == "quads"
        )
        self.assertEqual(quads["value"], "--Select--")
        self.assertEqual(quads["level"], "plan")
        self.assertEqual(
            self._field(result, "insuranceDetails.individualDeductibleAppliesPrev"),
            "No",
        )
        # The audit reads D2160 as No Frequency (above); the Fill Form says
        # "Frequency not available" for a frequency the portal does not state (12/01).
        self.assertEqual(self._cell(result, "D2160", "frequency"), "Frequency not available")

    def test_fill_form_uses_code_search_preventive_answer(self):
        portal = _portal()
        portal["plan_details"]["deductible_applies_to_preventive"] = "Yes"

        result = self._prefill(portal)

        self.assertEqual(
            self._field(result, "insuranceDetails.individualDeductibleAppliesPrev"),
            "Yes",
        )

    def test_d4346_percentage_and_frequency_prefill_with_selectable_values(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D4346",
            "coverage_status": "COVERED",
            "coverage_percentage": "100%",
            "frequency": "N/A",
        })
        portal["benefit_categories"].append({
            "category": "OTHER SERVICES",
            "services": [{
                "procedure": "Gingivectomies",
                "frequency_limitations": "Once per site every 36 months",
            }],
        })

        result = self._prefill(portal)

        percentage = next(
            g for g in result["grid"]
            if g["code"] == "D4346" and g["column"] == "percentage"
        )
        self.assertEqual(percentage["value"], "100%")
        self.assertEqual(percentage["level"], "plan")
        self.assertEqual(self._cell(result, "D4346", "frequency"), "Frequency not available")

    def test_jefferson_prefill_preserves_ddri_code_search_percentage(self):
        from sabrina.jefferson.prefill import build_prefill

        portal = _portal()
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D4346",
            "coverage_status": "COVERED",
            "coverage_percentage": "100%",
            "frequency": "N/A",
        })
        result = build_prefill(portal, "In")
        percentage = next(
            g for g in result["grid"]
            if g["code"] == "D4346" and g["column"] == "percentage"
        )
        self.assertEqual(percentage["value"], "100%")
        self.assertEqual(percentage["level"], "plan")
        self.assertEqual(
            self._cell(result, "D4346", "frequency"),
            "Frequency not available",
        )

    def test_as_required_is_not_replaced_with_frequency_not_available(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D0220",
            "coverage_status": "COVERED",
            "frequency": "No Frequency",
            "frequency_details": "As required",
            "frequency_source": "Single x-rays",
        })

        result = self._prefill(portal)

        self.assertEqual(self._cell(result, "D0220", "frequency"), "No Frequency")

    def test_not_covered_d6058_frequency_is_prefilled_as_nc(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D6058",
            "coverage_status": "NOT COVERED",
            "coverage_percentage": "N/A",
            "frequency": "Frequency not available",
            "frequency_details": "Frequency not available",
            "frequency_source": "Default: no frequency stated for this procedure",
        })

        self.assertEqual(self._cell(self._prefill(portal), "D6058", "frequency"), "NC")

    def test_varies_diagnostic_deductible_fills_yes_when_any_service_applies(self):
        portal = _portal()
        diagnostic = next(
            category for category in portal["benefit_categories"]
            if category["category"] == "DIAGNOSTIC"
        )
        diagnostic["services"].append({
            "procedure": "Complete x-ray series or panoramic film",
            "deductible_applies": "Yes",
        })

        result = self._prefill(portal)

        self.assertEqual(
            self._field(result, "insuranceDetails.individualDeductibleAppliesDiag"),
            "Yes",
        )

    def test_relation_mapping_covers_common_ddri_relationships(self):
        for relationship, expected in (
            ("Subscriber", "Self"),
            ("Spouse", "Spouse"),
            ("Dependent child", "Dependent"),
        ):
            with self.subTest(relationship=relationship):
                portal = _portal()
                portal["patient"]["relationship"] = relationship
                self.assertEqual(
                    self._field(
                        self._prefill(portal),
                        "demographic.relationToInsured",
                    ),
                    expected,
                )

    def test_relation_and_ortho_age_use_explicit_portal_data(self):
        portal = _portal()
        portal["patient"]["relationship"] = "Spouse"
        portal["plan_details"].update({
            "orthodontic_deductible_amount": "0",
            "orthodontic_deductible_met_amount": "0",
        })
        portal["plan_details"]["orthodontic_age_limit"] = (
            "dependent children under the age of 19"
        )
        portal["financials"]["maximums"].append({
            "category": "Elective Orthodontic Lifetime Maximum",
            "total": "Not Covered",
            "used": "N/A",
        })
        portal["benefit_coverage"]["procedures"].extend([
            {
                "procedure_code": "D8080",
                "coverage_status": "COVERED",
                "coverage_percentage": "50%",
                "age_limit": "dependent children under the age of 19",
            },
            {
                "procedure_code": "D8090",
                "coverage_status": "COVERED",
                "coverage_percentage": "50%",
                "age_limit": "dependent children under the age of 19",
            },
        ])

        result = self._prefill(portal)

        self.assertEqual(
            self._field(result, "demographic.relationToInsured"),
            "Spouse",
        )
        self.assertEqual(self._cell(result, "D8080", "ageLimit"), "19")
        self.assertIsNone(self._field(result, "benefitsInfo.orthoMaximumCovered"))
        self.assertEqual(
            {
                field["source"]: field["value"]
                for field in result["fields"]
                if field.get("source") in {
                    "ortho_max", "ortho_max_paid", "ortho_ded", "ortho_ded_paid",
                }
            },
            {
                "ortho_max": "0",
                "ortho_max_paid": "0",
                "ortho_ded": "0",
                "ortho_ded_paid": "0",
            },
        )

    def test_explicit_ortho_amounts_are_not_replaced_by_zero_defaults(self):
        portal = _portal()
        portal["financials"]["maximums"].append({
            "category": "Orthodontic Lifetime Maximum",
            "total": "$1,500",
            "used": "$300",
        })
        portal["financials"]["deductibles"].append({
            "category": "Orthodontic Deductible",
            "total": "$100",
            "used": "$25",
        })

        result = self._prefill(portal)
        amounts = {
            field["source"]: field["value"]
            for field in result["fields"]
            if field.get("source") in {
                "ortho_max", "ortho_max_paid", "ortho_ded", "ortho_ded_paid",
            }
        }

        self.assertEqual(amounts, {
            "ortho_max": "1500",
            "ortho_max_paid": "300",
            "ortho_ded": "100",
            "ortho_ded_paid": "25",
        })

    def test_ortho_age_is_filled_from_plan_or_procedure_for_other_patients(self):
        for source in ("plan", "procedure"):
            with self.subTest(source=source):
                portal = _portal()
                procedure = {
                    "procedure_code": "D8080",
                    "coverage_status": "COVERED",
                    "coverage_percentage": "50%",
                }
                if source == "plan":
                    portal["plan_details"]["orthodontic_age_limit"] = "Under age 18"
                else:
                    portal["plan_details"]["orthodontic_age_limit"] = "99"
                    procedure["age_limit"] = "Under age 18"
                portal["benefit_coverage"]["procedures"].append(procedure)

                self.assertEqual(
                    self._cell(self._prefill(portal), "D8080", "ageLimit"),
                    "18",
                )

    def test_unknown_ortho_age_is_not_filled_as_99(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D8080",
            "coverage_status": "COVERED",
            "coverage_percentage": "50%",
        })

        self.assertIsNone(self._cell(self._prefill(portal), "D8080", "ageLimit"))
        # The scraper's 99 with no ORTHODONTICS benefits read: still unknown.
        portal["plan_details"]["orthodontic_age_limit"] = "99"
        self.assertIsNone(self._cell(self._prefill(portal), "D8080", "ageLimit"))
        self.assertIsNone(portal_value({"portal": "_ortho_age"}, portal))

    def test_ortho_for_all_covered_members_is_no_age_limit_99(self):
        # Scrapes 371 / 528 / 741 …: "For all covered members. Subject to a
        # lifetime maximum." names no age, which is no age limit (team rule
        # 11/05): the scraper's 99 stands, on the form and in the audit.
        portal = _portal()
        portal["plan_details"]["orthodontic_age_limit"] = "99"
        portal["benefit_categories"].append({
            "category": "ORTHODONTICS",
            "services": [{
                "procedure": "Elective braces and related services",
                "frequency_limitations": (
                    "For all covered members. Subject to a lifetime maximum. "
                    "No pre-approval required."
                ),
            }],
        })
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D8080",
            "coverage_status": "COVERED",
            "coverage_percentage": "50 %",
            "age_limit": "N/A",
        })

        self.assertEqual(portal_value({"portal": "_ortho_age"}, portal), "99")
        result = self._prefill(portal)
        self.assertEqual(self._cell(result, "D8080", "ageLimit"), "99")
        self.assertEqual(
            len([g for g in result["grid"]
                 if (g["code"], g["column"]) == ("D8080", "ageLimit")]),
            1,
        )

    def test_ortho_amounts_stay_blank_when_no_maximums_table_was_read(self):
        # Scrapes 376 / 664: no maximums at all (not even the annual one) and
        # ortho covered at 50%: the ortho maximum is unknown, not $0.
        def amounts(portal):
            return {
                field["source"]: field["value"]
                for field in self._prefill(portal)["fields"]
                if field.get("source") in {"ortho_max", "ortho_max_paid"}
            }

        portal = _portal()
        portal["financials"]["maximums"] = []
        portal["benefit_coverage"]["procedures"].append({
            "procedure_code": "D8080",
            "coverage_status": "COVERED",
            "coverage_percentage": "50 %",
        })
        self.assertEqual(amounts(portal), {})

        # Ortho stated Not Covered (scrape 911): $0 even with no table read.
        portal["benefit_coverage"]["procedures"][-1].update({
            "coverage_status": "NOT COVERED",
            "coverage_percentage": "N/A",
        })
        self.assertEqual(amounts(portal), {"ortho_max": "0", "ortho_max_paid": "0"})

    def test_waiting_periods_per_code(self):
        portal = _portal()
        for row in portal["benefit_coverage"]["procedures"]:
            if row.get("procedure_code") == "D2160":
                row["waiting_period"] = "6 Months"
        rows = self._prefill(portal)["waiting_periods"]
        self.assertEqual([(w["applies_to"], w["period"], w["unit"]) for w in rows],
                         [("Basic", "6", "Months")])
        self.assertEqual(self._field(self._prefill(portal), "insuranceDetails.waitingPeriodFlag"), "Yes")

    def test_no_waiting_period_stated_adds_no_rows(self):
        self.assertEqual(self._prefill()["waiting_periods"], [])

    def test_xray_history_is_shared_when_only_d0330_has_history(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].extend([
            {
                "procedure_code": "D0210",
                "coverage_status": "COVERED",
                "history": [],
            },
            {
                "procedure_code": "D0330",
                "coverage_status": "COVERED",
                "history": [{"service_date": "12/18/2019"}],
            },
        ])

        result = self._prefill(portal)
        expected = "12/18/2019"
        self.assertEqual(self._cell(result, "D0210", "history"), expected)
        self.assertEqual(self._cell(result, "D0330", "history"), expected)

    def test_xray_history_keeps_both_codes_dates_newest_first(self):
        # Scrape 449 (BPO 11/30): each code dated. Neither date is dropped,
        # and the audit reads what the Fill Form fills.
        portal = _portal()
        portal["benefit_coverage"]["procedures"].extend([
            {"procedure_code": "D0210", "coverage_status": "COVERED",
             "history": [{"service_date": "02/19/2025"}]},
            {"procedure_code": "D0330", "coverage_status": "COVERED",
             "history": [{"service_date": "11/19/2026"}, {"service_date": "02/19/2025"}]},
        ])
        expected = "11/19/2026, 02/19/2025"
        result = self._prefill(portal)
        for code in ("D0210", "D0330"):
            self.assertEqual(self._cell(result, code, "history"), expected)
            self.assertEqual(
                portal_value({"portal": ("codefield", "late_date_of_service", code)}, portal),
                expected)

    def test_xray_history_with_no_dates_is_unchanged(self):
        portal = _portal()
        portal["benefit_coverage"]["procedures"].append(
            {"procedure_code": "D0330", "coverage_status": "COVERED", "history": []})
        self.assertEqual(portal_value({"portal": ("codefield", "history", "D0330")}, portal), "NH")
        self.assertIsNone(portal_value({"portal": ("codefield", "history", "D0210")}, portal))

if __name__ == "__main__":
    unittest.main()
