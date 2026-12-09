"""
Delta Dental of New Jersey's part of Star Dental's Sabrina Fill Form prefill
(12/08).

sabrina/star_dental/prefill.py does the common work and calls these.
Change DD NJ here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.

The extension's NJ pop-up picks PPO, Premier or Out of Network before the
crawl (`selected_network`), so the export holds that one network and brings
its own IN OR OON. Only what the portal states is filled (Star, 11/30):
Smile's NJ payer ID / address, its default Seat Date and "Ortho Maximum
Covered: Lifetime" are Smile's own and not here — the NJ export names no
payer, and prints the orthodontic maximum without saying it is a lifetime
one. Seat comes only from the portal's "paid upon Completion Date" (12/09).
"""

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. The exact codes' %, put in these breakdown
# keys by portals/delta_dental_nj.py.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]

_SCRAPE_NETWORK = {"ppo": "In", "premier": "In", "out_of_network": "Out"}

# The portal's Relationship wording → Star's Relation to Insured option
# (Self / Spouse / Child). Spouse and child are tried first, so "Child of
# Insured" is not Self. Only a relationship the portal states is used (the
# NJ export often leaves it blank; PR #97).
_RELATIONS = (
    (r"\b(?:spouse|husband|wife|domestic\s+partner)\b", "Spouse"),
    (r"\b(?:child|children|son|daughter|dependent|student)\b", "Child"),
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
)

# The codes each Fill Form waiting-period row is read from, first stated wins
# (the Eligible Benefits row naming the code states its wait).
_WAITING_CODES = (
    ("Basic", ("D2160", "D2391", "D2140", "D2331")),
    ("Major", ("D2740",)),
)


def _export(portal_raw: dict) -> dict:
    """The export as sent, unwrapped from the extension's envelope."""
    if not isinstance(portal_raw, dict):
        return {}
    inner = portal_raw.get("portal_data")
    return inner if isinstance(inner, dict) else portal_raw


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under: PPO and Premier are "In", Out of Network
    is "Out". None for an export without a pick, which the user's IN OR OON
    reads as before.
    """
    picked = str(_export(portal_raw).get("selected_network") or "").strip().lower().replace(" ", "_")
    return _SCRAPE_NETWORK.get(picked)


def waiting_periods(view: dict) -> list[dict]:
    """One row each for Basic and Major, from the first code whose Eligible Benefits row states a wait."""
    from ...prefill import _waiting_period

    rows_by_code = {}
    for row in ((view or {}).get("_nj_meta") or {}).get("eligible_benefit_rows") or []:
        if not isinstance(row, dict):
            continue
        for code in row.get("codes") or []:
            rows_by_code.setdefault(str(code).upper(), row)

    rows = []
    for applies_to, codes in _WAITING_CODES:
        for code in codes:
            found = _waiting_period((rows_by_code.get(code) or {}).get("waiting_period"))
            if found and found[0] != "0":
                rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
                             "source": code})
                break
    return rows


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the export states that Star's audit list doesn't
    read: Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan
    year's start Day, Family Preventative / Diagnostic?, and "Frequency not
    available" for a covered code whose lookup prints none (12/09).
    """
    raw = _export(values.get("_raw") or {})
    info = raw.get("patient_info") if isinstance(raw.get("patient_info"), dict) else {}
    meta = (view or {}).get("_nj_meta") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    relation = str(info.get("relationship") or "").strip()
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
        "appointment", "patient_info.relationship", "Relation to Insured")

    # Plan Type — "PPO Plus Premier" / "Delta Dental PPO" → PPO; DeltaCare (a
    # DHMO) → HMO. Any other plan type is left to the user.
    plan_type = str(info.get("plan_type") or "")
    kind = ("PPO" if re.search(r"\bPPO\b", plan_type, re.I)
            else "HMO" if re.search(r"\bD?HMO\b|deltacare", plan_type, re.I) else None)
    add("insuranceDetails.planType", kind, "plan", "patient_info.plan_type", "Plan Type")

    # Calendar / Fiscal and Day — the service year, "Jan 1, 2026 through Dec 31,
    # 2026": January 1 to December 31 is Calendar, any other year Fiscal; the
    # day it starts.
    start = str(meta.get("benefit_period_start") or "")
    if start:
        add("insuranceDetails.calendarorfiscal",
            "Calendar" if meta.get("benefit_period_calendar") else "Fiscal",
            "plan", "patient_info.service_year", "Calendar/Fiscal Year")
        m = re.match(r"\s*\d{1,2}/(\d{1,2})/\d{4}", start)
        if m and 1 <= int(m.group(1)) <= 31:
            add("insuranceDetails.planDay", str(int(m.group(1))), "plan",
                "patient_info.service_year", "Plan Start Day")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the deductible's exemptions
    # are stated once for the plan, so the family answers are the individual
    # ones (as on Star's DD RI). Only where the portal lists a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            answer = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
            add(f"insuranceDetails.{name}", answer, "plan", key, label)
    return out + _frequency_not_available(view, values)


FREQUENCY_NOT_AVAILABLE = "Frequency not available"


def _frequency_not_available(view: dict, values: dict) -> list[dict]:
    """
    "Frequency not available" for a code the portal looked up, covers above
    0%, and prints no frequency for ("N/A"), where its class row states none
    either (Star UAT 12/09, Paul Rigby: D0240, D5511, D5650, D9110, D9222,
    D9239). A failed lookup is not this: it says nothing, and stays blank.
    Fill Form only; the audit reads such a code as not stated.
    """
    from .rules import _nj_pays
    from .spec import _SPEC

    procedures = {str(p.get("procedure_code") or "").upper(): p
                  for p in ((view or {}).get("benefit_coverage") or {}).get("procedures") or []
                  if isinstance(p, dict)}
    out = []
    for field in _SPEC:
        source = field.get("portal")
        if not (field.get("aspect") == "freq" and isinstance(source, tuple) and len(source) > 2
                and source[0] == "codefield" and source[1] == "frequency_limit"):
            continue
        code = str(source[2]).upper()
        proc = procedures.get(code)
        if not proc or not proc.get("nj_listed") or not _nj_pays(proc) or proc.get("frequency_limit"):
            continue
        if str(values.get(field["key"]) or "").strip():
            continue
        out.append({"code": code, "column": "frequency", "value": FREQUENCY_NOT_AVAILABLE,
                    "level": "plan", "replace": True, "source": f"{field['key']} (not stated)",
                    "label": field["label"]})
    return out
