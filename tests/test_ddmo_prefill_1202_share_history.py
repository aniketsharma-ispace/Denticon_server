"""
DD MO Fill Form (12/02, QA: "D1110 & D4910 Shares Freq But missed to capture
History"). Since the Sharing Histories sheet (12/02) each code's History is
every date either carries, whatever their frequencies, in the audit and the
Fill Form. Star's "Prophy and Perio maintenance share freq?" still fills Yes
only when both state the same frequency. Smile and Star.
Synthetic export, no customer data.
"""
import os, sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners import prefill as smile
from sabrina.star_dental import prefill as star


def _row(code, freq, listed=True):
    return {"code": code, "listed": listed, "benefit_group": "Preventative", "description": "",
            "benefit_pct": 100, "deductible_applies": "NA", "last_service_dates": None,
            "waiting_period": None, "frequency": freq, "age_limit": None,
            "other_limitations": None, "max_advantage": "Yes"}


def _visit(code, when):
    m, d, y = when.split("/")
    return {"date_of_service": when, "date_of_service_iso": f"{y}-{m}-{d}", "provider": "X",
            "tooth": "", "surface": "", "code": code, "description": ""}


def _export(d1110_freq="2 per Calendar Year", d4910_freq="2 per Calendar Year", history=None):
    return {
        "source": "delta_mo", "carrier": "DELTA_MO", "extracted_at": "2026-12-01T10:00:00",
        "network_choice": "ppo", "selected_network": "PPO Dentist", "networks_paying": ["ppo"],
        "member_details": {}, "maximum_and_deductible": {},
        "coverage_levels": [_row("D0120", "2 per Calendar Year"),
                            _row("D1110", d1110_freq), _row("D4910", d4910_freq)],
        "patient_history": history if history is not None else [_visit("D1110", "04/14/2026")],
    }


def _cells(mod, raw):
    p = mod.build_prefill(raw, "In")
    hist = {c["code"]: c["value"] for c in p["grid"] if c["column"] == "history"}
    share = [q["value"] for q in p["questions"] if q["question"] == "ProphyandPeriomaintenancesharefreq?"]
    return hist, share


CLIENTS = pytest.mark.parametrize("mod", [smile, star], ids=["smile", "star"])


@CLIENTS
def test_d4910_takes_d1110_date_when_frequencies_match(mod):
    hist, share = _cells(mod, _export())
    assert hist.get("D1110") == "04/14/2026"
    assert hist.get("D4910") == "04/14/2026"
    assert share == (["Yes"] if mod is star else [])


@CLIENTS
def test_both_ways_newest_first(mod):
    raw = _export(history=[_visit("D1110", "04/14/2026"), _visit("D4910", "09/01/2026")])
    hist, _ = _cells(mod, raw)
    assert hist.get("D1110") == "09/01/2026, 04/14/2026"
    assert hist.get("D4910") == "09/01/2026, 04/14/2026"


@CLIENTS
def test_different_frequency_still_shares_history(mod):
    hist, share = _cells(mod, _export(d4910_freq="4 per Calendar Year"))
    assert hist.get("D1110") == "04/14/2026"
    assert hist.get("D4910") == "04/14/2026"
    assert share == []


@CLIENTS
def test_blank_frequency_still_shares_history(mod):
    hist, share = _cells(mod, _export(d1110_freq="", d4910_freq=""))
    assert hist.get("D4910") == "04/14/2026"
    assert share == []


@CLIENTS
def test_no_history_still_answers_share(mod):
    hist, share = _cells(mod, _export(history=[]))
    assert hist.get("D1110") == "NH" and hist.get("D4910") == "NH"
    assert share == (["Yes"] if mod is star else [])


@CLIENTS
def test_audit_shares_both_ways(mod):
    """The audit's portal reading shares D1110 and D4910 both ways (sheet, 12/02)."""
    _carrier, values, _spec = mod.portal_values(_export(d4910_freq="4 per Calendar Year"), "In")
    assert values.get("d4910__hist") == "04/14/2026"
