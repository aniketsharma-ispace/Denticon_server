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
_RELATIONS = (
    (r"subscriber|self|employee|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan year's start
    Day, Family Preventative / Diagnostic?, Ortho Maximum Covered and "Prophy
    and Perio maintenance share freq?".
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

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — MetLife states whether the
    # deductible applies per service class, for the plan's one deductible, so
    # the family answers are the individual ones. Only with a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                "plan", key, label)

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
