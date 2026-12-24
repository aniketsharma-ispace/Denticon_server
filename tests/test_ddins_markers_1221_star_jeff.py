"""
DD INS, Star Dental and Jefferson: the 1 / 2 markers on D0120 and D1110, as
Smile reads them (tests/test_ddins_markers_1214_review.py; user 12/21).
Synthetic data only.

  Deductible Applies to Diagnostics      D0120's 1 → No, no 1 → Yes
  Deductible Applies to Preventative     D1110's 1 → No, no 1 → Yes
  Preventative Included in Yearly Max    D1110's 2 → No, no 2 → Yes (audit;
                                         neither Fill Form has the row)

Run:  python -m pytest -q tests/test_ddins_markers_1221_star_jeff.py
"""

import importlib
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from test_ddins_markers_1214_review import (  # noqa: E402
    ANNUAL_WITH_PREV, DIAG, LIFETIME, PREV, ZERO_DED, _export)

CLIENTS = ("star_dental", "jefferson")
FAM_DIAG = "insuranceDetails.familyDeductibleAppliesDiag"
FAM_PREV = "insuranceDetails.familyDeductibleAppliesPrev"


def _fill(client, raw):
    build = importlib.import_module(f"sabrina.{client}.prefill").build_prefill
    return {f["name"]: f["value"] for f in build(raw, "In")["fields"]}


def _prev_in_max(client, raw):
    norm = importlib.import_module(f"sabrina.{client}.portals.delta_dental")._normalize_dd_portal
    read = importlib.import_module(f"sabrina.{client}.carriers.delta_dental.portal")._portal_prev_in_max
    return read({}, norm(raw))


@pytest.mark.parametrize("client", CLIENTS)
def test_both_markers_all_no(client):
    out = _fill(client, _export(d0120=("No", "No"), d1110=("No", "No"),
                                maximums=(ANNUAL_WITH_PREV, LIFETIME)))
    assert (out[DIAG], out[PREV]) == ("No", "No")


@pytest.mark.parametrize("client", CLIENTS)
def test_no_markers_all_yes(client):
    out = _fill(client, _export())
    assert (out[DIAG], out[PREV]) == ("Yes", "Yes")


@pytest.mark.parametrize("client", CLIENTS)
def test_diagnostic_reads_d0120_not_d0220(client):
    out = _fill(client, _export(d0120=("No", "Yes"), d0220=("Yes", "Yes")))
    assert (out[DIAG], out[PREV]) == ("No", "Yes")
    assert _fill(client, _export(d0220=("No", "No")))[DIAG] == "Yes"


@pytest.mark.parametrize("client", CLIENTS)
def test_preventive_reads_d1110(client):
    out = _fill(client, _export(d1110=("No", "Yes")))
    assert (out[DIAG], out[PREV]) == ("Yes", "No")


@pytest.mark.parametrize("client", CLIENTS)
def test_no_d1110_card_falls_back_to_d0120(client):
    assert _fill(client, _export(d1110=None, d0120=("No", "Yes")))[PREV] == "No"


@pytest.mark.parametrize("client", CLIENTS)
def test_zero_deductible_still_no_for_both(client):
    out = _fill(client, _export(deductibles=(ZERO_DED,)))
    assert (out[DIAG], out[PREV]) == ("No", "No")


def test_jefferson_family_answers_follow():
    out = _fill("jefferson", _export(d0120=("No", "Yes"), d1110=("Yes", "Yes")))
    assert (out[FAM_DIAG], out[FAM_PREV]) == ("No", "Yes")


@pytest.mark.parametrize("client", CLIENTS)
def test_audit_yearly_max_reads_d1110_marker_2(client):
    assert _prev_in_max(client, _export(d1110=("Yes", "No"))) == "No"
    # Yes even though the Annual maximum's category list leaves Preventive out.
    assert _prev_in_max(client, _export()) == "Yes"
    # D0120's 2 alone does not take preventive out of the maximum.
    assert _prev_in_max(client, _export(d0120=("Yes", "No"))) == "Yes"
    assert _prev_in_max(client, _export(d1110=None, d0120=("Yes", "No"))) == "No"
