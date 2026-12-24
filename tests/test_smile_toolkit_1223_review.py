"""
Smile Partners, DD Toolkit Fill Form review of 12/23 (synthetic exports only):
"Left blank for annual max used amount, missed to update age limit for D1351".

  * The plan has no annual maximum (99,999,999.99), but the website still states
    what was used against it: Yearly Max Used was left blank.
  * "Sealants are payable ... with no age limitation": D1351's Age Limit was left
    blank instead of 99, the form's "no age limit".

Run:  python -m pytest -q tests/test_smile_toolkit_1223_review.py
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

LIFETIME = " Sealants are payable once per tooth per lifetime."
NO_AGE = "Sealants are payable for first and second permanent molars with no age limitation." + LIFETIME


def with_maximum(amount, used, remaining):
    raw = toolkit()
    row = next(r for r in raw["maximums_and_deductibles"]["rows"]
               if r["type"] == "Maximum" and r["category"] == "General")
    row["individual"] = {"amount": amount, "used": used, "remaining": remaining}
    return raw


@pytest.mark.parametrize("maximum, yearly, used", [
    ((99999999.99, 145, 99999854.99), "99999", "145"),
    ((99999999.99, 0, 99999999.99), "99999", "0"),
    ((2000, 100, 1900), "2000", "100"),
    ((99999999.99, None, None), "99999", None),        # no used / remaining stated: still blank
])
def test_yearly_max_used(maximum, yearly, used):
    got = out(smile, with_maximum(*maximum))
    assert got["insuranceDetails.yearlyMaxAmount"] == yearly
    assert got.get("benefitsInfo.yearlyMaxUsed") == used


@pytest.mark.parametrize("pct, sentence, age", [
    ("100%", NO_AGE, "99"),
    ("50%", "Sealants are payable for all teeth with no age, frequency, or time limitations.", "99"),
    ("100%", "Sealants are payable for permanent molars for age 15 and under." + LIFETIME, "15"),
    ("100%", "Sealants are payable for first and second permanent molars." + LIFETIME, None),  # nothing stated
    ("Not Covered", NO_AGE, "0"),
])
def test_sealant_age_limit(pct, sentence, age):
    got = out(smile, toolkit(("D1351", pct, "Sealants", [sentence]), records=(sentence,)))
    assert got.get(("D1351", "ageLimit")) == age


def test_another_codes_no_age_sentence_is_not_the_sealants():
    fluoride = "Fluoride treatments are payable twice per calendar year with no age limitation."
    got = out(smile, toolkit(("D1351", "100%", "Sealants", [LIFETIME.strip()]), records=(fluoride,)))
    assert ("D1351", "ageLimit") not in got
