"""
Delta Dental's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change Delta Dental here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

import json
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


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Since 10/16 the extension's pop-up picks
    PPO, Premier or Out of Network before the procedure-code search, and only
    that network is searched (`tabs.benefits_search_selected`): PPO and
    Premier are "In", Out of Network is "Out". None for an export made before
    the pop-up, which the user's IN OR OON pick reads as before.
    """
    from .rules import _dd_selected_network
    return {"ppo": "In", "premier": "In", "oon": "Out"}.get(_dd_selected_network(portal_raw))


# ══════════════════════════════════════════════════════════════════════════════
#  FILL FORM CELLS STAR'S AUDIT DOESN'T READ (11/30)
# ══════════════════════════════════════════════════════════════════════════════
# Blank on every Star fill from Delta Dental, while Star's Toolkit, Cigna,
# DD MO and DD RI fill them. Read only from what Delta's site states.

# "Calendar Individual Maximum Accumulation period for this program
# (1/1/2026 - 12/31/2026)", "Contract Family Deductible … (7/1/2026 - 6/30/2027)".
_PERIOD_RE = re.compile(r"^\s*(calendar|contract|benefit|plan|policy|fiscal)\b.*?\((\d{1,2})/(\d{1,2})/\d{4}",
                        re.IGNORECASE)
_CALENDAR_RE = re.compile(r"\bcalendar\s+year\b", re.IGNORECASE)
_FISCAL_RE = re.compile(r"\b(?:contract|benefit|plan|policy|fiscal)\s+year\b", re.IGNORECASE)
# Member type → Relation to Insured in Star's options. "Dependent" also covers
# a spouse on Delta's site, so it is left to the user.
_RELATIONS = (
    (r"^\s*(?:subscriber|self|primary)\b", "Self"),
    (r"^\s*spouse\b|domestic\s+partner", "Spouse"),
    (r"^\s*(?:child|son|daughter)\b", "Child"),
)


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan year's start
    Day, Family Preventative / Diagnostic? and Ortho Maximum Covered.
    """
    raw = values.get("_raw") or {}
    tabs = raw.get("tabs") or {}
    overview = tabs.get("overview") or {}
    maximums = [r for r in overview.get("maximums") or [] if isinstance(r, dict)]
    deductibles = [r for r in overview.get("deductibles") or [] if isinstance(r, dict)]
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    fields = (raw.get("primary_patient") or {}).get("static_fields") or {}
    member_type = next((str(v) for k, v in fields.items() if str(k).strip().lower() == "member type"), "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, member_type, re.I)), None),
        "appointment", "primary_patient.static_fields.Member type", "Relation to Insured")

    # Plan Type — the member's plan ("Delta Dental PPO") → PPO, as Smile
    # Partners' copy reads it. Other products are left to the user.
    plans = [str((raw.get("primary_patient") or {}).get("plan") or "")]
    plans += [str(m.get("plan") or "") for m in tabs.get("family_members") or [] if isinstance(m, dict)]
    if any(re.search(r"\bPPO\b", p, re.I) for p in plans):
        add("insuranceDetails.planType", "PPO", "plan", "primary_patient.plan", "Plan Type")

    # Calendar / Fiscal and Day — the maximum's / deductible's accumulation
    # period ("Calendar … (1/1/2026 - 12/31/2026)"); without one, the benefit
    # limitations' "within a calendar year" / "contract year", as Smile reads them.
    period = next((m for m in (_PERIOD_RE.search(str(r.get("type") or "")) for r in maximums + deductibles) if m),
                  None)
    if period:
        add("insuranceDetails.calendarorfiscal", "Calendar" if period.group(1).lower() == "calendar" else "Fiscal",
            "plan", "overview accumulation period", "Calendar/Fiscal Year")
        add("insuranceDetails.planDay", str(int(period.group(3))), "plan", "overview accumulation period",
            "Plan Start Day")
    else:
        text = json.dumps(tabs.get("benefits_search") or {})
        cal, fis = bool(_CALENDAR_RE.search(text)), bool(_FISCAL_RE.search(text))
        if cal != fis:
            add("insuranceDetails.calendarorfiscal", "Calendar" if cal else "Fiscal", "plan",
                "benefits_search limitations", "Calendar/Fiscal Year")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — whether the deductible applies
    # to preventive / diagnostic work is decided code by code (D0120's, D0220's
    # benefit), for the plan's one deductible, so the family answers are the
    # individual ones (as Star's other carriers, 11/30). Not the deductible's
    # treatment-type list: that is its general scope, which names Diagnostic on
    # plans that waive it for diagnostic codes. Only where Delta lists a
    # family deductible.
    if any(re.search(r"\bfamily\b", str(r.get("type") or ""), re.I) for r in deductibles):
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                "plan", key, label)

    # Ortho Maximum Covered — a lifetime maximum naming Orthodontics (the one
    # whose amount fills Ortho Maximum$) → Lifetime; orthodontics only under a
    # calendar / contract maximum → Yearly.
    ortho = [r for r in maximums if any("orthodont" in str(t).lower() for t in r.get("treatment_types") or [])]
    kinds = [str(r.get("type") or "").lower() for r in ortho]
    add("benefitsInfo.orthoMaximumCovered",
        "Lifetime" if any("lifetime" in k for k in kinds)
        else "Yearly" if any(re.search(r"calendar|contract|benefit|plan", k) for k in kinds) else None,
        "appointment", "overview.maximums[Orthodontics].type", "Ortho Maximum Covered")
    return out
