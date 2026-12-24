"""
User review of 12/22 (synthetic exports only).

Star, DD Toolkit: D2140, D2331 and D2391 with no frequency on the website fill
"No Frequency", as D0220 / D0230 / D0240 since 12/17. Other codes keep
"Frequency not available".

DD INS, every client: Plan Type was left blank where the website names the plan
"DPO" (Delta Dental's name for its PPO in Texas). It is PPO. Smile first, then
the other clients (user 12/22).

Run:  python -m pytest -q tests/test_star_toolkit_smile_ins_1222.py
"""
import importlib
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
for path in (os.path.dirname(HERE), HERE):
    if path not in sys.path:
        sys.path.insert(0, path)

from sabrina.star_dental.prefill import build_prefill as star           # noqa: E402
from test_jefferson_star_dd_1217 import COMPOSITE_24, COMPOSITE_COVERED, ins, out, toolkit   # noqa: E402

FILLINGS = ["D2140", "D2331", "D2391"]


# ── Star Toolkit: fillings with no stated frequency ──────────────────────────
@pytest.mark.parametrize("code", FILLINGS)
def test_star_filling_without_a_frequency_is_no_frequency(code):
    got = out(star, toolkit((code, "80%", "Minor Restorative", [COMPOSITE_COVERED])))
    assert got[(code, "frequency")] == "No Frequency"


@pytest.mark.parametrize("code", FILLINGS)
def test_star_filling_not_covered_stays_nc(code):
    got = out(star, toolkit((code, "Not Covered", "Minor Restorative", [])))
    assert got[(code, "frequency")] == "NC"


def test_star_filling_keeps_a_stated_frequency():
    got = out(star, toolkit(("D2391", "80%", "Minor Restorative", [COMPOSITE_24]), records=(COMPOSITE_24,)))
    assert got[("D2391", "frequency")] not in ("No Frequency", "Frequency not available")


def test_star_other_codes_keep_frequency_not_available():
    got = out(star, toolkit(("D9310", "80%", "Adjunctive General Services", [])))
    assert got[("D9310", "frequency")] == "Frequency not available"


# ── DD INS, every client: Plan Type ──────────────────────────────────────────
CLIENTS = sorted(d for d in os.listdir(os.path.join(os.path.dirname(HERE), "sabrina"))
                 if os.path.isfile(os.path.join(os.path.dirname(HERE), "sabrina", d,
                                                "carriers", "delta_dental", "prefill.py")))


# Their forms have no Plan Type field (_NOT_ON_FORM_FIELDS), so it is never sent.
NO_PLAN_TYPE = {"chord", "marquee", "henritze", "plum"}


def test_every_client_is_covered():
    assert len(CLIENTS) == 15 and {"smile_partners", "star_dental", "jefferson"} <= set(CLIENTS)


@pytest.mark.parametrize("client", CLIENTS)
@pytest.mark.parametrize("plan, want", [
    ("DPO", "PPO"), ("Delta Dental DPO", "PPO"), ("Delta Dental PPO", "PPO"),
    ("Delta Dental Premier", None), ("DeltaCare USA", None), ("", None),
])
def test_ins_plan_type(client, plan, want):
    raw = ins()
    raw["primary_patient"]["plan"] = plan
    raw["tabs"]["family_members"] = []
    build = importlib.import_module(f"sabrina.{client}.prefill").build_prefill
    sent = [f["value"] for f in build(raw, "In")["fields"] if f["name"] == "insuranceDetails.planType"]
    assert sent == ([want] if want and client not in NO_PLAN_TYPE else [])
