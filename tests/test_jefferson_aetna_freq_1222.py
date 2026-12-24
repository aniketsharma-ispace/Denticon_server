"""
Jefferson, Aetna (Mad 12/22): "If frequency is not available in the Aetna
website - Update - Frequency not available." Jefferson only.

A code Aetna covers with no frequency stated (Frequency cell N/A or empty)
fills "Frequency not available" (it filled "No Frequency" before). A stated
frequency, a Not Covered code, a row stating nothing and a row that says
"Unlimited" are unchanged. Other clients' Aetna fill keeps "No Frequency".

Run:  python -m pytest tests/test_jefferson_aetna_freq_1222.py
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

NA = "Frequency not available"


def _export(*extra_rows):
    raw = copy.deepcopy(EXPORT)
    for net in ("in_network", "out_of_network"):
        raw[net]["service_level_benefits"] += [copy.deepcopy(r) for r in extra_rows]
    return raw


def _freq(module, raw, network="In"):
    r = module.build_prefill(raw, network)
    return {g["code"]: g["value"] for g in r["grid"] if g["column"] == "frequency"}


@pytest.fixture(scope="module")
def jefferson():
    import sabrina.jefferson.prefill as J
    return J


@pytest.mark.parametrize("network", ["In", "Out"])
def test_covered_code_without_frequency(jefferson, network):
    got = _freq(jefferson, _export(), network)
    assert (got["D2160"], got["D4341"]) == (NA, NA)


def test_stated_and_not_covered_unchanged(jefferson):
    got = _freq(jefferson, _export())
    assert (got["D0120"], got["D0274"]) == ("2X1Year", "1X1Year")
    # D1206 Not Covered: its whole row is blank on Aetna since 12/22 (BLANK_WHEN_NOT_COVERED_ALL).
    assert "D1206" not in got


def test_empty_frequency_cell(jefferson):
    got = _freq(jefferson, _export(_row("D2740", "50% / 50%", freq="")))
    assert got["D2740"] == NA


def test_lifetime_stays_lifetime(jefferson):
    got = _freq(jefferson, _export(_row("D2740", "50% / 50%", "1 Unit, for 999 Calendar Years PER FULL MOUTH.")))
    assert got["D2740"] == "1XLifetime"


def test_row_stating_nothing_stays_blank(jefferson):
    got = _freq(jefferson, _export(_row("D2740")))
    assert "D2740" not in got


def test_unlimited_keeps_no_frequency(jefferson):
    got = _freq(jefferson, _export(_row("D2740", "50% / 50%", "Unlimited")))
    assert got["D2740"] != NA


def test_one_cell_per_code(jefferson):
    r = jefferson.build_prefill(_export(), "In")
    cells = [(g["code"], g["column"]) for g in r["grid"]]
    assert len(cells) == len(set(cells))


def test_other_clients_unchanged():
    import sabrina.smile_partners.prefill as S
    got = _freq(S, _export())
    assert NA not in got.values()
