"""
MetLife's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work (the audit's readers,
the grid, formats) and calls these for what only MetLife's export can answer.
Change MetLife here; other carriers have their own carriers/<carrier>/prefill.py.

Written from the BPO team's QA of MetLife fills (AI Automation QA.xlsx, 11/25).
"""

from __future__ import annotations

import re

# "1 TIME IN 60 MONTHS", "2 TIMES IN 1 CALENDAR YEAR", "1 TIME IN 5 FISCAL YEARS"
_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\s*(?:times?)?\s*(?:in|per|every)\s*(\d*)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)
_COUNT_WORDS = {"once": 1, "one": 1, "twice": 2, "two": 2, "three": 3, "four": 4}


def form_frequency(value) -> str | None:
    """
    A grid Frequency in the unit MetLife states it in, as Sabrina writes it:
    "1 TIME IN 60 MONTHS" → "1X60Months", "2 TIMES IN 1 CALENDAR YEAR" →
    "2X1Year", "1 TIME IN 5 FISCAL YEARS" → "1X5Years".

    The shared reading turns 60 months into 1X5Year; the BPO team fills what
    the website says (QA 11/25: D0210, D0330, D1206, D1351, D2160, D4341, …).
    The panel still picks the years option when a form has no months one.
    None for Not Covered, No Limitations, Once per Lifetime and anything else,
    which the shared reading handles.
    """
    from .vocabulary import _select_frequency_clause
    clause = _select_frequency_clause(str(value or ""), None)[0]
    m = _LIMIT_RE.match(clause)
    if not m:
        return None
    count = int(m.group(1)) if m.group(1) else _COUNT_WORDS[m.group(2).lower()]
    span = int(m.group(3) or 1)
    unit = m.group(4).lower()
    if unit == "month" and span >= 999:
        return f"{count}XLifetime"
    return f"{count}X{span}{'Year' if unit == 'year' else 'Month'}{'s' if span != 1 else ''}"


# ══════════════════════════════════════════════════════════════════════════════
#  THE EXPORT AS THE FILL FORM READS IT (BPO, 11/30)
# ══════════════════════════════════════════════════════════════════════════════

# Plan Provisions › Cleanings and Periodontal Maintenance: "This plan combines
# the frequency limitation for cleanings and periodontal maintenance visits.
# The combined limit is 2" (also 4, and 0).
_COMBINES_RE = re.compile(r"\bcombines\s+the\s+frequency\s+limitation", re.IGNORECASE)


def _combines_cleaning_perio(portal_raw: dict) -> bool:
    ml = (portal_raw or {}).get("metlife_data") or {}
    return any(isinstance(p, dict)
               and "cleanings and periodontal maintenance" in str(p.get("rule", "")).lower()
               and _COMBINES_RE.search(str(p.get("value", "")))
               for p in ml.get("provisions") or [])


def prefill_export(portal_raw: dict) -> dict:
    """
    The export as the Fill Form reads it. The audit reads it as it arrives,
    by the team's rules (carriers/metlife/portal.py, _portal_for_sheet).

    · D1110 / D4910 History: when the plan combines the frequency limitation
      for cleanings and periodontal maintenance, each code's History is every
      date either carries, whatever combined limit is stated, "The combined
      limit is 0" included. BPO 11/30: D4910 shares frequency with D1110;
      D1110 11/19/26 and D4910 "—" must fill D4910 11/19/2026, which a fill
      of an existing plan had overwritten with NH. The audit shares them only
      above 0 (team rule, 11/20).
    · A code MetLife answers with "We cannot currently provide coverage
      information on the details shared." is left blank (BPO 11/30, D5899,
      the only code seen with it): its record is dropped, so the panel lists
      the row to check. The audit reads it as Not Covered (team rule, 11/10).
    """
    from .portal import _SHARED_HISTORY_CODES, _no_coverage_info, _shared_history
    bc = portal_raw.get("benefit_coverage") if isinstance(portal_raw, dict) else None
    procs = bc.get("procedures") if isinstance(bc, dict) else None
    if not isinstance(procs, list):
        return portal_raw
    kept = [p for p in procs if not _no_coverage_info(p)]
    # Jefferson (12/07): the Fill Form reads history as the audit does. Smile's
    # Fill-Form-only share (BPO 11/30, combined limit 0 included) is Smile's.
    shared = None
    if shared:
        kept = [dict(p, late_date_of_service=shared)
                if isinstance(p, dict) and str(p.get("procedure_code", "")).upper() in _SHARED_HISTORY_CODES
                else p for p in kept]
    if len(kept) == len(procs) and not shared:
        return portal_raw
    return dict(portal_raw, benefit_coverage=dict(bc, procedures=kept))


# Plan Overview › patient Relationship → the form's Relation to Insured.
_RELATION = (
    (r"subscriber|self|employee|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Dependent"),
)

# Plan Provisions › Ortho payment method ("Monthly Repetitive", "End of quarter")
# → the form's Ortho Payment Timing option. Semi-annual before annual.
_ORTHO_TIMING = (
    (r"month", "Monthly"),
    (r"quarter", "Quarterly"),
    (r"semi[\s-]?(?:annual|year)", "Semi Yearly"),
    (r"annual|year", "Yearly"),
    (r"one\s*time|lump", "One Time"),
)


def _first(table, text):
    return next((value for pattern, value in table if re.search(pattern, text, re.IGNORECASE)), None)


# An amount a Maximums & Deductibles card states ("$ 50.00 total"). The
# scraper's "0.0" stand-in for a plan with no Lifetime card is not one.
_CARD_AMOUNT_RE = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?")


def _card_has_amount(card) -> bool:
    return isinstance(card, dict) and any(
        _CARD_AMOUNT_RE.search(str(card.get(k) or "")) for k in ("total", "remaining", "used"))


def _no_annual_maximum(financials: dict) -> bool:
    """
    True when the plan has no annual maximum: the export has no Annual card
    amount (the scraper writes N/A when the page shows no Annual card), while
    another card on the same tab does state one, so the tab had loaded
    (scrapes 546 / 676, 12/01-02: deductible $50 and ortho $3,000, no annual
    maximum). When every card is N/A the tab was read before it loaded
    (extension 1.76's fix, 11/30), so nothing is said about the maximum.
    """
    if _card_has_amount(financials.get("annual_max")):
        return False
    return any(_card_has_amount(card) for key, card in financials.items() if key != "annual_max")


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year, Yearly Max 99999 when
    the plan has none, Ortho Maximum Covered, Ortho Payment Timing, and the
    four questions below (_jefferson_questions, 12/16).
    """
    from .portal import _ortho_is_covered
    from ...prefill import _money

    raw = values.get("_raw") or {}
    ml = raw.get("metlife_data") or raw
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient's Relationship ("Subscriber", "Spouse", …).
    relation = _first(_RELATION, str((ml.get("patient") or {}).get("relationship") or ""))
    add("demographic.relationToInsured", relation, "appointment",
        "patient.relationship", "Relation to Insured")

    # Plan Type — MetLife's PDP network (Preferred Dentist Program, "PDP PLUS")
    # is its PPO. Any other network is left to the user.
    network = str((ml.get("plan_details") or {}).get("network") or "")
    if re.search(r"\bPDP\b|\bPPO\b", network, re.IGNORECASE):
        add("insuranceDetails.planType", "PPO", "plan", "plan_details.network", "Plan Type")

    provisions = {str(p.get("rule") or "").strip().lower(): str(p.get("value") or "")
                  for p in (ml.get("provisions") or []) if isinstance(p, dict)}

    # Calendar / Fiscal — Plan Provisions › Benefit Period: "CALENDAR YEAR Start
    # Date: …" or "FISCAL YEAR Start Date: 07/01/2026 …".
    period = provisions.get("benefit period", "").lower()
    cal = ("Calendar" if "calendar" in period
           else "Fiscal" if re.search(r"fiscal|plan\s+year|benefit\s+year|contract\s+year", period)
           else None)
    add("insuranceDetails.calendarorfiscal", cal, "plan",
        "provisions.Benefit Period", "Calendar/Fiscal Year")

    # Yearly Max 99999 for a plan with no annual maximum (user, 12/02).
    # Jefferson (12/07): Smile's decision, not applied: Yearly Max stays blank.
    if False and "yearly_max" not in values and _no_annual_maximum(ml.get("financials") or {}):
        add("insuranceDetails.yearlyMaxAmount", "99999", "plan", "financials.annual_max", "Yearly Max($)")

    if _ortho_is_covered(raw) is True:
        # Ortho Maximum Covered — MetLife's orthodontic maximum is its Lifetime card.
        ortho_max = _money(values.get("ortho_max") or "")
        if ortho_max is not None and float(ortho_max) > 0:
            add("benefitsInfo.orthoMaximumCovered", "Lifetime", "appointment",
                "financials.ortho_lifetime", "Ortho Maximum Covered")
        # Ortho Payment Timing — a question row in the benefits grid.
        timing = _first(_ORTHO_TIMING, provisions.get("ortho payment method", ""))
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "provisions.Ortho payment method",
                        "label": "Ortho Payment Timing"})
    out += _jefferson_questions(raw, provisions)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  JEFFERSON'S QUESTIONS THE PORTAL ANSWERS (user, 12/16)
# ══════════════════════════════════════════════════════════════════════════════
#
# Four questions Jefferson's form asks that no MetLife fill answered, though
# the export states them on nearly every plan (255 stored MetLife scrapes):
#
#  · Pre-Molars Covered?: D1351's tooth clause. "PERMANENT MOLARS ONLY" and
#    "1 sealant per permanent 1st & 2nd non-restored molars" → No; "PERMANENT
#    MOLARS AND BICUSPIDS ONLY" → Yes. A D1351 with no tooth clause ("1 TIME
#    IN 60 MONTHS", Not Covered) answers nothing.
#  · Does it share Freq with Routine Exams? (D0140): D0140's footnote, "Problem
#    focused/limited oral exams share frequency with comprehensive oral
#    exams" → Yes, "… do not share …" → No.
#  · D4910_Shared_Freq_Prophy: Plan Provisions › Cleanings and Periodontal
#    Maintenance, "This plan combines the frequency limitation for cleanings
#    and periodontal maintenance visits. The combined limit is N": Yes above
#    0, No at 0 or when the plan doesn't combine them (the audit's rule, and
#    the one Jefferson's D1110 / D4910 History already follows).
#  · Adult Ortho Coverage, and the Subscriber Age Limit? row's Yes/No (as
#    Jefferson's DD MO reads them, 12/14): Plan Provisions › Maximum age for
#    orthodontics, "… Employee: Not Covered Spouse: Not Covered" → No,
#    "Employee: No age limit …" → Yes; orthodontics not covered → No. An age
#    stated for the employee ("Employee: 19, End Of Treatment", two scrapes)
#    is neither, and stays blank.

_PREMOLARS_RE = re.compile(r"pre-?\s*molars?|bicuspids?", re.IGNORECASE)
_MOLARS_RE = re.compile(r"\bmolars?\b", re.IGNORECASE)
_EXAMS_SHARE_RE = re.compile(r"limited\s+oral\s+exams?\s+(do\s+not\s+|does\s+not\s+)?share\s+frequency",
                             re.IGNORECASE)
_NOT_COMBINED_RE = re.compile(r"\b(?:does|do|is)\s+not\s+combine", re.IGNORECASE)
_ORTHO_AGE_RE = re.compile(r"\b(Employee|Spouse)\s*:\s*(No\s+age\s+limit|Not\s+Covered|\d+)", re.IGNORECASE)


def _ortho_age_answer(stated: str | None) -> str | None:
    """'No age limit' → Yes, 'Not Covered' → No, an age (or nothing) → None."""
    text = str(stated or "").strip().lower()
    return "Yes" if text.startswith("no age") else "No" if text.startswith("not covered") else None


def _jefferson_questions(raw: dict, provisions: dict) -> list[dict]:
    from sabrina.jefferson.prefill import GRID_QUESTIONS
    from .portal import _cleaning_perio_combined_limit, _ortho_is_covered

    bc = raw.get("benefit_coverage") or {}
    procs = {}
    for p in bc.get("procedures") or []:
        if isinstance(p, dict):
            procs.setdefault(str(p.get("procedure_code") or "").strip().upper(), p)
    out = []

    def question(key, value, source, label):
        if value:
            out.append({"question": GRID_QUESTIONS[key], "value": value, "level": "plan",
                        "source": source, "label": label})

    clause = str((procs.get("D1351") or {}).get("frequency_limit") or "")
    question("premolar_sealants",
             "Yes" if _PREMOLARS_RE.search(clause) else "No" if _MOLARS_RE.search(clause) else None,
             "D1351 frequency_limit", "Pre-Molars Covered?")

    # D0140's own footnote first; the portal sometimes prints it on another row.
    notes = [str((procs.get("D0140") or {}).get("footnote") or "")]
    notes += [str(p.get("footnote") or "") for code, p in procs.items() if code != "D0140"]
    share = next((m for m in map(_EXAMS_SHARE_RE.search, notes) if m), None)
    question("d0120_d0140_share_freq", ("No" if share.group(1) else "Yes") if share else None,
             "D0140 footnote", "Does it share Freq with Routine Exams?")

    cleanings = provisions.get("cleanings and periodontal maintenance")
    if cleanings is not None:
        limit = _cleaning_perio_combined_limit(raw)
        combined = ("No" if _NOT_COMBINED_RE.search(cleanings) or not _COMBINES_RE.search(cleanings)
                    else None if limit is None else "Yes" if limit > 0 else "No")
        question("prophy_perio_share_freq", combined,
                 "provisions.Cleanings and Periodontal Maintenance", "D4910_Shared_Freq_Prophy")

    covered = _ortho_is_covered(raw)
    ages = {who.lower(): stated for who, stated in
            _ORTHO_AGE_RE.findall(provisions.get("maximum age for orthodontics", ""))}
    if covered is False:
        adult = subscriber = "No"
    elif covered is True:
        subscriber = _ortho_age_answer(ages.get("employee"))
        answers = [_ortho_age_answer(stated) for stated in ages.values()]
        adult = ("Yes" if "Yes" in answers
                 else "No" if answers and all(a == "No" for a in answers) else None)
    else:
        adult = subscriber = None
    question("adult_ortho_coverage", adult, "provisions.Maximum age for orthodontics", "Adult Ortho Coverage")
    if subscriber:
        out.append({"code": "SubscriberAgeLimit?", "column": "covered", "value": subscriber, "level": "plan",
                    "source": "provisions.Maximum age for orthodontics", "label": "Subscriber Age Limit?"})
    return out
