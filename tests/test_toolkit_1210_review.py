"""
DD Toolkit, Smile (Observations - 10 December, AI Web Findings).

- "Routine prophylaxes (cleanings) are limited to 2 in 1 calendar year." is
  2X1Year: a digit count after "limited to" / "payable" needs no "times" when a
  span follows (App 366401: D1110 / D4910 were "Frequency not available").
- "Periodontal cleanings are limited to 4 per calendar year" is D4910's own
  limit (4X1Year); "not including periodontal cleanings" keeps a cleanings
  sentence off D4910.
- "unlimited periodontal cleanings" gives D4910 "No Frequency" (App 378475: it
  took D1110's 2X1Year). D4910 only (user 12/10): "no age or time limitations"
  on implants / space maintainers stays "Frequency not available".
- Family deductible $0 under an individual one: three times the individual
  (user 12/10, App 360590; replaces 12/09's blank).
- Posterior composite downgrade: blank when the website says nothing (user
  12/10, App 379544: it read Yes).
- Calendar/Fiscal for an accumulation period named "Benefit Period": the
  general maximum's dates decide (App 366225: 04/01-03/31 left blank).

Synthetic text only (no customer data).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_toolkit as dt
from sabrina.smile_partners.carriers.delta_toolkit import prefill as tk

ROUTINE = "Routine prophylaxes (cleanings) are limited to 2 in 1 calendar year."
PERIO_OWN = ("Periodontal cleanings are limited to 4 per calendar year and will be reduced by "
             "the number of cleanings received during the same calendar year.")
TOTAL = "The total number of cleanings will not exceed 4 in a calendar year."
NOT_INCL = ("Prophylaxes (cleanings), not including periodontal cleanings, are payable twice "
            "per calendar year.")
UNLIMITED = "In addition, unlimited periodontal cleanings are payable per calendar year."
IMPLANTS = "Implants are payable with no age or time limitations."


def test_digit_count_with_span():
    assert dt._frequency_from_text(ROUTINE) == "2X1Year"
    assert dt._frequency_from_text(PERIO_OWN) == "4X1Year"
    assert dt._frequency_from_text("Sealants are limited to 1 per tooth in 36 months.") == "1X36Months"


def test_digit_count_guards():
    # A dollar amount or an age is never a count.
    assert dt._frequency_from_text("Benefits are limited to $1,500 per calendar year.") is None
    assert dt._frequency_from_text("Fluoride treatments are payable for age 18 and under.") is None


def test_unlimited_and_no_time_limitation():
    # "unlimited" is read for D4910 only (see the 378475 shape below).
    assert dt._frequency_from_text(UNLIMITED) is None
    assert dt._frequency_from_text(IMPLANTS) is None
    # Unchanged wordings.
    assert dt._frequency_from_text("Payable up to age 19 with no time limitation.") == "No Frequency"
    assert dt._frequency_from_text(NOT_INCL) == "2X1Year"


def test_d4910_phrases():
    assert dt._phrase_applies("D4910", PERIO_OWN)
    assert dt._phrase_applies("D4910", UNLIMITED)
    assert not dt._phrase_applies("D4910", NOT_INCL)
    assert not dt._phrase_applies("D4910", ROUTINE)
    # One limitation entry holding both sentences still reaches D4910.
    assert dt._phrase_applies("D4910", NOT_INCL + " " + UNLIMITED)
    # 12/04 unchanged: "additional periodontal prophylaxes" is not D4910's own limit.
    assert not dt._phrase_applies(
        "D4910", "Prophylaxes (cleanings) are payable twice per calendar year. "
                 "Four additional periodontal prophylaxes are payable per calendar year.")


def test_366401_shape():
    sentences = [" ".join([ROUTINE, PERIO_OWN, TOTAL])]
    assert dt._derive_frequency("D1110", sentences, None)[0] == "2X1Year"
    assert dt._derive_frequency("D4910", sentences, None)[0] == "4X1Year"


def test_378475_shape():
    sentences = [" ".join([NOT_INCL, UNLIMITED])]
    assert dt._derive_frequency("D1110", sentences, None)[0] == "2X1Year"
    assert dt._derive_frequency("D4910", sentences, None)[0] == "No Frequency"
    # D4910 only (user 12/10).
    assert dt._derive_frequency("D6010", [IMPLANTS], None)[0] == "Frequency not available"
    assert dt._derive_frequency("D1110", [UNLIMITED], None)[0] == "Frequency not available"


def _cal(period, start="", end=""):
    raw = {"maximums_and_deductibles": {"accumulationPeriodType": period, "rows": [
        {"type": "Maximum", "category": "General", "from": start, "to": end,
         "individual": {"amount": 1000, "used": 0, "remaining": 1000},
         "family": {"amount": 0, "used": 0, "remaining": 0}},
    ]}}
    out = tk.form_only({}, {"_raw": raw})
    return next((e["value"] for e in out if e.get("name") == "insuranceDetails.calendarorfiscal"), None)


def test_calendar_fiscal_benefit_period():
    assert _cal("Benefit Period", "04/01/2026", "03/31/2027") == "Fiscal"
    assert _cal("Benefit Period", "01/01/2026", "12/31/2026") == "Calendar"
    assert _cal("Benefit Period") is None
    # Unchanged.
    assert _cal("Calendar Year", "01/01/2026", "12/31/2026") == "Calendar"
    assert _cal("Contract Year", "07/01/2026", "06/30/2027") == "Fiscal"


def _row(kind, cat, ind, fam):
    return {"type": kind, "category": cat, "name": cat, "from": "01/01/2026", "to": "12/31/2026",
            "individual": {"amount": ind[0], "used": ind[1], "remaining": ind[0] - ind[1]},
            "family": {"amount": fam[0], "used": fam[1], "remaining": fam[0] - fam[1]},
            "isLifetime": False, "isMaximum": kind == "Maximum"}


def _financials(ded_ind, ded_fam):
    raw = {"maximums_and_deductibles": {"accumulationPeriodType": "Calendar Year", "rows": [
        _row("Maximum", "General", (2000, 0), (0, 0)), _row("Deductible", "General", ded_ind, ded_fam)]}}
    return dt._normalize_delta_toolkit_portal(raw)["metlife_data"]["financials"]


def test_family_deductible_three_times_individual():
    fam = _financials((30, 30), (0, 0))["deductible_fam"]
    # Met as the individual deductible since 12/24 (App 397792); $0 before.
    assert (fam["total"], fam["used"], fam["remaining"]) == ("$90.00", "$30.00", "$60.00")


def test_family_deductible_stated_or_no_deductible_unchanged():
    assert _financials((50, 0), (150, 50))["deductible_fam"]["total"] == "$150.00"
    assert _financials((0, 0), (0, 0))["deductible_fam"]["total"] == "$0.00"


def _composite_answer(limitations):
    raw = {"exclusions_and_limitations": {"records": [
        {"procedure": "Minor Restorative", "exclusionsAndLimitations": limitations}]}}
    provisions = dt._normalize_delta_toolkit_portal(raw)["metlife_data"]["provisions"]
    return next((p["value"].rsplit(": ", 1)[1] for p in provisions if p["rule"] == "Alternate Benefit"), None)


def test_composite_downgrade_blank_when_not_stated():
    assert _composite_answer(["Metallic inlays are covered benefits."]) is None
    assert _composite_answer(["Posterior composite resin restorations are covered services."]) == "No"
    assert _composite_answer(["Composite resin restorations on posterior teeth are paid at the "
                              "amalgam allowance."]) == "Yes"
