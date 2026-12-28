"""
Delta Dental of Rhode Island provider portal, for Star Dental.

Recognizes the DD RI extension export (content_DD_RI.js, `ddri_data: true`)
and translates it into the shared portal contract Star's readers speak, the
way `delta_mo.py` does for Missouri. The original export stays reachable as
``_raw_export``.

Star Dental's own copy (11/30), begun from Smile Partners' module. Only what
the portal states is read (user decision, 11/30: portal-reading rules only).
Left out, as defaults rather than portal facts:

  - the export's plan_details.preventive_in_yearly_max (always "Yes") and
    d4341_quadrants (always "4"), which the scraper writes without reading
    the portal, and its orthodontic deductible "0" when the portal lists no
    orthodontic deductible;
  - Smile's family deductible of three times the individual one, and its
    family met = individual met;
  - Smile's "Standard" COB default, and "LOOKUP UNAVAILABLE" read as Not
    Covered for D4381 / D5899 / D9230: a code the portal could not look up
    is not stated.
"""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .common import _blank_present_end_date, _dollar


_BLANKS = {"", "n/a", "na", "not available", "unknown", "none", "null"}


def _is_ddri_portal(raw: Any) -> bool:
    """Whether a payload is a DD RI extension export, optionally wrapped."""
    if not isinstance(raw, dict):
        return False
    if raw.get("ddri_data") is True:
        return True
    wrapped = raw.get("portal_data")
    return isinstance(wrapped, dict) and wrapped.get("ddri_data") is True


def _raw_export(raw: dict) -> dict:
    """The extension's own export, unwrapped from the portal_data envelope or a translation."""
    normalized = raw.get("_raw_export")
    if raw.get("_ddri") is True and isinstance(normalized, dict):
        return normalized
    if raw.get("ddri_data") is True:
        return raw
    wrapped = raw.get("portal_data")
    return wrapped if isinstance(wrapped, dict) and wrapped.get("ddri_data") is True else {}


def _text(value) -> str:
    if value is None:
        return ""
    text = re.sub(r"\s+", " ", str(value)).strip()
    return "" if text.lower() in _BLANKS else text


# "children under age 19", "For dependent children under the age of 19",
# "through age 26": the number stated (as Smile's DD RI reads it).
_AGE_RE = re.compile(
    r"\b(?:(?:for\s+)?(?:dependent\s+)?children\s+)?(?:under|through|to|up\s+until)\s+(?:the\s+)?"
    r"(?:end\s+of\s+the\s+month\s+(?:that\s+)?they\s+turn\s+)?(?:age\s+(?:of\s+)?)?(\d{1,3})\b",
    re.IGNORECASE)


def _ddri_age(value) -> str:
    """The age a limitation states, as a number; "" where it states none."""
    m = _AGE_RE.search(_text(value))
    return m.group(1) if m else ""


def _procedure_rows(raw: dict) -> list[dict]:
    """
    Each looked-up code in the shared contract's terms.

    The export already words frequencies the sheet's way ("2X1Year",
    "1X60Months", "No Frequency", "NC"). NOT COVERED is Not Covered / NC. A
    code the portal could not look up ("LOOKUP UNAVAILABLE", which the
    scraper still marks NC) states nothing: no percentage, frequency or age.
    The benefit line a code's limit is printed on (`frequency_source`, e.g.
    "Oral exam" for D0120, D0140 and D0150) and its wording are kept for the
    share-frequency questions.
    """
    rows = []
    for row in ((raw.get("benefit_coverage") or {}).get("procedures") or []):
        if not isinstance(row, dict):
            continue
        code = _text(row.get("procedure_code")).upper()
        if not code:
            continue
        status = _text(row.get("coverage_status")).upper()
        dates = []
        history = row.get("history")
        if isinstance(history, list):
            dates = [_text(h.get("service_date")) for h in history
                     if isinstance(h, dict) and _text(h.get("service_date"))]
        elif _text(history):
            dates = [_text(history)]
        unavailable = "LOOKUP UNAVAILABLE" in status
        not_covered = "NOT COVERED" in status
        percentage = _text(row.get("coverage_percentage")).replace(" ", "")
        rows.append({
            **row,
            "procedure_code": code,
            "benefit_level": ("" if unavailable else "Not Covered" if not_covered else percentage),
            "frequency_limit": ("" if unavailable else "NC" if not_covered else _text(row.get("frequency"))),
            "age_limit": "" if unavailable or not_covered else _ddri_age(row.get("age_limit")),
            "late_date_of_service": ", ".join(dict.fromkeys(dates)) or "—",
            "deductible": _text(row.get("deductible_applies")),
            "limitation": _text(row.get("frequency_details")),
            "benefit_line": _text(row.get("frequency_source")),
            "ddri_lookup_unavailable": unavailable,
        })
    _share_radiograph_history(rows)
    return rows


# Full-mouth x-rays and the panoramic film share one service history: Smile's
# DD RI since PR #89, Star too by user decision (12/03), as the Sharing
# Histories sheet has it for DD MO and DD Toolkit (12/02).
_SHARED_HISTORY = ("D0210", "D0330")
_DATE_RE = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{2,4})")


def _share_radiograph_history(rows: list[dict]) -> None:
    """
    D0210 and D0330 both get every date either code carries, newest first
    (scrape 449: D0210 02/19/2025, D0330 11/19/2026 → "11/19/2026,
    02/19/2025" on both). Neither dated: each keeps its own "—". A code the
    crawl did not look up gets nothing. Star's frequency window still applies
    to the shared dates where the sheet says NH (rules._ri_history_in_window).
    """
    pair = [r for r in rows if r["procedure_code"] in _SHARED_HISTORY]
    dated, other = {}, []
    for row in pair:
        for text in row["late_date_of_service"].split(","):
            text = text.strip()
            m = _DATE_RE.fullmatch(text)
            if m:
                month, day, year = (int(g) for g in m.groups())
                dated.setdefault((year + 2000 if year < 100 else year, month, day), text)
            elif text and text != "—" and text not in other:
                other.append(text)
    if not dated:
        return
    merged = ", ".join([dated[k] for k in sorted(dated, reverse=True)] + other)
    for row in pair:
        row["late_date_of_service"] = merged


def _entry(financials: dict, collection: str, *terms: str) -> dict:
    for row in financials.get(collection) or []:
        if isinstance(row, dict) and all(t in _text(row.get("category")).lower() for t in terms):
            return row
    return {}


def _money(row: dict) -> dict:
    return {k: _dollar(row.get(k), default="") if _text(row.get(k)) else ""
            for k in ("total", "used", "remaining")}


def _normalized_categories(raw: dict) -> list[dict]:
    output = []
    for category in raw.get("benefit_categories") or []:
        if not isinstance(category, dict) or not _text(category.get("category")):
            continue
        output.append({"category": _text(category.get("category")), "services": [
            {"name": _text(s.get("procedure")), "coverage": _text(s.get("covered_at")),
             "deductible_applies": _text(s.get("deductible_applies")),
             "waiting_period": _text(s.get("waiting_period")),
             "frequency": _text(s.get("frequency_limitations"))}
            for s in category.get("services") or [] if isinstance(s, dict)]})
    return output


def _normalize_ddri_portal(raw: dict) -> dict:
    """Translate a DD RI extension export into the shared portal contract."""
    source = _raw_export(raw)
    if not source:
        return {}

    patient = source.get("patient") or {}
    plan = source.get("plan_details") or {}
    financials = source.get("financials") or {}
    procedures = _procedure_rows(source)
    categories = _normalized_categories(source)

    annual = _entry(financials, "maximums", "annual") or _entry(financials, "maximums", "yearly")
    ortho_max = _entry(financials, "maximums", "orthodont")
    individual = _entry(financials, "deductibles", "individual")
    family = _entry(financials, "deductibles", "family")
    ortho_ded = _entry(financials, "deductibles", "orthodont")

    # "01/01/2026 - 12/31/2026": the benefit year, a calendar year when it runs
    # January 1 to December 31.
    period = re.findall(r"(\d{1,2})/(\d{1,2})/(\d{4})", _text(plan.get("calendar_year")))
    period_start = "/".join(period[0][:2]) + "/" + period[0][2] if period else ""
    calendar = bool(period) and period[0][:2] in (("01", "01"), ("1", "1")) and (
        len(period) < 2 or period[1][:2] == ("12", "31"))

    relationship = _text(patient.get("relationship"))
    name = _text(patient.get("name"))
    normalized_patient = {**patient, "name": name, "dob": _text(patient.get("dob")),
                          "relationship": relationship}
    normalized_plan = {
        **plan,
        "start_date": _text(plan.get("effective_date")),
        "end_date": _blank_present_end_date(_text(plan.get("termination_date"))),
        "subscriber_id": _text(patient.get("member_id")),
        "employer_group": _text(plan.get("employer_group")),
        "group_number": _text(plan.get("group_number")),
        "network": _text(plan.get("network_status")),
        "plan_type": _text(plan.get("network_status")) or _text(plan.get("plan_type")),
    }
    normalized_financials = {
        "annual_max": {**_money(annual), "description": ""},
        "deductible_ind": _money(individual),
        "deductible_fam": _money(family),
        "ortho_lifetime": {**_money(ortho_max), "category": "Orthodontics"},
    }
    insurer = _text(plan.get("insurance_name")) or "Delta Dental of Rhode Island"

    return {
        "_skip_llm": True,
        "_source_insurer": "delta dental of rhode island",
        "_ddri": True,
        "ddri_data": True,
        "_raw_export": source,
        "carrier_information": {
            "name": insurer,
            "payer_id": _text(plan.get("payor_id")),
            "address": _text(plan.get("insurance_address")),
            "phone": _text(plan.get("insurance_phone")),
        },
        "subscriber_info": {
            "name": _text(patient.get("subscriber_name")) or (name if relationship.lower() in ("", "self") else ""),
            "dob": _text(patient.get("subscriber_dob")),
            "relation": relationship or "Self",
        },
        "metlife_data": {
            "patient": normalized_patient,
            "plan_details": normalized_plan,
            "financials": normalized_financials,
            "provider_info": {"provider_name": "", "provider_network_status": ""},
            "covered_services": [
                {"category": c["category"],
                 "services": "; ".join(s["name"] for s in c["services"]),
                 "in_network": ", ".join(dict.fromkeys(s["coverage"] for s in c["services"] if s["coverage"])),
                 "out_of_network": ""}
                for c in categories
            ],
            "provisions": [],
        },
        "benefit_coverage": {"procedures": procedures},
        "_ddri_meta": {
            "scraped_on": date.today().strftime("%m/%d/%Y"),
            "benefit_period_start": period_start,
            "benefit_period_calendar": calendar,
            "network_scope": _text(plan.get("benefit_network_scope")),
            "ortho_age_text": _text(plan.get("orthodontic_age_limit")),
            "ortho_deductible": _money(ortho_ded) if ortho_ded else {},
            "categories": categories,
        },
    }


def _apply_ddri_output_rules(data: dict, normalized: dict) -> dict:
    """
    DD RI answers the portal states outright, put over the shared extraction.
    Only stated values: anything the export leaves "N/A" stays as the shared
    extraction reads it, or not stated.
    """
    raw = normalized.get("_raw_export") or {}
    plan = raw.get("plan_details") or {}
    meta = normalized.get("_ddri_meta") or {}
    procedures = {p["procedure_code"]: p for p in (normalized.get("benefit_coverage") or {}).get("procedures") or []}

    def _yes_no(value):
        return {"yes": "Yes", "no": "No"}.get(_text(value).lower())

    # Preventative / Basic / Major: the exact code's percentage.
    for key, codes in (("pct_prev", ("D0120", "D1110", "D0150")),
                       ("pct_basic", ("D2160", "D2140", "D2331", "D2391")),
                       ("pct_major", ("D2740", "D6750", "D5110"))):
        level = next((procedures[c]["benefit_level"] for c in codes
                      if c in procedures and procedures[c]["benefit_level"]), "")
        if level:
            data[key] = "0%" if level == "Not Covered" else level

    # Stated directly in the export's plan details, read off the portal.
    for key, source in (("ded_prev", "deductible_applies_to_preventive"),
                        ("ded_diag", "deductible_applies_to_diagnostic"),
                        ("waiting_period", "waiting_period"),
                        ("posterior_composite_downgrade", "posterior_composite_downgrade"),
                        ("porcelain_posterior_downgrade", "porcelain_posterior_downgrade")):
        answer = _yes_no(plan.get(source))
        if key in {"ded_prev", "ded_diag"} and source in plan:
            data.pop(key, None)
        # Older exports lack this code-search field; an explicit N/A stays authoritative.
        if key == "ded_prev" and answer is None and source not in plan:
            preventive_answers = {
                _yes_no(service.get("deductible_applies"))
                for category in raw.get("benefit_categories") or []
                if isinstance(category, dict)
                and "preventive" in _text(category.get("category")).lower()
                for service in category.get("services") or []
                if isinstance(service, dict)
            }
            preventive_answers.discard(None)
            if len(preventive_answers) == 1:
                answer = preventive_answers.pop()
        if answer:
            data[key] = answer
    if data.get("waiting_period") == "No":
        data["waiting_period_mo"] = "0"
    missing = _yes_no(raw.get("missing_tooth_clause"))
    if missing:
        data["missing_tooth"] = missing
    # "Crowns, bridges, partials and complete dentures are paid when … seated."
    if _text(plan.get("major_services_paid_on")).lower() == "seat date":
        data["or_seat"], data["major_on_prep"] = "Yes", "No"
    if _text(plan.get("plan_year_start")):
        data["plan_year_start"] = _text(plan.get("plan_year_start"))
    # "Dependent children are covered … until the end of the month that they turn 26."
    dep_age = _ddri_age(raw.get("dependent_age_limit"))
    if dep_age:
        data["dep_age_limit"] = dep_age

    # Only the deductibles the portal lists: no family deductible derived from
    # the individual one, and an orthodontic deductible only where one is listed.
    financials = (normalized.get("metlife_data") or {}).get("financials") or {}
    # An amount used the portal shows as N/A is unknown, not 0 (the shared
    # extraction would read it as $0 met).
    for key, record in (("indiv_ded_paid", "deductible_ind"), ("yearly_max_paid", "annual_max")):
        if not str((financials.get(record) or {}).get("used") or "").strip():
            data[key] = "—"
    if not (financials.get("deductible_fam") or {}).get("total"):
        data["family_ded"] = "—"
        data["family_ded_paid"] = "—"
    ortho_ded = meta.get("ortho_deductible") or {}
    if ortho_ded.get("total"):
        data["ortho_ded"] = _dollar(ortho_ded["total"], default="—")
        data["ortho_ded_paid"] = _dollar(ortho_ded.get("used"), default="0.00") if ortho_ded.get("used") else "—"
    else:
        data["ortho_ded"] = "—"
        data["ortho_ded_paid"] = "—"
    if not str((financials.get("ortho_lifetime") or {}).get("total") or "").strip():
        data["ortho_max"] = "—"
        data["ortho_max_paid"] = "—"
    # Neither is stated by the export for Star: the scraper writes them itself.
    data["d4341_number_of_quads"] = "—"
    data["prev_in_max"] = "—"
    return data


__all__ = ["_is_ddri_portal", "_normalize_ddri_portal", "_apply_ddri_output_rules"]
