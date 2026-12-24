"""
United Concordia's part of the Sabrina Fill Form prefill.

sabrina/chord/prefill.py does the common work (the audit's readers,
the grid, formats) and calls these for what only UCCI's export can answer.
Change UCCI here; other carriers have their own carriers/<carrier>/prefill.py.

Plan Type and INS Fee Schedule are left to the user (team rule, 11/30).
"""

from __future__ import annotations

import re


def _export_and_meta(*sources) -> tuple[dict, dict]:
    """(the UCCI export, the translation's _ucci_meta), from whichever source has them."""
    from .rules import _ucci_export, _ucci_meta

    export, meta = {}, {}
    for source in sources:
        export = export or _ucci_export(source) or {}
        meta = meta or _ucci_meta(source)
    return export, meta


def scrape_network(portal_raw: dict) -> str | None:
    """
    IN OR OON from the network badge beside "Your Network": the green check
    "In-Network Dentist" is In, the grey "Out-of-Network Dentist" is Out
    (`patient_info.network_status`, read by content_ucci.js).

    UCCI shows the benefits of one network only, the one of the dentist the
    session is logged in as, so the scrape holds that network and the form
    no longer asks for IN OR OON first (team rule, 11/30). A scrape without
    the badge (older extension) returns None, and the user picks as before.
    """
    export, meta = _export_and_meta(portal_raw)
    status = (export.get("patient_info") or {}).get("network_status") or meta.get("network_status")
    status = str(status or "").strip().lower()
    return {"in": "In", "out": "Out"}.get(status)


def form_frequency(value) -> str | None:
    """
    "Frequency not available" stays as it is on the form (BPO QA 12/04: UCCI
    shows no frequency for D9110, D4346, D2980, D0140, and the form has its
    own option for that). The shared reading turns it into "No Frequency",
    which is for "No Frequency Limitation". Anything else: the shared reading.
    """
    if str(value or "").strip().lower() == "frequency not available":
        return "Frequency not available"
    return None


# Patient Relationship ("SELF", "SPOUSE", "CHILD", "HANDICAPPED", "STUDENT")
# → the form's Relation to Insured.
_RELATION = (
    (r"self|subscriber|member|employee", "Self"),
    (r"spouse|domestic\s+partner|husband|wife", "Spouse"),
    (r"child|son|daughter|dependent|student|handicap", "Dependent"),
)


def _first(table, text):
    return next((value for pattern, value in table if re.search(pattern, text, re.IGNORECASE)), None)


def _benefit_period(export: dict) -> str | None:
    """
    Calendar / Fiscal from the Deductibles and Maximums table: "Per Calendar
    Year" is Calendar; "Per Contract Year 03/01 - 02/28", a plan or benefit
    year, is Fiscal. A plan with only "None" there falls back to the sidebar's
    benefit period: 01/01 - 12/31 is Calendar, any other span Fiscal.
    """
    text = " ".join(str(row.get("coverage") or "") for row in export.get("deductibles_and_maximums") or []
                    if isinstance(row, dict)).lower()
    if "calendar year" in text:
        return "Calendar"
    if re.search(r"contract\s+year|plan\s+year|benefit\s+year|fiscal", text):
        return "Fiscal"
    for block in export.get("financial_accumulators") or []:
        for entry in (block or {}).get("entries") or []:
            start = str((entry or {}).get("period_start") or "")
            end = str((entry or {}).get("period_end") or "")
            if start[:5] and end[:5]:
                return "Calendar" if (start[:5], end[:5]) == ("01/01", "12/31") else "Fiscal"
    return None


def _ortho_max_covered(export: dict) -> str | None:
    """
    Ortho Maximum Covered from the "Individual Maximum … ~ Ortho Related" row:
    "$1,000 Per Lifetime" is Lifetime, a per-year maximum Yearly.
    """
    for row in export.get("deductibles_and_maximums") or []:
        if not isinstance(row, dict):
            continue
        coverage = str(row.get("coverage") or "").lower()
        if "maximum" not in str(row.get("benefit") or "").lower() or "ortho" not in coverage:
            continue
        if "lifetime" in coverage:
            return "Lifetime"
        if re.search(r"calendar\s+year|contract\s+year|plan\s+year|benefit\s+year|per\s+year", coverage):
            return "Yearly"
    return None


def form_only(view: dict, values: dict) -> list[dict]:
    """Relation to Insured, Calendar/Fiscal Year, Ortho Maximum Covered, Ortho Payment Timing."""
    export, meta = _export_and_meta(values.get("_raw"), view)
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient's Relationship.
    relation = _first(_RELATION, str((export.get("patient_info") or {}).get("relationship") or ""))
    add("demographic.relationToInsured", relation, "appointment",
        "patient_info.relationship", "Relation to Insured")

    add("insuranceDetails.calendarorfiscal", _benefit_period(export), "plan",
        "deductibles_and_maximums", "Calendar/Fiscal Year")

    # Ortho only when the plan has it: an ortho maximum on the plan counts even
    # when D8080 reads Covered No for a patient past the ortho age (11/05).
    if meta.get("ortho_covered") != "No":
        add("benefitsInfo.orthoMaximumCovered", _ortho_max_covered(export), "appointment",
            "deductibles_and_maximums", "Ortho Maximum Covered")
        # Ortho Payment Timing — a question row in the benefits grid, from D8080's
        # Reimbursement Method ("Lump Sum" → One Time, "Quarterly Payments" → Quarterly).
        timing = meta.get("ortho_payment_timing")
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "procedures.D8080.policy_details", "label": "Ortho Payment Timing"})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/23 — YES/NO ROWS FROM WHAT THE WEBSITE STATES
# ══════════════════════════════════════════════════════════════════════════════
# User 12/23: Chord's Yes/No rows fill from what the website states (as Pearl
# Street's 12/22 rule). The engine reads most rows itself
# (prefill._website_answers); this carrier's own field names for the rest.

FORM_ONLY_SPEC = [
    {"key": "q_alt_d2391", "label": "D2391 · alternate benefit", "kind": "text",
     "section": "Coverage by CDT Code", "portal": ("codefield", "_ucci_limitations", "D2391")},
]
