"""
AI Extension Findings (Sanath, 12/03), DD Toolkit rows 18 and 19 (appts 353020,
352990), Smile Partners. Synthetic data only.

  - A deductible row whose category is "General including Orthodontic" is the
    plan's general deductible: its amounts fill, and its "does not apply to oral
    exams, preventive services ... X-rays" exempts Preventive and Diagnostic.
  - "Prophylaxes (cleanings) are payable twice per calendar year. Four additional
    periodontal prophylaxes are payable per calendar year." gives D4910 the
    cleanings' 2X1Year, not the additional 4X1Year.

Local end-to-end checks on the reviewer's exports: tests/test_ai_findings_1204_local.py (untracked).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_toolkit as tk

_MAX = {"type": "Maximum", "category": "General", "individual": {"amount": 1500}}
_ORTHO = {"type": "Maximum", "category": "Orthodontic", "individual": {"amount": 1500}}


def _ded(category):
    return {"type": "Deductible", "category": category,
            "individual": {"amount": 50, "used": 0, "remaining": 50},
            "family": {"amount": 100, "used": 0, "remaining": 100}}


@pytest.mark.parametrize("category", ["General", "General including Orthodontic", "general including orthodontic"])
def test_general_deductible_row_found(category):
    row = tk._general_deductible_row([_MAX, _ORTHO, _ded(category)])
    assert row["individual"]["amount"] == 50


def test_exact_general_preferred():
    exact = _ded("General")
    exact["individual"] = {"amount": 25}
    row = tk._general_deductible_row([_ded("General including Orthodontic"), exact])
    assert row["individual"]["amount"] == 25


def test_maximum_never_read_as_deductible():
    assert tk._general_deductible_row([_MAX, _ORTHO]) == {}


def test_orthodontic_only_deductible_is_not_general():
    assert tk._general_deductible_row([_MAX, _ded("Orthodontic")]) == {}


_CLEANINGS = ("Prophylaxes (cleanings) are payable twice per calendar year. "
              "Four additional periodontal prophylaxes are payable per calendar year.")


def test_additional_perio_sentence_does_not_set_d4910():
    freq, _src, _scope = tk._derive_frequency("D4910", [_CLEANINGS], 40)
    assert freq == "Frequency not available"


def test_d1110_still_reads_twice_a_year():
    assert tk._derive_frequency("D1110", [_CLEANINGS], 40)[0] == "2X1Year"


def test_d4910_inherits_cleanings_2x1year():
    freq, src, scope = tk._derive_frequency("D1110", [_CLEANINGS], 40)
    procs = [
        {"procedure_code": "D1110", "frequency_limit": freq, "frequency_source": src,
         "frequency_scope": scope, "benefit_level": "100%"},
        {"procedure_code": "D4910", "frequency_limit": "Frequency not available",
         "frequency_source": "", "frequency_scope": "", "benefit_level": "80%"},
    ]
    tk._inherit_perio_maintenance_frequency(procs)
    assert procs[1]["frequency_limit"] == "2X1Year"


def test_d4910_own_maintenance_sentence_still_read():
    s = "Periodontal maintenance is payable four times per calendar year."
    assert tk._derive_frequency("D4910", [s], 40)[0] == "4X1Year"


# ── Missing Tooth Clause when no tooth replacement is covered (12/04) ───────
# Reviewer (12/04, Rakesh Arora): every major / prosthetic code Not Covered, so
# the website never prints the "replace a tooth missing prior to the effective
# date" sentence; the AI read its absence as Yes. Now not stated.

def _p(code, level):
    return {"procedure_code": code, "benefit_level": level}


_NONE_COVERED = [_p(c, "Not Covered") for c in ("D5110", "D5211", "D5212", "D6010", "D6240")]


def test_missing_tooth_not_stated_when_no_replacement_covered():
    assert tk._missing_tooth_answer(False, _NONE_COVERED) is None


def test_missing_tooth_yes_when_replacements_covered_and_no_sentence():
    procs = _NONE_COVERED[:-1] + [_p("D6240", "50%")]
    assert tk._missing_tooth_answer(False, procs) == "Yes"


def test_missing_tooth_no_when_sentence_present():
    assert tk._missing_tooth_answer(True, _NONE_COVERED) == "No"


def test_missing_tooth_unchanged_when_no_replacement_code_listed():
    assert tk._missing_tooth_answer(False, [_p("D0120", "100%")]) == "Yes"


def test_zero_percent_counts_as_not_covered():
    assert tk._missing_tooth_answer(False, [_p("D5110", "0%"), _p("D6010", "Not Covered")]) is None
