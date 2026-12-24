"""
United Concordia's part of the Sabrina Fill Form prefill.

sabrina/riccobene/prefill.py does the common work (the audit's readers,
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
    out += _fill_report_1216(view, values, export)
    return out


# ── Riccobene UCCI fill report, 12/16 (member 02042572) ──────────────────────
# Portal readings from Jefferson's UCCI reader (12/15). UCCI lists, under each
# limitation, the related procedures that limit applies to; the group of the
# limitation a code's frequency comes from is the codes sharing it (the same
# group decides the code's History, team rule 11/05).

# A frequency the code's limitations state ("2X12Months", "1X60Months"), not
# NOT COVERED or "Frequency not available".
_STATED_FREQUENCY = re.compile(r"^\d+X\d*\s*[A-Za-z]+$")


def _procedures(view: dict) -> dict:
    """The translation's procedure records by code (portals/ucci.py)."""
    rows = ((view or {}).get("benefit_coverage") or {}).get("procedures") or []
    return {str(p.get("procedure_code") or "").upper(): p for p in rows if isinstance(p, dict)}


def _shares(proc: dict | None, codes: tuple[str, ...]) -> str | None:
    """
    Yes when the code's own frequency group holds any of `codes`, No when the
    group leaves them out. None when the code states no frequency.
    """
    if not proc or not _STATED_FREQUENCY.match(str(proc.get("frequency_limit") or "").strip()):
        return None
    group = {str(c).upper() for c in proc.get("_ucci_history_codes") or []}
    return "Yes" if group & set(codes) else "No"


def _plan_start_day(export: dict) -> str | None:
    """
    The benefit period's first day: an accumulator's period start
    ("01/01/2026 - 12/31/2026" → 1), else "Per Calendar Year" → 1.
    """
    for block in export.get("financial_accumulators") or []:
        for entry in (block or {}).get("entries") or []:
            m = re.match(r"\s*(\d{1,2})/(\d{1,2})/\d{4}", str((entry or {}).get("period_start") or ""))
            if m:
                return str(int(m.group(2)))
    text = " ".join(str(row.get("coverage") or "") for row in export.get("deductibles_and_maximums") or []
                    if isinstance(row, dict))
    return "1" if re.search(r"calendar\s+year", text, re.IGNORECASE) else None


def _fill_report_1216(view: dict, values: dict, export: dict) -> list[dict]:
    """
    Blank on the 12/16 fill report although UCCI states them (on a complete
    scrape; that one's lookups stopped at a session redirect):

      * Day: the benefit period's first day.
      * Pre-Molars Covered?: D1351's tooth clause. "Permanent Molars" → No;
        premolars or bicuspids named → Yes. Read for a patient past the
        sealant age too: the clause is the plan's.
      * D0140/D0160 share frequency?: Yes when D0140's group holds D0160, No
        when it doesn't.
      * D0210/D0330 shared frequency?: Yes when D0210's group holds D0330.
      * D4910/D1110 share frequency?: No for "In Addition To Routine
        Prophylaxis"; otherwise Yes when D4910's group holds D1110 / D1120.
    """
    from ...prefill import FORM_QUESTIONS

    out = []
    day = _plan_start_day(export)
    if day:
        out.append({"name": "insuranceDetails.planDay", "value": day, "level": "plan",
                    "source": "financial_accumulators period_start", "label": "Day"})

    def question(key, value, source):
        if value and key not in values:
            name, label = FORM_QUESTIONS[key]
            out.append({"question": name, "value": value, "level": "plan", "source": source, "label": label})

    procs = _procedures(view)
    sealant = procs.get("D1351")
    if sealant and (sealant.get("_ucci_age_excluded")
                    or _STATED_FREQUENCY.match(str(sealant.get("frequency_limit") or "").strip())):
        clause = " ".join(str(line) for line in sealant.get("_ucci_limitations") or [])
        if re.search(r"pre-?\s*molars?|bicuspids?", clause, re.I):
            question("pre_molars_covered", "Yes", "D1351 limitations")
        elif re.search(r"\bmolars?\b", clause, re.I):
            question("pre_molars_covered", "No", "D1351 limitations")

    question("d0140_d0160_share_freq", _shares(procs.get("D0140"), ("D0160",)), "D0140 related procedures")
    question("d0210_d0330_share_freq", _shares(procs.get("D0210"), ("D0330",)), "D0210 related procedures")

    perio = procs.get("D4910")
    lines = " ".join(str(line) for line in (perio or {}).get("_ucci_limitations") or [])
    prophy = ("No" if perio and re.search(r"in\s+addition\s+to\s+routine\s+prophylaxis", lines, re.I)
              else _shares(perio, ("D1110", "D1120")))
    question("d4910_d1110_share_freq", prophy, "D4910 related procedures")
    return out