"""
Delta Dental of Missouri, as Star Dental's sheet needs it.

Translating the portal's export — its frequency wording, its masked dates of
birth, its accumulator table — is about reading the portal, not about this
sheet, so it lives in `portals/delta_mo.py`.

A rule about how *this* sheet records a Delta answer belongs here. Star fills
in the same sheet for any Delta plan, so these are Star's Delta Dental rules
(`delta_dental/rules.py`) read off this portal's export, built 11/30. Smile
Partners' DD MO team decisions (11/10–11/12: the sheet's verification date,
an SSN member ID, payer ID 43090, the identity gate, "not available" answers,
history a sheet skips) are Smile's and are not here (user decision, 11/30).
"""

from __future__ import annotations

import re

from .vocabulary import _blank, _norm_network


def _mo_export(portal_raw: dict) -> bool:
    """Whether this is the translated Delta Dental of Missouri export."""
    return str((portal_raw or {}).get("_source_insurer", "")).lower() == "delta dental mo"


def _mo_meta(portal_raw: dict) -> dict:
    return (portal_raw or {}).get("_mo_meta") or {}


def _mo_wrapped_history(sab_fields: dict, benefit_rows: dict | None, portal_norm: dict) -> dict:
    """
    The sheet's fields with every wrapped History cell read in full, as the
    Delta Dental audit reads them: where a History cell lists several dates
    and wraps after a comma, the parser keeps the first line as the cell and
    the whole list as `history_wrapped`, and the whole list is compared.
    """
    if not _mo_export(portal_norm) or not isinstance(benefit_rows, dict):
        return sab_fields
    fields = dict(sab_fields)
    for row_key, columns in benefit_rows.items():
        wrapped = (columns or {}).get("history_wrapped")
        if wrapped:
            fields[f"{row_key}__hist"] = wrapped
    return fields


def _mo_procedure(portal_raw: dict, code: str) -> dict | None:
    """One code's translated coverage entry; None where it was not requested."""
    for proc in ((portal_raw or {}).get("benefit_coverage") or {}).get("procedures") or []:
        if isinstance(proc, dict) and str(proc.get("procedure_code", "")).upper() == code:
            return proc
    return None


def _mo_pays(proc: dict | None) -> bool:
    """Whether the plan pays anything for a translated procedure."""
    level = str((proc or {}).get("benefit_level") or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", level)
    return bool(m) and float(m.group(1)) > 0 and "not covered" not in level


def _mo_code_override(value, portal_raw: dict, codes: tuple, what: str, sab_raw=None):
    """
    Correct a per-code value, as Star's Delta Dental rules do. Returns
    (handled, value).

    A code the coverage table does not list is one the plan does not cover:
    it has no age it is covered to, and the sheet records its age as 0 or
    leaves it blank — a 0 is compared against 0, a blank is left with nothing
    to compare. History is held to the frequency window where the sheet says
    NH (see `_mo_history_in_window`).
    """
    if what == "late_date_of_service" and _mo_export(portal_raw):
        return _mo_history_in_window(value, portal_raw, codes, sab_raw)
    if what != "age_limit" or not _mo_export(portal_raw):
        return False, value
    proc = next((p for p in (_mo_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    if "not covered" not in str((proc or {}).get("benefit_level") or "").lower():
        return False, value
    return True, (None if _blank(sab_raw) else "0")


_MO_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
# How the sheet writes "no history".
_HISTORY_NONE_WORDS = {"nh", "no history", "none", "n/h", "-", "--", "—", "–"}
_MO_FREQ_SPAN_RE = re.compile(r"^\d+X(\d+)(Year|Month|Day)s?$", re.IGNORECASE)


def _mo_date(text):
    """The first date in `text`, as a date; None where there is none."""
    import datetime
    m = _MO_DATE_RE.search(str(text or ""))
    if not m:
        return None
    month, day, year = (int(g) for g in m.groups())
    year += 2000 if year < 100 else 0
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def _mo_history_in_window(value, portal_raw: dict, codes: tuple, sab_raw=None):
    """
    The portal's history, as a sheet reading NH should be held to it — the
    reading Star's Delta Dental audit applies.

    A sheet that lists service dates is compared against every date the
    portal has. A sheet that says NH, or leaves the cell blank, is saying no
    service affects the frequency, which is right when every portal date falls
    outside the frequency's window, measured back from the day the portal was
    read:

        NX1Year      on a calendar-year plan, the current benefit year;
                     otherwise the last 12 months
        NXkYears     the last k years
        NXkMonths    the last k months
        NXkDays      the last k days

    A lifetime limit, no stated frequency or NC keeps every date. Where no
    date counts, the portal side reads "—", the same as the sheet's NH.
    """
    import datetime
    sheet = str(sab_raw or "").strip()
    if sheet and sheet.lower() not in _HISTORY_NONE_WORDS and _MO_DATE_RE.search(sheet):
        return False, value
    proc = next((p for p in (_mo_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    span = _MO_FREQ_SPAN_RE.match(str((proc or {}).get("frequency_limit") or "").strip())
    dates = [(m.group(0), _mo_date(m.group(0))) for m in _MO_DATE_RE.finditer(str(value or ""))]
    dates = [(text, d) for text, d in dates if d]
    if not span or not dates:
        return False, value

    meta = _mo_meta(portal_raw)
    today = _mo_date(meta.get("scraped_on")) or datetime.date.today()
    count, unit = int(span.group(1)), span.group(2).lower()

    def _months_back(n):
        y, m = divmod(today.year * 12 + today.month - 1 - n, 12)
        return datetime.date(y, m + 1, min(today.day, 28))

    if unit == "year" and count == 1:
        start = None
        if meta.get("benefit_period_calendar"):
            start = _mo_date(meta.get("benefit_period_start")) or datetime.date(today.year, 1, 1)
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


def _mo_major_paid_on(portal_raw: dict) -> str | None:
    """
    "Are Major Services Paid on Prep or Seat date?"

    The portal does not state it. As for every Delta plan, the sheet records
    "Seat Date" wherever crowns (D2740) are covered and leaves the field blank
    where they are not.
    """
    if _mo_pays(_mo_procedure(portal_raw, "D2740")):
        return "Seat Date"
    return None


def _mo_downgraded(proc: dict | None) -> bool:
    """
    Whether the plan pays this code only at another code's benefit. Delta
    Dental's own site says so for a posterior composite; this portal's table
    states each code's own percentage, so nothing is read as downgraded.
    """
    return bool((proc or {}).get("alternate_benefit_from"))


def _mo_shares_frequency(portal_raw: dict, code_a: str, code_b: str) -> str | None:
    """
    Whether two codes draw on one frequency limit, as the codes' limitations
    say (Star's Delta Dental reading): one code's limitation names the other,
    or both carry the same pooled sentence ("two of any …"). Limits stated
    separately are not shared. A code the plan does not pay for, or that
    states no limitation, settles nothing.
    """
    a, b = _mo_procedure(portal_raw, code_a), _mo_procedure(portal_raw, code_b)
    if not (_mo_pays(a) and _mo_pays(b)):
        return None
    text_a = re.sub(r"\s+", " ", str(a.get("limitation") or "")).strip()
    text_b = re.sub(r"\s+", " ", str(b.get("limitation") or "")).strip()
    if not text_a or not text_b:
        return None
    if re.search(rf"\b{code_b}\b", text_a) or re.search(rf"\b{code_a}\b", text_b):
        return "Yes"
    if text_a.lower() == text_b.lower() and re.search(r"\b(?:any|either)\b", text_a, re.IGNORECASE):
        return "Yes"
    return "No"


_MO_COUNT_WORDS = {"once": 1, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4}

# "This procedure is a benefit once per provider per lifetime."
_MO_PER_PROVIDER_RE = re.compile(
    r"(?:limited to|is a benefit)\s+(once|twice|one|two|three|four|\d+)\b"
    r"(?:(?!limited to|is a benefit)[^.])*?\bper\s+(?:provider|dentist|office|location)\b",
    re.IGNORECASE)


def _mo_d0150_per_provider(portal_raw: dict) -> str | None:
    """"D0150 freq per provider?" — the sheet's "1XProvider", where D0150's limitation states it."""
    proc = _mo_procedure(portal_raw, "D0150")
    m = _MO_PER_PROVIDER_RE.search(str((proc or {}).get("limitation") or ""))
    if not m:
        return None
    word = m.group(1).lower()
    count = int(word) if word.isdigit() else _MO_COUNT_WORDS[word]
    return f"{count}XProvider"


def _mo_ortho_age_limit(portal_raw: dict, adult: bool, sab_raw=None) -> str | None:
    """
    The orthodontic age ceiling — Star Dental's "Subscriber Age Limit?" for an
    adult, "Dependent Age Limit?" for a child — with 99 meaning none.

    This portal states it as the plan's orthodontic age ("No age limit.",
    "Dependents through age 18."). Where that class's orthodontics is not
    covered (the member record's Ortho coverage: No, or no D8090 benefit for
    an adult) there is no age to state, and the sheet's 0 is compared as with
    any code the plan does not pay for.
    """
    meta = _mo_meta(portal_raw)
    proc = _mo_procedure(portal_raw, "D8090" if adult else "D8080")
    text = str(meta.get("ortho_age_text") or "").lower()
    not_covered = meta.get("has_ortho") == "No" or (proc is not None and not _mo_pays(proc))
    if not_covered:
        return None if _blank(sab_raw) else "0"
    if "no age limit" in text and (not adult or "adult" in text or not re.search(r"child|dependent", text)):
        return "99"
    m = re.search(r"\bage\s*(\d{1,2})\b", text)
    if m and (not adult or "adult" in text):
        return m.group(1)
    return None


def _mo_member_id(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """The member ID the portal states: the subscriber ID on the member record."""
    value = bd.get("member_id")
    return None if _blank(value) else str(value).strip()


def _mo_general_ortho_deductible(bd: dict, portal_raw: dict) -> tuple[str, str] | None:
    """
    The orthodontic deductible and amount met, where the plan has no separate
    orthodontic deductible.

    The portal marks such an orthodontic deductible SHARED: orthodontic work
    draws on the ordinary individual deductible, and Star's sheet records that
    one as the orthodontic deductible (as on Delta Dental's own site). Only
    where orthodontics is covered.
    """
    if not _mo_meta(portal_raw).get("ortho_deductible_shared"):
        return None
    if not (_mo_pays(_mo_procedure(portal_raw, "D8080")) or _mo_pays(_mo_procedure(portal_raw, "D8090"))):
        return None
    total, used = bd.get("indiv_ded"), bd.get("indiv_ded_paid")
    return None if _blank(total) else (str(total), "" if _blank(used) else str(used))


def _mo_member_active(portal_raw: dict) -> bool:
    """Whether the coverage runs on: eligible, with no termination date."""
    meta = _mo_meta(portal_raw)
    patient = ((portal_raw or {}).get("metlife_data") or {}).get("patient") or {}
    return patient.get("eligibility") == "Yes" and _blank(meta.get("termination_date"))


# "Prophylaxis procedures are a benefit following active periodontal therapy
# once a 30 day post-operative period has completed."
_MO_POST_OP_RE = re.compile(r"(\d+)[\s-]*day\s+post[\s-]*operative\s+period", re.IGNORECASE)


def _mo_perio_after_srp(portal_raw: dict) -> str | None:
    """
    "When Is First Perio Maintenance Allowed After SRP?"

    Read from a post-operative period named in D4910's limitation. Where it
    names none the sheet records "Not available in website", as for Delta
    Dental's own site. An export without D4910 says nothing either way.
    """
    proc = _mo_procedure(portal_raw, "D4910")
    if proc is None:
        return None
    m = _MO_POST_OP_RE.search(str(proc.get("limitation") or ""))
    return f"{m.group(1)} Days" if m else "Not available in website"


# A Premier Lite fee schedule ("DD LITE Pr", "PremLT") is audited against PPO;
# any other fee schedule naming Premier ("GA - DD GP Premier B") against
# Premier — as on Delta Dental's own site.
_MO_LITE_FEE_RE = re.compile(r"lite|prem\s*lt\b", re.IGNORECASE)
_MO_PREMIER_FEE_RE = re.compile(r"\bprem", re.IGNORECASE)

_MO_NETWORK_NAMES = {"ppo": "PPO", "premier": "Premier", "oon": "Out of Network"}


def _mo_selected_network(portal_raw: dict) -> str:
    """
    The network picked in the extension's pop-up before the crawl (extension
    1.67+) — "ppo", "premier" or "oon" — or "" for an older export holding
    every network. Read from the translation or the raw export.
    """
    value = str(_mo_meta(portal_raw).get("export_network") or "").strip().lower()
    if not value:
        raw = (portal_raw or {}).get("_raw_export") or portal_raw or {}
        value = str(raw.get("network_choice") or "").strip().lower() if isinstance(raw, dict) else ""
    return value if value in ("ppo", "premier", "oon") else ""


def _mo_fee_schedule_network(fee_schedule) -> str:
    """"premier", "ppo" for a Premier Lite schedule, or "" where it names neither."""
    text = str(fee_schedule or "")
    if _MO_LITE_FEE_RE.search(text):
        return "ppo"
    if _MO_PREMIER_FEE_RE.search(text):
        return "premier"
    return ""


def _mo_network_export(portal_raw: dict, sheet_in_network, fee_schedule=None) -> dict:
    """
    The export marked with the network whose percentages the sheet records.

    An export from before extension 1.67 states the PPO, Premier and
    out-of-network percentage side by side: a sheet whose In Network reads
    "Out" is read against the out-of-network ones, an in-network sheet whose
    fee schedule names Premier (not Premier Lite) against Premier, anything
    else against PPO — Star's Delta Dental reading. A 1.67+ export holds the
    picked network alone, which is read whatever this says.
    """
    if not isinstance(portal_raw, dict):
        return portal_raw
    if _norm_network(sheet_in_network) == "OUT":
        network = "oon"
    elif _mo_fee_schedule_network(fee_schedule) == "premier":
        network = "premier"
    else:
        network = "ppo"
    return {**portal_raw, "_mo_network": network}
