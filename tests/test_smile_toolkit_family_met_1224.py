"""
Smile Partners, DD Toolkit, Web Extension Tracker 12/24 (App 397792): "Missed to
update Family Met Amount, Extension updated as Zero(0) instead of 25". The website
lists only an individual deductible ($25, $25 met; family $0 / $0). The family
deductible is three times the individual one, and what is met toward the
individual one is met toward it too. Synthetic exports only.
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.smile_partners.prefill import build_prefill as smile       # noqa: E402
from test_jefferson_star_dd_1217 import out, toolkit                    # noqa: E402


def _amounts(amount, used):
    return {"amount": amount, "used": used, "remaining": max(amount - used, 0)}


@pytest.mark.parametrize("individual, family, want", [
    ((25, 25), (0, 0), ("75", "25", "No")),          # App 397792
    ((50, 12.5), (0, 0), ("150", "12.50", "No")),    # partly met
    ((50, 0), (0, 0), ("150", "0", "No")),           # nothing met yet
    ((50, 50), (150, 64), ("150", "64", "No")),      # a family deductible the website states
    ((50, 50), (150, 0), ("150", "0", "No")),
    ((50, 50), (150, 150), ("150", "150", "Yes")),
])
def test_family_met_amount(individual, family, want):
    raw = toolkit()
    row = next(r for r in raw["maximums_and_deductibles"]["rows"] if r["type"] == "Deductible")
    row["individual"], row["family"] = _amounts(*individual), _amounts(*family)
    got = out(smile, raw)
    assert (got["insuranceDetails.familyDeductible"], got["benefitsInfo.familyMetAmount"],
            got["benefitsInfo.familyDeductibleMet"]) == want
