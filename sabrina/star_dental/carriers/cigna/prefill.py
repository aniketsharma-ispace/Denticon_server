"""
Cigna's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change Cigna here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the exact code's %; a Not Covered code gives 0.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
]


import re

# Relation to Insured in Star's options (Self / Spouse / Child).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|husband|wife", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)

# Star's "share freq?" questions → the two codes Cigna would group.
_SHARED = (
    ("D0120andD0140sharefreq?",             "D0120", "D0140", "D0120 and D0140 share freq?"),
    ("FMXandPanosharefreq?",                "D0210", "D0330", "FMX and Pano share freq?"),
    ("ProphyandPeriomaintenancesharefreq?", "D1110", "D4910", "Prophy and Perio maintenance share freq?"),
)


def _has_ortho(record: dict) -> bool:
    from ...portals.cigna import _cigna_class_codes
    return "4" in _cigna_class_codes(record) or "ortho" in str(record.get("classDesc") or "").lower()


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the Cigna export states that Star's audit list
    doesn't read (BPO data check 11/30, Tyler Wright: all left blank): Relation
    to Insured, Plan Type, Calendar/Fiscal Year, Day, Family Preventative /
    Diagnostic?, Ortho Maximum Covered (read as Smile's Cigna copy reads them),
    the share-frequency questions, and Dependent Age Limit? as the ortho age.
    """
    from ...portals.cigna import _cigna_class_codes, _cigna_matching_records

    raw = values.get("_raw") or {}
    plan = raw.get("plan_details") or {}
    network = raw.get("selected_network") or plan.get("network") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient card's Relationship.
    relationship = str((raw.get("patient") or {}).get("relationship") or "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relationship, re.I)), None),
        "appointment", "patient.relationship", "Relation to Insured")

    # Plan Type — "DENTAL PPO" → PPO, "DENTAL INDEMNITY" → Indemnity.
    plan_type = str(plan.get("plan_type") or (raw.get("summary") or {}).get("plan_type") or "")
    kind = ("PPO" if re.search(r"\bPPO\b|preferred provider", plan_type, re.I)
            else "Indemnity" if re.search(r"indemnity", plan_type, re.I) else None)
    add("insuranceDetails.planType", kind, "plan", "plan_details.plan_type", "Plan Type")

    # Calendar / Fiscal and Day — Plan Renews: "Every Calendar Year" is
    # Calendar, starting on the 1st; another plan year is Fiscal, whose start
    # day Cigna doesn't state.
    renews = str(plan.get("plan_renews") or "").lower()
    if "calendar" in renews:
        add("insuranceDetails.calendarorfiscal", "Calendar", "plan", "plan_details.plan_renews",
            "Calendar/Fiscal Year")
        add("insuranceDetails.planDay", "1", "plan", "plan_details.plan_renews", "Plan Start Day")
    elif "year" in renews:
        add("insuranceDetails.calendarorfiscal", "Fiscal", "plan", "plan_details.plan_renews",
            "Calendar/Fiscal Year")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the family deductible's own
    # classes: class 1 (Diagnostic and Preventive) listed → Yes, else No.
    financials = raw.get("financials") or {}
    family = [r for r in _cigna_matching_records(financials.get("deductible_records") or [], network)
              if str(r.get("covers") or "").upper() == "FAM" and not _has_ortho(r)]
    if family:
        record = family[0]
        desc = str(record.get("classDesc") or "").lower()
        classes = _cigna_class_codes(record)
        for word, name, label in (("preventive", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                  ("diagnostic", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", "Yes" if "1" in classes or word in desc else "No",
                "plan", "financials.deductible_records[FAM].classCode", label)

    # Ortho Maximum Covered — Orthodontics under the yearly maximum → Yearly;
    # its own Lifetime maximum → Lifetime.
    ortho = [r for r in _cigna_matching_records(financials.get("maximum_records") or [], network)
             if _has_ortho(r)]
    lifetime = lambda r: (str(r.get("planPeriodCode") or "").upper() == "LFT"
                          or "lifetime" in str(r.get("desc") or "").lower())
    if ortho:
        add("benefitsInfo.orthoMaximumCovered",
            "Yearly" if any(not lifetime(r) for r in ortho) else "Lifetime",
            "appointment", "financials.maximum_records", "Ortho Maximum Covered")

    # Share-frequency questions — Cigna's procedure lookup names the frequency
    # group a code belongs to ("Standard Exam Group": D0150, D0140, D0120). Two
    # codes in one group share their frequency: Yes. Both looked up, neither in
    # the other's group, while the export does state groups: No.
    groups = {}
    for result in (raw.get("procedures") or {}).get("results") or []:
        if isinstance(result, dict) and isinstance(result.get("api_details"), dict):
            code = str(result.get("procedure_code") or "").upper()
            groups[code] = {str(c).upper() for c in result["api_details"].get("procedure_group") or []}
    if any(groups.values()):
        for question, a, b, label in _SHARED:
            if a in groups and b in groups:
                answer = "Yes" if b in groups[a] or a in groups[b] else "No"
                out.append({"question": question, "value": answer, "level": "plan",
                            "source": f"procedures.api_details.procedure_group[{a},{b}]", "label": label})

    # Dependent Age Limit? — on Star's form the orthodontic age ceiling for a
    # child (sheet spec), not the plan's dependent age (often 26): Cigna's
    # "Ortho Age Limitation" row. It replaces the spec's dependent-age reading;
    # with no number there ("None"), the cell is left blank rather than given 26.
    ortho_age = next((str(row.get("age") or "").strip() for row in raw.get("age_limits") or []
                      if isinstance(row, dict) and "ortho" in str(row.get("type") or "").lower()), "")
    out.append({"code": "DependentAgeLimit?", "column": "ageLimit",
                "value": ortho_age if re.fullmatch(r"\d{1,3}", ortho_age) else None,
                "level": "plan", "source": "age_limits[Ortho Age Limitation]",
                "label": "Dependent Age Limit", "replace": True})
    return out


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Cigna's network is picked on the portal
    (Plan View dropdown) before scraping, so the scrape holds that one only:
    TOTAL / ADVANTAGE / ... are "In", Out-of-Network (OONET) is "Out".
    """
    from .portal import _portal_normalized
    from .rules import _cigna_in_network
    return _cigna_in_network(_portal_normalized(portal_raw))
