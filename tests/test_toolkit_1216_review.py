"""
DD Toolkit review 12/16, appt 376445 (New Plan), Smile: "Bitewing x-rays are
payable twice per twelve consecutive months age 17 and under and once every
twelve consecutive months age 18 and over." gave D0274 "Frequency not
available"; it is 1X12Months (the higher age band, 11/11 rule). The period was
spelled out and the reader knew number words only up to ten.

Synthetic text only (no customer data).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_toolkit as dt   # noqa: E402

BITEWINGS = ("Bitewing x-rays are payable twice per twelve consecutive months age 17 and under "
             "and once every twelve consecutive months age 18 and over.")


@pytest.mark.parametrize("code", ["D0272", "D0274"])
@pytest.mark.parametrize("age", [None, 10, 45])
def test_bitewings_take_the_higher_age_band(code, age):
    assert dt._derive_frequency(code, [BITEWINGS], age)[0] == "1X12Months"


@pytest.mark.parametrize("words, months", [
    ("twelve", 12), ("eighteen", 18), ("twenty-four", 24), ("twenty four", 24),
    ("thirty-six", 36), ("forty-eight", 48), ("sixty", 60)])
def test_spelled_out_month_periods(words, months):
    for text in (f"Payable once every {words} consecutive months.",
                 f"Payable once in any period of {words} months.",
                 f"Payable once per tooth per {words}-month period."):
        assert dt._frequency_from_text(text) == f"1X{months}Months", text


def test_spelled_out_age_is_not_a_count():
    assert dt._frequency_from_text("Fluoride treatments are payable to age eighteen.") is None


def test_shorter_periods_unchanged():
    assert dt._frequency_from_text("Payable once in any six-month period.") == "1X6Months"
    assert dt._frequency_from_text("Payable once in any 24 consecutive months.") == "1X24Months"
    assert dt._frequency_from_text("Payable once in any five-year period.") == "1X5Years"
