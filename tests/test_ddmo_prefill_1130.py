"""
Delta Dental of Missouri on Smile Partners' Fill Form: cells the export states
but the prefill left blank (11/30). Synthetic data only.

Relation to Insured, Plan Type, Calendar/Fiscal Year, Ortho Maximum Covered
and Ortho Payment Timing are all in a DD MO export (member_details and
maximum_and_deductible), but the Fill Form got none of them.

Run:  python tests/test_ddmo_prefill_1130.py
"""

import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for path in (ROOT, os.path.join(ROOT, "tests")):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.smile_partners.prefill import build_prefill   # noqa: E402
from sabrina.star_dental.prefill import build_prefill as star_prefill   # noqa: E402
from test_ddmo_single_network import _export_167            # noqa: E402


def _export(**member):
    raw = copy.deepcopy(_export_167("ppo"))
    raw["member_details"].update(member)
    return raw


def _field(result, name):
    return next((f["value"] for f in result["fields"] if f["name"] == name), None)


def _question(result, name):
    return next((q["value"] for q in result["questions"] if q["question"] == name), None)


class RelationToInsured(unittest.TestCase):
    def test_portal_relationship_in_smiles_options(self):
        got = [_field(build_prefill(_export(relationship=r), ""), "demographic.relationToInsured")
               for r in ("Self", "Spouse", "Child", "Dependent", "Domestic Partner", "", None)]
        # 12/03: a child is "Child", as the website says (AI Extension Findings).
        self.assertEqual(got, ["Self", "Spouse", "Child", "Dependent", "Spouse", None, None])


class PlanTypeAndYear(unittest.TestCase):
    def test_program_type_ppo(self):
        self.assertEqual(_field(build_prefill(_export(program_type="Delta Dental (PPO)"), ""),
                              "insuranceDetails.planType"), "PPO")

    def test_other_program_left_to_the_user(self):
        self.assertIsNone(_field(build_prefill(_export(program_type="DeltaCare USA"), ""),
                                 "insuranceDetails.planType"))

    def test_benefit_cycle(self):
        got = [_field(build_prefill(_export(benefit_cycle=c), ""), "insuranceDetails.calendarorfiscal")
               for c in ("Calendar Year 01/01", "Contract Year 07/01", "Plan Year 10/01", "", None)]
        self.assertEqual(got, ["Calendar", "Fiscal", "Fiscal", None, None])


class Ortho(unittest.TestCase):
    def _ortho(self, **member):
        raw = _export(has_ortho="Yes", **member)
        raw["maximum_and_deductible"]["individual_orthodontic_lifetime_maximum"] = {
            "amount": 2000, "used": 0, "remaining": 2000}
        return build_prefill(raw, "")

    def test_lifetime_ortho_maximum(self):
        self.assertEqual(_field(self._ortho(), "benefitsInfo.orthoMaximumCovered"), "Lifetime")

    def test_no_ortho_maximum_no_answer(self):
        self.assertIsNone(_field(build_prefill(_export(), ""), "benefitsInfo.orthoMaximumCovered"))

    def test_payment_timing_from_the_pay_cycle(self):
        got = [_question(self._ortho(ortho_pay_cycle=c), "OrthoPaymentTiming")
               for c in ("Quarterly", "Monthly", "Annual", "Semi-Annual", "")]
        self.assertEqual(got, ["Quarterly", "Monthly", "Yearly", "Semi Yearly", None])

    def test_no_payment_timing_without_ortho(self):
        self.assertIsNone(_question(build_prefill(_export(has_ortho="No", ortho_pay_cycle="Quarterly"), ""),
                                    "OrthoPaymentTiming"))


class OtherClientsUntouched(unittest.TestCase):
    def test_star_gets_none_of_smiles_dd_mo_extras(self):
        # Since 11/30 Star has its own DD MO folder, which reads Relation in
        # Star's options. Smile's "Dependent" must never reach Star's form,
        # and since 12/17 (BPO, every Star carrier) only Self / Spouse do:
        # a child is left blank.
        raw = _export(relationship="Child", program_type="Delta Dental (PPO)")
        r = star_prefill(raw, "")
        self.assertIsNone(_field(r, "demographic.relationToInsured"))
        raw = _export(relationship="Spouse", program_type="Delta Dental (PPO)")
        self.assertEqual(_field(star_prefill(raw, ""), "demographic.relationToInsured"), "Spouse")


if __name__ == "__main__":
    unittest.main(verbosity=1)
