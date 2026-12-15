"""
Cigna's part of the Sabrina Fill Form prefill.

sabrina/riccobene/prefill.py does the common work and calls these.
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
    # Yes, else No. No family deductible: not stated.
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

    out += _d1510_not_covered(raw)
    out += _fill_report_1215(raw, values)
    return out


# Riccobene's share-frequency questions → the two codes Cigna would group.
_SHARED = (
    ("d0140_d0160_share_freq", "D0140", "D0160", "D0140/D0160 share frequency?"),
    ("d0210_d0330_share_freq", "D0210", "D0330", "D0210/D0330 shared frequency?"),
    ("d4910_d1110_share_freq", "D4910", "D1110", "D4910/D1110 share frequency?"),
)


def _fill_report_1215(raw: dict, values: dict) -> list[dict]:
    """
    Riccobene's Cigna fill report (12/15, U6017867601), left blank though the
    export states them (Star's readings of the same cards):

      * Day: "Every Calendar Year" → 1 (another plan year's start day Cigna
        doesn't state).
      * The share-frequency questions: Cigna's procedure lookup names the
        frequency group a code belongs to ("D0330, D0210"). Two codes in one
        group → Yes; both looked up, neither in the other's group, while the
        export states groups → No.
    """
    from ...prefill import GRID_QUESTIONS

    out = []
    if "calendar" in str((raw.get("plan_details") or {}).get("plan_renews") or "").lower():
        out.append({"name": "insuranceDetails.planDay", "value": "1", "level": "plan",
                    "source": "plan_details.plan_renews", "label": "Day"})

    groups = {}
    for result in (raw.get("procedures") or {}).get("results") or []:
        if isinstance(result, dict) and isinstance(result.get("api_details"), dict):
            code = str(result.get("procedure_code") or "").upper()
            groups[code] = {str(c).upper() for c in result["api_details"].get("procedure_group") or []}
    if any(groups.values()):
        for key, a, b, label in _SHARED:
            if a in groups and b in groups and key not in values:
                out.append({"question": GRID_QUESTIONS[key],
                            "value": "Yes" if b in groups[a] or a in groups[b] else "No",
                            "level": "plan", "source": f"procedures.api_details.procedure_group[{a},{b}]",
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