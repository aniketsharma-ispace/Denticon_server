"""
DD INS (Smile Partners) review 12/15, appt 376906 (New Plan): ortho is covered
for PPO dentists only. The Overview's "Lifetime Individual Maximum $2,000"
(Orthodontics) names Delta Dental PPO Dentist only, but an out-of-network
export filled Ortho Maximum 2000. An orthodontic maximum listed for other
networks only is not the audited network's (Smile, Star and Jefferson).

Synthetic records, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_dental as smile_dd   # noqa: E402
from sabrina.star_dental.portals import delta_dental as star_dd   # noqa: E402
from sabrina.jefferson.portals import delta_dental as jefferson_dd   # noqa: E402

# Smile, Star and Jefferson (user 12/15: the same fix for all three).
_CLIENTS = pytest.mark.parametrize("mod", [smile_dd, star_dd, jefferson_dd],
                                   ids=["smile", "star", "jefferson"])

_ANNUAL = {"type": "Calendar Individual Maximum", "treatment_types": ["Preventive", "Restorative"],
           "networks": ["Delta Dental PPO Dentist"], "amount": "$2,000.00"}
_ORTHO_PPO = {"type": "Lifetime Individual Maximum", "treatment_types": ["Diagnostic", "Orthodontics"],
              "networks": ["Delta Dental PPO Dentist"], "amount": "$2,000.00"}
_OON = "Non-Delta Dental Dentist"


@_CLIENTS
def test_ppo_only_ortho_maximum_is_not_out_of_network(mod):
    assert mod._dd_maximum([_ANNUAL, _ORTHO_PPO], lifetime=True, network=_OON) == {}


@_CLIENTS
def test_ppo_only_ortho_maximum_under_ppo(mod):
    got = mod._dd_maximum([_ANNUAL, _ORTHO_PPO], lifetime=True, network="Delta Dental PPO Dentist")
    assert got["amount"] == "$2,000.00"


@_CLIENTS
def test_ortho_maximum_naming_no_network_applies_everywhere(mod):
    untagged = {**_ORTHO_PPO, "networks": []}
    assert mod._dd_maximum([untagged], lifetime=True, network=_OON)["amount"] == "$2,000.00"


@_CLIENTS
def test_ortho_maximum_listed_for_out_of_network(mod):
    oon = {**_ORTHO_PPO, "networks": ["Delta Dental Premier Dentist", _OON + " (Benefits based on contract allowance)"],
           "amount": "$1,000.00"}
    assert mod._dd_maximum([_ORTHO_PPO, oon], lifetime=True, network=_OON)["amount"] == "$1,000.00"


@_CLIENTS
def test_unknown_network_keeps_the_maximum(mod):
    assert mod._dd_maximum([_ORTHO_PPO], lifetime=True, network="")["amount"] == "$2,000.00"


# Star: no ortho maximum for the network searched and its ortho codes Not
# Covered → Ortho Maximum and Used 0, as Smile's and Jefferson's fills.
from sabrina.star_dental.carriers.delta_dental import portal as star_portal   # noqa: E402

_NC = {"benefit_level": "Not Covered"}


def test_star_no_maximum_and_ortho_not_covered_is_zero():
    bd = {"ortho_max": "—", "ortho_max_paid": "—", "procs": {"D8080": _NC, "D8090": _NC}}
    assert star_portal._portal_ortho_max(bd, {}) == "0.00"
    assert star_portal._portal_ortho_used(bd, {}) == "0.00"


def test_star_no_maximum_but_ortho_covered_stays_unstated():
    bd = {"ortho_max": "—", "ortho_max_paid": "—",
          "procs": {"D8080": {"benefit_level": "50%"}, "D8090": _NC}}
    assert star_portal._portal_ortho_max(bd, {}) is None


def test_star_stated_maximum_is_kept():
    bd = {"ortho_max": "$1,500.00", "ortho_max_paid": "$0.00", "procs": {"D8080": _NC, "D8090": _NC}}
    assert star_portal._portal_ortho_max(bd, {}) == "$1,500.00"
