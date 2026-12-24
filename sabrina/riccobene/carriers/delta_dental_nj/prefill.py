"""
Delta Dental of New Jersey's part of the Sabrina Fill Form prefill (12/02).

sabrina/riccobene/prefill.py does the common work and calls these.
Change DD NJ here; other carriers have their own carriers/<carrier>/prefill.py.

The extension's NJ pop-up picks PPO, Premier or Out of Network before the
crawl (`selected_network`), so the export holds that one network and brings
its own IN OR OON. Every value comes from the audit's readers, as for the
other carriers; this file adds only what the Fill Form needs on top. Checked
against the first real export (scraped 12/01) and the team's sheet for that
patient.
"""

import re
from datetime import datetime

_SCRAPE_NETWORK = {"ppo": "In", "premier": "In", "out_of_network": "Out"}


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under: PPO and Premier are "In", Out of Network
    is "Out". None for an export without a pick (made by the old shared AR
    script), which the user's IN OR OON reads as before.
    """
    if not isinstance(portal_raw, dict):
        return None
    picked = str(portal_raw.get("selected_network") or "").strip().lower().replace(" ", "_")
    return _SCRAPE_NETWORK.get(picked)


def _mmddyyyy(text) -> str | None:
    """'Oct 13, 1986' / 'January 1, 2026' → '10/13/1986'; None for anything else."""
    value = " ".join(str(text or "").replace(".", "").split())
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%b %d %Y", "%B %d %Y"):
        try:
            return datetime.strptime(value, fmt).strftime("%m/%d/%Y")
        except ValueError:
            continue
    return None


def prefill_export(portal_raw: dict) -> dict:
    """
    The portal prints dates as "Oct 13, 1986". The Fill Form's date fields and
    the scrape store's patient match take MM/DD/YYYY, so the date of birth and
    the effective date are restated that way (Patient Eff Date was left blank,
    and the scrape was stored without a usable DOB). Fill Form only: the audit
    reads the export as sent.
    """
    info = portal_raw.get("patient_info") if isinstance(portal_raw, dict) else None
    if not isinstance(info, dict):
        return portal_raw
    recast = {}
    for key in ("date_of_birth", "effective_date"):
        found = _mmddyyyy(info.get(key))
        if found:
            recast[key] = found
    if not recast:
        return portal_raw
    return {**portal_raw, "patient_info": {**info, **recast}}


_FREQ_SPAN_RE = re.compile(
    r"^\s*(\d+)\s*x\s+per\s+(\d+)?\s*(months?|days?)\b", re.IGNORECASE)


def form_frequency(value) -> str | None:
    """
    A grid Frequency in the portal's own span, as the team writes it:

      "1x Per 60 Months"           → 1X60Months  (the sheet's wording; the shared
                                                  reading made it 1X5Year)
      "3x Per Day - 3 out of 3 …"  → 3X1Day      (the shared reading made it 3X1Month)
      "Frequency not available"    → the form's own "Frequency not available"
                                     option (a covered code the portal gives no
                                     frequency for), not "No Frequency"

    Years, benefit periods, lifetime and NC go to the shared reading (None).
    """
    text = str(value or "").strip()
    if text.lower() == "frequency not available":
        return "Frequency not available"
    m = _FREQ_SPAN_RE.match(text)
    if not m:
        return None
    count, span, unit = m.group(1), m.group(2) or "1", m.group(3).lower()
    if unit.startswith("month"):
        return f"{count}X{span}Months"
    return f"{count}X{span}Day"


# ══════════════════════════════════════════════════════════════════════════════
#  FILL FORM CELLS THE SHEET DOESN'T PRINT (or the NJ spec doesn't read)
# ══════════════════════════════════════════════════════════════════════════════
#
# Read exactly like the audit's spec rows (same readers), but only filled.

_GRID = "Coverage by CDT Code"


def _cell(key, row_key, label, aspect, portal):
    return {"key": key, "label": label, "kind": {"age": "agelimit", "freq": "frequency"}[aspect],
            "section": _GRID, "portal": portal, "derived": True, "row_key": row_key,
            "aspect": aspect}


FORM_ONLY_SPEC = [
    # PREVENTIVE(D0120)% / BASIC(D2160)% / MAJOR(D2740)%: the exact code's %,
    # as the sheet's "D0120 Preventative" row reads it; Not Covered gives 0.
    {"key": "pct_prev",  "label": "Preventive (D0120)%", "kind": "pct", "section": "Insurance",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "Basic (D2160)%",      "kind": "pct", "section": "Insurance",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "Major (D2740)%",      "kind": "pct", "section": "Insurance",
     "portal": ("code", "D2740")},
    # D4381 Arestin: on the form and on the team's sheet (NC 0), not in the NJ spec.
    {"key": "d4381", "label": "D4381 Arestin", "kind": "pct", "section": _GRID,
     "portal": ("code", "D4381")},
    _cell("d4381__freq", "d4381", "D4381 Arestin · Frequency", "freq",
          ("codefield", "frequency_limit", "D4381")),
    # The NJ spec reads no Frequency for D4260; the sheet has one (1X3Years).
    _cell("d4260__freq", "d4260", "D4260 Osseous Surgery · Frequency", "freq",
          ("codefield", "frequency_limit", "D4260")),
    # D1510's Age Limit: 0 when it is not covered (the shared 11/25 rule needs the cell).
    _cell("d1510__age", "d1510", "D1510 Space Maintainer · Age Limit", "age",
          ("codefield", "age_limit", "D1510")),
    # Ortho Coverage's Age Limit: the audit's ortho age reader ("Age limit:
    # None" → 99, as the sheet has it).
    _cell("ortho_coverage__age", "ortho_coverage", "Ortho Coverage · Age Limit", "age", "_ortho_age"),
]


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year and Ortho Maximum
    Covered, and the Prep or Seat question, which the audit reads under NJ's
    own spec keys the shared form map doesn't know.
    """
    from ...prefill import POLICY_NUMBER_FIELD

    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    ml = (view or {}).get("metlife_data") or {}
    meta = (view or {}).get("_nj_meta") or {}

    # RELATION TO INSURED — only the relationship the portal states (Smile's
    # PR #97: the old "Benefits for <name>" match made a spouse Self; Riccobene
    # DD NJ fill report 12/15, Casey Daino: Spouse). Not stated: blank.
    patient_info = (values.get("_raw") or {}).get("patient_info") or {}
    add("demographic.relationToInsured", _relation_to_insured(patient_info.get("relationship")),
        "appointment", "patient_info.relationship", "Relation to Insured")

    # POLICY NUMBER — the portal's subscriber number (DD NJ fill report, 12/15).
    add(POLICY_NUMBER_FIELD, str(patient_info.get("subscriber_number") or "").strip(),
        "appointment", "patient_info.subscriber_number", "Policy Number")

    # PLAN TYPE — "PPO Plus Premier" / "Delta Dental PPO" → PPO; DeltaCare
    # (a DHMO) → HMO. Any other plan type is left to the user.
    plan_type = str((ml.get("plan_details") or {}).get("plan_type") or "")
    kind = None
    if re.search(r"\bPPO\b", plan_type, re.IGNORECASE):
        kind = "PPO"
    elif re.search(r"\bD?HMO\b|deltacare", plan_type, re.IGNORECASE):
        kind = "HMO"
    add("insuranceDetails.planType", kind, "plan", "patient_info.plan_type", "Plan Type")

    # CALENDAR/FISCAL YEAR — the service year: Jan 1 – Dec 31 is Calendar,
    # any other year ("May 1, 2026 through Apr 30, 2027") is Fiscal.
    if meta.get("benefit_period_start"):
        add("insuranceDetails.calendarorfiscal",
            "Calendar" if meta.get("benefit_period_calendar") else "Fiscal",
            "plan", "patient_info.service_year", "Calendar/Fiscal Year")

    # ORTHO MAXIMUM COVERED — the audit's reading (an orthodontic maximum
    # above $0, which the NJ portal prints as a lifetime one).
    add("benefitsInfo.orthoMaximumCovered", values.get("ortho_maximum_covered"),
        "appointment", "ortho_maximum_covered", "Ortho Maximum Covered")

    # ARE MAJOR SERVICES PAID ON PREP OR SEAT DATE? — the audit's reading.
    seat = values.get("major_paid_prep_or_seat")
    if seat:
        out.append({"question": "AreMajorServicesPaidonPreporSeatdate?", "value": seat,
                    "level": "plan", "source": "major_paid_prep_or_seat",
                    "label": "Are Major Services Paid on Prep or Seat date?"})

    out += _fill_report_1215(view, values)
    return out


_RELATIONS = (
    (r"\b(?:spouse|husband|wife|domestic\s+partner)\b", "Spouse"),
    (r"\b(?:child|children|son|daughter|dependent|student)\b", "Dependent"),
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
)


def _relation_to_insured(value) -> str | None:
    text = str(value or "").strip()
    return next((option for pattern, option in _RELATIONS if re.search(pattern, text, re.IGNORECASE)), None)


def _procedure_pays(proc: dict | None) -> bool | None:
    """Above 0% → True; Not Covered / 0% → False; not looked up → None."""
    if not proc:
        return None
    level = str(proc.get("benefit_level") or "")
    if re.search(r"not\s*covered", level, re.IGNORECASE):
        return False
    m = re.search(r"(\d+(?:\.\d+)?)\s*%?", level)
    return float(m.group(1)) > 0 if m else None


def _fill_report_1215(view: dict, values: dict) -> list[dict]:
    """
    Riccobene's DD NJ fill report (12/15, Casey Daino), questions left blank
    though the portal states them:

      * Pre-Molars Covered?: D1351 not covered ("Sealants: Not A Covered
        Benefit") → No; a covered D1351 naming bicuspids / premolars → Yes,
        molars only → No.
      * Posterior composite downgrade? (D2391): an alternate benefit stated
        against D2391 → Yes; the amalgam (D2160) and the posterior composite
        each paid as themselves → No (D2391 80%, no "covered as Amalgam"
        note); anything else says nothing (Star's reading). The audit's
        breakdown answers it, but the Fill Form's reading never got it.
    """
    from ...prefill import GRID_QUESTIONS, premolar_answer

    procs = {str(p.get("procedure_code") or "").upper(): p
             for p in ((view or {}).get("benefit_coverage") or {}).get("procedures") or []
             if isinstance(p, dict)}
    out = []

    def question(key, value, source, label):
        if value and key not in values:
            out.append({"question": GRID_QUESTIONS[key], "value": value, "level": "plan",
                        "source": source, "label": label})

    sealant = procs.get("D1351")
    covered = _procedure_pays(sealant)
    if covered is not None:
        question("pre_molars_covered", premolar_answer((sealant or {}).get("limitation"), covered),
                 "D1351 lookup", "Pre-Molars Covered?")

    composite, amalgam = procs.get("D2391"), procs.get("D2160")
    if composite and composite.get("alternate_benefit"):
        question("posterior_composite_downgrade", "Yes", "D2391 alternate benefit", "D2391")
    elif (composite and amalgam and not amalgam.get("alternate_benefit")
          and _procedure_pays(composite) and _procedure_pays(amalgam)):
        question("posterior_composite_downgrade", "No", "D2391 / D2160 each paid as itself", "D2391")
    return out
