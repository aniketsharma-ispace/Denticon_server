"""
The audit itself, for a Delta Dental of Missouri portal export.

Parse the sheet, read the portal, compare field by field, and return a
UI-ready result: per-section rows carrying both sides' raw values, a
mismatches-only list, and the counts.
"""

from __future__ import annotations

import re

from .spec import _CRITICAL_KEYS
from .vocabulary import _blank_for, _blank_means_no_limit, _num_date
from .parser import _MIN_MARKERS, parse_sabrina_pdf
from .spec import _SPEC
from .compare import _compare
from .portal import (_breakdown_for_sheet, _portal_breakdown, _portal_for_sheet,
                     _portal_normalized, _portal_value)
from .rules import (_MO_NETWORK_NAMES, _mo_identity_gate, _mo_in_network_conflict,
                    _mo_history_skipped, _mo_relationship_agrees, _mo_wrapped_history)


# ══════════════════════════════════════════════════════════════════════════════
#  PUBLIC ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

STATUS_MATCH = "match"


STATUS_MISMATCH = "mismatch"


STATUS_NOT_IN_PORTAL = "not_in_portal"


STATUS_MISSING_IN_SABRINA = "missing_in_sabrina"


STATUS_NOT_STATED = "not_stated"


STATUS_NOT_COMPARABLE = "not_comparable"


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


# Amounts the portal keeps moving as claims are paid.
_PAID_TO_DATE_KEYS = {"yearly_max_paid", "indiv_ded_paid", "family_ded_paid",
                      "ortho_max_paid", "ortho_ded_paid"}


def _sheet_as_of(verified_on, appointment_on) -> str | None:
    """
    The day the sheet describes, as MM/DD/YYYY [11/10 + 11/11, team rule].

    Its Verification Date, or the day before its Appointment Date when the
    visit came first or on the same day. A portal service on the appointment
    day is the visit itself, not history the sheet could have recorded
    (Rylann Chandler: verified and seen 11/05; NeShawn Austin: seen 11/06,
    sheet re-verified 11/09; Gaye Stewart-Tooson: verified and seen 11/03).
    """
    import datetime
    from .rules import _mo_date
    as_of = _mo_date(verified_on)
    visit = _mo_date(appointment_on)
    if visit:
        before_visit = visit - datetime.timedelta(days=1)
        if as_of is None or before_visit < as_of:
            as_of = before_visit
    return as_of.strftime("%m/%d/%Y") if as_of else None


# A 9-digit Member ID is an SSN, which Delta Dental of Missouri accepts as an ID
# but its portal never shows.
_SSN_SHAPED_RE = re.compile(r"\d{9}")


def _services_after(portal_norm, verified_on) -> list[str]:
    """Portal service dates later than the sheet's verification date, oldest first."""
    from .rules import _mo_date
    verified = _mo_date(verified_on)
    raw = (portal_norm or {}).get("_raw_export") if isinstance(portal_norm, dict) else None
    if not verified or not isinstance(raw, dict):
        return []
    later = {}
    for row in raw.get("patient_history") or []:
        if not isinstance(row, dict):
            continue
        when = _mo_date(row.get("date_of_service"))
        if when and when > verified:
            later[when] = str(row.get("date_of_service")).strip()
    return [later[d] for d in sorted(later)]


def _says_not_on_website(value) -> bool:
    """A sheet answer of "Not available in/on (the) web/website" or a clipped "Not available in"."""
    return bool(re.fullmatch(r"\s*not\s+available(?:\s+(?:in|on))?(?:\s+the)?(?:\s+(?:web\s*site|web|portal))?\s*",
                             str(value or ""), re.IGNORECASE))


def _team_rule_status(key, status, note, sab_raw, por_raw, sheet_ssn, verified_on, later_services,
                      relationship="", kind=""):
    """DD MO review rules [11/10, team rule] applied on top of the plain comparison."""
    import re
    from .vocabulary import _num_yesno

    # A Member ID that is the SSN on the sheet is accepted.
    if key == "member_id" and status == STATUS_MISMATCH and sheet_ssn:
        if re.sub(r"\D", "", str(sab_raw or "")) == sheet_ssn:
            return STATUS_MATCH, f"the sheet's Member ID is the SSN on file; portal ID {str(por_raw).strip()}"

    # Any other SSN-shaped Member ID (the subscriber's SSN on a dependent's
    # sheet — Anna Hayes, 11/11) cannot be checked: the portal shows no SSNs.
    if key == "member_id" and status == STATUS_MISMATCH:
        if _SSN_SHAPED_RE.fullmatch(re.sub(r"\D", "", str(sab_raw or ""))):
            return STATUS_NOT_COMPARABLE, (f"a 9-digit Member ID is an SSN, which the portal does not show; "
                                           f"portal ID {str(por_raw).strip()}")

    # The portal gives a dependent's subscriber no full date of birth, so the
    # team leaves it unchecked [11/11, team rule, Mahesh].
    if key == "subscriber_dob" and status == STATUS_NOT_IN_PORTAL and relationship not in ("", "self"):
        return STATUS_NOT_STATED, ("the portal does not give a dependent's subscriber a full date of birth; "
                                   "not checked (team rule)")

    # A sheet that calls a Yes/No question "not available" on the website
    # disagrees with a portal that answers it (ported from DD Toolkit, 11/11;
    # crowns since 11/10: the portal answers them from D2740's limitations,
    # none stated = No).
    if (kind == "yesno" and status == STATUS_NOT_COMPARABLE and _num_yesno(por_raw) is not None
            and (key == "porcelain_posterior_downgrade" or _says_not_on_website(sab_raw))):
        if key == "porcelain_posterior_downgrade":
            return STATUS_MISMATCH, "the portal answers this from D2740's limitations (none stated = No)"
        return STATUS_MISMATCH, "the sheet says this is not available on the website, but the portal states it"

    # Claims the portal paid after the sheet was verified move these amounts.
    if key in _PAID_TO_DATE_KEYS and status == STATUS_MISMATCH and later_services:
        shown = ", ".join(later_services[:4]) + ("…" if len(later_services) > 4 else "")
        return STATUS_NOT_COMPARABLE, (f"the portal has services dated after the sheet's as-of day "
                                       f"({verified_on}): {shown}; amounts have moved since")
    return status, note


def compare_sabrina_to_portal(sabrina_parsed: dict, portal_raw: dict) -> dict:
    """
    Audit a parsed Sabrina PDF against the insurance portal export.

    Returns a UI-ready payload: per-section rows, a mismatches-only list, and
    counts. Every row carries both raw values so a reviewer can see exactly
    what each system says.
    """
    sab_fields = sabrina_parsed.get("fields", {})
    # Pick what the sheet should be read against: the network its In Network
    # field names, and for an in-network office the one its fee schedule
    # names (Premier, or PPO for Premier Lite).
    portal_raw = _portal_for_sheet(portal_raw, sab_fields, sabrina_parsed.get("fee_schedule"))
    bd = _portal_breakdown(portal_raw)
    # Derived readers work off the translated export, not the raw one.
    portal_norm = _portal_normalized(portal_raw)
    # The sheet is held to the day it was verified [11/10, team rule].
    verified_on = _sheet_as_of(sabrina_parsed.get("verification_date"),
                               sabrina_parsed.get("appointment_date"))
    if verified_on and isinstance(portal_norm, dict) and isinstance(portal_norm.get("_mo_meta"), dict):
        portal_norm = {**portal_norm, "_mo_meta": {**portal_norm["_mo_meta"], "verified_on": verified_on}}
    later_services = _services_after(portal_norm, verified_on)
    sheet_ssn = sabrina_parsed.get("ssn")
    relationship = (str(((portal_norm.get("subscriber_info") or {}).get("relation")) or "").strip().lower()
                    if isinstance(portal_norm, dict) else "")
    bd = _breakdown_for_sheet(bd, portal_norm)
    # A History cell that wraps onto a second line is read in full.
    sab_fields = _mo_wrapped_history(sab_fields, sabrina_parsed.get("benefit_rows"), portal_norm)

    # Some portal rules are stated per age band ("… TO AGE 19, … FOR ADULTS"),
    # so the patient's age decides which one governs. Taken as of today, which
    # is right to within a day or two of the appointment.
    ctx = {"age": _age_from_dob(sab_fields.get("patient_dob"))}

    # Same member on both sides, or nothing is compared (ported from DD
    # Toolkit, 11/11).
    identity_ok, identity_issues = _mo_identity_gate(sabrina_parsed, portal_norm)

    sections: dict[str, list] = {}
    rows: list[dict] = []

    for field in _SPEC:
        key = field["key"]
        if field.get("omit_from_audit"):
            continue             # not printed on Plum's breakdown
        # A CDT percentage row anchors its code's group.
        if field["section"] == "Coverage by CDT Code" and not field.get("derived"):
            field.setdefault("group", key)
            field.setdefault("group_label", field["label"])
            field.setdefault("aspect", "pct")
        sab_raw = (sabrina_parsed.get(field["sheet_source"]) if field.get("sheet_source")
                   else sab_fields.get(key))
        por_raw = _portal_value(field, bd, portal_norm, sab_raw)
        # A sheet that contradicts itself (Premier fee schedule + Out, UCR + In):
        # its In Network answer is flagged against the network compared.
        in_network_conflict = (_mo_in_network_conflict(portal_raw, sab_raw)
                               if key == "in_network" else None)
        if in_network_conflict:
            por_raw = in_network_conflict[0]

        sab_blank = _blank_for(field["kind"], sab_raw)
        por_blank = _blank_for(field["kind"], por_raw)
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
            # The portal states a value the sheet left out: a mismatch, not a
            # separate "blank" category (agreed with the team, 2026-10-16).
            status = STATUS_MISMATCH
            note = "blank on the Sabrina sheet, but the portal states it"
        elif field.get("uncomparable"):
            status = STATUS_NOT_COMPARABLE
            note = field["uncomparable"]
        elif in_network_conflict:
            status, note = STATUS_MISMATCH, in_network_conflict[1]
        else:
            if key == "relationship":
                equal, cmp_note = _mo_relationship_agrees(sab_raw, por_raw)
            else:
                equal, cmp_note = _compare(field["kind"], sab_raw, por_raw, ctx)
            note = cmp_note
            if equal is None:
                status = STATUS_NOT_COMPARABLE
                note = note or "values are not in a comparable form"
            else:
                status = STATUS_MATCH if equal else STATUS_MISMATCH
            src = field.get("portal")
            if (status == STATUS_MATCH and field["kind"] == "history" and isinstance(src, tuple)
                    and src[:2] == ("codefield", "late_date_of_service")):
                skipped = _mo_history_skipped(sab_raw, por_raw, portal_norm, src[2:])
                if skipped:
                    status = STATUS_MISMATCH
                    note = f"the sheet leaves out the portal's {', '.join(skipped)}"

        status, note = _team_rule_status(key, status, note, sab_raw, por_raw,
                                         sheet_ssn, verified_on, later_services, relationship,
                                         field["kind"])
        if not identity_ok:
            # The safety gate applies to every row.
            status = STATUS_NOT_COMPARABLE
            note = "Identity validation failed: " + ", ".join(identity_issues)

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
        "portal_insurer": bd.get("source_insurer") or (portal_raw or {}).get("summary", {}).get("insurer") or "",
        "summary": {
            "total_fields": len(rows),
            "compared": compared,
            "matches": matched,
            "mismatches": len(mismatches),
            "critical_mismatches": sum(1 for r in mismatches if r["critical"]),
            "not_in_portal": _count(STATUS_NOT_IN_PORTAL),
            "missing_in_sabrina": _count(STATUS_MISSING_IN_SABRINA),
            "not_stated": _count(STATUS_NOT_STATED, STATUS_NOT_COMPARABLE),
            # The UI's "Not Comparable" tile reads this key.
            "not_comparable": _count(STATUS_NOT_COMPARABLE),
            "match_rate": round(matched / compared * 100, 1) if compared else 0.0,
        },
        "mismatches": mismatches,
        "sections": [{"section": name, "rows": rws} for name, rws in sections.items()],
        "diagnostics": {
            "labels_not_found": sabrina_parsed.get("labels_not_found", []),
            "marker_count": sabrina_parsed.get("marker_count"),
            "pdf_line_count": sabrina_parsed.get("line_count"),
            # Delta only: the provider network the per-code rows were read under.
            "portal_network": ((portal_raw or {}).get("tabs") or {}).get("benefits_search_network")
                              if isinstance((portal_raw or {}).get("tabs"), dict) else None,
            # Same member on both sides; the UI shows a blocked banner when not.
            "identity": {"valid": identity_ok, "issues": identity_issues},
            # The network whose percentages were compared, and what chose it.
            "benefit_network": _MO_NETWORK_NAMES.get((portal_raw or {}).get("_mo_network") or "ppo"),
            "benefit_network_reason": "; ".join(x for x in (
                (portal_raw or {}).get("_mo_network_reason"),
                (portal_raw or {}).get("_mo_network_conflict")) if x),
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