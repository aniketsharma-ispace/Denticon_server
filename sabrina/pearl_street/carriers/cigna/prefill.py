"""
Cigna's part of the Sabrina Fill Form prefill.

sabrina/pearl_street/prefill.py does the common work and calls these.
Change Cigna here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import re


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Cigna's network is picked on the portal
    (Plan View dropdown) before scraping, so the scrape holds that one only:
    TOTAL / ADVANTAGE / ... are "In", Out-of-Network (OONET) is "Out".
    """
    from .portal import _portal_normalized
    from .rules import _cigna_in_network
    return _cigna_in_network(_portal_normalized(portal_raw))


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year and Ortho Maximum
    Covered, from the Patient and Plan Detail and Benefit Maximums cards
    (business rules, 11/2026); Family Preventative / Diagnostic? from the
    family deductible and a Not Covered D1510's cells (12/11).
    """
    from .rules import _cigna_export
    from ...portals.cigna import _cigna_class_codes, _cigna_matching_records

    raw = _cigna_export(view) or {}
    plan = raw.get("plan_details") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient card's Relationship ("Self", "Spouse",
    # "Child"); BPO feedback 11/25: it was never filled for Cigna.
    relationship = str((raw.get("patient") or {}).get("relationship") or "").lower()
    relation = None
    if re.search(r"self|subscriber|employee|member|insured", relationship):
        relation = "Self"
    elif re.search(r"spouse|domestic partner|husband|wife", relationship):
        relation = "Spouse"
    elif re.search(r"child|son|daughter|dependent|student", relationship):
        relation = "Dependent"
    add("demographic.relationToInsured", relation, "appointment",
        "patient.relationship", "Relation to Insured")

    # Plan Type — "DENTAL PPO" / "Preferred Provider Organization-..." -> PPO,
    # "DENTAL INDEMNITY" -> Indemnity.
    plan_type = str(plan.get("plan_type") or (raw.get("summary") or {}).get("plan_type") or "")
    kind = None
    if re.search(r"\bPPO\b|preferred provider", plan_type, re.IGNORECASE):
        kind = "PPO"
    elif re.search(r"indemnity", plan_type, re.IGNORECASE):
        kind = "Indemnity"
    add("insuranceDetails.planType", kind, "plan", "plan_details.plan_type", "Plan Type")

    # Calendar / Fiscal — Plan Renews: "Every Calendar Year" is Calendar; any
    # other plan year ("Every Policy Year", "Plan Year", ...) is Fiscal.
    renews = str(plan.get("plan_renews") or "").lower()
    cal = None
    if "calendar" in renews:
        cal = "Calendar"
    elif "year" in renews:
        cal = "Fiscal"
    add("insuranceDetails.calendarorfiscal", cal, "plan", "plan_details.plan_renews",
        "Calendar/Fiscal Year")

    # Ortho Maximum Covered — Benefit Maximums card:
    #   Orthodontics listed under the yearly maximum (with Basic, Major, ...) -> Yearly;
    #   Orthodontics in its own section with a Lifetime maximum            -> Lifetime.
    network = raw.get("selected_network") or plan.get("network") or {}
    records = _cigna_matching_records(
        (raw.get("financials") or {}).get("maximum_records") or [], network)

    def has_ortho(record):
        return ("4" in _cigna_class_codes(record)
                or "ortho" in str(record.get("classDesc") or "").lower())

    def is_lifetime(record):
        return (str(record.get("planPeriodCode") or "").upper() == "LFT"
                or "lifetime" in str(record.get("desc") or "").lower())

    covered = None
    ortho_records = [r for r in records if isinstance(r, dict) and has_ortho(r)]
    if any(not is_lifetime(r) for r in ortho_records):
        covered = "Yearly"
    elif ortho_records:
        covered = "Lifetime"
    add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
        "financials.maximum_records", "Ortho Maximum Covered")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — on Jefferson's live form
    # (Cigna fill report, 12/11). Star's reading of the same card: the family
    # deductible's own classes, class 1 (Diagnostic and Preventive) listed →
    # Yes, else No. No family deductible: No (user 12/31).
    family = [r for r in _cigna_matching_records(
                  (raw.get("financials") or {}).get("deductible_records") or [], network)
              if isinstance(r, dict) and str(r.get("covers") or "").upper() == "FAM" and not has_ortho(r)]
    if family:
        classes = _cigna_class_codes(family[0])
        desc = str(family[0].get("classDesc") or "").lower()
        for word, name, label in (("preventive", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                  ("diagnostic", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", "Yes" if "1" in classes or word in desc else "No",
                "plan", "financials.deductible_records[FAM].classCode", label)
    else:
        # User 12/31: "Fields should be default No whenever there is no family
        # deductible" (was: the individual answers copied).
        for name, label in (("familyDeductibleAppliesPrev", "Family Preventative?"),
                            ("familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", "No", "plan", "no family deductible → No", label)

    # PRE-AUTHORIZE OVER $ (user 12/30): the amount the website states
    # (the export's notes.predetermination_amount, e.g. "200"). None stated
    # leaves it blank.
    pre = re.sub(r"[^\d.]", "", str((raw.get("notes") or {}).get("predetermination_amount") or ""))
    if re.fullmatch(r"\d+(?:\.\d+)?", pre):
        add("insuranceDetails.preAuthRequiredAmount", pre, "plan",
            "notes.predetermination_amount", "Pre-Authorize Over")

    out += _d1510_not_covered(raw)
    out += _fill_report_1231(raw)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/31 — PEARL STREET CIGNA FILL REPORT
# ══════════════════════════════════════════════════════════════════════════════
# Left blank whatever the website states (user 12/31): "If Yes Covered as
# Major?" and "Is D8670 … adult dentition a covered benefit?" (BLANK_QUESTIONS),
# and the Yes/No (C-question) cell of Are D2620 / D2630 / D2642 / D2643
# Downgraded? (BLANK_CELLS); those rows' Frequency and Percentage still fill.
BLANK_QUESTIONS = ("covered_as_major", "adult_ortho")
BLANK_CELLS = tuple((code, "covered") for code in ("D2620", "D2630", "D2642", "D2643"))


def _procedure(raw: dict, code: str) -> dict | None:
    results = (raw.get("procedures") or {}).get("results") or []
    return next((r for r in results if isinstance(r, dict)
                 and str(r.get("procedure_code") or "").upper() == code), None)


def _fill_report_1231(raw: dict) -> list[dict]:
    """
    User 12/31:
      * Are Major Services Paid on Prep? / -or- Seat?: "It is default seat
        when Major (D2740) services are covered" → Prep No, Seat Yes; D2740
        Not Covered (or not looked up) → both blank.
      * Are Composite Fillings Covered on Posterior Teeth?: "not a downgrade
        question but covered one" — D2391 with an alternate benefit → No,
        without one → Yes; D2391 Not Covered → No; not looked up → blank.
      * Subscriber / Dependent Age Limit?: "Whenever Ortho age is None,
        update 99 for both" (was NAL / blank).
    """
    from ...portals.cigna import _cigna_has_alternate_benefit_phrase
    out = []

    def ask(key, value, source, label):
        out.append({"question": key, "value": value, "level": "plan", "source": source, "label": label})

    crown = _procedure(raw, "D2740")
    if crown and crown.get("covered") is True:
        ask("major_paid_prep", "No", "D2740 covered → paid on seat (default)",
            "Are Major Services Paid on Prep?")
        ask("major_paid_seat", "Yes", "D2740 covered → paid on seat (default)", "-or- Seat?")

    composite = _procedure(raw, "D2391")
    if composite and composite.get("covered") is True:
        alt = _cigna_has_alternate_benefit_phrase(
            {**composite, "_cigna_alternate_benefit": composite.get("alternate_benefit")})
        ask("posterior_composites", "No" if alt else "Yes",
            "D2391 alternate benefit" if alt else "D2391 covered, no alternate benefit",
            "Are Composite Fillings Covered on Posterior Teeth?")
    elif composite and composite.get("covered") is False:
        ask("posterior_composites", "No", "D2391 Not Covered",
            "Are Composite Fillings Covered on Posterior Teeth?")

    ortho_age = next((str(row.get("age") or "").strip() for row in raw.get("age_limits") or []
                      if isinstance(row, dict) and "ortho" in str(row.get("type") or "").lower()), None)
    if ortho_age is not None and ortho_age.lower() in ("none", "no limit", "no age limit"):
        for row, label in (("SubscriberAgeLimit?", "Subscriber Age Limit?"),
                           ("DependentAgeLimit?", "Dependent Age Limit?")):
            out.append({"code": row, "column": "ageLimit", "value": "99", "replace": True,
                        "level": "plan", "source": f"Ortho Age Limitation {ortho_age!r} → 99",
                        "label": label})
    return out


def _d1510_not_covered(raw: dict) -> list[dict]:
    """
    D1510 that Cigna answers "Not a covered service" / "No benefits for this
    service": 0, NC and its history (NH without a date), as every other Not
    Covered code on Jefferson's form (Cigna fill report, 12/11: the row was
    left blank). The audit keeps its own rule (rules.py,
    _CIGNA_BLANK_WHEN_NOT_COVERED: nothing to compare). A failed lookup
    ("Benefit lookup failed") says nothing and stays blank.
    """
    from ...prefill import _history
    results = (raw.get("procedures") or {}).get("results") or []
    rec = next((r for r in results if isinstance(r, dict)
                and str(r.get("procedure_code") or "").upper() == "D1510"), None)
    if not rec or rec.get("covered") is not False:
        return []
    said = f'{rec.get("benefit_status") or ""} {rec.get("frequency_limit") or ""}'
    if not re.search(r"not\s+a\s+covered|no\s+benefits?\s+for", said, re.IGNORECASE):
        return []
    dates = (rec.get("api_details") or {}).get("history_dates") or []
    history = _history(", ".join(str(d) for d in dates if d) or rec.get("history_date") or "") or "NH"
    label = "D1510 – Space Maintainer - unilateral – per quad"
    return [{"code": "D1510", "column": column, "value": value, "replace": True,
             "level": "appointment" if column == "history" else "plan",
             "source": "procedures.results[D1510] (Not a covered service)", "label": f"{label} · {name}"}
            for column, value, name in (("percentage", "0", "Percentage"), ("frequency", "NC", "Frequency"),
                                        ("history", history, "History"))]


# ══════════════════════════════════════════════════════════════════════════════
#  12/22 — YES/NO ROWS FROM WHAT THE WEBSITE STATES
# ══════════════════════════════════════════════════════════════════════════════
# User 12/22: "fill what the website states for every Pearl carrier". The
# engine reads most rows itself (prefill._website_answers); this carrier's own
# field names / readings for the rest. Items go out under the engine's
# WEBSITE_QUESTIONS keys.

# Cigna's alternate benefit is a field of its own.
FORM_ONLY_SPEC = [
    {"key": f"q_alt_{code.lower()}", "label": f"{code} · alternate benefit", "kind": "text",
     "section": "Coverage by CDT Code", "portal": ("codefield", "_cigna_alternate_benefit", code)}
    for code in ("D2620", "D2630", "D2642", "D2643", "D2740")
]
