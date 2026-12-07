"""DD INS Fill Form, Smile (12/07, user): Calendar/Fiscal Year from the Overview's
accumulation period, as Star reads it (11/30). Synthetic data only."""
from sabrina.smile_partners.carriers.delta_dental import prefill as dd

BOTH = "two within a contract period. two prophylaxis within a calendar year. once per 3 contract year"


def _raw(max_type=None, ded_type=None, limitation=BOTH):
    overview = {}
    if max_type:
        overview["maximums"] = [{"type": max_type, "treatment_types": ["Diagnostic"]}]
    if ded_type:
        overview["deductibles"] = [{"type": ded_type}]
    return {"tabs": {"overview": overview,
                     "benefits_search": [{"code": "D0120", "rows": [{"limitation": limitation}]}]}}


def test_calendar_maximum_wins_over_mixed_limitations():
    # Dorsey-style plan: limitations say both "calendar year" and "contract year".
    raw = _raw("Calendar Individual Maximum Accumulation period for this program (1/1/2026 - 12/31/2026)")
    assert dd._calendar_or_fiscal(raw) == "Calendar"


def test_contract_period_is_fiscal():
    raw = _raw("Contract Individual Maximum Accumulation period for this program (7/1/2026 - 6/30/2027)",
               limitation="two within a calendar year")
    assert dd._calendar_or_fiscal(raw) == "Fiscal"


def test_deductible_period_when_no_maximum():
    raw = _raw(ded_type="Calendar Individual Deductible Accumulation period for this program (1/1/2026 - 12/31/2026)")
    assert dd._calendar_or_fiscal(raw) == "Calendar"


def test_lifetime_maximum_states_no_year():
    raw = _raw("Lifetime Individual Maximum")
    assert dd._calendar_or_fiscal(raw) is None


def test_no_period_falls_back_to_limitations():
    assert dd._calendar_or_fiscal(_raw(limitation="two within a calendar year")) == "Calendar"
    assert dd._calendar_or_fiscal(_raw(limitation="twice per contract year")) == "Fiscal"
    assert dd._calendar_or_fiscal(_raw()) is None
