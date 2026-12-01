"""
Delta Dental of Rhode Island's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change DD RI here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. The exact codes' %, put in these breakdown
# keys by portals/delta_dental_ri.py.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]

# Relation to Insured in Star's options (Self / Spouse / Child).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)

# The codes each Fill Form waiting-period row is read from, first stated wins
# (as Smile Partners' DD RI reads them: the portal states a period per code).
_WAITING_CODES = (
    ("Basic", ("D2160", "D2391", "D2140", "D2331")),
    ("Major", ("D2740",)),
)


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the export's benefits are for, as the portal states it
    (`benefit_network_scope`: "In Network" → "In"), so IN OR OON is set from
    the scrape and an Out pick on in-network figures is refused. None where
    the export does not say: the user's pick is read as before.
    """
    from .rules import _ri_selected_network
    if not isinstance(portal_raw, dict):
        return None
    raw = portal_raw.get("portal_data") if isinstance(portal_raw.get("portal_data"), dict) else portal_raw
    return {"ppo": "In", "oon": "Out"}.get(_ri_selected_network({"_raw_export": raw}))


def waiting_periods(view: dict) -> list[dict]:
    """One row each for Basic and Major, from the first code stating a period ("6 Months")."""
    from ...prefill import _waiting_period
    from .rules import _ri_procedure

    rows = []
    for applies_to, codes in _WAITING_CODES:
        for code in codes:
            found = _waiting_period((_ri_procedure(view or {}, code) or {}).get("waiting_period"))
            if found:
                rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
                             "source": code})
                break
    return rows


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the export states that Star's audit list doesn't
    read: Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan
    year's start Day, Family Preventative / Diagnostic? and Ortho Maximum
    Covered (as Star's Toolkit, Cigna and DD MO copies read them, 11/30).
    """
    raw = values.get("_raw") or {}
    raw = raw.get("portal_data") if isinstance(raw.get("portal_data"), dict) else raw
    plan = raw.get("plan_details") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    relation = str((raw.get("patient") or {}).get("relationship") or "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
        "appointment", "patient.relationship", "Relation to Insured")

    # Plan Type — the product, "Delta Dental PPO Plus Premier" → PPO. ("National
    # Coverage", the export's plan_type, is the plan's reach, not its type.)
    if re.search(r"\bPPO\b", str(plan.get("network_status") or ""), re.I):
        add("insuranceDetails.planType", "PPO", "plan", "plan_details.network_status", "Plan Type")

    # Calendar / Fiscal and Day — the benefit year, "01/01/2026 - 12/31/2026":
    # January 1 to December 31 is Calendar, any other year Fiscal; the day it starts.
    period = re.findall(r"(\d{1,2})/(\d{1,2})/\d{4}", str(plan.get("calendar_year") or ""))
    if period:
        (m1, d1), end = period[0], (period[1] if len(period) > 1 else None)
        calendar = int(m1) == 1 and int(d1) == 1 and (end is None or (int(end[0]), int(end[1])) == (12, 31))
        add("insuranceDetails.calendarorfiscal", "Calendar" if calendar else "Fiscal", "plan",
            "plan_details.calendar_year", "Calendar/Fiscal Year")
        if 1 <= int(d1) <= 31:
            add("insuranceDetails.planDay", str(int(d1)), "plan", "plan_details.calendar_year", "Plan Start Day")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the deductible's exemptions
    # are stated once for the plan, so the family answers are the individual
    # ones. Only where the portal lists a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            answer = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
            add(f"insuranceDetails.{name}", answer, "plan", key, label)

    # Ortho Maximum Covered — the orthodontic benefit's wording ("Subject to a
    # lifetime maximum"): lifetime → Lifetime, a yearly / annual one → Yearly.
    for category in raw.get("benefit_categories") or []:
        if not isinstance(category, dict) or "ortho" not in str(category.get("category") or "").lower():
            continue
        text = " ".join(str(s.get("frequency_limitations") or "") for s in category.get("services") or []
                        if isinstance(s, dict)).lower()
        covered = ("Lifetime" if re.search(r"lifetime\s+max", text)
                   else "Yearly" if re.search(r"(?:annual|yearly|calendar\s+year)\s+max", text) else None)
        add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
            "benefit_categories[ORTHODONTICS].frequency_limitations", "Ortho Maximum Covered")
        break
    return out
