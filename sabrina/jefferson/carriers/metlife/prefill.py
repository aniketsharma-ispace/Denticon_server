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

# The same limit with what it counts between the count and the span: "1 per
# quadrant in any 60 month period", "1 per tooth in 10 calendar years", "1
# sealant per permanent 1st & 2nd non-restored molars in 60 months". Smile's
# portal reading (BPO 12/09), brought to Jefferson 12/16: the sentence itself
# went into D4341 / D2950 / D1351's Frequency.
_QUALIFIED_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\b(?:\s+(?:times?|sealants?))?"
    r"\s+per\s+[^,;()]*?\s+(?:in|within)\s+(?:any\s+|a\s+)?(\d+)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)

# D6069 is a Fill Form row absent from the shared sheet spec; read its
# frequency from MetLife's procedure record for this carrier only.
FORM_ONLY_SPEC = [{
    "key": "d6069__freq",
    "label": "D6069 · Frequency",
    "kind": "frequency",
    "section": "Coverage by CDT Code",
    "portal": ("codefield", "frequency_limit", "D6069"),
    "derived": True,
    "row_key": "d6069",
    "aspect": "freq",
}]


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
#  THE EXPORT AS THE FILL FORM READS IT (BPO, 11/30)
# ══════════════════════════════════════════════════════════════════════════════

# Plan Provisions › Cleanings and Periodontal Maintenance: "This plan combines
# the frequency limitation for cleanings and periodontal maintenance visits.
# The combined limit is 2" (also 4, and 0).
_COMBINES_RE = re.compile(r"\bcombines\s+the\s+frequency\s+limitation", re.IGNORECASE)


def _combines_cleaning_perio(portal_raw: dict) -> bool:
    ml = (portal_raw or {}).get("metlife_data") or {}
    for provision in ml.get("provisions") or []:
        if not (isinstance(provision, dict)
                and "cleanings and periodontal maintenance" in str(provision.get("rule", "")).lower()
                and _COMBINES_RE.search(str(provision.get("value", "")))):
            continue
        from .portal import _cleaning_perio_combined_limit
        limit = _cleaning_perio_combined_limit(portal_raw)
        return bool(limit and limit > 0)
    return False


def prefill_export(portal_raw: dict) -> dict:
    """
    The export as the Fill Form reads it. The audit reads it as it arrives,
    by the team's rules (carriers/metlife/portal.py, _portal_for_sheet).

    · D1110 / D4910 History: read as the audit reads it (shared above a
      combined limit of 0, team rule 11/20; Jefferson 12/07).
    · A code MetLife answers with "We cannot currently provide coverage
      information on the details shared." is Not Covered: 0 / NC, as the
      audit reads it (Smile BPO 12/07 for D5899, brought over 12/17 with every
      Smile MetLife rule; until then the record was dropped and the row left
      blank, BPO 11/30).

    From the 12/16 accuracy check over the stored MetLife scrapes:

    · A copay plan ("CoPay varies by procedure") states what MetLife pays in
      dollars ("$82.00"), not a %: those codes' % is left blank ("$650.00"
      went in as "650%", and Basic / Major as 127 / 650). Codes it does state
      as a % (D0120 100%, ortho 50%) fill as before.
    · A 0% code whose Frequency is "NA" is Not Covered: Frequency NC (it went
      in as "No Frequency", a limit the plan doesn't have).
    · A Frequency stated per age band ("2 PER 1 CALENDAR YEAR(S) FOR CHILDREN,
      1 PER 1 CALENDAR YEAR(S) FOR ADULTS") is the patient's band, by the
      patient's date of birth as of today (as the audit takes it); children
      got the adults' "1X1Year". With no date of birth, the most restrictive
      band, as before.
    · "PER 1 PERIOD" ("2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1
      PER 1 PERIOD FOR ADULTS (LIBERAL INTERPRETATION)", D0274 on 40 members)
      is per benefit period, one year: 2X1Year / 1X1Year. The sentence itself
      went into the Frequency cell.

    Smile's portal readings since 12/07, brought to Jefferson 12/16:

    · D0140 / D0150 share History when D0140's footnote says "Problem
      focused/limited oral exams share frequency with comprehensive oral
      exams" (Smile BPO 12/10); "… do not share …" leaves each its own. A code
      MetLife states is not covered takes no date.
    · A plan stating orthodontics is not covered reads D8080 / D8090 as not
      covered when the search returned no row for them (Smile BPO 12/10).
    """
    bc = portal_raw.get("benefit_coverage") if isinstance(portal_raw, dict) else None
    procs = bc.get("procedures") if isinstance(bc, dict) else None
    if not isinstance(procs, list):
        return portal_raw
    age = _patient_age(portal_raw)
    out = [_as_form_reads(p, age) if isinstance(p, dict) else p for p in procs]
    if _combines_cleaning_perio(portal_raw):
        out = _share_history(out, ("D1110", "D4910"))
    if _exams_share(out):
        out = _share_history(out, ("D0140", "D0150"))
    from sabrina.metlife_shared_history import share_explicitly_linked_history
    out = share_explicitly_linked_history(portal_raw, out)
    out = _ortho_rows_from_plan(portal_raw, out)
    if out == procs:
        return portal_raw
    return dict(portal_raw, benefit_coverage=dict(bc, procedures=out))


_DOLLAR_LEVEL_RE = re.compile(r"^\s*\$\s*\d")
_NA_FREQUENCY = ("NA", "N/A")
_PERIOD_RE = re.compile(r"\b(per|in|every)\s+(\d+)\s+periods?\b", re.IGNORECASE)
_EXAMS_SHARE_RE = re.compile(r"limited\s+oral\s+exams?\s+(do\s+not\s+|does\s+not\s+)?share\s+frequency",
                             re.IGNORECASE)
_NOT_COVERED_RE = re.compile(r"\bnot\s+covered\b", re.IGNORECASE)
_ORTHO_ROW_CODES = ("D8080", "D8090")


def _patient_age(portal_raw: dict) -> int | None:
    """The patient's age today, from Plan Overview's date of birth."""
    from .audit import _age_from_dob
    ml = (portal_raw or {}).get("metlife_data") or {}
    dob = (ml.get("patient") or {}).get("dob") or ((portal_raw or {}).get("subscriber_info") or {}).get("dob")
    try:
        return _age_from_dob(dob)
    except Exception:          # an unreadable date answers nothing
        return None


def _as_form_reads(proc: dict, age: int | None) -> dict:
    """One procedure row as the Fill Form reads it (prefill_export, 12/16)."""
    from .vocabulary import _select_frequency_clause
    out = proc
    level = str(proc.get("benefit_level") or "")
    freq = str(proc.get("frequency_limit") or "")
    if _DOLLAR_LEVEL_RE.match(level):
        # The dollar amount stays on the row for the covered Yes/No answers
        # (_copay_covered): MetLife paying it means the code is covered.
        out = dict(out, benefit_level="", _copay_paid=level)
    elif re.fullmatch(r"\s*0+(?:\.0+)?\s*%\s*", level) and freq.strip().upper() in _NA_FREQUENCY:
        out = dict(out, frequency_limit="*NOT COVERED")
        freq = out["frequency_limit"]
    if age is not None:
        clause, why = _select_frequency_clause(freq, age)
        if why.startswith("patient is"):
            freq = clause
    freq = _PERIOD_RE.sub(lambda m: f"{m.group(1)} {m.group(2)} YEAR", freq)
    if _TOOTH_CLAUSE_ONLY_RE.match(freq):
        # "PERMANENT MOLARS ONLY, EXCLUDING WISDOM TEETH" with no count: no
        # frequency stated, so the cell stays blank (the sentence went in).
        # Pre-Molars still reads the clause (_jefferson_questions).
        out = dict(out, frequency_limit="", _tooth_clause=freq)
    elif freq != str(out.get("frequency_limit") or ""):
        out = dict(out, frequency_limit=freq)
    return out


# A frequency that is only a tooth clause, with no count ("PERMANENT MOLARS
# ONLY, EXCLUDING WISDOM TEETH"; D1351 on 2 stored scrapes).
_TOOTH_CLAUSE_ONLY_RE = re.compile(r"^\s*(?:permanent|primary|deciduous)\b[^\d]*$", re.IGNORECASE)


def _exams_share(procs: list) -> bool:
    """D0140's footnote (else any row's) says limited oral exams share frequency with comprehensive ones."""
    notes = [str(p.get("footnote") or "") for p in procs
             if isinstance(p, dict) and str(p.get("procedure_code") or "").upper() == "D0140"]
    notes += [str(p.get("footnote") or "") for p in procs
              if isinstance(p, dict) and str(p.get("procedure_code") or "").upper() != "D0140"]
    m = next((m for m in map(_EXAMS_SHARE_RE.search, notes) if m), None)
    return bool(m) and not m.group(1)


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


# Plan Overview › patient Relationship → the form's Relation to Insured.
_RELATION = (
    (r"^\s*self\s*$", "Self"),
    (r"^\s*spouse\s*$", "Spouse"),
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
    Relation to Insured, Plan Type (left blank for Jefferson), Calendar/Fiscal Year, Yearly Max 99999 when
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
    # Yearly Max Used 0 (Smile BPO 12/07, appointment 324361). Madhu's 12/07
    # copy left both out as Smile's decision; on since 12/17 (user: every
    # MetLife of every client as Smile Partners).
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
            # Ortho Used Amount above the maximum: the maximum. Sabrina refuses
            # a used amount above Ortho Maximum, so the stated one never stays
            # on the form (Smile BPO 12/10, appointment 367626; brought to
            # Jefferson 12/16: $2,000 used of $1,500 on 3 stored members).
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
    out += _jefferson_questions(raw, provisions)
    out += _copay_covered(raw)
    return out


def _copay_covered(raw: dict) -> list[dict]:
    """
    On a copay plan the codes MetLife pays in dollars have no % on the form
    (prefill_export), so the covered Yes/No rows that read the % ("Is
    Endodontic Treatment a Covered Benefit?", D4910's Coverage cell, …) get
    Yes here when MetLife pays more than $0 for one of their codes. Codes
    stated as a % are left to the shared reading.
    """
    from sabrina.jefferson.prefill import COVERAGE_CELLS, COVERED_BENEFIT_QUESTIONS, COVERED_ROWS, _money

    paid = {}
    for p in (raw.get("benefit_coverage") or {}).get("procedures") or []:
        if isinstance(p, dict) and p.get("_copay_paid"):
            amount = _money(p["_copay_paid"])
            if amount is not None:
                paid[str(p.get("procedure_code") or "").upper()] = float(amount) > 0
    if not paid:
        return []
    out = []
    for name, (label, codes) in COVERED_BENEFIT_QUESTIONS.items():
        if any(paid.get(code) for code in codes):
            out.append({"question": name, "value": "Yes", "level": "plan",
                        "source": "copay " + "/".join(c for c in codes if paid.get(c)), "label": label})
    for code in (*COVERED_ROWS, *COVERAGE_CELLS):
        if paid.get(code):
            out.append({"code": code, "column": "covered", "value": "Yes", "level": "plan",
                        "source": f"{code.lower()} copay", "label": f"{code} Coverage"})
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

    sealant = procs.get("D1351") or {}
    clause = str(sealant.get("_tooth_clause") or sealant.get("frequency_limit") or "")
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
