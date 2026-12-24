"""
United Concordia's part of the Sabrina Fill Form prefill.

sabrina/pearl_street/prefill.py does the common work (the audit's readers,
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
    out += _fill_report_1216(view, export, meta, values)
    out += _website_questions_1222(view, export)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/16 FILL REPORT
# ══════════════════════════════════════════════════════════════════════════════

def _age_excluded_cells(view: dict) -> list[dict]:
    """
    A code UCCI prints as Covered No, "No Coverage Due to Age Limitation",
    0% (the patient is past the code's age band): Percentage 0, as the page
    shows (fill report, 12/16: D4346, D1351, D1354, D1510, D2991, D2930 /
    D2931 "-> 0"; D8080 is the ortho Coverage "-> 0"), and "Frequency not
    available" where no limitation states one (D1510). This client's team
    reads the page's 0 (Smile's BPO, 11/25, leaves it blank: Smile's rule).
    Only on this form's rows, its paired rows included.
    """
    from ... import prefill as engine

    pair_codes = {c for _row, codes, _cols in getattr(engine, "_PAIR_ROWS", ()) for c in codes}

    def has(code, column):
        return code in pair_codes or column in (engine.FORM_GRID.get(code) or ("", set()))[1]

    out = []
    for proc in (view.get("benefit_coverage") or {}).get("procedures") or []:
        if not (isinstance(proc, dict) and proc.get("_ucci_age_excluded")):
            continue
        code = str(proc.get("procedure_code") or "").upper()
        target = "Coverage" if code == "D8080" else code
        source = f"procedures.{code} (No Coverage Due to Age Limitation, 0%)"
        if not str(proc.get("benefit_level") or "").strip() and has(target, "percentage"):
            out.append({"code": target, "column": "percentage", "value": "0", "level": "plan",
                        "source": source, "label": f"{target} · Percentage"})
        if target != "Coverage" and not str(proc.get("frequency_limit") or "").strip() and has(code, "frequency"):
            out.append({"code": code, "column": "frequency", "value": "Frequency not available", "level": "plan",
                        "source": source, "label": f"{code} · Frequency"})
    return out


def _subscriber_ortho_age(export: dict) -> str | None:
    """
    Subscriber Age Limit? from D8080's "Canceled Enrollment Benefits Cease ~
    Ortho Related" row that takes in subscribers: "All Members To Any Age" →
    99 (NAL), "Student, Spouse, Selected Reserve & Irr Service Members ~ Age 23
    And Older" → 23 (fill report, 12/16; the row the Dependent Age Limit
    reads, team rule 11/17). A plan with only a "Dependent ~" row says nothing
    of subscribers.
    """
    record = (export.get("procedures") or {}).get("D8080") or {}
    for row in record.get("policy_details") or []:
        if not isinstance(row, dict):
            continue
        kind, desc = str(row.get("type") or "").lower(), str(row.get("description") or "")
        low = desc.lower()
        if "canceled enrollment" not in kind or "ortho" not in low:
            continue
        if not re.search(r"\ball\s+members\b|\bspouse\b|service\s+members?\b|\bsubscriber", low):
            continue
        m = re.search(r"age\s+(\d{1,3})\s+and\s+older", low)
        if m:
            return m.group(1)
        if re.search(r"to\s+any\s+age", low):
            return "99"
    return None


def _initial_pay_percent(export: dict) -> str | None:
    """D8080's Reimbursement Method "25% Initial Pay ~ Quarterly Payments …" → 25."""
    record = (export.get("procedures") or {}).get("D8080") or {}
    for row in record.get("policy_details") or []:
        if not isinstance(row, dict) or "reimbursement method" not in str(row.get("type") or "").lower():
            continue
        m = re.search(r"(\d+(?:\.\d+)?)\s*%\s*initial\s+pay", str(row.get("description") or ""), re.IGNORECASE)
        if m:
            return f"{float(m.group(1)):g}"
    return None


def _fill_report_1216(view: dict, export: dict, meta: dict, values: dict) -> list[dict]:
    """
    Fields Pearl Street's 12/16 UCCI fill report found blank although the
    export states them: age-excluded codes' 0 and Subscriber Age Limit.
    """
    from ...prefill import subscriber_age_cell

    out = _age_excluded_cells(view)
    if meta.get("ortho_covered") != "No":
        age = _subscriber_ortho_age(export)
        if age:
            out += subscriber_age_cell(age, "procedures.D8080.policy_details (Canceled Enrollment)")
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/22 — YES/NO ROWS FROM WHAT THE WEBSITE STATES
# ══════════════════════════════════════════════════════════════════════════════
# User 12/22: "fill what the website states for every Pearl carrier". The
# engine reads most rows itself (prefill._website_answers); this carrier's own
# field names / readings for the rest. Items go out under the engine's
# WEBSITE_QUESTIONS keys.

# UCCI prints a code's alternate benefit and deductible in fields of its own.
FORM_ONLY_SPEC = [
    *[{"key": f"q_alt_{code.lower()}", "label": f"{code} · alternate benefit", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "_ucci_limitations", code)}
      for code in ("D2620", "D2630", "D2642", "D2643", "D2740")],
    {"key": "q_d0210_ded", "label": "D0210 · deductible", "kind": "text", "section": "Coverage by CDT Code",
     "portal": ("codefield", "_ucci_applies_to_deductible", "D0210")},
    {"key": "q_lim_d1351", "label": "D1351 · limitation", "kind": "text", "section": "Coverage by CDT Code",
     "portal": ("codefield", "_ucci_limitations", "D1351")},
]

# A frequency the code's limitations state ("2X12Months"), not NOT COVERED or
# "Frequency not available" (Riccobene's UCCI reading, 12/16).
_Q_STATED_FREQUENCY = re.compile(r"^\d+X\d*\s*[A-Za-z]+$")


def _q_procedures(view: dict) -> dict:
    rows = ((view or {}).get("benefit_coverage") or {}).get("procedures") or []
    return {str(p.get("procedure_code") or "").upper(): p for p in rows if isinstance(p, dict)}


def _q_shares(proc: dict | None, codes: tuple[str, ...]) -> str | None:
    """Yes when the code's frequency group (the related procedures UCCI lists
    under its limitation) holds any of `codes`, No when it leaves them out;
    None when the code states no frequency (Riccobene, 12/16)."""
    if not proc or not _Q_STATED_FREQUENCY.match(str(proc.get("frequency_limit") or "").strip()):
        return None
    group = {str(c).upper() for c in proc.get("_ucci_history_codes") or []}
    return "Yes" if group & set(codes) else "No"


def _website_questions_1222(view: dict, export: dict) -> list[dict]:
    """
    D0150 / D0120 share frequency?, … with D0140?, D4910_Shared_Freq_Prophy
    ("In Addition To Routine Prophylaxis" → No; "In Combination With Routine
    Cleanings" → Yes; else D4910's group), and Does the Birthday rule apply?
    ("COB Benefit Order ~ Birthday Rule ~ Will Apply" → Yes).
    """
    procs = _q_procedures(view)
    out = []

    def question(key, value, source):
        if value in ("Yes", "No"):
            out.append({"question": key, "value": value, "level": "plan", "source": source})

    question("exam_share", _q_shares(procs.get("D0120"), ("D0150",)) or _q_shares(procs.get("D0150"), ("D0120",)),
             "D0120 / D0150 related procedures")
    question("exam_d0140_share", _q_shares(procs.get("D0140"), ("D0120", "D0150")), "D0140 related procedures")
    perio = procs.get("D4910")
    lines = " ".join(str(line) for line in (perio or {}).get("_ucci_limitations") or [])
    prophy = ("No" if perio and re.search(r"in\s+addition\s+to\s+routine\s+prophylaxis", lines, re.I)
              else "Yes" if perio and re.search(r"in\s+combination\s+with\s+routine\s+cleanings", lines, re.I)
              else _q_shares(perio, ("D1110", "D1120")))
    if prophy:
        out.append({"code": "Sabrina007", "column": "covered", "value": prophy, "level": "plan",
                    "source": "D4910 related procedures", "label": "D4910_Shared_Freq_Prophy"})
    for line in (export or {}).get("coordination_and_other_benefits") or []:
        m = re.search(r"benefit\s+order\W+birthday\s+rule\W+will\s+(not\s+)?apply", str(line), re.I)
        if m:
            question("birthday_rule", "No" if m.group(1) else "Yes", "coordination_and_other_benefits")
            break
    return out
