"""
The audit itself, for a Delta Dental NJ portal export.

Parse the sheet, read the portal, compare field by field, and return a
UI-ready result: per-section rows carrying both sides' raw values, a
mismatches-only list, and the counts.
"""

from __future__ import annotations

import re

from .spec import _CRITICAL_KEYS
from .vocabulary import _blank_for, _blank_means_no_limit, _num_date, _num_history, _num_yesno
from .parser import _MIN_MARKERS, parse_sabrina_pdf
from .spec import _SPEC
from .compare import _compare
from .portal import (
    _portal_breakdown,
    _portal_normalized,
    _portal_value,
)
from .rules import (
    _nj_meta,
    _nj_not_covered_age_agrees,
    _nj_requested_codes,
    _nj_row_code,
    _nj_unread_codes,
)


# ══════════════════════════════════════════════════════════════════════════════
#  PUBLIC ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

# Public status constants consumed by the API/UI package. Keep the legacy
# lowercase values so existing clients remain wire-compatible.
STATUS_MATCH = "match"
STATUS_MISMATCH = "mismatch"
STATUS_NOT_IN_PORTAL = "not_in_portal"
STATUS_MISSING_IN_SABRINA = "missing_in_sabrina"
STATUS_NOT_STATED = "not_stated"
STATUS_NOT_COMPARABLE = "not_comparable"


def _fields_for_sabrina_pdf(sabrina_parsed: dict) -> list[dict]:
    """Include every CDT row and populated detail column read from this PDF."""
    fields = list(_SPEC)
    existing = {field["key"] for field in fields}
    benefit_rows = sabrina_parsed.get("benefit_rows") or {}
    labels = sabrina_parsed.get("benefit_labels") or {}

    for key, columns in benefit_rows.items():
        match = re.fullmatch(r"d(\d{4})", key, re.IGNORECASE)
        if not match:
            continue
        code = f"D{match.group(1)}"
        label = labels.get(key, code)
        if key not in existing:
            fields.append({
                "key": key,
                "label": label,
                "kind": "pct",
                "section": "Coverage by CDT Code",
                "portal": ("code", code),
                "group": key,
                "group_label": label,
                "aspect": "pct",
            })
            existing.add(key)

        for suffix, title, kind, portal_field, column in (
            ("freq", "Frequency", "frequency", "frequency_limit", "frequency"),
            ("age", "Age Limit", "agelimit", "age_limit", "age_limit"),
            ("hist", "History", "history", "late_date_of_service", "history"),
        ):
            aspect_key = f"{key}__{suffix}"
            if aspect_key in existing or not columns.get(column):
                continue
            fields.append({
                "key": aspect_key,
                "label": f"{label} · {title}",
                "kind": kind,
                "section": "Coverage by CDT Code",
                "portal": ("codefield", portal_field, code),
                "derived": True,
                "row_key": key,
                "aspect": suffix,
                "group": key,
                "group_label": label,
            })
            existing.add(aspect_key)

    return fields


def _age_from_dob(dob) -> int | None:
    """Patient age today, from the date of birth printed on the sheet."""
    normalized = _num_date(dob)
    if not normalized:
        return None
    import datetime
    try:
        born = datetime.datetime.strptime(normalized, "%m/%d/%Y").date()
    except ValueError:
        return None
    today = datetime.date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    return age if 0 <= age <= 130 else None


def _is_freq_not_available(value) -> bool:
    return bool(re.fullmatch(r"\s*(?:frequency\s+)?not\s+available\s*", str(value or ""), re.IGNORECASE))


def _is_active_plan(portal_norm: dict) -> bool:
    metlife = portal_norm.get("metlife_data") or {}
    patient = metlife.get("patient") or {}
    eligibility = str(patient.get("eligibility") or "").strip().casefold()
    if eligibility in {"yes", "active", "eligible"}:
        return True
    plan_details = metlife.get("plan_details") or {}
    return _num_date(plan_details.get("end_date")) == "12/31/9999"


def _says_not_on_website(value) -> bool:
    """A sheet or portal answer that says the information is not online."""
    return bool(re.fullmatch(r"\s*not\s+available\s+(?:in|on)"
                             r"(?:\s+(?:(?:the\s+)?(?:web|website|portal)|the))?\s*",
                             str(value or ""), re.IGNORECASE))


def compare_sabrina_to_portal(sabrina_parsed: dict, portal_raw: dict) -> dict:
    """
    Audit a parsed Sabrina PDF against the insurance portal export.

    Returns a UI-ready payload: per-section rows, a mismatches-only list, and
    counts. Every row carries both raw values so a reviewer can see exactly
    what each system says.
    """
    sab_fields = sabrina_parsed.get("fields", {})
    bd = _portal_breakdown(portal_raw)
    # Derived readers work off the translated export, not the raw one.
    portal_norm = _portal_normalized(portal_raw)

    nj_meta = _nj_meta(portal_norm)
    requested = _nj_requested_codes(portal_norm)
    unread = _nj_unread_codes(portal_norm)

    # Some portal rules are stated per age band ("… TO AGE 19, … FOR ADULTS"),
    # so the patient's age decides which one governs. Taken as of today, which
    # is right to within a day or two of the appointment.
    ctx = {"age": _age_from_dob(sab_fields.get("patient_dob"))}

    sections: dict[str, list] = {}
    rows: list[dict] = []

    for field in _fields_for_sabrina_pdf(sabrina_parsed):
        key = field["key"]
        # These Sabrina-only details are intentionally excluded from the
        # comparison; other fields without a portal equivalent remain visible.
        if field.get("omit_from_audit"):
            continue
        # A CDT percentage row anchors its code's group.
        if field["section"] == "Coverage by CDT Code" and not field.get("derived"):
            field.setdefault("group", key)
            field.setdefault("group_label", field["label"])
            field.setdefault("aspect", "pct")
        sab_raw = sab_fields.get(key)
        # Benefit Details is the canonical source for procedure percentages.
        # The same CDT label can appear in the page-1 coverage summary with a
        # different display token such as "Optional"; never let that summary
        # override the six-column Benefit Details row.
        if (
            field.get("section") == "Coverage by CDT Code"
            and field.get("aspect") == "pct"
        ):
            benefit_row = (sabrina_parsed.get("benefit_rows") or {}).get(key)
            if isinstance(benefit_row, dict) and benefit_row.get("percentage") is not None:
                sab_raw = benefit_row.get("percentage")
        # Keep every comparison field visible even when either side is blank;
        # the status below distinguishes missing, unstated, and unavailable values.
        sab_blank = _blank_for(field["kind"], sab_raw)
        por_raw = _portal_value(field, bd, portal_norm, sab_raw)

        if key == "eligibility_term_date" and _is_active_plan(portal_norm):
            continue

        por_blank = _blank_for(field["kind"], por_raw)

        # The portal shows a dash (or nothing) in History where a procedure was
        # never performed — the same statement the sheet writes as "NH". When
        # the sheet says NH and the portal cell is empty, read the portal as NH
        # so the pair is compared as a match instead of "not comparable".
        if (
            field["kind"] == "history"
            and por_blank
            and not sab_blank
            and _num_history(sab_raw) == "NONE"
        ):
            por_raw = "NH"
            por_blank = False
        note = ""

        if sab_blank and por_blank:
            status = STATUS_NOT_STATED
        elif por_blank:
            # The portal never stated it → cannot be called a mismatch.
            status = STATUS_NOT_IN_PORTAL
            note = ("no equivalent field in the portal export"
                    if field.get("portal") is None
                    else "portal did not state this value")
        elif sab_blank and _blank_means_no_limit(field["kind"], por_raw):
            status = STATUS_MATCH
            note = "blank on the sheet and no limit on the portal — same thing"
        elif sab_blank:
            status = STATUS_MISSING_IN_SABRINA
            note = "blank on the Sabrina sheet"
        elif field.get("uncomparable"):
            status = STATUS_NOT_COMPARABLE
            note = field["uncomparable"]
        else:
            if field["kind"] == "frequency" and (
                    _is_freq_not_available(sab_raw) or _is_freq_not_available(por_raw)):
                equal, cmp_note = _is_freq_not_available(sab_raw) and _is_freq_not_available(por_raw), ""
            elif (field["kind"] == "text"
                  and _says_not_on_website(sab_raw)
                  and _says_not_on_website(por_raw)):
                equal, cmp_note = True, ""
            elif field["kind"] == "agelimit" and str(por_raw).strip().casefold() == "not covered":
                equal, cmp_note = _nj_not_covered_age_agrees(sab_raw)
            elif (
                field["kind"] == "yesno"
                and _says_not_on_website(sab_raw)
                and _num_yesno(por_raw) is not None
            ):
                # The sheet says the website does not state this, yet the portal
                # does: the sheet's answer is wrong.
                equal, cmp_note = False, "the sheet says this is not available on the website, but the portal states it"
            else:
                equal, cmp_note = _compare(field["kind"], sab_raw, por_raw, ctx)
            note = cmp_note
            if equal is None:
                status = STATUS_NOT_COMPARABLE
                note = note or "values are not in a comparable form"
            else:
                status = STATUS_MATCH if equal else STATUS_MISMATCH

        # The extension asks the portal about a fixed list of CDT codes. A row
        # whose code the portal answered with nothing to read is data that was
        # never retrieved, not a benefit mismatch; one whose code was never
        # asked is only a gap in the extension's list.
        code = None
        if field.get("section") == "Coverage by CDT Code":
            code = _nj_row_code(field, bd.get("procs") or {})
            if code and requested and code in unread:
                status = STATUS_NOT_COMPARABLE
                note = f"the NJ portal returned no benefit for {code}; nothing to compare."
            elif (code and requested and code not in requested
                  and status == STATUS_NOT_IN_PORTAL):
                note = f"{code} is not in the extension's NJ code list, so it was never looked up."

        row = {
            "key": key,
            "label": field["label"],
            "section": field["section"],
            "kind": field["kind"],
            # Set for the CDT rows so the UI can show one line per code with a
            # cell per column instead of four separate rows.
            "group": field.get("group"),
            "group_label": field.get("group_label"),
            "aspect": field.get("aspect"),
            "sabrina": None if sab_blank else str(sab_raw).strip(),
            "portal": None if por_blank else str(por_raw).strip(),
            "status": status,
            "critical": key in _CRITICAL_KEYS,
            "note": note,
        }
        if code:
            proc = (bd.get("procs") or {}).get(code) or {}
            row["source_trace"] = {
                "cdt_code": code,
                "percentage": proc.get("benefit_level"),
                "raw_limitation": proc.get("limitation") or proc.get("limitations"),
                "derived_frequency": proc.get("frequency_limit"),
                "age_limit": proc.get("age_limit"),
                "history": proc.get("late_date_of_service"),
                "retrieval_status": ("READ" if proc
                                     else "NO_BENEFIT_RETURNED" if code in unread
                                     else "NOT_REQUESTED" if requested and code not in requested
                                     else None),
            }
        rows.append(row)
        sections.setdefault(field["section"], []).append(row)

    def _count(*statuses) -> int:
        return sum(1 for r in rows if r["status"] in statuses)

    mismatches = [r for r in rows if r["status"] == STATUS_MISMATCH]
    # Critical disagreements first, then sheet order.
    mismatches.sort(key=lambda r: (not r["critical"], rows.index(r)))

    matched = _count(STATUS_MATCH)
    compared = matched + len(mismatches)

    return {
        "source": "sabrina",
        "patient": {
            "name": sab_fields.get("patient_name"),
            "dob": sab_fields.get("patient_dob"),
            "member_id": sab_fields.get("member_id"),
            "insurance": sab_fields.get("ins_name"),
        },
        "portal_insurer": bd.get("source_insurer") or "Delta Dental NJ",
        "summary": {
            "total_fields": len(rows),
            "compared": compared,
            "matches": matched,
            "mismatches": len(mismatches),
            "critical_mismatches": sum(1 for r in mismatches if r["critical"]),
            "not_in_portal": _count(STATUS_NOT_IN_PORTAL),
            "missing_in_sabrina": _count(STATUS_MISSING_IN_SABRINA),
            "not_stated": _count(STATUS_NOT_STATED),
            "not_comparable": _count(STATUS_NOT_COMPARABLE),
            "match_rate": round(matched / compared * 100, 1) if compared else 0.0,
        },
        "mismatches": mismatches,
        "sections": [{"section": name, "rows": rws} for name, rws in sections.items()],
        "diagnostics": {
            "labels_not_found": sabrina_parsed.get("labels_not_found", []),
            "marker_count": sabrina_parsed.get("marker_count"),
            "pdf_line_count": sabrina_parsed.get("line_count"),
            "nj": {
                "requested_codes": sorted(requested),
                "codes_without_benefit": sorted(unread),
                "scraped_on": nj_meta.get("scraped_on"),
                "benefit_period_start": nj_meta.get("benefit_period_start"),
                "claim_submit_time_limit_days": nj_meta.get("claim_submit_time_limit_days"),
            } if portal_norm.get("_nj") else None,
        },
    }


async def audit_sabrina_pdf(pdf_bytes: bytes, portal_raw: dict) -> dict:
    """
    Full path: Sabrina PDF bytes + portal export → comparison payload.

    Raises ValueError (→ HTTP 422) when the upload is not a Sabrina breakdown,
    so the caller can tell the user they picked the wrong file.
    """
    parsed = parse_sabrina_pdf(pdf_bytes)

    if parsed["marker_count"] < _MIN_MARKERS:
        raise ValueError(
            "This PDF doesn't look like a Sabrina patient breakdown "
            f"(matched only {parsed['marker_count']} of the expected field "
            "labels). Upload the breakdown PDF downloaded from Sabrina, or use "
            "the Denticon JSON export instead."
        )

    if not portal_raw:
        raise ValueError("Upload the insurance portal export (JSON or PDF) to compare against.")

    return compare_sabrina_to_portal(parsed, portal_raw)