"""
United Concordia's part of the Sabrina Fill Form prefill.

sabrina/eastern/prefill.py does the common work (the audit's readers,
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
    out += _fill_report_1217(export)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  EASTERN UCCI FILL REPORT (12/17, zip of 12/22)
# ══════════════════════════════════════════════════════════════════════════════

_ORTHO_CODES = ("D8080", "D8090", "D8010", "D8070")
# "Dependent ~ Age 19 And Older ~ Ortho Related": ortho stops for dependents at 19
# and is for dependents only.
_DEPENDENTS_ONLY_RE = re.compile(r"^\s*dependent\b.*\bage\s+\d+\s+and\s+older\b.*ortho", re.IGNORECASE)


def _lines(record) -> list[str]:
    details = (record or {}).get("details") or {}
    lines = details.get("limitations") or []
    return [str(x) for x in ([lines] if isinstance(lines, str) else lines) if x]


def _fill_report_1217(export: dict) -> list[dict]:
    """
    Eastern's UCCI fill report (Kaitlin Lauer, 12/17):
      * EXPIRATION DATE: the end date of the patient's coverage_effective
        ("08/11/2024 - 01/01/2027" → 01/01/2027). An open coverage ("- Present")
        has none.
      * Pre-Molars Covered?: D1351's limitation ("Under 19 Years Of Age ~
        Permanent Molars" → No; bicuspids / premolars → Yes).
      * Subscriber Age Limit?: 0 when the ortho codes are for dependents only
        ("Dependent ~ Age 19 And Older ~ Ortho Related"): the subscriber has no
        ortho (Eastern's not-covered age).
    """
    from ...prefill import FORM_QUESTIONS, premolar_answer

    out = []
    procedures = export.get("procedures") or {}
    if not isinstance(procedures, dict):
        procedures = {}

    dates = re.findall(r"\d{2}/\d{2}/\d{4}", str((export.get("patient_info") or {}).get("coverage_effective") or ""))
    if len(dates) == 2:
        out.append({"name": "benefitsInfo.expirationDate", "value": dates[1], "level": "appointment",
                    "source": "patient_info.coverage_effective", "label": "Expiration Date"})

    sealant = procedures.get("D1351")
    if isinstance(sealant, dict) and not sealant.get("error"):
        answer = premolar_answer(" ".join(_lines(sealant)), None)
        if answer:
            name, label = FORM_QUESTIONS["pre_molars_covered"]
            out.append({"question": name, "value": answer, "level": "plan",
                        "source": "procedures.D1351.limitations", "label": label})

    ortho = [procedures.get(code) for code in _ORTHO_CODES if isinstance(procedures.get(code), dict)]
    if ortho and any(_DEPENDENTS_ONLY_RE.search(line) for rec in ortho for line in _lines(rec)):
        out.append({"code": "BOT-CDQ-004", "column": "ageLimit", "value": "0", "level": "plan",
                    "source": "ortho codes: dependents only", "label": "Subscriber Age Limit?"})
    return out
