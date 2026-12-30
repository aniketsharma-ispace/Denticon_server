"""
Pearl Street Dental Partners (ClientID 16), DD Toolkit: the Web Extension
Tracker rows of 12/30 (App 337852) the user approved.

  1. Timely Filing Limit 12 Months / 1 Year, Pre-Authorize Over $250 and
     $/% Suggested are defaults.
  2. Is this for Bruxism Only?: D9944 and D9945 both not covered -> No, both
     covered -> Yes; one of each, or a code not looked up -> blank.
  3. D0274's Frequency is the patient's age band's.
  4. The downgrade questions (D2740, D2620, D2630, D2642, D2643) stay blank,
     Frequency and % too. The Crown D2740 row keeps its own.

Synthetic exports only. Run: python -m pytest -q tests/test_pearl_toolkit_1230.py
"""
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.marquee.prefill import build_prefill as marquee            # noqa: E402
from sabrina.pearl_street.portals.delta_toolkit import _derive_frequency  # noqa: E402
from sabrina.pearl_street.prefill import build_prefill as pearl         # noqa: E402
from test_jefferson_star_dd_1217 import out, toolkit                    # noqa: E402

BITEWINGS = ("Bitewing x-rays are payable once in any period of 12 consecutive months age 17 and under and "
             "once in any period of 24 consecutive months for age 18 and over.")
CAST = ("Cast restorations (including crowns and onlays) and associated procedures (such as cores and "
        "substructures) on the same tooth are payable once in any five-year period.")
INLAYS = "Inlays are not covered services and will be optioned to an amalgam or resin restoration."
TIMELY, PRE_AUTH, FLAG = ("insuranceDetails.timelyfilinglimit", "insuranceDetails.preAuthRequiredAmount",
                          "insuranceDetails.orthoAmountFlag")
BRUXISM, CROWNS = "Q:IsthisforBruxismOnly?", "Q:Arecrowns(D2740)downgraded?"


def guards(d9944, d9945):
    rows = [(c, pct, "Periodontics", []) for c, pct in (("D9944", d9944), ("D9945", d9945)) if pct]
    return out(pearl, toolkit(*rows))


def born(birthdate):
    raw = toolkit(("D0274", "100%", "Bitewing Radiographs", [BITEWINGS]))
    raw["member_details"]["selectedMember"]["birthdate"] = birthdate
    return raw


def test_defaults():
    got = out(pearl, toolkit())
    assert got[TIMELY] == "12 Months / 1 Year"
    assert got[PRE_AUTH] == "250"
    assert got[FLAG] == "Suggested"


def test_defaults_are_pearl_streets_only():
    got = out(marquee, toolkit())
    assert not {TIMELY, PRE_AUTH, FLAG} & set(got)


@pytest.mark.parametrize("d9944, d9945, want", [
    ("Not Covered", "Not Covered", "No"),
    ("80%", "80%", "Yes"),
    ("80%", "Not Covered", None),
    ("Not Covered", "50%", None),
    ("80%", None, None),
])
def test_bruxism_only(d9944, d9945, want):
    assert guards(d9944, d9945).get(BRUXISM) == want


@pytest.mark.parametrize("birthdate, want", [       # the export is of 12/14/2026
    ("01/01/1985", "1X24Months"),
    ("12/14/2008", "1X24Months"),                   # 18 that day
    ("12/15/2008", "1X12Months"),                   # still 17
    ("05/01/2016", "1X12Months"),
    ("", "1X24Months"),                             # age unknown: the older band, as before
])
def test_bitewings_by_the_patients_age(birthdate, want):
    assert out(pearl, born(birthdate))[("D0274", "frequency")] == want


def test_bitewings_two_sentences_and_other_codes():
    two = ["Bitewing x-rays are payable once per calendar year age 14 and under.",
           "Bitewing x-rays are payable once in any period of 24 consecutive months age 15 and over."]
    assert _derive_frequency("D0274", two, 10)[0] == "1X1Year"
    assert _derive_frequency("D0274", two, 40)[0] == "1X24Months"
    # The older band stays the rule (11/11) for every other code.
    fluoride = ["Fluoride treatments are payable twice per calendar year age 14 and under and "
                "once per calendar year age 15 and over."]
    assert _derive_frequency("D1206", fluoride, 10)[0] == "1X1Year"


def test_other_clients_keep_the_older_band():
    assert out(marquee, born("05/01/2016"))[("D0274", "frequency")] == "1X24Months"


def test_downgrade_rows_stay_blank():
    got = out(pearl, toolkit(
        ("D2740", "50%", "Major Restorative", [CAST]), ("D2620", "Optional", "Major Restorative", [INLAYS]),
        ("D2630", "Optional", "Major Restorative", [INLAYS]), ("D2642", "50%", "Major Restorative", [CAST]),
        ("D2643", "50%", "Major Restorative", [CAST])))
    assert CROWNS not in got
    assert not [k for k in got if k[0] in ("D2620", "D2630", "D2642", "D2643")]
    assert got[("D2740", "frequency")] == "1X5Years"
    assert got[("D2740", "percentage")] == "50%"
