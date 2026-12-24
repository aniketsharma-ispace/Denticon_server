"""
Cigna's part of the Sabrina Fill Form prefill.

sabrina/smile_partners/prefill.py does the common work and calls these.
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
    (business rules, 11/2026).
    """
    from .rules import _cigna_export
    from ...portals.cigna import (_cigna_class_codes, _cigna_matching_records,
                                  _cigna_ortho_max_record)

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
    # A plan can show both (appt 389497, 12/22: Orthodontics named in the $1,500
    # Calendar Year heading, and its own $1,250 Lifetime maximum). The own section
    # wins: it is the record Ortho Maximum Amount $ is read from.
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
    own = _cigna_ortho_max_record(records, network)
    ortho_records = [own] if own else [r for r in records if isinstance(r, dict) and has_ortho(r)]
    if any(not is_lifetime(r) for r in ortho_records):
        covered = "Yearly"
    elif ortho_records:
        covered = "Lifetime"
    add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
        "financials.maximum_records", "Ortho Maximum Covered")

    # Waiting period (user 12/09, Teri Bahri): every code under a waiting
    # period leaves Percentage, Frequency and Age blank (not 0 / NC), and so
    # do BASIC(D2160)% / MAJOR(D2740)% when that class waits.
    waits = _cigna_waits(raw)
    for code in sorted(waits["codes"]):
        for column in ("percentage", "frequency", "ageLimit"):
            out.append({"code": code, "column": column, "value": None, "replace": True,
                        "level": "plan", "source": "waiting_period",
                        "label": f"{code} under waiting period"})
    # Their downgrade questions follow the code (user 12/09): D2391 blank ->
    # composites downgraded blank; D2740 blank -> crowns downgraded blank.
    for code, question in (("D2391", "ArePosteriorCompositesDowngradedToAmalgam?"),
                           ("D2740", "ArePosteriorCrownsDowngraded?")):
        if code in waits["codes"]:
            out.append({"question": question, "value": None, "replace": True, "level": "plan",
                        "source": "waiting_period", "label": f"{code} under waiting period"})
    for applies_to, name in (("Basic", "insuranceDetails.basic"),
                             ("Major", "insuranceDetails.major")):
        if applies_to in waits["classes"]:
            out.append({"name": name, "value": None, "replace": True, "level": "plan",
                        "source": "waiting_period", "label": f"{applies_to} % (waiting period)"})
    return out


# Cigna's class codes on a waiting period record: only Basic and Major get a
# row on the Fill Form (business team, 11/2026).
_WAIT_CLASSES = {"2": "Basic", "3": "Major"}


def _cigna_waits(raw: dict) -> dict:
    """
    {"classes": {"Basic": "12", ...}, "codes": {"D2160", ...}} for the
    crawled network. Read from the plan's waiting period table and from each
    code's own waiting_period (the plan table may list Basic only: older
    extensions dropped every record after the first).
    """
    from ...portals.cigna import _cigna_network_matches

    network = raw.get("selected_network") or (raw.get("plan_details") or {}).get("network") or {}

    def records(value):
        return [r for r in (value if isinstance(value, list) else [value])
                if isinstance(r, dict)
                and str(r.get("waitingPeriodIndicator") or "Y").upper() == "Y"
                and _cigna_network_matches(r, network)]

    def class_of(record):
        found = _WAIT_CLASSES.get(str(record.get("classCode") or "").strip())
        if found:
            return found
        desc = str(record.get("classDesc") or "").lower()
        return "Basic" if "basic" in desc else "Major" if "major" in desc else None

    classes, codes = {}, set()

    def take(record):
        months = re.search(r"\d+", str(record.get("waitingPeriodMonth") or ""))
        label = class_of(record)
        if label and months:
            classes.setdefault(label, months.group(0))

    for record in records((raw.get("notes") or {}).get("waiting_period")):
        take(record)
    procedures = raw.get("procedures") or {}
    results = procedures.get("results") if isinstance(procedures, dict) else procedures
    for proc in results or []:
        if not isinstance(proc, dict):
            continue
        found = records((proc.get("api_details") or {}).get("waiting_period"))
        if found and proc.get("procedure_code"):
            codes.add(str(proc["procedure_code"]).upper())
            for record in found:
                take(record)
    return {"classes": classes, "codes": codes}


def waiting_periods(view: dict) -> list[dict]:
    """Is there a waiting period = Yes, with a Basic and/or Major row (12 / Months)."""
    from .rules import _cigna_export

    waits = _cigna_waits(_cigna_export(view) or {})["classes"]
    return [{"applies_to": label, "period": waits[label], "unit": "Months",
             "source": "notes.waiting_period"}
            for label in ("Basic", "Major") if label in waits]