"""
Delta Dental INS, every client's Fill Form (user 12/24): the website shows no
frequency for D1206, D1208, D1351, D1510 and D1516, so their Frequency is left
blank. The other cells of those codes, the other codes and the other carriers are
unchanged, and a Not Covered code keeps NC. Synthetic exports only.
"""
import glob
import importlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for path in (ROOT, HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina import always_blank                                                    # noqa: E402
from test_smile_ddins_website_frequency_1224 import FLUORIDE, LIFETIME, SEALANT, _child, _code  # noqa: E402

CLIENTS = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, "sabrina", "*", "prefill.py")))
CODES = ("D1206", "D1208", "D1351", "D1510", "D1516")
EXAM = "Benefit is limited to two within a calendar year"


def _export(dob="11/21/2000", pct="100%"):
    codes = [_code("D1206", FLUORIDE, _child(19), pct=pct), _code("D1208", FLUORIDE, _child(19), pct=pct),
             _code("D1351", SEALANT, _child(16), pct=pct), _code("D1510", LIFETIME, _child(14), pct=pct),
             _code("D1516", LIFETIME, _child(14), pct=pct), _code("D0140", EXAM)]
    return {"source": "Delta Dental", "timestamp": "2026-12-24T09:00:00.000Z",
            "primary_patient": {"name": "Test Member", "plan": "Delta Dental PPO", "group": "Test Group",
                                "static_fields": {"Member type": "Subscriber", "Date of birth": dob,
                                                  "Member ID": "1", "Group number": "1-1"}},
            "tabs": {"overview": {}, "benefits_search": codes, "benefits_search_network": "Delta Dental PPO Dentist",
                     "benefits_search_selected": "ppo", "treatment_history": []}}


def _built(client, raw):
    return importlib.import_module(f"sabrina.{client}.prefill").build_prefill(raw, "In")


def _cells(result):
    return {(g["code"], g["column"]): g["value"] for g in result["grid"]}


def test_every_client_is_here():
    assert len(CLIENTS) == 15


@pytest.mark.parametrize("dob", ["11/21/2000", "03/02/2019"])       # an adult and a child
@pytest.mark.parametrize("client", CLIENTS)
def test_the_five_codes_have_no_frequency(client, dob):
    before = _cells(_built(client, _export(dob)))
    result = always_blank.apply(_built(client, _export(dob)))
    after = _cells(result)
    dropped = {(c, "frequency") for c in CODES} & set(before)
    assert dropped or client == "beacon"                            # Beacon's form has none of the five
    assert after == {k: v for k, v in before.items() if k not in dropped and k != ("D8090", "ageLimit")}
    # Not sent, and a frequency the form already holds is not emptied either.
    assert not [c for c in result["clear"] if c.get("code") in CODES]


@pytest.mark.parametrize("client", ["smile_partners", "star_dental", "jefferson"])
def test_a_not_covered_code_keeps_nc(client):
    got = _cells(always_blank.apply(_built(client, _export(pct="0%"))))
    assert (got["D1206", "frequency"], got["D1351", "frequency"]) == ("NC", "NC")


@pytest.mark.parametrize("carrier", ["delta_dental_nj", "delta_dental_ri", "delta_mo", "delta_toolkit", "cigna", None])
def test_other_carriers_keep_theirs(carrier):
    cell = {"code": "D1351", "column": "frequency", "value": "1X24Months"}
    assert always_blank.apply({"carrier": carrier, "grid": [cell]})["grid"] == [cell]
