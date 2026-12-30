"""
Smile Partners: D0367, D4212 and D7953 were added to its Fill Form (Mad, 12/30).
Each fills % and Frequency from its own code, for every carrier.

Synthetic exports, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_ddmo_1204_review as mo                      # noqa: E402  (synthetic exports)
import test_delta_dental_nj as nj                       # noqa: E402
import test_smile_ddins_history_1223 as ins             # noqa: E402
from sabrina.smile_partners.prefill import build_prefill  # noqa: E402

CODES = ("D0367", "D4212", "D7953")


def _metlife(code):
    return {
        "subscriber_info": {"name": "Test Subscriber", "dob": "01/01/1970", "relation": "Subscriber"},
        "metlife_data": {
            "source": "MetLife Portal - Plan Overview",
            "patient": {"name": "Test Subscriber", "dob": "01/01/1970", "relationship": "Subscriber"},
            "plan_details": {"network": "PDP PLUS", "group_number": "123456", "start_date": "01/01/2026"},
            "provider_info": {"provider_network_status": "In-Network"},
            "financials_network": "In-Network", "financials": {}, "deductible_notes": [],
            "covered_services": [], "provisions": []},
        "benefit_coverage": {
            "source": "MetLife Portal - Benefit & Coverage Details",
            "provider_network_status": "In-Network", "procedure_categories": [], "codes_not_returned": [],
            "procedures": [{"procedure_code": code, "description": code, "frequency_limit": "1 TIME IN 36 MONTHS",
                            "benefit_level": "80%", "age_limit": "0-99", "deductible": "NO",
                            "late_date_of_service": "—", "network_fee": "N/A",
                            "patient_responsibility": "20%"}]},
    }


def _ri(code):
    return {
        "ddri_data": True,
        "patient": {"name": "Test Patient", "member_id": "0000000001", "dob": "01/01/1990",
                    "relationship": "Subscriber"},
        "plan_details": {"insurance_name": "Delta Dental of Rhode Island", "network_status": "Delta Dental PPO",
                         "in_network": "Yes", "calendar_year": "Calendar Year"},
        "financials": {"maximums": [], "deductibles": []}, "benefit_categories": [],
        "benefit_coverage": {"procedures": [{
            "procedure_code": code, "description": "Test service", "coverage_status": "COVERED",
            "coverage_percentage": "80%", "deductible_applies": "No", "waiting_period": "N/A",
            "alternate_benefit": "N/A", "frequency": "Once per 36 months",
            "frequency_details": "Once per 36 months", "frequency_source": "Test service", "age_limit": "N/A", "history": []}]},
    }


def _ins(code):
    return ins._export([ins._proc(code, "Benefit is limited to once within a 36 month period", pct="80%")])


def _mo(code):
    raw = mo._export([])
    raw["coverage_levels"].append({**raw["coverage_levels"][0], "code": code, "ppo_pct": 80,
                                   "frequency": "1 every 36 Months from the last date of service of the same treatment"})
    return raw


def _nj(code):
    raw = nj._export()
    raw["procedure_lookup"].append({"code": code, "plan_pays": "80%", "frequency": "1 per 36 Months"})
    return raw


def _toolkit(code):
    return {
        "source": "Delta Dental Toolkit", "portal": "toolkit", "selected_network": "PPO Dentist",
        "member_details": {"selectedMember": {"relationship": "Self"}},
        "coverages": {"coverage_rows": [], "procedure_code_search": {"results": [
            {"procedureCode": code, "status": "Covered", "percentCovered": "80%",
             "selected_network": "PPO Dentist"}]}},
        "exclusions_and_limitations": {"records": []},
        "maximums_and_deductibles": {"rows": []},
        "ortho_information": {},
    }


def _guardian(code):
    coinsurance = [{"network": "In-Network", "amount": "80%"}, {"network": "Out-Network", "amount": "70%"}]
    row = {"service": "Oral Surgery", "category": "Basic", "message": [], "last_visit_date": None,
           "coinsurance": coinsurance}
    return {
        "source": "Guardian", "scraped_at": "2026-12-30T10:00:00.000Z", "patient_name": "Test Patient",
        "relation_to_member": "Self",
        "plan_information": {"benefit_period": "January 01 - December 31", "date_of_birth": "01/01/1980"},
        "effective_dates_of_coverage": [], "deductibles": [], "plan_allowance": [], "plan_options": [row],
        "procedure_codes": [{
            "code": code, "covered": True, "dental_service": "Oral Surgery", "message": [],
            "frequency": "once in any 36 consecutive month period", "coinsurance": coinsurance,
            "age_limit": None, "age_eligible": None, "last_visit_date": None,
            "lookup_status": "Guardian CDT code search",
            "cdt_search": {"method": "api", "rows_found": 1, "row": row}}],
    }


EXPORTS = {"metlife": _metlife, "delta_dental_ri": _ri, "delta_dental": _ins, "delta_mo": _mo,
           "delta_dental_nj": _nj, "delta_toolkit": _toolkit, "guardian": _guardian}


def _cells(raw, code):
    out = build_prefill(raw, "In")
    cells = [c for c in out["grid"] if c["code"] == code]
    assert len({c["column"] for c in cells}) == len(cells), "one entry per cell"
    return out["carrier"], {c["column"]: c["value"] for c in cells}


@pytest.mark.parametrize("code", CODES)
@pytest.mark.parametrize("carrier", sorted(EXPORTS))
def test_each_new_row_fills_its_own_percentage_and_frequency(carrier, code):
    got_carrier, cells = _cells(EXPORTS[carrier](code), code)
    assert got_carrier == carrier
    # The Toolkit states a frequency in the plan's limitation text only; none here.
    want = {"No Frequency", "Frequency not available"} if carrier == "delta_toolkit" else {"1X36Months", "1X3Year", "1X3Years"}
    assert cells.pop("frequency") in want
    assert cells == {"percentage": "80%"}


@pytest.mark.parametrize("carrier", sorted(EXPORTS))
def test_a_code_the_scrape_lacks_stays_blank(carrier):
    """An older scrape: no value is borrowed from another code."""
    assert _cells(EXPORTS[carrier]("D7953"), "D4212")[1] == {}


def test_dd_ri_without_a_stated_frequency_says_so():
    """The website names no frequency for these codes: DD RI's own export wording."""
    raw = _ri("D4212")
    raw["benefit_coverage"]["procedures"][0].update(
        frequency="Frequency not available", frequency_details="Frequency not available",
        frequency_source="Default: no frequency stated for this procedure")
    assert _cells(raw, "D4212")[1] == {"percentage": "80%", "frequency": "Frequency not available"}


def test_not_covered_is_zero_and_nc():
    raw = _metlife("D4212")
    raw["benefit_coverage"]["procedures"][-1].update(benefit_level="0%", frequency_limit="NA")
    assert _cells(raw, "D4212")[1] == {"percentage": "0", "frequency": "NC"}


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
