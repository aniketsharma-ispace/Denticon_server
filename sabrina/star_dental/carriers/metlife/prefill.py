"""
MetLife's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change MetLife here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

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
#  FILL FORM CELLS STAR'S AUDIT DOESN'T READ (11/30)
# ══════════════════════════════════════════════════════════════════════════════
# Blank on every Star fill from MetLife, while Star's Toolkit, Cigna, DD MO and
# DD RI fill them. Read as Smile Partners' MetLife copy reads them (BPO QA
# 11/25), in Star's options, plus Star's own Day, Family Preventative /
# Diagnostic? and Prophy / Perio maintenance question.

import re

# Plan Overview › patient Relationship → Relation to Insured in Star's options.
# MetLife's "Dependent" (it never says Child) is left blank: a dependent is not
# always a child, and Star's form has no Dependent option (BPO 12/16, apps
# 431369 / 554696: "captured as child - per website its dependent - Leave it
# blank").
_RELATIONS = (
    (r"subscriber|self|employee|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|\bson\b|daughter", "Child"),
)


# ══════════════════════════════════════════════════════════════════════════════
#  FREQUENCY IN THE WEBSITE'S MONTHS (BPO 12/16, apps 431369 / 554696)
# ══════════════════════════════════════════════════════════════════════════════
# "1 TIME IN 24 MONTHS" was filled 1X2Year (D2331, D2140, D2391, D4341, D5511,
# D9310, D0210, D0330, D1351): "Frequencies captured in years - per website its
# in months". Smile Partners' MetLife reading (11/26, 12/09), for months only:
# a limit MetLife states in years keeps Star's own reading.

# "1 TIME IN 60 MONTHS", "2 TIMES IN 1 CALENDAR YEAR"
_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\s*(?:times?)?\s*(?:in|per|every)\s*(\d*)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)
_COUNT_WORDS = {"once": 1, "one": 1, "twice": 2, "two": 2, "three": 3, "four": 4}
# The same with what it counts in between: "1 per quadrant in any 60 month
# period", "1 sealant per permanent 1st & 2nd non-restored molars in 60 months".
_QUALIFIED_LIMIT_RE = re.compile(
    r"^\s*(?:(\d+)|(once|twice|one|two|three|four))\b(?:\s+(?:times?|sealants?))?"
    r"\s+per\s+[^,;()]*?\s+(?:in|within)\s+(?:any\s+|a\s+)?(\d+)\s*"
    r"(?:calendar\s*|fiscal\s*|contract\s*|plan\s*|benefit\s*|consecutive\s*)*(year|month)s?\b",
    re.IGNORECASE)


def form_frequency(value) -> str | None:
    """
    A grid Frequency MetLife states in months, in months: "1 TIME IN 24 MONTHS"
    → "1X24Months", "1 TIME IN 12 MONTHS" → "1X12Months". None for a limit in
    years, Not Covered, No Limitations or anything else: Star's shared reading
    handles those as before.
    """
    from .vocabulary import _select_frequency_clause
    clause = _select_frequency_clause(str(value or ""), None)[0]
    m = _LIMIT_RE.match(clause) or _QUALIFIED_LIMIT_RE.match(clause)
    if not m or m.group(4).lower() != "month":
        return None
    count = int(m.group(1)) if m.group(1) else _COUNT_WORDS[m.group(2).lower()]
    span = int(m.group(3) or 1)
    if span >= 999:
        return f"{count}XLifetime"
    return f"{count}X{span}Month{'s' if span != 1 else ''}"


# A Deductibles footnote waiving the deductible for named classes: "No
# deductible applies for Diagnostic & Preventive services".
_NO_DEDUCTIBLE_NOTE_RE = re.compile(r"no\s+deductible\s+applies\s+(?:for|to)\s+(.+)", re.IGNORECASE)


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
    """
    from .portal import _ortho_is_covered
    from ...prefill import _money

    raw = values.get("_raw") or {}
    ml = raw.get("metlife_data") or raw
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    relation = str((ml.get("patient") or {}).get("relationship") or "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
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

    # Ortho Maximum Covered — MetLife's orthodontic maximum is its Lifetime card.
    if _ortho_is_covered(raw) is True:
        ortho_max = _money(values.get("ortho_max") or "")
        if ortho_max is not None and float(ortho_max) > 0:
            add("benefitsInfo.orthoMaximumCovered", "Lifetime", "appointment",
                "financials.ortho_lifetime", "Ortho Maximum Covered")

    # Prophy and Perio maintenance share freq? — the "Cleanings and Periodontal
    # Maintenance" provision: "This plan combines the frequency limitation for
    # cleanings and periodontal maintenance visits" → Yes; a plan keeping them
    # apart → No. MetLife states nothing of the kind for exams or x-rays.
    cleanings = provisions.get("cleanings and periodontal maintenance", "")
    share = ("No" if re.search(r"\b(?:does\s+not|do\s+not|doesn't|separate)", cleanings, re.I)
             else "Yes" if re.search(r"\bcombine", cleanings, re.I) else None)
    if share:
        out.append({"question": "ProphyandPeriomaintenancesharefreq?", "value": share, "level": "plan",
                    "source": "provisions.Cleanings and Periodontal Maintenance",
                    "label": "Prophy and Perio maintenance share freq?"})
    return out
