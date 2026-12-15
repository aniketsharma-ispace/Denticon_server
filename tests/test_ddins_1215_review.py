"""
DD INS (Smile Partners) review 12/15, appt 376906 (New Plan): ortho is covered
for PPO dentists only. The Overview's "Lifetime Individual Maximum $2,000"
(Orthodontics) names Delta Dental PPO Dentist only, but an out-of-network
export filled Ortho Maximum 2000. An orthodontic maximum listed for other
networks only is not the audited network's.

Synthetic records, no customer data.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals.delta_dental import _dd_maximum   # noqa: E402

_ANNUAL = {"type": "Calendar Individual Maximum", "treatment_types": ["Preventive", "Restorative"],
           "networks": ["Delta Dental PPO Dentist"], "amount": "$2,000.00"}
_ORTHO_PPO = {"type": "Lifetime Individual Maximum", "treatment_types": ["Diagnostic", "Orthodontics"],
              "networks": ["Delta Dental PPO Dentist"], "amount": "$2,000.00"}
_OON = "Non-Delta Dental Dentist"


def test_ppo_only_ortho_maximum_is_not_out_of_network():
    assert _dd_maximum([_ANNUAL, _ORTHO_PPO], lifetime=True, network=_OON) == {}


def test_ppo_only_ortho_maximum_under_ppo():
    got = _dd_maximum([_ANNUAL, _ORTHO_PPO], lifetime=True, network="Delta Dental PPO Dentist")
    assert got["amount"] == "$2,000.00"


def test_ortho_maximum_naming_no_network_applies_everywhere():
    untagged = {**_ORTHO_PPO, "networks": []}
    assert _dd_maximum([untagged], lifetime=True, network=_OON)["amount"] == "$2,000.00"


def test_ortho_maximum_listed_for_out_of_network():
    oon = {**_ORTHO_PPO, "networks": ["Delta Dental Premier Dentist", _OON + " (Benefits based on contract allowance)"],
           "amount": "$1,000.00"}
    assert _dd_maximum([_ORTHO_PPO, oon], lifetime=True, network=_OON)["amount"] == "$1,000.00"


def test_unknown_network_keeps_the_maximum():
    assert _dd_maximum([_ORTHO_PPO], lifetime=True, network="")["amount"] == "$2,000.00"
