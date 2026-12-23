"""
PLAN START MONTH's Day (insuranceDetails.planDay, required on Henritze's form;
Mad's console list of 12/22). Dentologie's form has no Day, so its carrier
copies don't read it. Read as Riccobene and Star read the same cards: the first
day of the benefit period the portal states, else 1 for a plan the portal calls
a Calendar Year. A Fiscal plan whose start day isn't stated stays blank.
"""

from __future__ import annotations

import re

_START = re.compile(r"\s*\d{1,2}/(\d{1,2})(?:/\d{2,4})?\b")
_ISO = re.compile(r"\s*\d{4}-\d{2}-(\d{2})\b")
_PERIOD = re.compile(r"\(\s*\d{1,2}/(\d{1,2})/\d{2,4}\s*-\s*\d{1,2}/\d{1,2}/\d{2,4}\s*\)")


def _rows(value) -> list[dict]:
    return [r for r in value or [] if isinstance(r, dict)]


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _delta_dental(raw, view):
    overview = _dict(_dict(raw.get("tabs")).get("overview"))
    for row in _rows(overview.get("deductibles")) + _rows(overview.get("maximums")):
        m = _PERIOD.search(str(row.get("type") or ""))
        if m:
            return m
    return None


def _delta_mo(raw, view):
    return re.search(r"\b\d{1,2}/(\d{1,2})\b", str(_dict(raw.get("member_details")).get("benefit_cycle") or ""))


def _delta_toolkit(raw, view):
    rows = _rows(_dict(raw.get("maximums_and_deductibles")).get("rows"))
    general = [r for r in rows if str(r.get("type") or "").lower() == "maximum"
               and "ortho" not in str(r.get("category") or "").lower()]
    return next((m for m in (_START.match(str(r.get("from") or "")) for r in general or rows) if m), None)


def _delta_dental_ri(raw, view):
    plan = _dict(view.get("plan_details")) or _dict(raw.get("plan_details"))
    return _START.match(str(plan.get("calendar_year") or ""))


def _delta_dental_nj(raw, view):
    return _START.match(str(_dict(view.get("_nj_meta")).get("benefit_period_start") or ""))


def _metlife(raw, view):
    ml = _dict(raw.get("metlife_data")) or raw
    for p in _rows(ml.get("provisions")):
        if str(p.get("rule") or "").strip().lower() == "benefit period":
            return re.search(r"start\s+date:?\s*\d{1,2}/(\d{1,2})/\d{2,4}", str(p.get("value") or ""), re.I)
    return None


def _guardian(raw, view):
    from .carriers.guardian.prefill import _export
    info = _dict(_dict(_export(raw)).get("plan_information"))
    text = str(info.get("benefit_period") or "")
    return re.match(r"\s*[A-Za-z]{3,9}\.?\s+(\d{1,2})\b", text) or _START.match(text) or _ISO.match(text)


def _ucci(raw, view):
    from .carriers.ucci.prefill import _export_and_meta
    export, _meta = _export_and_meta(raw, view)
    for block in _rows(export.get("financial_accumulators")):
        for entry in _rows(block.get("entries")):
            m = _START.match(str(entry.get("period_start") or ""))
            if m:
                return m
    return None


_READERS = {"delta_dental": _delta_dental, "delta_mo": _delta_mo, "delta_toolkit": _delta_toolkit,
            "delta_dental_ri": _delta_dental_ri, "delta_dental_nj": _delta_dental_nj,
            "metlife": _metlife, "guardian": _guardian, "ucci": _ucci}


def plan_day(carrier: str, raw: dict, view: dict, calendar: str | None) -> dict | None:
    """The Day field, or None. `calendar` is what fills CALENDAR/FISCAL YEAR."""
    reader = _READERS.get(carrier)
    m = reader(raw or {}, view or {}) if reader else None
    day = int(m.group(1)) if m else 0
    source = "benefit period start"
    # DD RI's Calendar can come from the start month alone: its date only.
    if not 1 <= day <= 31 and calendar == "Calendar" and carrier != "delta_dental_ri":
        day, source = 1, "Calendar Year"
    if not 1 <= day <= 31:
        return None
    return {"name": "insuranceDetails.planDay", "value": str(day), "level": "plan",
            "source": source, "label": "Day"}
