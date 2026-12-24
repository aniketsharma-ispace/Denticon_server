"""
DD Toolkit, every client: Age Limit 99 where the website says a sealant or a space
maintainer has no age limit (synthetic exports only; user 12/23, "Missed to update
age limit for D1351 & D1510 - left blank", applied to all clients).

Run:  python -m pytest -q tests/test_toolkit_no_age_limit_1223.py
"""
import importlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from test_jefferson_star_dd_1217 import out, toolkit                    # noqa: E402

SEALANT = ("Sealants are payable for first and second permanent molars with no age limitation, "
           "limited to twice per tooth per lifetime.")
SPACE = "Space maintainers are payable with no age limitations, once per area per lifetime."
WIDE = ("Sealants are payable for all teeth with no age, frequency, or time limitations.",
        "Space maintainers are payable with no age or time limitations.")

# The sealant and space maintainer age cells each client's form has.
CELLS = {
    "affinity": {"D1351"}, "chord": {"CDQ0771", "CDQ0772", "D1516"}, "dentologie": {"D1351", "D1510"},
    "eastern": {"D1351"}, "henritze": {"D1351"}, "jefferson": {"D1351"}, "marquee": {"D1351", "D1510"},
    "park_dental": {"D1351"}, "pearl_street": {"D1351", "D1510"}, "riccobene": {"D1351"},
    "smile_partners": {"D1351", "D1510"}, "star_dental": {"D1351"}, "willis": {"D1351"},
    "plum": {"D1351"}, "beacon": set(),       # Beacon's form has neither row
}
ROWS = {"D1351", "D1510", "D1516", "CDQ0771", "CDQ0772"}


def ages(client, sealant, space, pct="100%"):
    build = importlib.import_module(f"sabrina.{client}.prefill").build_prefill
    raw = toolkit(("D1351", pct, "Sealants", [sealant]), ("D1510", pct, "Preventive", [space]),
                  ("D1516", pct, "Preventive", [space]), records=(sealant, space))
    got = out(build, raw)               # out() also checks that no cell is sent twice
    return {k[0]: v for k, v in got.items() if isinstance(k, tuple) and k[1] == "ageLimit" and k[0] in ROWS}


@pytest.mark.parametrize("client", CELLS)
@pytest.mark.parametrize("sealant, space", [(SEALANT, SPACE), WIDE], ids=["no-age", "no-age-or-time"])
def test_no_age_limitation_is_99(client, sealant, space):
    assert ages(client, sealant, space) == {row: "99" for row in CELLS[client]}


@pytest.mark.parametrize("client", CELLS)
def test_a_stated_age_is_kept(client):
    got = ages(client, "Sealants are payable once per tooth per lifetime for age 15 and under.",
               "Space maintainers are payable once per area per lifetime for age 13 and under.")
    assert got == {row: "13" if row in ("D1510", "D1516") else "15" for row in CELLS[client]}


@pytest.mark.parametrize("client", CELLS)
def test_nothing_said_about_age_stays_blank(client):
    assert ages(client, "Sealants are payable once per tooth per lifetime.",
                "Space maintainers are payable once per area per lifetime.") == {}


@pytest.mark.parametrize("client", CELLS)
def test_not_covered_is_never_99(client):
    assert "99" not in ages(client, SEALANT, SPACE, pct="Not Covered").values()


@pytest.mark.parametrize("client", CELLS)
def test_another_services_sentence_is_not_used(client):
    implants = "Implants are payable with no age or time limitations."
    assert ages(client, implants, implants) == {}
