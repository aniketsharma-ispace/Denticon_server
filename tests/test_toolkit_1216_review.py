"""
DD Toolkit review 12/16, appt 376445 (New Plan), every client: "Bitewing x-rays are
payable twice per twelve consecutive months age 17 and under and once every
twelve consecutive months age 18 and over." gave D0274 "Frequency not
available"; it is 1X12Months (the higher age band, 11/11 rule). The period was
spelled out and the reader knew number words only up to ten.

Synthetic text only (no customer data).
"""
import importlib
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CLIENTS = ["affinity", "beacon", "chord", "dentologie", "eastern", "henritze", "jefferson", "marquee", "park_dental", "pearl_street", "plum",
           "riccobene", "smile_partners", "star_dental", "willis"]


@pytest.fixture(params=CLIENTS)
def dt(request):
    return importlib.import_module(f"sabrina.{request.param}.portals.delta_toolkit")


def _frequency(dt, code, sentences, age):
    # Park Dental's reader takes no patient age.
    extra = [age] if "age" in inspect.signature(dt._derive_frequency).parameters else []
    return dt._derive_frequency(code, sentences, *extra)[0]


BITEWINGS = ("Bitewing x-rays are payable twice per twelve consecutive months age 17 and under "
             "and once every twelve consecutive months age 18 and over.")


@pytest.mark.parametrize("code", ["D0272", "D0274"])
@pytest.mark.parametrize("age", [None, 10, 45])
def test_bitewings_take_the_higher_age_band(dt, code, age):
    if (dt.__name__, code, age) == ("sabrina.pearl_street.portals.delta_toolkit", "D0274", 10):
        # Pearl Street's D0274 is the patient's own band's since 12/30.
        assert _frequency(dt, code, [BITEWINGS], age) == "2X12Months"
        return
    assert _frequency(dt, code, [BITEWINGS], age) == "1X12Months"


@pytest.mark.parametrize("words, months", [
    ("twelve", 12), ("eighteen", 18), ("twenty-four", 24), ("twenty four", 24),
    ("thirty-six", 36), ("forty-eight", 48), ("sixty", 60)])
def test_spelled_out_month_periods(dt, words, months):
    for text in (f"Payable once every {words} consecutive months.",
                 f"Payable once in any period of {words} months.",
                 f"Payable once per tooth per {words}-month period."):
        assert dt._frequency_from_text(text) == f"1X{months}Months", text


def test_spelled_out_age_is_not_a_count(dt):
    assert dt._frequency_from_text("Fluoride treatments are payable to age eighteen.") is None


def test_shorter_periods_unchanged(dt):
    assert dt._frequency_from_text("Payable once in any six-month period.") == "1X6Months"
    assert dt._frequency_from_text("Payable once in any 24 consecutive months.") == "1X24Months"
    assert dt._frequency_from_text("Payable once in any five-year period.") == "1X5Years"


def test_a_later_sentence_never_gives_the_span():
    # Star can read an entry whole: "per N months" counts only right after the
    # count. (Park Place moved onto Smile's carrier layer 12/21, as the other
    # Sabrina clients.)
    text = "Composites are payable once. Sealants are payable per 36 months."
    for client in ("star_dental",):
        dt = importlib.import_module(f"sabrina.{client}.portals.delta_toolkit")
        assert dt._frequency_from_text(text) is None


def test_every_toolkit_client_is_covered():
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sabrina")
    found = [c for c in os.listdir(root)
             if os.path.isfile(os.path.join(root, c, "portals", "delta_toolkit.py"))]
    assert sorted(found) == CLIENTS
