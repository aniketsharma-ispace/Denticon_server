"""History propagation for MetLife procedures explicitly sharing a frequency."""

from __future__ import annotations

from datetime import datetime
import re

_CODE_RE = re.compile(r"\bD\d{4}\b", re.IGNORECASE)
_DATE_RE = re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")
_SHARES_RE = re.compile(
    r"\b(?:share(?:s|d|ing)?\s+(?:(?:the|their|a|same)\s+)?"
    r"(?:frequency|frequencies|frequency\s+limits?|limitations?)|"
    r"share(?:s|d|ing)?\s+with|"
    r"(?:frequency|frequencies|frequency\s+limits?|limitations?)\s+(?:is|are)?\s*shared)\b",
    re.IGNORECASE,
)
_NOT_SHARED_RE = re.compile(
    r"\b(?:do|does|did|will)\s+not\s+(?:share|combine)\b|"
    r"\bnot\s+(?:shared|combined)\b|\bno\s+sharing\b",
    re.IGNORECASE,
)
_COMBINED_LIMIT_RE = re.compile(r"\bcombined\s+limit\s+is\s+(\d+)\b", re.IGNORECASE)
_CLEANING_PERIO_RE = re.compile(r"cleanings?\s+and\s+periodontal\s+maintenance", re.IGNORECASE)
_NOT_COVERED_RE = re.compile(r"\bnot\s+covered\b", re.IGNORECASE)


def _date(raw: str) -> datetime | None:
    parts = re.split(r"[/-]", raw)
    if len(parts) != 3:
        return None
    month, day, year = (int(part) for part in parts)
    if year < 100:
        year += 2000
    try:
        return datetime(year, month, day)
    except ValueError:
        return None


def _explicit_groups(portal_raw: dict, procedures: list[dict]) -> list[tuple[str, ...]]:
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    provisions = ml.get("provisions") or []
    sources = []
    cleaning_limit = None
    cleaning_rule_seen = False

    for provision in provisions:
        if not isinstance(provision, dict):
            continue
        text = f"{provision.get('rule') or ''} {provision.get('value') or ''}"
        sources.append(text)
        if _CLEANING_PERIO_RE.search(str(provision.get("rule") or "")):
            cleaning_rule_seen = True
            match = _COMBINED_LIMIT_RE.search(text)
            if match:
                cleaning_limit = int(match.group(1))

    for procedure in procedures:
        if not isinstance(procedure, dict):
            continue
        code = str(procedure.get("procedure_code") or "").upper()
        for field in ("frequency_limit", "footnote"):
            value = str(procedure.get(field) or "")
            if value:
                sources.append(f"{code} {value}")

    groups = []
    for text in sources:
        codes = tuple(dict.fromkeys(code.upper() for code in _CODE_RE.findall(text)))
        if len(codes) < 2:
            continue
        combined_limit = _COMBINED_LIMIT_RE.search(text)
        if _NOT_SHARED_RE.search(text) or (combined_limit and int(combined_limit.group(1)) == 0):
            continue
        if set(codes) == {"D1110", "D4910"}:
            if cleaning_rule_seen and not (cleaning_limit and cleaning_limit > 0):
                continue
            if not cleaning_rule_seen:
                continue
        elif not _SHARES_RE.search(text) and not (combined_limit and int(combined_limit.group(1)) > 0):
            continue
        groups.append(codes)
    return groups


def share_explicitly_linked_history(portal_raw: dict, procedures: list) -> list:
    """Pool dates only for code groups the MetLife export explicitly links."""
    groups = _explicit_groups(portal_raw, procedures)
    if not groups:
        return procedures

    out = list(procedures)
    for group in groups:
        dates = {}
        for procedure in out:
            if not isinstance(procedure, dict):
                continue
            code = str(procedure.get("procedure_code") or "").upper()
            if code not in group or _NOT_COVERED_RE.search(str(procedure.get("frequency_limit") or "")):
                continue
            for raw_date in _DATE_RE.findall(str(procedure.get("late_date_of_service") or "")):
                parsed = _date(raw_date)
                if parsed:
                    dates[parsed] = parsed.strftime("%m/%d/%Y")
        if not dates:
            continue
        shared = ", ".join(dates[day] for day in sorted(dates, reverse=True))
        out = [
            dict(procedure, late_date_of_service=shared)
            if isinstance(procedure, dict)
            and str(procedure.get("procedure_code") or "").upper() in group
            and not _NOT_COVERED_RE.search(str(procedure.get("frequency_limit") or ""))
            else procedure
            for procedure in out
        ]
    return out
