"""
MetLife's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change MetLife here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.

Since 12/17 (user: "make every MetLife of every client as Smile Partners")
this file reads MetLife as Smile Partners' copy does: its frequency in the
website's own unit, its Fill-Form-only export (shared histories, ortho rows
from the plan), Yearly Max 99999 / Used 0 and the ortho used cap (Star's form
has no Ortho Payment Timing row). Star's own form cells (Day, IND / Family
Preventative / Diagnostic?, OON default, FAMILY MAX, Dependent Age Limit?, the
Prophy / Perio question) and Star's 12/16 BPO answers stay. Pre-Authorize Over
defaults to $300 per the 12/23 observation; Crown Downgrade remains blank.
"""

from __future__ import annotations

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the plan's class percentages, as Smile Partners' spec reads them.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]


# ══════════════════════════════════════════════════════════════════════════════
#  FREQUENCY IN THE WEBSITE'S UNIT (Smile Partners' reading, 11/26 and 12/09)
# ══════════════════════════════════════════════════════════════════════════════
# "1 TIME IN 24 MONTHS" was filled 1X2Year (BPO 12/16, apps 431369 / 554696:
# "Frequencies captured in years - per website its in months"). Until 12/17
# only months were read here; a limit in years now reads as on Smile's form
# too ("1 TIME IN 10 CALENDAR YEARS" → 1X10Years). The panel picks a "Year" or
# "Years" option either way.

# "1 TIME IN 60 MONTHS", "2 TIMES IN 1 CALENDAR YEAR", "1 TIME IN 5 FISCAL YEARS"
_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\s*(?:times?)?\s*(?:in|per|every)\s*(\d*)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)
_COUNT_WORDS = {"once": 1, "one": 1, "twice": 2, "two": 2, "three": 3, "four": 4}

# The same limit with what it counts between the count and the span: "1 per
# quadrant in any 60 month period", "1 per tooth in 10 calendar years", "1
# sealant per permanent 1st & 2nd non-restored molars in 60 months".
_QUALIFIED_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\b(?:\s+(?:times?|sealants?))?"
    r"\s+per\s+[^,;()]*?\s+(?:in|within)\s+(?:any\s+|a\s+)?(\d+)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)


def form_frequency(value) -> str | None:
    """
    A grid Frequency in the unit MetLife states it in, as Sabrina writes it:
    "1 TIME IN 60 MONTHS" → "1X60Months", "2 TIMES IN 1 CALENDAR YEAR" →
    "2X1Year", "1 TIME IN 5 FISCAL YEARS" → "1X5Years". None for Not Covered,
    No Limitations, Once per Lifetime and anything else, which Star's shared
    reading handles.
    """
    from .vocabulary import _select_frequency_clause
    # Star's fill has no prefill_export step, so "PER 1 PERIOD" is read here
    # (12/30, see _PERIOD_RE): every patient gets the most restrictive band.
    value = _PERIOD_RE.sub(lambda m: f"{m.group(1)} {m.group(2)} YEAR", str(value or ""))
    clause = _select_frequency_clause(value, None)[0]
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
#  THE EXPORT AS THE FILL FORM READS IT (Smile Partners' rules, 12/17)
# ══════════════════════════════════════════════════════════════════════════════
#
# Read as the audit reads it (carriers/metlife/portal.py, _portal_for_sheet),
# after prefill_export below, which adds what only the Fill Form reads:
#
#  · Codes the website says share a frequency share their History: a date on
#    one fills the other's blank History (Smile BPO 12/10, appointment 379509).
#      - D1110 / D4910 when Plan Provisions › Cleanings and Periodontal
#        Maintenance states a combined limit above 0. "The combined limit is 0"
#        means they do not share (user 12/11).
#      - D0140 / D0150 when D0140's footnote says "Problem focused/limited oral
#        exams share frequency with comprehensive oral exams".
#    A code MetLife states is not covered takes no date.
#  · A plan stating orthodontics is not covered reads Ortho Coverage and D8090
#    as not covered when the procedure search returned no row for them (Smile
#    BPO 12/10, appointment 368492).
#  · A code MetLife answers with "We cannot currently provide coverage
#    information on the details shared." is Not Covered (portal.py).

_CLEANINGS_PERIO_RULE = "cleanings and periodontal maintenance"
_COMBINES_RE = re.compile(r"\bcombine[sd]?\b", re.IGNORECASE)
_NOT_COMBINED_RE = re.compile(r"\b(?:does|do|is)\s+not\s+combine", re.IGNORECASE)
_EXAMS_SHARE_RE = re.compile(r"limited\s+oral\s+exams?\s+(do\s+not\s+|does\s+not\s+)?share\s+frequency",
                             re.IGNORECASE)
_NOT_COVERED_RE = re.compile(r"\bnot\s+covered\b", re.IGNORECASE)
_ORTHO_ROW_CODES = ("D8080", "D8090")


def _cleanings_perio_provision(portal_raw: dict) -> str | None:
    """Plan Provisions › Cleanings and Periodontal Maintenance, or None when the plan has none."""
    ml = (portal_raw or {}).get("metlife_data") or {}
    for prov in (ml.get("provisions") or []):
        if isinstance(prov, dict) and _CLEANINGS_PERIO_RULE in str(prov.get("rule") or "").lower():
            return str(prov.get("value") or "")
    return None


def _cleanings_perio_combined(portal_raw: dict) -> bool:
    """
    Plan Provisions › Cleanings and Periodontal Maintenance combines them with
    a combined limit above 0. A limit of 0, no limit stated, or "does not
    combine" is no sharing (user 12/11).
    """
    from .portal import _cleaning_perio_combined_limit
    text = _cleanings_perio_provision(portal_raw)
    if text is None or not _COMBINES_RE.search(text) or _NOT_COMBINED_RE.search(text):
        return False
    limit = _cleaning_perio_combined_limit(portal_raw)
    return bool(limit and limit > 0)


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
    out = _ortho_rows_from_plan(portal_raw, out)
    if out == procs:
        return portal_raw
    return dict(portal_raw, benefit_coverage=dict(bc, procedures=out))


# ══════════════════════════════════════════════════════════════════════════════
#  FILL FORM CELLS STAR'S AUDIT DOESN'T READ (11/30)
# ══════════════════════════════════════════════════════════════════════════════
# Read as Smile Partners' MetLife copy reads them, in Star's options, plus
# Star's own Day, Family Preventative / Diagnostic? and Prophy / Perio
# maintenance question.

# Plan Overview › patient Relationship → Relation to Insured: Self or Spouse
# only (BPO 12/17, every Star carrier: "if it does not match leave blank";
# the engine's _relation_self_or_spouse). MetLife's "Dependent" was already
# left blank (BPO 12/16, apps 431369 / 554696).
_RELATIONS = (
    (r"subscriber|self|employee|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
)

# A Deductibles footnote waiving the deductible for named classes: "No
# deductible applies for Diagnostic & Preventive services".
_NO_DEDUCTIBLE_NOTE_RE = re.compile(r"no\s+deductible\s+applies\s+(?:for|to)\s+(.+)", re.IGNORECASE)


def _first(table, text):
    return next((value for pattern, value in table if re.search(pattern, text, re.IGNORECASE)), None)


def _no_annual_maximum(financials: dict) -> bool:
    """
    True when the plan has no annual maximum: no Annual card amount while
    another card on the same tab states one, so the tab had loaded (Smile
    Partners, scrapes 546 / 676). When every card is N/A the tab was read
    before it loaded, so nothing is said about the maximum.
    """
    from .portal import _card_has_amount
    if _card_has_amount(financials.get("annual_max")):
        return False
    return any(_card_has_amount(card) for key, card in financials.items() if key != "annual_max")


def _deductible_waived_for(ml: dict, word: str) -> bool:
    """
    Whether a Deductibles footnote waives the deductible for a class. As Smile
    Partners reads it, the footnote wins over Covered Services (a plan showed
    "Deductible Applies : Yes" on every Diagnostic / Preventive row while the
    footnote said no deductible applies, and the footnote was right).
    """
    for note in (ml.get("deductible_notes") or []):
        m = _NO_DEDUCTIBLE_NOTE_RE.search(str(note))
        if m and word in m.group(1).lower():
            return True
    return False


def _ortho_child_age(provisions: dict) -> str | None:
    """
    Dependent Age Limit? (Star's Orthodontics row: the child's orthodontic age
    ceiling, not the plan's dependent age): Plan Provisions › Maximum age for
    orthodontics, "Child: 19, End Of Month Student: 19 …" → "19"; "Child: No
    age limit" → "99". "Child: Not Covered" or no provision → None (blank).
    """
    text = provisions.get("maximum age for orthodontics", "")
    m = re.search(r"\bchild:\s*(\d{1,3}|no\s+age\s+limit)", text, re.IGNORECASE)
    if not m:
        return None
    return m.group(1) if m.group(1).isdigit() else "99"


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan year's start
    Day, Family Preventative / Diagnostic?, Ortho Maximum Covered and "Prophy
    and Perio maintenance share freq?". Since 12/16 (BPO, apps 431369 /
    554696) also Dependent Age Limit?, IND PREVENTATIVE? / IND DIAGNOSTIC? from
    the Deductibles footnote, DOES PLAN HAS OON BENEFITS? and FAMILY MAX:$.
    Since 12/17 (Smile Partners' rules) Yearly Max 99999 / Used 0 with no
    annual maximum and the ortho used cap.
    """
    from .portal import _ortho_is_covered
    from ...prefill import _money

    raw = values.get("_raw") or {}
    ml = raw.get("metlife_data") or raw
    out = []

    out.extend([
        {"name": "insuranceDetails.preAuthRequiredAmount", "value": "300", "replace": True,
         "level": "plan", "source": "default (Star MetLife observation 12/23)", "label": "Pre-Authorize Over"},
        {"question": "CrownDowngradebasedonmaterial?", "value": None, "replace": True, "clear": True,
         "level": "plan", "source": "user observation: blank", "label": "Crown Downgrade based on material?"},
    ])

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    add("demographic.relationToInsured",
        _first(_RELATIONS, str((ml.get("patient") or {}).get("relationship") or "")),
        "appointment", "patient.relationship", "Relation to Insured")

    # Plan Type — MetLife's PDP network (Preferred Dentist Program, "PDP PLUS")
    # is its PPO. Any other network is left to the user.
    if re.search(r"\bPDP\b|\bPPO\b", str((ml.get("plan_details") or {}).get("network") or ""), re.I):
        add("insuranceDetails.planType", "PPO", "plan", "plan_details.network", "Plan Type")

    provisions = {str(p.get("rule") or "").strip().lower(): str(p.get("value") or "")
                  for p in (ml.get("provisions") or []) if isinstance(p, dict)}

    # Calendar / Fiscal and Day — Plan Provisions › Benefit Period: "CALENDAR
    # YEAR Start Date: 01/01/2026 …" / "FISCAL YEAR Start Date: 07/01/2026 …".
    period = provisions.get("benefit period", "")
    cal = ("Calendar" if re.search(r"calendar", period, re.I)
           else "Fiscal" if re.search(r"fiscal|plan\s+year|benefit\s+year|contract\s+year", period, re.I)
           else None)
    add("insuranceDetails.calendarorfiscal", cal, "plan", "provisions.Benefit Period", "Calendar/Fiscal Year")
    start = re.search(r"start\s+date:?\s*\d{1,2}/(\d{1,2})/\d{2,4}", period, re.I)
    if start and 1 <= int(start.group(1)) <= 31:
        add("insuranceDetails.planDay", str(int(start.group(1))), "plan", "provisions.Benefit Period",
            "Plan Start Day")

    # Yearly Max 99999 for a plan with no annual maximum, and Yearly Max Used 0
    # (Smile Partners: user 12/02, BPO 12/07 appointment 324361).
    if "yearly_max" not in values and _no_annual_maximum(ml.get("financials") or {}):
        add("insuranceDetails.yearlyMaxAmount", "99999", "plan", "financials.annual_max", "Yearly Max($)")
        if "yearly_max_paid" not in values:
            add("benefitsInfo.yearlyMaxUsed", "0", "appointment", "financials.annual_max", "Yearly Max Used")

    # IND PREVENTATIVE? / IND DIAGNOSTIC? — a Deductibles footnote waiving the
    # deductible ("No deductible applies for Diagnostic & Preventive services")
    # answers No, over Covered Services (Smile Partners' reading). It also
    # fills them when Covered Services never loaded (BPO 12/16, app 431369:
    # "Fields are blank").
    answers = {}
    for key, word, name, label in (("ded_prev", "prevent", "individualDeductibleAppliesPrev", "IND PREVENTATIVE?"),
                                   ("ded_diag", "diagnos", "individualDeductibleAppliesDiag", "IND DIAGNOSTIC?")):
        answers[key] = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
        if _deductible_waived_for(ml, word):
            answers[key] = "No"
            out.append({"name": f"insuranceDetails.{name}", "value": "No", "level": "plan", "replace": True,
                        "source": "deductible_notes (no deductible applies)", "label": label})

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — MetLife states whether the
    # deductible applies per service class, for the plan's one deductible, so
    # the family answers are the individual ones. Only with a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", answers.get(key), "plan", key, label)

    # DOES PLAN HAS OON BENEFITS? — Yes when the export doesn't say (BPO 12/16,
    # app 431369: "Default Yes"). Every MetLife export that states it says Yes;
    # it goes unread only when Covered Services never loaded.
    if str(values.get("oon_benefits") or "").strip() == "":
        add("insuranceDetails.planHasOonBenefits", "Yes", "plan", "default (MetLife)", "DOES PLAN HAS OON BENEFITS?")

    # FAMILY MAX:$ — MetLife shows no family maximum, so 0 (BPO 12/16, apps
    # 431369 / 554696: "Default 0"), as Star's DD RI fills an amount the portal
    # doesn't state.
    if str(values.get("family_max") or "").strip() == "":
        add("insuranceDetails.familyMaxAmount", "0", "plan", "default (MetLife has no family maximum)", "FAMILY MAX:$")

    # Dependent Age Limit? — the child's orthodontic age ceiling (Star's sheet
    # spec: "not the plan's dependent age (often 26)"). The spec read "Maximum
    # age for non-orthodontic services for a child: 26" (BPO 12/16, app 431369:
    # "Incorrect captured 26"); a plan stating no child age for orthodontics
    # leaves the row blank.
    out.append({"code": "DependentAgeLimit?", "column": "ageLimit", "value": _ortho_child_age(provisions),
                "level": "plan", "replace": True, "source": "provisions.Maximum age for orthodontics",
                "label": "Dependent Age Limit?"})

    if _ortho_is_covered(raw) is True:
        # Ortho Maximum Covered — MetLife's orthodontic maximum is its Lifetime card.
        ortho_max = _money(values.get("ortho_max") or "")
        if ortho_max is not None and float(ortho_max) > 0:
            add("benefitsInfo.orthoMaximumCovered", "Lifetime", "appointment",
                "financials.ortho_lifetime", "Ortho Maximum Covered")
            # Ortho Used Amount above the maximum: the maximum. Sabrina refuses a
            # used amount above Ortho Maximum (Smile BPO 12/10, appointment 367626).
            ortho_used = _money(values.get("ortho_max_paid") or "")
            if ortho_used is not None and float(ortho_used) > float(ortho_max):
                out.append({"name": "benefitsInfo.orthoUsedAmount", "value": ortho_max, "replace": True,
                            "level": "appointment", "source": "financials.ortho_lifetime (used above the maximum)",
                            "label": "Orthodontics Used Amount $"})
        # No Ortho Payment Timing: Star's form has no such row (11/30; DD INS 12/16).

    # Prophy and Perio maintenance share freq? — the "Cleanings and Periodontal
    # Maintenance" provision: "This plan combines the frequency limitation …"
    # → Yes; "does not combine", or "The combined limit is 0" → No (user 12/11
    # for Smile: "As per website D1110 & D4910 does not share frequency" at a
    # combined limit of 0; until 12/17 this answered Yes there, 31 of 247
    # stored MetLife scrapes). MetLife states nothing of the kind for exams or
    # x-rays.
    from .portal import _cleaning_perio_combined_limit
    cleanings = _cleanings_perio_provision(raw) or ""
    share = ("No" if _NOT_COMBINED_RE.search(cleanings) or re.search(r"\b(?:doesn't|separate)", cleanings, re.I)
             else ("No" if _cleaning_perio_combined_limit(raw) == 0 else "Yes")
             if _COMBINES_RE.search(cleanings) else None)
    if share:
        out.append({"question": "ProphyandPeriomaintenancesharefreq?", "value": share, "level": "plan",
                    "source": "provisions.Cleanings and Periodontal Maintenance",
                    "label": "Prophy and Perio maintenance share freq?"})
    # SRP Quads per day? (user 12/21: "Need to be left blank"): MetLife states
    # no quad count, and the 4 its portal reader gives a covered D4341 is a
    # standard (Smile's, brought over 12/17), so it is not sent. Star's Cigna
    # does the same (BPO 12/18). The audit still compares the sheet with 4.
    out.append({"question": "SRPQuadsperday?", "value": None, "replace": True, "level": "plan",
                "source": "user 12/21: blank", "label": "SRP Quads per day?"})
    return out
