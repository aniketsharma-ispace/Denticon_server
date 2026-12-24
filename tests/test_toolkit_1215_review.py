"""
DD Toolkit review 12/15, appt 376168 (New Plan): "Fixed and removable
prosthetic procedures are benefits once per eight-year period." gave D6750
"No Frequency"; it is 1X8Years. User 12/15: D6750 and D6245 (the bridge codes,
which already share "bridgework"), on Smile, Star and Jefferson. The dentures
keep their own phrases.

Synthetic text only (no customer data).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_toolkit as smile_tk   # noqa: E402
from sabrina.star_dental.portals import delta_toolkit as star_tk   # noqa: E402
from sabrina.jefferson.portals import delta_toolkit as jefferson_tk   # noqa: E402

_CLIENTS = pytest.mark.parametrize("dt", [smile_tk, star_tk, jefferson_tk], ids=["smile", "star", "jefferson"])

PROSTHETIC = "Fixed and removable prosthetic procedures are benefits once per eight-year period."
BRIDGEWORK = "Bridgework is limited to once in an eight year period."


@_CLIENTS
def test_sentence_reads_eight_years(dt):
    assert dt._frequency_from_text(PROSTHETIC) == "1X8Years"


@_CLIENTS
@pytest.mark.parametrize("code", ["D6750", "D6245"])
def test_bridge_codes_take_the_prosthetic_sentence(dt, code):
    assert dt._phrase_applies(code, PROSTHETIC)
    assert dt._derive_frequency(code, [PROSTHETIC], None)[0] == "1X8Years"


@_CLIENTS
@pytest.mark.parametrize("code", ["D5110", "D5212", "D5213", "D2740"])
def test_other_codes_do_not(dt, code):
    assert not dt._phrase_applies(code, PROSTHETIC)


@_CLIENTS
def test_bridgework_unchanged(dt):
    assert dt._derive_frequency("D6750", [BRIDGEWORK], None)[0] == "1X8Years"
