"""
Star Dental: Delta Dental of Missouri exports are audited and fill Star's
Fill Form (11/30). Synthetic data only.

Star's DD MO folder is Star's own Delta Dental folder reading this portal's
export. Only the rules about reading the portal came from Smile Partners'
DD MO folder (user decision, 11/30); Smile's team decisions (fixed history
pairs, payer ID 43090, a missing ortho maximum read as $0, downgrades from
limitations, 4 quads from D4341's description, the sheet's verification
date, the identity gate) are checked here to stay out.

Run:  python tests/test_star_ddmo.py
"""

import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from sabrina.star_dental.carriers import carrier_rules
from sabrina.star_dental.carriers.delta_mo import audit
from sabrina.star_dental.carriers.delta_mo import portal as mo_portal
from sabrina.star_dental.portals.delta_mo import _normalize_dd_mo_portal
from sabrina.star_dental.prefill import build_prefill as star_prefill
from sabrina.smile_partners.portals.delta_mo import _normalize_dd_mo_portal as smile_normalize


def _row(code, group, ppo, premier, oon, freq="", age="", limitation="", description="", listed=True):
    if not listed:
        return {"code": code, "listed": False}
    return {"code": code, "listed": True, "description": description, "benefit_group": group,
            "frequency": freq, "age_limit": age, "other_limitations": limitation,
            "ppo_pct": ppo, "premier_pct": premier, "oon_pct": oon,
            "ppo_deductible_applies": "NA", "premier_deductible_applies": "NA",
            "oon_deductible_applies": "Yes"}


def _older_export():
    """A three-column export (extension 1.66 and before)."""
    return {
        "carrier": "DELTA_MO",
        "source": "Delta Dental of Missouri Provider Portal",
        "extracted_at": "2026-11-30T10:00:00Z",
        "member_details": {
            "patient_name": "TEST PATIENT", "dob": "05/19/XXXX", "age": 41, "relationship": "Self",
            "eligible": "Yes", "termination_date": None, "subscriber_id": "123456789000",
            "group_number": "MO12345", "group_name": "TEST GROUP", "insurer": "Delta Dental of Missouri",
            "program_type": "Delta Dental (PPO)", "benefit_cycle": "Calendar Year 01/01",
            "cob_type": "Non-Duplicate", "waiting_period": "No", "existing_tooth_clause": "No",
            "is_max_advantage": "Yes", "has_ortho": "Yes", "ortho_age": "Dependents through age 18.",
            "family_members": [{"patient_name": "TEST PATIENT", "relationship": "Self"}],
        },
        "maximum_and_deductible": {
            "individual_regular_annual_maximum": {"amount": 1500, "used": 300, "remaining": 1200},
            "individual_regular_deductible": {"amount": 50, "met": 50, "remaining": 0},
            "family_regular_deductible": {"amount": 150, "met": 50, "remaining": 100},
            "individual_orthodontic_lifetime_maximum": {"amount": None, "used": None, "remaining": None},
            "individual_orthodontic_deductible": {"amount": "SHARED", "met": None, "remaining": None},
        },
        "coverage_levels": [
            _row("D0120", "Preventative", 100, 100, 80, "2 per Calendar Year", "3+"),
            _row("D0150", "Preventative", 100, 100, 80, "2 per Calendar Year"),
            _row("D0220", "Diagnostic", 100, 100, 80),
            _row("D0210", "Diagnostic", 100, 100, 80, "1 every 60 Months from the last date"),
            _row("D0330", "Diagnostic", 100, 100, 80, "1 every 60 Months from the last date"),
            _row("D1206", "Preventative", 100, 100, 80, "2 per Calendar Year", "0 to 15"),
            _row("D1208", "Preventative", 100, 100, 80, "2 per Calendar Year", "0 to 15",
                 limitation="Frequency shared with D1206."),
            _row("D2391", "Basic", 80, 70, 50, "1 every 24 Months",
                 limitation="Covered as amalgam on molars"),
            _row("D2740", "Major", 50, 50, 50, "1 every 60 Months", limitation="Once per tooth"),
            _row("D4341", "Perio", 80, 80, 50, description="Periodontal Scaling And Root Planing - "
                                                           "Four Or More Teeth Per Quadrant"),
            _row("D4910", "Perio", 100, 100, 80, "2 per Calendar Year"),
            _row("D8080", "Orthodontics", 50, 50, 50),
            _row("D8090", "Orthodontics", 0, 0, 0, listed=False),
            _row("D9944", "Adjunctive", 0, 0, 0, listed=False),
        ],
        "patient_history": [
            {"code": "D0210", "date_of_service": "09/26/2024"},
            {"code": "D1206", "date_of_service": "03/03/2026"},
        ],
    }


def _export_167(choice, paying=("ppo", "premier", "oon")):
    """The same member as extension 1.67+ exports it for one network."""
    raw = copy.deepcopy(_older_export())
    for row in raw["coverage_levels"]:
        if row.get("listed"):
            row["benefit_pct"] = row.pop(f"{choice}_pct")
            row["deductible_applies"] = row.pop(f"{choice}_deductible_applies")
            for net in ("ppo", "premier", "oon"):
                row.pop(f"{net}_pct", None)
                row.pop(f"{net}_deductible_applies", None)
    raw["network_choice"] = choice
    raw["networks_paying"] = list(paying)
    return raw


def _cell(result, code, column):
    return next((g["value"] for g in result["grid"] if g["code"] == code and g["column"] == column), None)


def _field(result, name):
    return next((f["value"] for f in result["fields"] if f["name"] == name), None)


def _question(result, name):
    return next((q["value"] for q in result["questions"] if q["question"] == name), None)


def _audit_rows(sheet_fields, raw, fee_schedule=""):
    parsed = {"fields": sheet_fields, "benefit_rows": {}, "fee_schedule": fee_schedule, "marker_count": 99}
    result = audit.compare_sabrina_to_portal(parsed, raw)
    return {row["key"]: row for section in result["sections"] for row in section["rows"]}, result


class RecognisedForStar(unittest.TestCase):
    def test_both_shapes_go_to_star_delta_mo(self):
        self.assertEqual(carrier_rules(_older_export())[0], "delta_mo")
        for choice in ("ppo", "premier", "oon"):
            self.assertEqual(carrier_rules(_export_167(choice))[0], "delta_mo")


class PortalReading(unittest.TestCase):
    """The rules about reading the portal, as Smile's DD MO reads it."""

    def setUp(self):
        self.norm = _normalize_dd_mo_portal(_older_export())
        self.procs = {p["procedure_code"]: p for p in self.norm["benefit_coverage"]["procedures"]}

    def test_masked_birth_year_from_the_age(self):
        self.assertEqual(self.norm["metlife_data"]["patient"]["dob"], "05/19/1985")

    def test_frequency_and_age_wording(self):
        self.assertEqual(self.procs["D0120"]["frequency_limit"], "2X1Year")
        self.assertEqual(self.procs["D0210"]["frequency_limit"], "1X60Months")
        self.assertEqual(self.procs["D1206"]["age_limit"], "0-15")
        self.assertEqual(self.procs["D0120"]["age_limit"], "3-99")

    def test_a_code_the_table_leaves_out_is_not_covered(self):
        self.assertEqual((self.procs["D9944"]["benefit_level"], self.procs["D9944"]["frequency_limit"]),
                         ("Not Covered", "NC"))

    def test_fluoride_codes_share_history(self):
        # Sharing Histories sheet (12/02) kept D1206 and D1208 apart on Star;
        # Smile's 12/04 groups since 12/16 (user), whatever the limitation says.
        self.assertEqual(self.procs["D1208"]["late_date_of_service"], "03/03/2026")

    def test_network_column_from_the_sheet(self):
        for net, want in (("ppo", "80%"), ("premier", "70%"), ("oon", "50%")):
            norm = _normalize_dd_mo_portal({**_older_export(), "_mo_network": net})
            procs = {p["procedure_code"]: p for p in norm["benefit_coverage"]["procedures"]}
            self.assertEqual(procs["D2391"]["benefit_level"], want, net)

    def test_no_ortho_coverage_is_zero_amounts(self):
        raw = _older_export()
        raw["member_details"]["has_ortho"] = "No"
        bd = mo_portal._portal_breakdown(raw)
        self.assertEqual((bd["ortho_max"], bd["ortho_ded"]), ("0.00", "0.00"))


class SmileTeamRulesStayOut(unittest.TestCase):
    """Smile Partners' 11/10–11/12 team decisions are not Star's, except the ones the user has ported since."""

    def setUp(self):
        self.raw = _older_export()
        self.norm = _normalize_dd_mo_portal(self.raw)
        self.procs = {p["procedure_code"]: p for p in self.norm["benefit_coverage"]["procedures"]}
        self.bd = mo_portal._portal_breakdown(self.raw)

    def test_sheet_history_pairs_shared_by_both(self):
        # Sharing Histories sheet (12/02): Star shares D0210 <-> D0330 as Smile does.
        self.assertEqual(self.procs["D0330"]["late_date_of_service"], "09/26/2024")
        smile = {p["procedure_code"]: p for p in smile_normalize(self.raw)["benefit_coverage"]["procedures"]}
        self.assertEqual(smile["D0330"]["late_date_of_service"], "09/26/2024")

    def test_no_payer_id_or_claims_address(self):
        self.assertEqual(self.norm["carrier_information"]["payer_id"], "")
        self.assertEqual(self.norm["carrier_information"]["address"], "")
        self.assertEqual(smile_normalize(self.raw)["carrier_information"]["payer_id"], "43090")

    def test_missing_ortho_maximum_is_zero(self):
        # Smile's 11/10 team rule, Star's too since 12/28 (user).
        self.assertIn(self.bd.get("ortho_max"), ("0.00", "$0.00"))

    def test_no_four_quads_from_the_description(self):
        self.assertNotEqual(self.bd.get("d4341_number_of_quads"), "4")

    def test_no_identity_gate(self):
        # A group number that differs is one mismatched row, not a blocked audit.
        rows, result = _audit_rows({"patient_name": "Test Patient", "patient_dob": "05/19/1985",
                                    "group_number": "OTHER", "in_network": "In", "d0120": "100%"}, self.raw)
        self.assertEqual(rows["d0120"]["status"], "match")
        self.assertNotIn("identity", result["diagnostics"])


class StarConventions(unittest.TestCase):
    """Star's Delta Dental rules, read off this portal."""

    def test_downgrade_answers_from_limitations(self):
        # Smile's 11/10 rule, ported to Star 12/01 (user decision): D2391
        # "Covered as amalgam on molars" → Yes; D2740 states a limitation → Yes.
        result = star_prefill(_older_export(), "In")
        self.assertEqual(_question(result, "Posteriorcompositedowngrade?"), "Yes")
        self.assertEqual(_question(result, "CrownDowngradebasedonmaterial?"), "Yes")
        raw = _older_export()
        for row in raw["coverage_levels"]:
            if row.get("code") in ("D2391", "D2740"):
                row["other_limitations"] = None
        result = star_prefill(raw, "In")
        self.assertEqual(_question(result, "Posteriorcompositedowngrade?"), "No")
        self.assertEqual(_question(result, "CrownDowngradebasedonmaterial?"), "No")

    def test_d8090_covered_follows_its_percentage(self):
        # Not listed: its Percentage fills 0, so covered is No.
        self.assertEqual(_cell(star_prefill(_older_export(), "In"), "D8090", "covered"), "No")
        raw = _older_export()
        raw["coverage_levels"][-2] = _row("D8090", "Orthodontics", 50, 50, 50)
        self.assertEqual(_cell(star_prefill(raw, "In"), "D8090", "covered"), "Yes")

    def test_ortho_age_ceilings(self):
        result = star_prefill(_older_export(), "In")
        # "Dependents through age 18." → a child's ceiling 18; no adult benefit
        # (D8090 not listed) → the adult row is left (0 where the sheet states it).
        self.assertEqual(_cell(result, "DependentAgeLimit?", "ageLimit"), "18")
        self.assertIsNone(_cell(result, "SubscriberAgeLimit?", "ageLimit"))
        rows, _ = _audit_rows({"subscriber_age_limit": "0", "in_network": "In"}, _older_export())
        self.assertEqual(rows["subscriber_age_limit"]["status"], "match")

    def test_no_age_limit_is_99(self):
        raw = _older_export()
        raw["member_details"]["ortho_age"] = "No age limit."
        raw["coverage_levels"][-2] = _row("D8090", "Orthodontics", 50, 50, 50)
        result = star_prefill(raw, "In")
        self.assertEqual([_cell(result, r, "ageLimit") for r in ("SubscriberAgeLimit?", "DependentAgeLimit?")],
                         ["99", "99"])

    def test_shared_ortho_deductible_is_the_ordinary_one(self):
        result = star_prefill(_older_export(), "In")
        self.assertEqual((_field(result, "benefitsInfo.orthoDedAmount"),
                          _field(result, "benefitsInfo.orthoDedMetAmount")), ("50", "50"))

    def test_active_member_with_no_term_date_matches(self):
        rows, _ = _audit_rows({"in_network": "In"}, _older_export())
        self.assertEqual(rows["term_date"]["status"], "match")

    def test_nh_held_to_the_frequency_window(self):
        # D0210 last taken 09/26/2024, 1X60Months: inside the window, so NH is a mismatch.
        rows, _ = _audit_rows({"d0210__hist": "NH", "in_network": "In"}, _older_export())
        self.assertEqual(rows["d0210__hist"]["status"], "mismatch")


class FillForm(unittest.TestCase):
    def test_network_from_the_pop_up_pick(self):
        self.assertEqual(star_prefill(_export_167("ppo"), "")["network"], "In")
        self.assertEqual(star_prefill(_export_167("oon"), "")["network"], "Out")
        with self.assertRaises(ValueError):
            star_prefill(_older_export(), "")          # an older export needs the pick

    def test_single_network_percentages(self):
        self.assertEqual(_cell(star_prefill(_export_167("premier"), ""), "D2391", "percentage"), "70%")
        self.assertEqual(_cell(star_prefill(_export_167("oon"), ""), "D2391", "percentage"), "50%")

    def test_oon_benefits_from_networks_paying(self):
        self.assertEqual(_field(star_prefill(_export_167("ppo"), ""), "insuranceDetails.planHasOonBenefits"), "Yes")
        self.assertEqual(_field(star_prefill(_export_167("ppo", paying=("ppo", "premier")), ""),
                                "insuranceDetails.planHasOonBenefits"), "No")

    def test_form_only_cells(self):
        result = star_prefill(_export_167("ppo"), "")
        self.assertEqual([_field(result, n) for n in (
            "demographic.relationToInsured", "insuranceDetails.planType", "insuranceDetails.calendarorfiscal",
            "insuranceDetails.planDay", "insuranceDetails.familyDeductibleAppliesPrev",
            "insuranceDetails.familyDeductibleAppliesDiag", "insuranceDetails.coordinationOfBenefits",
            "benefitsInfo.yearlyMaxUsed", "insuranceDetails.preventive", "insuranceDetails.basic",
            "insuranceDetails.major")],
            ["Self", "PPO", "Calendar", "1", "No", "No", "Non-Duplicate", "300", "100", "80", "50"])

    def test_ortho_maximum_covered_only_when_stated(self):
        self.assertIsNone(_field(star_prefill(_export_167("ppo"), ""), "benefitsInfo.orthoMaximumCovered"))
        raw = _export_167("ppo")
        raw["maximum_and_deductible"]["individual_orthodontic_lifetime_maximum"] = {
            "amount": 2000, "used": 0, "remaining": 2000}
        result = star_prefill(raw, "")
        self.assertEqual((_field(result, "benefitsInfo.orthoMaximumCovered"),
                          _field(result, "benefitsInfo.orthoMaximumAmount")), ("Lifetime", "2000"))

    def test_questions_portal_states(self):
        result = star_prefill(_export_167("ppo"), "")
        self.assertEqual((_question(result, "DoesMissingToothClauseApply?"),
                          _question(result, "Aremajorpaidatpreporseatdate?")), ("No", "Seat"))

    def test_payer_id_not_hinted(self):
        self.assertNotIn("INS E-Claim Payer ID", star_prefill(_export_167("ppo"), "")["hints"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
