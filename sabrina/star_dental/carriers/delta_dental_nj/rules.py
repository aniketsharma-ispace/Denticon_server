"""
Delta Dental of New Jersey, as Star Dental's sheet needs it.

Translating the export is about reading the portal, not about this sheet, so
it lives in `portals/delta_dental_nj.py`. A rule about how *this* sheet
records a Delta answer belongs here. Star fills in the same sheet for any
Delta plan, so these are Star's Delta Dental rules (as its DD RI folder reads
them, `delta_dental_ri/rules.py`) read off this portal's export, built 12/08.
Smile Partners' NJ defaults (Seat Date, "Not available on website" when the
portal is silent, preventive in max Yes) are not Star's.
"""

from __future__ import annotations

import re

from .vocabulary import _blank


def _nj_export(portal_raw: dict) -> bool:
    """Whether this is the translated Delta Dental of New Jersey export."""
    return bool((portal_raw or {}).get("_nj"))


def _nj_meta(portal_raw: dict) -> dict:
    meta = (portal_raw or {}).get("_nj_meta") if isinstance(portal_raw, dict) else None
    return meta if isinstance(meta, dict) else {}


def _nj_raw_export(portal_raw: dict) -> dict:
    raw = (portal_raw or {}).get("_raw_export") if isinstance(portal_raw, dict) else None
    return raw if isinstance(raw, dict) else {}


def _nj_candidates(portal_raw) -> list[dict]:
    """The export itself plus anything the extension may have wrapped it in."""
    if not isinstance(portal_raw, dict):
        return []
    found = [portal_raw]
    for key in ("delta_dental_nj_data", "nj_data", "portal_data", "cigna_data", "aetna_data"):
        inner = portal_raw.get(key)
        if isinstance(inner, dict):
            found.append(inner)
    return found


def _nj_wrapped_history(sab_fields: dict, benefit_rows: dict | None, portal_norm: dict) -> dict:
    """The sheet's wrapped History cells read in full, as the Delta Dental audit reads them."""
    if not _nj_export(portal_norm) or not isinstance(benefit_rows, dict):
        return sab_fields
    fields = dict(sab_fields)
    for row_key, columns in benefit_rows.items():
        wrapped = (columns or {}).get("history_wrapped")
        if wrapped:
            fields[f"{row_key}__hist"] = wrapped
    return fields


def _nj_procedure(portal_raw: dict, code: str) -> dict | None:
    """One code's translated lookup; None where it was not looked up."""
    for proc in ((portal_raw or {}).get("benefit_coverage") or {}).get("procedures") or []:
        if isinstance(proc, dict) and str(proc.get("procedure_code", "")).upper() == code:
            return proc
    return None


def _nj_pays(proc: dict | None) -> bool:
    level = str((proc or {}).get("benefit_level") or "").lower()
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", level)
    return bool(m) and float(m.group(1)) > 0 and "not covered" not in level


def _nj_not_covered(proc: dict | None) -> bool:
    return "not covered" in str((proc or {}).get("benefit_level") or "").lower()


def _nj_code_override(value, portal_raw: dict, codes: tuple, what: str, sab_raw=None):
    """
    Correct a per-code value, as Star's Delta Dental rules do. Returns
    (handled, value): a code the plan does not cover has no age it is covered
    to (the sheet's 0, or blank); history is held to the frequency window
    where the sheet says NH.
    """
    if what == "late_date_of_service" and _nj_export(portal_raw):
        return _nj_history_in_window(value, portal_raw, codes, sab_raw)
    if what != "age_limit" or not _nj_export(portal_raw):
        return False, value
    proc = next((p for p in (_nj_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    if not _nj_not_covered(proc):
        return False, value
    return True, (None if _blank(sab_raw) else "0")


_NJ_DATE_RE = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b")
_HISTORY_NONE_WORDS = {"nh", "no history", "none", "n/h", "-", "--", "—", "–"}
_NJ_FREQ_SPAN_RE = re.compile(r"^\d+X(\d+)(Year|Month|Day)s?$", re.IGNORECASE)


def _nj_date(text):
    import datetime
    m = _NJ_DATE_RE.search(str(text or ""))
    if not m:
        return None
    month, day, year = (int(g) for g in m.groups())
    year += 2000 if year < 100 else 0
    try:
        return datetime.date(year, month, day)
    except ValueError:
        return None


def _nj_history_in_window(value, portal_raw: dict, codes: tuple, sab_raw=None):
    """
    The portal's history, as a sheet reading NH should be held to it — Star's
    Delta Dental reading: a sheet listing dates is compared against every
    portal date; NH is right when every portal date falls outside the
    frequency's window (NX1Year: the current benefit year on a calendar-year
    plan, else 12 months; NXkYears / NXkMonths / NXkDays back from the day the
    portal was read).
    """
    import datetime
    sheet = str(sab_raw or "").strip()
    if sheet and sheet.lower() not in _HISTORY_NONE_WORDS and _NJ_DATE_RE.search(sheet):
        return False, value
    proc = next((p for p in (_nj_procedure(portal_raw, str(c).upper()) for c in codes) if p), None)
    span = _NJ_FREQ_SPAN_RE.match(str((proc or {}).get("frequency_limit") or "").strip())
    dates = [(m.group(0), _nj_date(m.group(0))) for m in _NJ_DATE_RE.finditer(str(value or ""))]
    dates = [(text, d) for text, d in dates if d]
    if not span or not dates:
        return False, value

    meta = _nj_meta(portal_raw)
    today = _nj_date(meta.get("scraped_on")) or datetime.date.today()
    count, unit = int(span.group(1)), span.group(2).lower()

    def _months_back(n):
        y, m = divmod(today.year * 12 + today.month - 1 - n, 12)
        return datetime.date(y, m + 1, min(today.day, 28))

    if unit == "year" and count == 1:
        start = None
        if meta.get("benefit_period_calendar"):
            start = _nj_date(meta.get("benefit_period_start")) or datetime.date(today.year, 1, 1)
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


_NJ_PAID_ON_RE = re.compile(
    r"paid\s+upon\s+(?:the\s+)?(completion|seat|preparation|prep)\s+date|"
    r"benefit\s+determination\s+based\s+on\s+the\s+(completion|seat|preparation|prep)\s+date",
    re.IGNORECASE)


def _nj_major_paid_on(portal_raw: dict) -> str | None:
    """
    "Are Major Services Paid on Prep or Seat date?" — where the portal states
    it (Star UAT 12/09): a lookup's "This Service paid upon Completion Date"
    (D2740's first, then any major code's) or the plan note "the plan will
    make a benefit determination based on the completion date of service".
    Completion (seat) date → Seat Date, preparation date → Prep Date. Not
    stated otherwise (Smile Partners answers Seat Date by default).
    """
    raw = _nj_raw_export(portal_raw)
    lookups = [r for r in raw.get("procedure_lookup") or [] if isinstance(r, dict)]
    lookups.sort(key=lambda r: str(r.get("code") or "").upper() != "D2740")
    texts = [" ".join(str(v) for v in r.get("variations") or []) for r in lookups]
    texts += [str(note) for note in raw.get("procedure_notes") or []]
    for text in texts:
        m = _NJ_PAID_ON_RE.search(text)
        if m:
            word = (m.group(1) or m.group(2)).lower()
            return "Seat Date" if word in ("completion", "seat") else "Prep Date"
    return None


def _nj_downgraded(proc: dict | None) -> bool:
    """
    The portal states each code's own percentage, which Star's sheet records
    as stated; a substitution is answered on "Posterior composite downgrade?"
    instead.
    """
    return False


# "Similar Procedures: - D0120-D0180, D9310, D9450" (a code's lookup) and
# "Similar procedures performed impact frequency limitations - D0210,D0330"
# (an Eligible Benefits row): the codes drawing on one frequency limit.
_NJ_SIMILAR_RE = re.compile(
    r"similar\s+procedures(?:\s+performed\s+impact\s+(?:the\s+)?frequency\s+limit(?:ation)?s?)?"
    r"[\s:\-–—]*((?:D\d{4}(?:\s*[-–]\s*D\d{4})?\s*(?:[,/&]|and)?\s*)+)",
    re.IGNORECASE)


def _nj_code_list(text: str) -> set[str]:
    """'D0120-D0180, D9310' → every code it names, a range by its number."""
    codes = set()
    for m in re.finditer(r"D(\d{4})(?:\s*[-–]\s*D(\d{4}))?", str(text or ""), re.IGNORECASE):
        low = int(m.group(1))
        high = int(m.group(2)) if m.group(2) else low
        if high < low or high - low > 200:
            high = low
        codes.update(f"D{n:04d}" for n in range(low, high + 1))
    return codes


def _nj_similar_lists(portal_raw: dict) -> list[set[str]]:
    """Every list of codes the portal states as sharing a frequency limit."""
    lists = []
    texts = [str(row.get("services_and_usage") or "")
             for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or [] if isinstance(row, dict)]
    for proc in (_nj_raw_export(portal_raw).get("procedure_lookup") or []):
        if isinstance(proc, dict):
            texts.extend(str(v) for v in (proc.get("variations") or []))
    for text in texts:
        for m in _NJ_SIMILAR_RE.finditer(text):
            found = _nj_code_list(m.group(1))
            if found:
                lists.append(found)
    return lists


def _nj_shares_frequency(portal_raw: dict, code_a: str, code_b: str) -> str | None:
    """
    Whether two codes draw on one frequency limit, as the portal states it:
    both named in one "Similar Procedures" list (a code's lookup, or an
    Eligible Benefits row's "impact frequency limitations" list) → Yes; each
    named in lists that never name the other → No. A code the plan does not
    pay for, or one no list names, settles nothing.
    """
    a, b = _nj_procedure(portal_raw, code_a), _nj_procedure(portal_raw, code_b)
    if not (_nj_pays(a) and _nj_pays(b)):
        return None
    lists = _nj_similar_lists(portal_raw)
    if any(code_a in group and code_b in group for group in lists):
        return "Yes"
    if any(code_a in group for group in lists) and any(code_b in group for group in lists):
        return "No"
    return None


_NJ_COUNT_WORDS = {"once": 1, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4}
_NJ_PER_PROVIDER_RE = re.compile(
    r"\b(once|twice|one|two|three|four|\d+)\b[^.]*?\bper\s+(?:provider|dentist|office|location)\b",
    re.IGNORECASE)


def _nj_d0150_per_provider(portal_raw: dict) -> str | None:
    """"D0150 freq per provider?" — "1XProvider", where D0150's limit says so."""
    proc = _nj_procedure(portal_raw, "D0150")
    m = _NJ_PER_PROVIDER_RE.search(str((proc or {}).get("limitation") or ""))
    if not m:
        return None
    word = m.group(1).lower()
    return f"{int(word) if word.isdigit() else _NJ_COUNT_WORDS[word]}XProvider"


def _nj_ortho_age_limit(portal_raw: dict, adult: bool, sab_raw=None) -> str | None:
    """
    The orthodontic age ceiling — Star Dental's "Subscriber Age Limit?" for an
    adult, "Dependent Age Limit?" for a child — with 99 meaning none.

    Read from the Orthodontics row of the Eligible Benefits tab ("Age limit:
    None", "Age 2 and Over", "Thru age 18"), translated to a range: no ceiling
    is 99 for both; a ceiling is the child's, and says nothing of an adult's,
    which is left unstated (as on Star's DD RI). Orthodontics not covered at
    all is the sheet's 0.
    """
    proc = _nj_procedure(portal_raw, "D8090" if adult else "D8080")
    if proc is not None and _nj_not_covered(proc):
        return None if _blank(sab_raw) else "0"
    found = str(_nj_meta(portal_raw).get("ortho_age") or "").strip()
    if not found and proc is not None:
        found = str(proc.get("age_limit") or "").strip()
    m = re.fullmatch(r"(\d{1,3})(?:-(\d{1,3}))?", found)
    if not m:
        return None
    high = int(m.group(2) or m.group(1))
    if high >= 99:
        return "99"
    return None if adult else str(high)


def _nj_member_id(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """The member ID the portal states."""
    value = bd.get("member_id")
    return None if _blank(value) else str(value).strip()


def _nj_general_ortho_deductible(bd: dict, portal_raw: dict) -> tuple[str, str] | None:
    """
    The NJ portal lists no orthodontic deductible amount. Where the Eligible
    Benefits Orthodontics row states "Deductible: No" and pays above 0%, no
    deductible applies to orthodontics: $0, $0 met (Star UAT 12/09, Paul
    Rigby). A row saying Yes, or none, states no amount: nothing stands in.
    """
    for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or []:
        if not isinstance(row, dict) or not re.search(r"orthodont", str(row.get("benefit_class") or ""), re.I):
            continue
        pays = re.search(r"(\d+(?:\.\d+)?)\s*%", str(row.get("plan_pays") or ""))
        if pays and float(pays.group(1)) > 0 and str(row.get("deductible") or "").strip().lower() == "no":
            return "0.00", "0.00"
        return None
    return None


def _nj_member_active(portal_raw: dict) -> bool:
    """Coverage the portal states as Active, with no eligible-through date, runs on."""
    patient = ((portal_raw or {}).get("metlife_data") or {}).get("patient") or {}
    plan = ((portal_raw or {}).get("metlife_data") or {}).get("plan_details") or {}
    return patient.get("eligibility") == "Yes" and _blank(plan.get("end_date"))


_NJ_INTERVAL_RE = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s*(days?|weeks?|months?)\b",
    re.IGNORECASE)


def _nj_perio_after_srp(portal_raw: dict) -> str | None:
    """
    "When Is First Perio Maintenance Allowed After SRP?" — an interval the
    portal states after SRP (an Eligible Benefits row or D4910's lines); where
    none is stated the sheet records "Not available in website", as for Delta
    Dental's own site. An export without D4910 says nothing either way.
    """
    proc = _nj_procedure(portal_raw, "D4910")
    if proc is None:
        return None
    texts = [str(proc.get("limitation") or "")]
    texts += [str(row.get("services_and_usage") or "")
              for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or [] if isinstance(row, dict)]
    for text in texts:
        if re.search(r"after.{0,40}(?:SRP|scaling|root\s+plan)", text, re.IGNORECASE):
            m = _NJ_INTERVAL_RE.search(text)
            if m:
                return m.group(0)
    return "Not available in website"


def _nj_selected_network(portal_raw: dict) -> str:
    """
    The network the crawl ran under, picked in the extension's pop-up: PPO or
    Premier → "ppo", Out of Network → "oon", "" where the export does not say.
    """
    picked = str(_nj_meta(portal_raw).get("selected_network") or "").strip().lower()
    if not picked:
        picked = str(_nj_raw_export(portal_raw).get("selected_network") or "").strip().lower()
    picked = picked.replace(" ", "_")
    if picked in ("out_of_network", "oon"):
        return "oon"
    if picked in ("ppo", "premier"):
        return "ppo"
    return ""


def _nj_network_export(portal_raw: dict, sheet_in_network, fee_schedule=None) -> dict:
    """The export holds the picked network's benefits only; there is nothing to choose."""
    return portal_raw


# ── D4341 ──────────────────────────────────────────────────────────────────

_NJ_NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4",
                    "five": "5", "six": "6", "seven": "7", "eight": "8"}
_NJ_QUADS_RE = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven|eight)\s+(?:full\s+)?quad(?:rant)?s?\s+"
    r"(?:are\s+)?(?:allowed\s+)?(?:per|each)\s+day\b",
    re.IGNORECASE)


def _nj_d4341_quads(portal_raw: dict) -> str | None:
    """
    D4341's quadrants per day, as an Eligible Benefits row for D4341 states
    them ("4 full quads allowed per day"); not stated otherwise.
    """
    for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or []:
        if not isinstance(row, dict) or "D4341" not in {str(c).upper() for c in (row.get("codes") or [])}:
            continue
        m = _NJ_QUADS_RE.search(str(row.get("services_and_usage") or ""))
        if m:
            return _NJ_NUMBER_WORDS.get(m.group(1).lower(), m.group(1))
    return None
