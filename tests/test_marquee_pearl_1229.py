"""
Marquee and Pearl Street before production (user, 12/29): the Smile and Star
DD INS, DD MO and DD Toolkit rules they still lacked. Synthetic exports only,
no customer data.

  INS      History is every service date on the website (Smile 12/23);
           Subscriber Age Limit NAL where adult ortho has no age limit (Star
           12/17); an ortho deductible listed for other networks only is 0
           (Star 12/29)
  MO       Subscriber Age Limit from "No age limit."; D4341's History takes
           D4342's dates, one way (Smile 12/28)
  Toolkit  Frequency from the bridgework, cast restorations and partial
           dentures sentences

Run:  python -m pytest -q tests/test_marquee_pearl_1229.py
"""
import copy
import os
import sys
from importlib import import_module

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

import test_ddins_1211_review as ins                      # noqa: E402  (synthetic exports)
import test_smile_ddins_history_1223 as hist              # noqa: E402
import test_smile_ddmo_1228_srp_history as srp            # noqa: E402
from test_jefferson_star_dd_1217 import BRIDGE, DENTURES, toolkit      # noqa: E402

BOTH = pytest.mark.parametrize("client", ["marquee", "pearl_street"])
SUBSCRIBER, DEPENDENT = ("SubscriberAgeLimit?", "ageLimit"), ("DependentAgeLimit?", "ageLimit")
QUADRANTS = [(f"Sabrina0{n}", "history") for n in (39, 40, 41, 42)]
ORTHO_DED = "benefitsInfo.orthoDedAmount"
CAST = ("Cast restorations (including crowns and onlays) and associated procedures (such as cores and "
        "substructures) on the same tooth are payable once in any five-year period.")


def fill(client, raw):
    r = import_module(f"sabrina.{client}.prefill").build_prefill(copy.deepcopy(raw), "In")
    got = {f["name"]: f["value"] for f in r["fields"]}
    got.update({(g["code"], g["column"]): g["value"] for g in r["grid"]})
    assert len(got) == len(r["fields"]) + len(r["grid"])          # nothing sent twice
    return got


def perio_history(client):
    """D4910's History cell: on Pearl Street's form it is on the shared-frequency row."""
    return ("Sabrina007" if client == "pearl_street" else "D4910", "history")


# ── DD INS: History is every service date ────────────────────────────────────
@BOTH
def test_ins_history_before_the_benefit_year_is_filled(client):
    got = fill(client, hist._export([hist._proc("D0140", hist.LIMITED, "09/22/2025, 04/18/2024")]))
    assert got[("D0140", "history")] == "09/22/2025, 04/18/2024"


@BOTH
def test_ins_d4910_history_is_every_date_too(client):
    got = fill(client, hist._export([hist._proc("D4910", hist.EXAMS, "04/22/2026, 06/30/2025")]))
    assert got[perio_history(client)] == "04/22/2026, 06/30/2025"


@BOTH
def test_ins_no_service_date_is_still_nh(client):
    got = fill(client, hist._export([hist._proc("D0140", hist.LIMITED)]))
    assert got[("D0140", "history")] == "NH"


@BOTH
def test_ins_the_audit_keeps_its_window(client):
    portal = import_module(f"sabrina.{client}.portals.delta_dental")
    rules = import_module(f"sabrina.{client}.carriers.delta_dental.rules")
    norm = portal._normalize_dd_portal(hist._export([hist._proc("D0140", hist.LIMITED, "09/22/2025")]))
    assert rules._dd_history_in_window("09/22/2025", norm, ("D0140",), "NH") == (True, "—")


def test_ins_pearl_quadrants_are_not_nh_beside_an_older_srp():
    got = fill("pearl_street", hist._export([hist._proc("D4341", hist.SRP, "09/16/2024")]))
    assert got[("D4341", "history")] == "09/16/2024"
    assert not [q for q in QUADRANTS if q in got]


# ── DD INS: Subscriber Age Limit ─────────────────────────────────────────────
def _ins_ortho(ages="None", adult="50%"):
    raw = ins._export()
    for entry in raw["tabs"]["benefits_search"]:
        if entry["code"].startswith("D80"):
            entry["rows"][0]["age_limits"] = ages
        if entry["code"] == "D8090":
            entry["benefit_level"] = adult
    return raw


@BOTH
def test_ins_adult_ortho_without_an_age_limit_is_nal(client):
    got = fill(client, _ins_ortho())
    assert (got[SUBSCRIBER], got[DEPENDENT]) == ("NAL", "NAL")


@BOTH
@pytest.mark.parametrize("raw", [_ins_ortho("Child up to and not including age 19"), _ins_ortho(adult="Not Covered")],
                         ids=["children only", "adult ortho not covered"])
def test_ins_subscriber_age_otherwise_stays_blank(client, raw):
    assert SUBSCRIBER not in fill(client, raw)


# ── DD INS: an ortho deductible for other networks only ──────────────────────
def _ins_ortho_deductible(network):
    ortho = {"type": "Lifetime Individual Deductible", "treatment_types": ["Orthodontics"],
             "networks": [network], "amount": "$75.00", "used": "$25.00", "remaining": "$50.00"}
    return ins._export(deductibles=(ins.DEDUCTIBLE, ortho))          # searched under PPO


@BOTH
def test_ins_another_networks_ortho_deductible_is_0(client):
    got = fill(client, _ins_ortho_deductible("Non-Delta Dental Dentist"))
    assert float(got[ORTHO_DED]) == 0


@BOTH
def test_ins_own_networks_ortho_deductible_is_kept(client):
    got = fill(client, _ins_ortho_deductible("Delta Dental PPO Dentist"))
    assert float(got[ORTHO_DED]) == 75


# ── DD MO: D4341's History takes D4342's dates ───────────────────────────────
def _mo(history=(), **member):
    raw = {**srp._export(list(history)), "extracted_at": "2026-12-28T09:00:00Z"}
    row = raw["coverage_levels"][0]
    raw["coverage_levels"] += [{**row, "code": c, "frequency": "", "benefit_group": "ORTHODONTICS", "ppo_pct": 50}
                               for c in ("D8080", "D8090")]
    raw["member_details"].update(member)
    return raw


@BOTH
def test_mo_d4342_dates_are_d4341s(client):
    assert fill(client, _mo(srp.FOUR_QUADS))[("D4341", "history")] == "01/08/2026, 01/07/2026"


@BOTH
def test_mo_d4341_dates_do_not_reach_d4342(client):
    portal = import_module(f"sabrina.{client}.portals.delta_mo")
    assert srp._hist(portal, [("D4341", "03/03/2026")])["D4342"] == "—"


def test_mo_pearl_quadrants_are_not_nh_beside_d4342_dates():
    got = fill("pearl_street", _mo(srp.FOUR_QUADS))
    assert not [q for q in QUADRANTS if q in got]


@BOTH
def test_mo_no_srp_is_still_nh(client):
    assert fill(client, _mo())[("D4341", "history")] == "NH"


# ── DD MO: Subscriber Age Limit ──────────────────────────────────────────────
@BOTH
def test_mo_no_age_limit_is_nal(client):
    assert fill(client, _mo(has_ortho="Yes", ortho_age="No age limit."))[SUBSCRIBER] == "NAL"


@BOTH
@pytest.mark.parametrize("member", [{"has_ortho": "Yes", "ortho_age": "Dependents through age 18."},
                                    {"has_ortho": "No", "ortho_age": None},
                                    {"has_ortho": "No", "ortho_age": "No age limit."}],
                         ids=["dependents only", "no ortho", "no ortho but an age"])
def test_mo_subscriber_age_otherwise_stays_blank(client, member):
    assert SUBSCRIBER not in fill(client, _mo(**member))


# ── DD Toolkit: Frequency from the website's own sentences ───────────────────
# Pearl Street's D2642 row stays blank since 12/30 (test_pearl_toolkit_1230.py).
FREQUENCIES = [("marquee", "D6240", "D6240", BRIDGE), ("marquee", "D5120", "D5120", DENTURES),
               ("pearl_street", "D6250", "D6250", BRIDGE), ("pearl_street", "D2751", "D2751", CAST)]
SENTENCES = pytest.mark.parametrize("client, code, row, sentence", FREQUENCIES,
                                    ids=[f"{c}-{code}" for c, code, *_ in FREQUENCIES])


@SENTENCES
def test_toolkit_frequency_from_its_sentence(client, code, row, sentence):
    got = fill(client, toolkit((code, "50%", "Prosthodontics", [sentence])))
    assert got[(row, "frequency")] == "1X5Years"


@SENTENCES
def test_toolkit_without_the_sentence_stays_not_available(client, code, row, sentence):
    got = fill(client, toolkit((code, "50%", "Prosthodontics", [])))
    assert got[(row, "frequency")] == "Frequency not available"


@BOTH
def test_toolkit_implant_crown_keeps_smiles_rule(client):
    """D6058 (user 12/03: "Frequency not available") was not part of this change."""
    implants = "Implants and/or the restorations are payable once per tooth per five-year period."
    got = fill(client, toolkit(("D6058", "50%", "Implant Services", [implants])))
    assert got[("D6058", "frequency")] == "Frequency not available"
