"""
Delta Dental of Rhode Island, as Star Dental's sheet needs it.

Translating the export is about reading the portal, not about this sheet, so
it lives in `portals/delta_dental_ri.py`. A rule about how *this* sheet
records a Delta answer belongs here. Star fills in the same sheet for any
Delta plan, so these are Star's Delta Dental rules (`delta_dental/rules.py`)
read off this portal's export, built 11/30.
"""

from __future__ import annotations

import re

from .vocabulary import _blank


def _ri_export(portal_raw: dict) -> bool:
    """Whether this is the translated Delta Dental of Rhode Island export."""
    return bool((portal_raw or {}).get("_ddri"))


def _ri_meta(portal_raw: dict) -> dict:
    return (portal_raw or {}).get("_ddri_meta") or {}


def _ri_plan(portal_raw: dict) -> dict:
    return ((portal_raw or {}).get("_raw_export") or {}).get("plan_details") or {}


def _ri_wrapped_history(sab_fields: dict, benefit_rows: dict | None, portal_norm: dict) -> dict:
    """The sheet's wrapped History cells read in full, as the Delta Dental audit reads them."""
    if not _ri_export(portal_norm) or not isinstance(benefit_rows, dict):
        return sab_fields
    fields = dict(sab_fields)
    for row_key, columns in benefit_rows.items():
        wrapped = (columns or {}).get("history_wrapped")
        if wrapped:
            fields[f"{row_key}__hist"] = wrapped
    return fields


def _ri_procedure(portal_raw: dict, code: str) -> dict | None:
    """One code's translated lookup; None where it was not looked up."""
    for proc in ((portal_raw or {}).get("benefit_coverage") or {}).get("procedures") or []:
        if isinstance(proc, dict) and str(proc.get("procedure_code", "")).upper() == code:
            return proc
    return None


def _ri_pays(proc: dict | None) -> bool:
    level = str((proc or {}).get("benefit_level") or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", level)
    return bool(m) and float(m.group(1)) > 0 and "not covered" not in level


def _ri_code_override(value, portal_raw: dict, codes: tuple, what: str, sab_raw=None):
    """
    Correct a per-code value, as Star's Delta Dental rules do. Returns
    (handled, value): a code the plan does not cover has no age it is covered
    to (the sheet's 0, or blank); history is held to the frequency window
    where the sheet says NH.
    """
    if what == "late_date_of_service" and _ri_export(portal_raw):
        return _ri_history_in_window(value, portal_raw, codes, sab_raw)
    if what != "age_limit" or not _ri_export(portal_raw):
        return False, value
    proc = next((p for p in (_ri_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    if "not covered" not in str((proc or {}).get("benefit_level") or "").lower():
        return False, value
    return True, (None if _blank(sab_raw) else "0")


_RI_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
_HISTORY_NONE_WORDS = {"nh", "no history", "none", "n/h", "-", "--", "—", "–"}
_RI_FREQ_SPAN_RE = re.compile(r"^\d+X(\d+)(Year|Month|Day)s?$", re.IGNORECASE)


def _ri_date(text):
    import datetime
    m = _RI_DATE_RE.search(str(text or ""))
    if not m:
        return None
    month, day, year = (int(g) for g in m.groups())
    year += 2000 if year < 100 else 0
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def _ri_history_in_window(value, portal_raw: dict, codes: tuple, sab_raw=None):
    """
    The portal's history, as a sheet reading NH should be held to it — Star's
    Delta Dental reading: a sheet listing dates is compared against every
    portal date; NH is right when every portal date falls outside the
    frequency's window (NX1Year: the current benefit year on a calendar-year
    plan, else 12 months; NXkYears / NXkMonths / NXkDays back from today).
    """
    import datetime
    sheet = str(sab_raw or "").strip()
    if sheet and sheet.lower() not in _HISTORY_NONE_WORDS and _RI_DATE_RE.search(sheet):
        return False, value
    proc = next((p for p in (_ri_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    span = _RI_FREQ_SPAN_RE.match(str((proc or {}).get("frequency_limit") or "").strip())
    dates = [(m.group(0), _ri_date(m.group(0))) for m in _RI_DATE_RE.finditer(str(value or ""))]
    dates = [(text, d) for text, d in dates if d]
    if not span or not dates:
        return False, value

    meta = _ri_meta(portal_raw)
    today = _ri_date(meta.get("scraped_on")) or datetime.date.today()
    count, unit = int(span.group(1)), span.group(2).lower()

    def _months_back(n):
        y, m = divmod(today.year * 12 + today.month - 1 - n, 12)
        return datetime.date(y, m + 1, min(today.day, 28))

    if unit == "year" and count == 1:
        start = None
        if meta.get("benefit_period_calendar"):
            start = _ri_date(meta.get("benefit_period_start")) or datetime.date(today.year, 1, 1)
        if not start or start > today:
            start = _months_back(12)
    elif unit == "year":
        start = _months_back(12 * count)
    elif unit == "month":
        start = _months_back(count)
    else:
        start = today - datetime.timedelta(days=count)
    kept = [text for text, d in dates if d >= start]
    return True, (", ".join(kept) if kept else "—")


def _ri_major_paid_on(portal_raw: dict) -> str | None:
    """
    "Are Major Services Paid on Prep or Seat date?" — the portal's benefit
    text ("crowns, bridges, partials and complete dentures are paid when …
    seated"), which the export records as Seat Date; otherwise not stated.
    """
    answer = str(_ri_plan(portal_raw).get("major_services_paid_on") or "").strip().lower()
    return "Seat Date" if answer == "seat date" else ("Prep Date" if answer == "prep date" else None)


def _ri_downgraded(proc: dict | None) -> bool:
    """
    This portal states each code's own percentage (D2391 at 80% with an
    alternate-benefit flag), which Star's sheet records as stated; the
    substitution is answered on "Posterior composite downgrade?" instead.
    """
    return False


def _ri_shares_frequency(portal_raw: dict, code_a: str, code_b: str) -> str | None:
    """
    Whether two codes draw on one frequency limit.

    The portal prints each limit once, on a benefit line ("Oral exam: Twice
    per calendar year"), and the export records which line each code's limit
    is read from (`frequency_source`): D0120, D0140 and D0150 all on "Oral
    exam", D0210 and D0330 on "Complete x-ray series or panoramic film". Two
    codes on the same line share it; on different lines, they do not. A code
    the plan does not pay for, or with no line, settles nothing. (The same
    frequency on two lines is not a shared one.)
    """
    a, b = _ri_procedure(portal_raw, code_a), _ri_procedure(portal_raw, code_b)
    if not (_ri_pays(a) and _ri_pays(b)):
        return None
    line_a, line_b = (str(p.get("benefit_line") or "").strip().lower() for p in (a, b))
    if not line_a or not line_b:
        return None
    return "Yes" if line_a == line_b else "No"


_RI_COUNT_WORDS = {"once": 1, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4}
_RI_PER_PROVIDER_RE = re.compile(
    r"\b(once|twice|one|two|three|four|\d+)\b[^.]*?\bper\s+(?:provider|dentist|office|location)\b",
    re.IGNORECASE)


def _ri_d0150_per_provider(portal_raw: dict) -> str | None:
    """"D0150 freq per provider?" — "1XProvider", where D0150's limit says so."""
    proc = _ri_procedure(portal_raw, "D0150")
    m = _RI_PER_PROVIDER_RE.search(str((proc or {}).get("limitation") or ""))
    if not m:
        return None
    word = m.group(1).lower()
    return f"{int(word) if word.isdigit() else _RI_COUNT_WORDS[word]}XProvider"


def _ri_ortho_age_limit(portal_raw: dict, adult: bool, sab_raw=None) -> str | None:
    """
    The orthodontic age ceiling — Star Dental's "Subscriber Age Limit?" for an
    adult, "Dependent Age Limit?" for a child — with 99 meaning none.

    This portal states it in the orthodontic benefit ("For dependent children
    under the age of 19"): the child's ceiling is the age stated. A benefit for
    dependent children only says nothing of an adult's, which is left unstated
    (as on Delta Dental's own site). Orthodontics not covered at all is the
    sheet's 0.
    """
    from ...portals.delta_dental_ri import _ddri_age
    proc = _ri_procedure(portal_raw, "D8090" if adult else "D8080")
    text = str(_ri_meta(portal_raw).get("ortho_age_text") or "").lower()
    if proc is not None and not _ri_pays(proc) and "not covered" in str(proc.get("benefit_level") or "").lower():
        return None if _blank(sab_raw) else "0"
    if "no age limit" in text and (not adult or "adult" in text or not re.search(r"child|dependent", text)):
        return "99"
    age = _ddri_age(text)
    if age and (not adult or "adult" in text):
        return age
    return None


def _ri_member_id(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """The member ID the portal states."""
    value = bd.get("member_id")
    return None if _blank(value) else str(value).strip()


def _ri_general_ortho_deductible(bd: dict, portal_raw: dict) -> tuple[str, str] | None:
    """This export lists an orthodontic deductible only where the portal shows one; nothing to stand in."""
    return None


def _ri_member_active(portal_raw: dict) -> bool:
    """The export states no eligibility period, so coverage running on is not known."""
    return False


_RI_POST_OP_RE = re.compile(r"(\d+)[\s-]*day\s+post[\s-]*operative\s+period", re.IGNORECASE)


def _ri_perio_after_srp(portal_raw: dict) -> str | None:
    """
    "When Is First Perio Maintenance Allowed After SRP?" — a post-operative
    period on D4910's limit, or the export's own answer; where neither states
    one the sheet records "Not available in website", as for Delta Dental's
    own site. An export without D4910 says nothing either way.
    """
    proc = _ri_procedure(portal_raw, "D4910")
    if proc is None:
        return None
    stated = str(_ri_plan(portal_raw).get("perio_maintenance_after_srp") or "").strip()
    m = _RI_POST_OP_RE.search(str(proc.get("limitation") or "")) or _RI_POST_OP_RE.search(stated)
    return f"{m.group(1)} Days" if m else "Not available in website"


def _ri_selected_network(portal_raw: dict) -> str:
    """
    The network the export's benefits are for: "In Network" → "ppo", an
    out-of-network scope → "oon", or "" where it does not say.
    """
    scope = str(_ri_meta(portal_raw).get("network_scope") or "").lower()
    if not scope:
        raw = (portal_raw or {}).get("_raw_export") or portal_raw or {}
        scope = str(((raw.get("plan_details") or {}) if isinstance(raw, dict) else {})
                    .get("benefit_network_scope") or "").lower()
    if re.search(r"\bout[\s-]*of[\s-]*network\b|non[\s-]*par", scope):
        return "oon"
    if re.search(r"\bin[\s-]*network\b", scope):
        return "ppo"
    return ""


def _ri_network_export(portal_raw: dict, sheet_in_network, fee_schedule=None) -> dict:
    """The export holds one network's benefits only; there is nothing to choose."""
    return portal_raw
