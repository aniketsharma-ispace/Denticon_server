"""
MetLife's part of the Sabrina Fill Form prefill.

sabrina/dentologie/prefill.py does the common work (the audit's readers,
the grid, formats) and calls these for what only MetLife's export can answer.
Change MetLife here; other carriers have their own carriers/<carrier>/prefill.py.

Smile Partners' copy of this file, brought over on 12/17 (user: "make every
MetLife of every client as Smile Partners"); it replaced Madhu's 12/07 copy of
Jefferson's, which left out Smile's later rules.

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

# The same limit with what it counts between the count and the span: "1 per
# quadrant in any 60 month period", "1 per tooth in 10 calendar years", "1
# sealant per permanent 1st & 2nd non-restored molars in 60 months" (BPO
# 12/09: D4341, D4260, D1351 left blank; D2950 the same). Lifetime wordings
# ("1 per tooth per lifetime") the shared reading already reads.
_QUALIFIED_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\b(?:\s+(?:times?|sealants?))?"
    r"\s+per\s+[^,;()]*?\s+(?:in|within)\s+(?:any\s+|a\s+)?(\d+)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)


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
    m = _LIMIT_RE.match(clause) or _QUALIFIED_LIMIT_RE.match(clause)
    if not m:
        return None
    count = int(m.group(1)) if m.group(1) else _COUNT_WORDS[m.group(2).lower()]
    span = int(m.group(3) or 1)
    unit = m.group(4).lower()
    if unit == "month" and span >= 999:
        return f"{count}XLifetime"
    return f"{count}X{span}{'Year' if unit == 'year' else 'Month'}{'s' if span != 1 else ''}"


# ══════════════════════════════════════════════════════════════════════════════
#  THE EXPORT AS THE FILL FORM READS IT
# ══════════════════════════════════════════════════════════════════════════════
#
# Read as the audit reads it (carriers/metlife/portal.py, _portal_for_sheet),
# after prefill_export below, which adds what only the Fill Form reads:
#
#  · Codes the website says share a frequency share their History: a date on
#    one fills the other's blank History (BPO 12/10, appointment 379509: "D1110
#    & D4910 shares frequency, however AI missed to capture history for
#    D4910"). Frequencies stay as MetLife states each code.
#      - D1110 / D4910 when Plan Provisions › Cleanings and Periodontal
#        Maintenance states a combined limit above 0 ("The combined limit is
#        4"). "The combined limit is 0" means they do not share (user 12/11,
#        appointments 368242 / 368892: "As per website D1110 & D4910 does not
#        share frequency, however AI Extension updated history for D4910 from
#        D1110"), which reverses 12/10 and matches the audit's 11/20 rule.
#      - D0140 / D0150 when D0140's footnote says "Problem focused/limited oral
#        exams share frequency with comprehensive oral exams" (one plan shape
#        dates D0150 only). "… do not share …" leaves each its own.
#    A code MetLife states is not covered takes no date: it has no frequency
#    to share.
#  · A plan stating orthodontics is not covered reads Ortho Coverage and D8090
#    as not covered when the procedure search returned no row for them (BPO
#    12/10, appointment 368492: "no Ortho coverage, missed to update Zero";
#    scrapes 2679–2711 crawled with no provider selected came back with no
#    procedures at all). They fill 0 / Age 0 like any not-covered plan.
#  · A code MetLife answers with "We cannot currently provide coverage
#    information on the details shared." is Not Covered: 0 / NC (BPO 12/07 for
#    D5899, replacing 11/30's "leave it blank"; the audit's 11/10 team rule).

_CLEANINGS_PERIO_RULE = "cleanings and periodontal maintenance"
_COMBINES_RE = re.compile(r"\bcombine[sd]?\b", re.IGNORECASE)
_NOT_COMBINED_RE = re.compile(r"\b(?:does|do|is)\s+not\s+combine", re.IGNORECASE)
_EXAMS_SHARE_RE = re.compile(r"limited\s+oral\s+exams?\s+(do\s+not\s+|does\s+not\s+)?share\s+frequency",
                             re.IGNORECASE)
_NOT_COVERED_RE = re.compile(r"\bnot\s+covered\b", re.IGNORECASE)
_ORTHO_ROW_CODES = ("D8080", "D8090")


def _cleanings_perio_combined(portal_raw: dict) -> bool:
    """
    Plan Provisions › Cleanings and Periodontal Maintenance combines them with
    a combined limit above 0. A limit of 0, no limit stated, or "does not
    combine" is no sharing (user 12/11).
    """
    from .portal import _cleaning_perio_combined_limit
    ml = (portal_raw or {}).get("metlife_data") or {}
    for prov in (ml.get("provisions") or []):
        if isinstance(prov, dict) and _CLEANINGS_PERIO_RULE in str(prov.get("rule") or "").lower():
            text = str(prov.get("value") or "")
            if not _COMBINES_RE.search(text) or _NOT_COMBINED_RE.search(text):
                return False
            limit = _cleaning_perio_combined_limit(portal_raw)
            return bool(limit and limit > 0)
    return False


def _exams_share(procs: list) -> bool:
    """A procedure footnote says limited oral exams share frequency with comprehensive ones."""
    for p in procs:
        m = _EXAMS_SHARE_RE.search(str(p.get("footnote") or "")) if isinstance(p, dict) else None
        if m:
            return not m.group(1)
    return False


def _share_history(procs: list, codes: tuple) -> list:
    """Each of the codes MetLife covers gets every date the codes carry between them."""
    from .portal import _shared_history
    shared = _shared_history(procs, codes)
    if not shared:
        return procs
    return [dict(p, late_date_of_service=shared)
            if isinstance(p, dict) and str(p.get("procedure_code") or "").upper() in codes
            and not _NOT_COVERED_RE.search(str(p.get("frequency_limit") or ""))
            else p
            for p in procs]


def _ortho_rows_from_plan(portal_raw: dict, procs: list) -> list:
    """MetLife's own *NOT COVERED rows for the ortho codes the search didn't return."""
    from .portal import _ortho_is_covered
    if _ortho_is_covered(portal_raw) is not False:
        return procs
    have = {str(p.get("procedure_code") or "").upper() for p in procs if isinstance(p, dict)}
    return procs + [
        {"procedure_code": code, "description": "Orthodontics is not covered under this plan (Plan Provisions)",
         "frequency_limit": "*NOT COVERED", "benefit_level": "N/A", "deductible": "N/A", "age_limit": "",
         "late_date_of_service": "—", "network_fee": "N/A", "patient_responsibility": "0.00"}
        for code in _ORTHO_ROW_CODES if code not in have]


# Jefferson's 12/16 reading, brought to every client 12/30 (BPO appointments
# 402321 on 12/22 and 397701 on 12/30: "Miss to update frequency for D0274"):
#  · "PER 1 PERIOD" ("2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1 PER
#    1 PERIOD FOR ADULTS (LIBERAL INTERPRETATION)", D0272 / D0274) is per
#    benefit period, one year: 2X1Year / 1X1Year. The sentence itself went to
#    the form, which refused it, so the cell stayed blank.
#  · A Frequency stated per age band is the patient's band, by the patient's
#    date of birth as of today (as the audit takes it): a child gets "2 PER 1
#    CALENDAR YEAR(S) FOR CHILDREN", where every patient got the adults' one.
#    With no date of birth, the most restrictive band, as before.
_PERIOD_RE = re.compile(r"\b(per|in|every)\s+(\d+)\s+periods?\b", re.IGNORECASE)


def _patient_age(portal_raw: dict) -> int | None:
    """The patient's age today, from Plan Overview's date of birth."""
    from .audit import _age_from_dob
    ml = (portal_raw or {}).get("metlife_data") or {}
    dob = (ml.get("patient") or {}).get("dob") or ((portal_raw or {}).get("subscriber_info") or {}).get("dob")
    try:
        return _age_from_dob(dob)
    except Exception:          # an unreadable date answers nothing
        return None


def _frequencies_as_form_reads(procs: list, age: int | None) -> list:
    """Each row's Frequency in the patient's band, a period read as a year."""
    from .vocabulary import _select_frequency_clause
    out = []
    for proc in procs:
        freq = str(proc.get("frequency_limit") or "") if isinstance(proc, dict) else ""
        if freq:
            new = freq
            if age is not None:
                clause, why = _select_frequency_clause(new, age)
                if why.startswith("patient is"):
                    new = clause
            new = _PERIOD_RE.sub(lambda m: f"{m.group(1)} {m.group(2)} YEAR", new)
            if new != freq:
                proc = dict(proc, frequency_limit=new)
        out.append(proc)
    return out


def prefill_export(portal_raw: dict) -> dict:
    """The export as the Fill Form reads it (see above); the audit never sees this."""
    bc = (portal_raw or {}).get("benefit_coverage")
    procs = bc.get("procedures") if isinstance(bc, dict) else None
    if not isinstance(procs, list):
        return portal_raw
    out = _frequencies_as_form_reads(procs, _patient_age(portal_raw))
    if _cleanings_perio_combined(portal_raw):
        out = _share_history(out, ("D1110", "D4910"))
    if _exams_share(out):
        out = _share_history(out, ("D0140", "D0150"))
    from sabrina.metlife_shared_history import share_explicitly_linked_history
    out = share_explicitly_linked_history(portal_raw, out)
    out = _ortho_rows_from_plan(portal_raw, out)
    if out == procs:
        return portal_raw
    return dict(portal_raw, benefit_coverage=dict(bc, procedures=out))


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


def _no_annual_maximum(financials: dict) -> bool:
    """
    True when the plan has no annual maximum: the export has no Annual card
    amount (the scraper writes N/A when the page shows no Annual card), while
    another card on the same tab does state one, so the tab had loaded
    (scrapes 546 / 676, 12/01-02: deductible $50 and ortho $3,000, no annual
    maximum). When every card is N/A the tab was read before it loaded
    (extension 1.76's fix, 11/30), so nothing is said about the maximum.
    """
    from .portal import _card_has_amount
    if _card_has_amount(financials.get("annual_max")):
        return False
    return any(_card_has_amount(card) for key, card in financials.items() if key != "annual_max")


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year, Yearly Max 99999 and
    Yearly Max Used 0 when the plan has none, Ortho Maximum Covered, Ortho
    Payment Timing.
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

    # Yearly Max 99999 for a plan with no annual maximum (user, 12/02), and
    # Yearly Max Used 0: nothing is used against a maximum the plan doesn't
    # have, and the page shows no used amount (BPO 12/07, appointment 324361,
    # left blank). Aetna and UCCI fill 0 under an unlimited maximum too.
    if "yearly_max" not in values and _no_annual_maximum(ml.get("financials") or {}):
        add("insuranceDetails.yearlyMaxAmount", "99999", "plan", "financials.annual_max", "Yearly Max($)")
        if "yearly_max_paid" not in values:
            add("benefitsInfo.yearlyMaxUsed", "0", "appointment", "financials.annual_max", "Yearly Max Used")

    if _ortho_is_covered(raw) is True:
        # Ortho Maximum Covered — MetLife's orthodontic maximum is its Lifetime card.
        ortho_max = _money(values.get("ortho_max") or "")
        if ortho_max is not None and float(ortho_max) > 0:
            add("benefitsInfo.orthoMaximumCovered", "Lifetime", "appointment",
                "financials.ortho_lifetime", "Ortho Maximum Covered")
            # Ortho Used Amount above the maximum: the maximum. Sabrina refuses a
            # used amount above Ortho Maximum, so the stated one never stayed on
            # the form (BPO 12/10, appointment 367626: "used amount for ortho
            # lifetime Maximum, AI missed to capture"; scrapes 2609 $2000 used of
            # $1500, 2807 $3823.40 of $3500). The user's 12/09 Toolkit rule.
            ortho_used = _money(values.get("ortho_max_paid") or "")
            if ortho_used is not None and float(ortho_used) > float(ortho_max):
                out.append({"name": "benefitsInfo.orthoUsedAmount", "value": ortho_max, "replace": True,
                            "level": "appointment", "source": "financials.ortho_lifetime (used above the maximum)",
                            "label": "Orthodontics Used Amount $"})
        # Ortho Payment Timing — a question row in the benefits grid.
        timing = _first(_ORTHO_TIMING, provisions.get("ortho payment method", ""))
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "provisions.Ortho payment method",
                        "label": "Ortho Payment Timing"})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  WHAT THE WEBSITE STATES (Affinity's 12/23 readings, Dentologie 12/24)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/24 (Dentologie; Affinity 12/23): yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

def _fill_report_1223(view: dict, values: dict) -> list[dict]:
    """
    D4910_Shared_Freq_Prophy: Plan Provisions › Cleanings and Periodontal
    Maintenance (combined with a limit above 0 → Yes; else No; user 12/11);
    SHARED WITH D0120 OR D0150?: a procedure footnote on limited exams sharing
    frequency (Pearl Street's 12/22); Full Time Student / Dependent Age Limit:
    the "Maximum age for non-orthodontic services for a student / child"
    provisions; $/% and ORTHO-AMOUNT-OR-PERCENT PAID ON INITIAL INSTALL:
    "Percentage considered at initial ortho placement: 20%".
    """
    from .portal import _cleaning_perio_combined_limit
    from ...prefill import ORTHO_INITIAL_FIELD, ORTHO_MAX_UNIT_FIELD, plan_age_cells
    raw = values.get("_raw") or {}
    ml = raw.get("metlife_data") or {}
    provisions = [p for p in ml.get("provisions") or [] if isinstance(p, dict)]
    out = []
    for prov in provisions:
        if _CLEANINGS_PERIO_RULE in str(prov.get("rule") or "").lower():
            text = str(prov.get("value") or "")
            limit = _cleaning_perio_combined_limit(raw)
            shared = bool(_COMBINES_RE.search(text) and not _NOT_COMBINED_RE.search(text) and limit and limit > 0)
            out.append({"code": "D4910", "column": "covered", "value": "Yes" if shared else "No",
                        "level": "plan", "source": "provisions.Cleanings and Periodontal Maintenance",
                        "label": "D4910_Shared_Freq_Prophy"})
            break
    for p in ((raw.get("benefit_coverage") or {}).get("procedures") or []):
        m = _EXAMS_SHARE_RE.search(str(p.get("footnote") or "")) if isinstance(p, dict) else None
        if m:
            out.append({"question": "d0140_shared", "value": "No" if m.group(1) else "Yes",
                        "level": "plan", "source": "procedure footnote"})
            break
    ages = {}
    for prov in provisions:
        m = re.search(r"non-orthodontic\s+services\s+for\s+a\s+(child|student)\s*:\s*(\d{1,3})",
                      str(prov.get("value") or ""), re.IGNORECASE)
        if m:
            ages[m.group(1).lower()] = m.group(2)
    out += plan_age_cells(ages.get("student"), ages.get("child"),
                          "provisions (Maximum age for non-orthodontic services)")
    covered = re.search(r"[1-9]", str(values.get("ortho_coverage") or "")) and \
        not re.search(r"not\s*covered", str(values.get("ortho_coverage") or ""), re.IGNORECASE)
    if covered:
        for prov in provisions:
            m = re.search(r"percentage\s+considered\s+at\s+initial\s+ortho\s+placement\s*:\s*(\d+(?:\.\d+)?)\s*%",
                          str(prov.get("value") or ""), re.IGNORECASE)
            if m and float(m.group(1)) > 0:
                out.append({"name": ORTHO_MAX_UNIT_FIELD, "value": "%", "level": "appointment",
                            "source": "provisions (initial ortho placement %)", "label": "$/% (ortho)"})
                out.append({"name": ORTHO_INITIAL_FIELD, "value": f"{float(m.group(1)):g}", "level": "appointment",
                            "source": "provisions (initial ortho placement %)",
                            "label": "Ortho Amount or Percent Paid on Initial Install"})
                break
    return out


_form_only_1216 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1216(view, values) or [])
    try:
        out += _fill_report_1223(view, values)
    except Exception:          # a 12/23 reading must never sink the others
        pass
    return out
