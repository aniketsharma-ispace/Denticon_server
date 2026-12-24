"""
Delta Dental of New Jersey's part of the Sabrina Fill Form prefill (12/02).

sabrina/dentologie/prefill.py does the common work and calls these.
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
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    ml = (view or {}).get("metlife_data") or {}
    meta = (view or {}).get("_nj_meta") or {}

    # RELATION TO INSURED — the patient is the subscriber when the portal's
    # "Benefits for <name>" is the subscriber. A dependent may be a spouse or
    # a child, which the portal doesn't say: left to the user.
    if str((ml.get("patient") or {}).get("relationship") or "").strip().lower() == "subscriber":
        add("demographic.relationToInsured", "Self", "appointment",
            "patient_info.patient_name", "Relation to Insured")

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
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  WHAT THE WEBSITE STATES (Affinity's 12/23 readings, Dentologie 12/24)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/24 (Dentologie; Affinity 12/23): yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

# DD NJ's missing-tooth reader is its own (Neha, PR #81; Pearl Street's 12/22).
FORM_ONLY_SPEC += [
    {"key": "q_missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno",
     "section": "Clauses", "portal": "_missing_tooth"},
]

def _fill_report_1223(view: dict, values: dict) -> list[dict]:
    """
    INS PLAN NAME: the plan type (12/24). Full Time Student / Dependent Age Limit: student_eligibility /
    dependent_eligibility ("Through age 26" → 26); Subscriber Age Limit?: the
    ortho age limit DD NJ states (none → NAL) where ortho is covered.
    """
    from ...prefill import plan_age_cells, subscriber_age_cell
    raw = values.get("_raw") or {}
    info = raw.get("patient_info") or {}
    out = []
    # INS PLAN NAME — the plan type DD NJ prints ("PPO Plus Premier"), as the
    # 12/24 fill report reads it (DD INS sends its primary_patient.plan).
    plan = str((((view or {}).get("metlife_data") or {}).get("plan_details") or {}).get("plan_type") or "").strip()
    if plan:
        out.append({"name": "insuranceDetails.planName", "value": plan, "level": "plan",
                    "source": "patient_info.plan_type", "label": "INS Plan Name"})
    # Xray_Bitewings: D0274 listed "0x Per Calendar Year" with "Alternate
    # benefit applies" (paid as D0272) states no limit of its own; the Bitewing
    # X-Rays class's "Frequency: 1 per 1 Service Year" is the bitewings' limit
    # (12/23 fill report: "1X1Year").
    d0274 = next((p for p in raw.get("procedure_lookup") or [] if isinstance(p, dict)
                  and str(p.get("code") or "").upper() == "D0274"), None)
    if d0274 and re.match(r"\s*0x\b", str(d0274.get("frequency") or ""), re.IGNORECASE) and \
            "alternate benefit" in str(d0274.get("coverage_type") or "").lower():
        rows = [r for block in raw.get("eligible_benefits") or [] if isinstance(block, dict)
                for r in (block.get("rows") or [block])]
        for row in rows:
            if isinstance(row, dict) and str(row.get("benefit_class") or "").strip().lower() == "bitewing x-rays":
                m = re.search(r"frequency:\s*(\d+)\s+per\s+(\d+)\s+(?:service\s+|calendar\s+|benefit\s+)?year",
                              str(row.get("services_and_usage") or ""), re.IGNORECASE)
                if m:
                    out.append({"code": "D0274", "column": "frequency", "value": f"{m.group(1)}X{m.group(2)}Year",
                                "level": "plan", "replace": True, "label": "Xray_Bitewings · Frequency",
                                "source": "eligible_benefits[Bitewing X-Rays] (D0274 alternate benefit, 0x)"})
                break
    out += plan_age_cells(info.get("student_eligibility"), info.get("dependent_eligibility"),
                          "patient_info (student / dependent eligibility)")
    covered = re.search(r"[1-9]", str(values.get("ortho_coverage") or "")) and \
        not re.search(r"not\s*covered", str(values.get("ortho_coverage") or ""), re.IGNORECASE)
    if covered:
        age = values.get("ortho_dep_age") or values.get("dep_age_limit")
        if age not in (None, ""):
            out += subscriber_age_cell(age, "ortho age limit (DD NJ states one limit for all members)")
    return out


_form_only_1216 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1216(view, values) or [])
    try:
        out += _fill_report_1223(view, values)
    except Exception:          # a 12/23 reading must never sink the others
        pass
    return out
