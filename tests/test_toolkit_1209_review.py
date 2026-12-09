"""
DD Toolkit Fill Form, Smile (12/09 review, New Plan): family deductible,
ortho used amount and ortho payment timing were not filled.

- A Toolkit deductible row with a family amount of $0 under an individual
  deductible states no family deductible: Family Deductible, Family Met Amount
  and Family Deductible Met? are left blank (user 12/09).
- Ortho Used Amount above the ortho maximum (used 2000, max 1500, remaining 0)
  is filled as the maximum: Sabrina refuses a used amount above Ortho Maximum
  (user 12/09).
- Ortho Payment Timing "Equal Payments" takes the interval between payments:
  First Eligible Month, then 6 Months → Semi Yearly (user 12/09).

Synthetic exports only (no customer data).
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.carriers.delta_toolkit import prefill as tk


def _row(kind, category, ind, fam, lifetime=False):
    return {"type": kind, "category": category, "name": category,
            "individual": {"amount": ind[0], "used": ind[1], "remaining": max(ind[0] - ind[1], 0)},
            "family": {"amount": fam[0], "used": fam[1], "remaining": max(fam[0] - fam[1], 0)},
            "isLifetime": lifetime, "isMaximum": kind == "Maximum"}


def _raw(family=(0, 0), ortho_used=2000, schedule=None):
    return {
        "maximums_and_deductibles": {"accumulationPeriodType": "Calendar Year", "rows": [
            _row("Maximum", "Orthodontic", (1500, ortho_used), (0, 0), lifetime=True),
            _row("Maximum", "General", (1500, 0), (0, 0)),
            _row("Deductible", "General", (50, 0), family),
        ]},
        "ortho_information": {"orthoPaymentSchedule": schedule if schedule is not None else {
            "paymentFrequencyType": {"code": "EP", "value": "Equal Payments"},
            "numberOfEqualPayments": 2,
            "orthoPaymentIntervalConfig": [
                {"paymentIntervalType": {"code": "FIRST_ELIGIBLE_MONTH", "value": "First Eligible Month"},
                 "paymentNumber": 1},
                {"paymentIntervalType": {"code": "SIX_MONTHS", "value": "6 Months"}, "paymentNumber": 2},
            ]}},
    }


def _extras(raw, **values):
    v = {"_raw": raw, "ortho_coverage": "50%", "ortho_max": "1500", "ortho_max_paid": "2000"}
    v.update(values)
    return tk.form_only({}, v)


def _fields(extras):
    return {e["name"]: e for e in extras if e.get("name")}


def _timing(extras):
    return [e["value"] for e in extras if e.get("question") == "OrthoPaymentTiming"]


# ── family deductible ────────────────────────────────────────────────────────
def test_family_zero_under_individual_is_left_blank():
    f = _fields(_extras(_raw(family=(0, 0))))
    for name in ("insuranceDetails.familyDeductible", "benefitsInfo.familyMetAmount",
                 "benefitsInfo.familyDeductibleMet"):
        assert f[name]["replace"] is True and f[name]["value"] is None, name


def test_family_stated_is_left_to_the_spec():
    f = _fields(_extras(_raw(family=(150, 0))))
    assert "insuranceDetails.familyDeductible" not in f


def test_no_deductible_at_all_keeps_zero_family():
    raw = _raw()
    raw["maximums_and_deductibles"]["rows"][2]["individual"] = {"amount": 0, "used": 0, "remaining": 0}
    assert "insuranceDetails.familyDeductible" not in _fields(_extras(raw))


# ── ortho used amount ────────────────────────────────────────────────────────
def test_ortho_used_above_max_is_the_max():
    f = _fields(_extras(_raw()))
    assert f["benefitsInfo.orthoUsedAmount"]["value"] == "1500"
    assert f["benefitsInfo.orthoUsedAmount"]["replace"] is True


def test_ortho_used_within_max_left_to_the_spec():
    f = _fields(_extras(_raw(ortho_used=500), ortho_max_paid="500"))
    assert "benefitsInfo.orthoUsedAmount" not in f


# ── ortho payment timing ─────────────────────────────────────────────────────
def test_equal_payments_six_months_is_semi_yearly():
    assert _timing(_extras(_raw())) == ["Semi Yearly"]


def test_equal_payments_other_intervals():
    for interval, want in (("3 Months", "Quarterly"), ("1 Month", "Monthly"),
                           ("12 Months", "Yearly"), ("Unknown", None)):
        raw = _raw()
        sched = raw["ortho_information"]["orthoPaymentSchedule"]
        sched["orthoPaymentIntervalConfig"][1]["paymentIntervalType"]["value"] = interval
        assert _timing(_extras(raw)) == ([want] if want else []), interval


def test_stated_frequency_unchanged():
    for freq, want in (("Quarterly", "Quarterly"), ("Monthly", "Monthly")):
        raw = _raw(schedule={"paymentFrequencyType": {"value": freq}})
        assert _timing(_extras(raw)) == [want]


def test_timing_only_when_ortho_covered():
    assert _timing(_extras(_raw(), ortho_coverage="Not Covered")) == []


# ── the engine: a replace field takes the spec's place ───────────────────────
def test_engine_replace_fields():
    from sabrina.smile_partners import prefill as engine
    fields = [{"name": "a", "value": "1"}, {"name": "b", "value": "2"}]
    out = engine._apply_field_extras(fields, [{"name": "a", "value": None, "replace": True},
                                              {"name": "b", "value": "9", "replace": True},
                                              {"name": "c", "value": "3"}])
    assert out == [{"name": "b", "value": "9"}, {"name": "c", "value": "3"}]


# ── Star and Jefferson (user 12/09: port the ortho used cap and the timing) ──
import pytest
from sabrina.star_dental.carriers.delta_toolkit import prefill as star_tk
from sabrina.jefferson.carriers.delta_toolkit import prefill as jef_tk


@pytest.mark.parametrize("mod", [star_tk, jef_tk], ids=["star", "jefferson"])
def test_port_ortho_used_cap_and_timing(mod):
    v = {"_raw": _raw(), "ortho_coverage": "50%", "ortho_max": "1500", "ortho_max_paid": "2000"}
    extras = mod.form_only({}, v)
    f = _fields(extras)
    assert f["benefitsInfo.orthoUsedAmount"]["value"] == "1500"
    assert _timing(extras) == ["Semi Yearly"]
    v["ortho_max_paid"] = "500"
    assert "benefitsInfo.orthoUsedAmount" not in _fields(mod.form_only({}, v))


@pytest.mark.parametrize("mod", [star_tk, jef_tk], ids=["star", "jefferson"])
def test_port_family_unchanged(mod):
    # The family $0 blank is Smile's only (Star derives 3x; Jefferson as before).
    assert "insuranceDetails.familyDeductible" not in _fields(mod.form_only({}, {"_raw": _raw()}))


@pytest.mark.parametrize("client", ["star_dental", "jefferson"])
def test_port_engine_replace_fields(client):
    engine = __import__(f"sabrina.{client}.prefill", fromlist=["x"])
    out = engine._apply_field_extras([{"name": "a", "value": "1"}],
                                     [{"name": "a", "value": "9", "replace": True}])
    assert out == [{"name": "a", "value": "9"}]
