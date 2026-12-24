"""
Jefferson, Aetna: the BPO review of appointment 453750 (New Plan), Mad 12/24.
Fill Form only (sabrina/jefferson/carriers/aetna/prefill.py: form_only and
bpo_blanks); the audit is unchanged.

Run:  python -m pytest tests/test_jefferson_aetna_bpo_1224.py
"""

import copy
import os
import sys
import tempfile
import warnings

import pytest

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

_src = open(os.path.join(HERE, "test_sabrina_prefill.py"), encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _row"):_src.index("def field")], _ns)
_row, EXPORT = _ns["_row"], _ns["EXPORT"]

CROWN = "1 Unit, per 60 Months TOOTH NUMBER 01 TO 32."


def _export(d8080_age="Maximum Age: 99", d8080_pct="50% / 50%", extra=()):
    raw = copy.deepcopy(EXPORT)
    rows = [
        _row("D0220", "0% / 100%", "N/A", "N/A", "Maximum Age: 99"),
        _row("D2740", "50% / 50%", CROWN, "N/A", "Maximum Age: 99"),
        _row("D4341", "20% / 80%", "1 Unit, per 24 Months PER QUADRANT.", "N/A", "Maximum Age: 99"),
        _row("D4910", "20% / 80%", "2 Units, for 1 Calendar Year PER FULL MOUTH.", "N/A", "Maximum Age: 99"),
        _row("D6010", "50% / 50%", CROWN, "N/A", "Maximum Age: 99"),
        _row("D6069", "50% / 50%", CROWN, "N/A", "Maximum Age: 99"),
        _row("D8040", "50% / 50%", "N/A", "N/A", "N/A"),
        _row("D8080", d8080_pct, "N/A", "N/A", d8080_age),
        _row("D8090", d8080_pct, "N/A", "N/A", d8080_age),
        *extra,
    ]
    for net in ("in_network", "out_of_network"):
        table = raw[net]["service_level_benefits"]
        codes = {r["procedure_code"] for r in rows}
        raw[net]["service_level_benefits"] = [r for r in table if r["procedure_code"] not in codes] + \
            copy.deepcopy(rows)
    return raw


@pytest.fixture(scope="module")
def J():
    import sabrina.jefferson.prefill as J
    return J


def _fill(J, raw, network="In"):
    r = J.build_prefill(raw, network)
    fields = {f["name"]: f["value"] for f in r["fields"]}
    grid = {(g["code"], g["column"]): g["value"] for g in r["grid"]}
    questions = {q["question"]: q["value"] for q in r["questions"]}
    return fields, grid, questions


CROWN_QUESTIONS = (
    "IsD2740(AllCeramic/PorcelainCrown)DowngradedToD2791(BaseMetalCrown)orsimilar?",
    "Ceramic/PorcelainCrownsCovered?", "Ceramic/PorcelainCrownsdowngraded?",
)


def test_only_the_four_left_blank(J):
    _, grid, questions = _fill(J, _export())
    assert not set(questions) & set(CROWN_QUESTIONS)
    assert ("D4910", "covered") not in grid
    # The rest of D4910's row still fills.
    assert grid[("D4910", "percentage")] == "80%"


def test_other_answers_unchanged(J):
    """Mad 12/24: "only these keep blank" - the rest fills as on master."""
    _, grid, questions = _fill(J, _export())
    assert grid[("D0220", "percentage")] == "100%"
    assert grid[(J.PAS_ROW, "percentage")] == "100%"
    assert questions.get("DoesMissingToothClauseApply?") == "Yes"


def test_family_max_and_family_prev_diag(J):
    fields, _, _ = _fill(J, _export())
    assert fields["insuranceDetails.familyMaxAmount"] == "0"
    assert fields["benefitsInfo.familyMaxUsed"] == "0"
    assert fields["insuranceDetails.familyDeductibleAppliesPrev"] == fields["insuranceDetails.individualDeductibleAppliesPrev"]
    assert fields["insuranceDetails.familyDeductibleAppliesDiag"] == fields["insuranceDetails.individualDeductibleAppliesDiag"]


def test_srp_and_d6010_age_and_d6069(J):
    _, grid, _ = _fill(J, _export())
    assert (grid[("D4341", "ageLimit")], grid[("D6010", "ageLimit")]) == ("99", "99")
    assert grid[("D6069", "percentage")] == "50%"


@pytest.mark.parametrize("network", ["In", "Out"])
def test_ortho_age_99(J, network):
    _, grid, _ = _fill(J, _export(), network)
    assert (grid.get(("SubscriberAgeLimit?", "ageLimit")), grid.get(("DependentAgeLimit?", "ageLimit"))) == ("99", "99")


def test_ortho_age_19(J):
    _, grid, _ = _fill(J, _export("Maximum Age: 19"))
    assert grid.get(("DependentAgeLimit?", "ageLimit")) == "19"
    assert ("SubscriberAgeLimit?", "ageLimit") not in grid


def test_ortho_not_covered_or_no_age_blank(J):
    for raw in (_export("N/A"), _export("N/A", "", extra=())):
        _, grid, _ = _fill(J, raw)
        assert ("DependentAgeLimit?", "ageLimit") not in grid
        assert ("SubscriberAgeLimit?", "ageLimit") not in grid


def test_frequency_not_available_still_there(J):
    _, grid, _ = _fill(J, _export())
    assert grid[("D2160", "frequency")] == "Frequency not available"


def test_one_cell_per_slot(J):
    r = J.build_prefill(_export(), "In")
    cells = [(g["code"], g["column"]) for g in r["grid"]]
    names = [f["name"] for f in r["fields"]]
    assert len(cells) == len(set(cells)) and len(names) == len(set(names))
