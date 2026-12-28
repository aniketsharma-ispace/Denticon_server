"""
Delta Dental Office Toolkit's part of the Sabrina Fill Form prefill.

sabrina/dentologie/prefill.py does the common work and calls these.
Change the Toolkit here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import re

from ....smile_delta_rules import no_tooth_replacement
from ....toolkit_no_age import cells as _no_age_stated

# Out-of-network names the Toolkit uses: "Nonparticipating Dentist", and on
# Medicare Advantage plans "Non-PPO Dentist" (extension 1.58).
_OUT_OF_NETWORK_RE = re.compile(r"\bnon[\s-]?(?:participating|par|ppo)\b", re.IGNORECASE)


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Since extension 1.53 the pop-up picks PPO,
    Premier or Non-participating Dentist before the crawl, and the export holds
    that network's benefits only (`selected_network`): PPO and Premier Dentist
    are "In", Nonparticipating Dentist is "Out". None for an older export that
    holds every network, which the user's IN OR OON pick reads as before.
    """
    from .portal import _portal_normalized
    meta = _portal_normalized(portal_raw).get("_toolkit_meta") or {}
    network = str(meta.get("export_network") or "").strip()
    if not network:
        return None
    if _OUT_OF_NETWORK_RE.search(network):
        return "Out"
    if re.search(r"\b(?:ppo|premier)\b", network, re.IGNORECASE):
        return "In"
    return None


def form_frequency(value) -> str | None:
    """
    A covered code whose frequency the Toolkit doesn't state is read as
    "Frequency not available", and the form has that option: fill it as is,
    not as "No Frequency" (AI Automation QA 1, 12/01). "No Frequency" stays for
    a code the Toolkit says has no limit ("no time limitation"). None hands
    every other value to the shared reading.
    """
    if str(value or "").strip().lower() == "frequency not available":
        return "Frequency not available"
    return None


# ══════════════════════════════════════════════════════════════════════════════
#  FILL FORM CELLS THE SHEET DOESN'T PRINT (11/25 review)
# ══════════════════════════════════════════════════════════════════════════════
#
# Read exactly like the audit's spec rows (same readers, same rules), but only
# filled: the Sabrina sheet has no such cell, so the audit never sees them.

_GRID = "Coverage by CDT Code"


def _cell(key, row_key, label, aspect, portal, **extra):
    return {"key": key, "label": label, "kind": {"age": "agelimit", "freq": "frequency"}[aspect],
            "section": _GRID, "portal": portal, "derived": True, "row_key": row_key,
            "aspect": aspect, **extra}


FORM_ONLY_SPEC = [
    # PREVENTIVE(D0120)% / BASIC(D2160)% / MAJOR(D2740)%: the exact code's %;
    # a Not Covered code gives 0 (RULES.md, plan-level % rows).
    {"key": "pct_prev",  "label": "Preventive (D0120)%", "kind": "pct", "section": "Insurance",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "Basic (D2160)%",      "kind": "pct", "section": "Insurance",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "Major (D2740)%",      "kind": "pct", "section": "Insurance",
     "portal": ("code", "D2740")},
    # D4381 Arestin: on the form, not on the sheet.
    {"key": "d4381", "label": "D4381 Arestin", "kind": "pct", "section": _GRID,
     "portal": ("code", "D4381")},
    _cell("d4381__freq", "d4381", "D4381 Arestin · Frequency", "freq",
          ("codefield", "frequency_limit", "D4381")),
    # The sheet prints no Frequency for D4260 and no Age Limit for D1510; the form has both.
    _cell("d4260__freq", "d4260", "D4260 Osseous Surgery · Frequency", "freq",
          ("codefield", "frequency_limit", "D4260")),
    _cell("d1510__age", "d1510", "D1510 Space Maintainer · Age Limit", "age",
          ("codefield", "age_limit", "D1510", "D1516"), toolkit_fallback=True),
    # Ortho Coverage's Age Limit: the audit's ortho age reader (orthoAgeLimitConfig).
    _cell("ortho_coverage__age", "ortho_coverage", "Ortho Coverage · Age Limit", "age", "_ortho_age"),
]


# The Toolkit's relationship words → Smile's RELATION TO INSURED options, as
# DD MO reads them: a child is "Child" (the panel falls back to "Dependent" on
# a form without it), the Toolkit's own "Dependent" is Dependent.
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),
    (r"child|\bson\b|daughter", "Child"),
    (r"dependent|student", "Dependent"),
)

# The Toolkit's ortho payment frequency → the form's Ortho Payment Timing option.
_ORTHO_TIMING = {
    "monthly": "Monthly", "quarterly": "Quarterly",
    "semi-annual": "Semi Yearly", "semiannual": "Semi Yearly", "semi annual": "Semi Yearly",
    "semi yearly": "Semi Yearly", "semi-yearly": "Semi Yearly",
    "annual": "Yearly", "annually": "Yearly", "yearly": "Yearly",
    "one time": "One Time", "lump sum": "One Time",
}


# "Equal Payments" (12/09): the schedule's interval after the first payment
# ("First Eligible Month", then "6 Months") → the form's timing. As Smile's.
_ORTHO_INTERVAL = {
    "1 month": "Monthly", "1 months": "Monthly", "monthly": "Monthly",
    "3 months": "Quarterly", "quarterly": "Quarterly",
    "6 months": "Semi Yearly", "semi-annual": "Semi Yearly", "semi annual": "Semi Yearly",
    "12 months": "Yearly", "annual": "Yearly", "yearly": "Yearly",
}


def _ortho_timing(sched: dict) -> str | None:
    """
    The form's Ortho Payment Timing from the Toolkit's payment schedule: its
    frequency when it names one (Monthly, Quarterly, …); for "Equal Payments",
    the interval between payments, the first interval after "First Eligible
    Month" (6 Months → Semi Yearly, user 12/09). Anything else: None.
    """
    freq = str((sched.get("paymentFrequencyType") or {}).get("value") or "").strip().lower()
    if freq in _ORTHO_TIMING:
        return _ORTHO_TIMING[freq]
    if freq != "equal payments":
        return None
    intervals = sorted((i for i in sched.get("orthoPaymentIntervalConfig") or [] if isinstance(i, dict)),
                       key=lambda i: i.get("paymentNumber") or 0)
    for item in intervals:
        value = str((item.get("paymentIntervalType") or {}).get("value") or "").strip().lower()
        if value and "first eligible" not in value:
            return _ORTHO_INTERVAL.get(value)
    return None


def _num(value) -> float | None:
    try:
        return float(str(value).replace("$", "").replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _ortho_used_cap(values: dict) -> list[dict]:
    """
    Ortho Used Amount above the ortho maximum (12/09, user: used 2000 under a
    1500 maximum, remaining 0): the maximum. Sabrina refuses a used amount
    above Ortho Maximum, so the stated one never stayed on the form.
    """
    o_max, o_used = _num(values.get("ortho_max")), _num(values.get("ortho_max_paid"))
    if o_max and o_used is not None and o_used > o_max:
        return [{"name": "benefitsInfo.orthoUsedAmount", "value": f"{o_max:g}", "replace": True,
                 "level": "appointment", "source": "ortho_max (used above it)",
                 "label": "Orthodontics Used Amount $"}]
    return []


def _calendar_from_dates(rows: list) -> str | None:
    """Calendar / Fiscal from the general maximum's from / to dates, else None."""
    general = next((r for r in rows if isinstance(r, dict)
                    and str(r.get("type") or "").lower() == "maximum"
                    and str(r.get("category") or "").strip().lower() == "general"), None)
    if not general:
        return None
    start = re.match(r"\s*(\d{1,2})/(\d{1,2})/\d{2,4}", str(general.get("from") or ""))
    end = re.match(r"\s*(\d{1,2})/(\d{1,2})/\d{2,4}", str(general.get("to") or ""))
    if not start:
        return None
    if (int(start.group(1)), int(start.group(2))) == (1, 1) and (
            not end or (int(end.group(1)), int(end.group(2))) == (12, 31)):
        return "Calendar"
    return "Fiscal"


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Plan Type, Calendar/Fiscal Year, Ortho Maximum Covered and Ortho Payment
    Timing, from the Toolkit export itself (11/25), and the perio maintenance
    after SRP default (12/01).
    """
    raw = values.get("_raw") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # RELATION TO INSURED — the member picked in All Family Members
    # (member_details.selectedMember.relationship), as the website says it
    # (AI Extension Findings 12/08, Apps 368250 / 375511: left blank).
    picked = (raw.get("member_details") or {}).get("selectedMember") or {}
    relation = str(picked.get("relationship") or "").strip() if isinstance(picked, dict) else ""
    add("demographic.relationToInsured",
        next((option for pattern, option in _RELATIONS if re.search(pattern, relation, re.I)), None)
        if relation else None,
        "appointment", "member_details.selectedMember.relationship", "Relation to Insured")

    # Plan Type — Client Benefit Information's product, e.g. "Delta Dental PPO
    # (Point-of-Service)" → PPO. Other products are left to the user.
    more = raw.get("more_information") or {}
    product = str(((more.get("client_benefit_information") or {}).get("display_fields") or {})
                  .get("product") or "")
    if re.search(r"\bPPO\b", product, re.IGNORECASE):
        add("insuranceDetails.planType", "PPO", "plan",
            "client_benefit_information.product", "Plan Type")

    # Calendar / Fiscal — Maximums and Deductibles' accumulation period:
    # "Calendar Year" is Calendar; any other year (Contract, Benefit, Plan) is Fiscal.
    period = str((raw.get("maximums_and_deductibles") or {}).get("accumulationPeriodType") or "").lower()
    # A period named without a year ("Benefit Period") is read off the general
    # maximum's dates: 01/01 – 12/31 is Calendar, any other start is Fiscal
    # (App 366225, 12/10: 04/01/2026 – 03/31/2027 was left blank).
    cal = "Calendar" if "calendar" in period else ("Fiscal" if "year" in period else None)
    if cal is None:
        cal = _calendar_from_dates((raw.get("maximums_and_deductibles") or {}).get("rows") or [])
    add("insuranceDetails.calendarorfiscal", cal, "plan",
        "maximums_and_deductibles.accumulationPeriodType", "Calendar/Fiscal Year")

    # Ortho Maximum Covered — the Orthodontic maximum row: lifetime → Lifetime,
    # otherwise Yearly.
    rows = (raw.get("maximums_and_deductibles") or {}).get("rows") or []
    ortho = [r for r in rows if isinstance(r, dict)
             and str(r.get("type") or "").lower() == "maximum"
             and "ortho" in str(r.get("category") or "").lower()]
    if ortho:
        lifetime = str(ortho[0].get("isLifetime")).strip().lower() == "true"
        add("benefitsInfo.orthoMaximumCovered", "Lifetime" if lifetime else "Yearly",
            "appointment", "maximums_and_deductibles.rows", "Ortho Maximum Covered")

    out += _ortho_used_cap(values)

    # Ortho Payment Timing — the ortho payment schedule's frequency, only when
    # the plan covers ortho (the schedule is printed even when it doesn't).
    covered = values.get("ortho_coverage")
    if covered and not re.search(r"not\s*covered|^0+%?$", str(covered), re.IGNORECASE):
        sched = (raw.get("ortho_information") or {}).get("orthoPaymentSchedule") or {}
        timing = _ortho_timing(sched) if isinstance(sched, dict) else None
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "ortho_information.orthoPaymentSchedule",
                        "label": "Ortho Payment Timing"})

    # When Is First Perio Maintenance Allowed After SRP? — the Toolkit never
    # states it: "Not available in website" by default (AI Automation QA 1, 12/01).
    out.append({"question": "WhenIsFirstPerioMaintenanceAllowedAfterSRP?",
                "value": "Not available in website", "level": "plan",
                "source": "default", "label": "When Is First Perio Maintenance Allowed After SRP ?"})

    out += _fluoride_no_age_limit(values)
    out += _no_age_stated(raw, values, _NO_AGE_STATED_ROWS)
    out += _student_age_cell(raw)
    from ...prefill import FORM_QUESTIONS
    # Smile's 12/21 rule, here since 12/28: No where the plan pays for no tooth
    # replacement.
    if no_tooth_replacement(view, values):
        out.append({"question": FORM_QUESTIONS["missing_tooth"][0], "value": "No", "level": "plan",
                    "source": "no tooth replacement covered", "label": "Does Missing Tooth Clause Apply?"})
    return out


def _student_age(raw: dict) -> str | None:
    """More Information's Age Limitations: the full-time student's age limit ("26")."""
    ages = ((raw.get("more_information") or {}).get("age_limitations") or {}).get("ageLimitations") or {}
    text = str(ages.get("studentMaxAgeLimit") or "").strip()
    return text if re.fullmatch(r"\d{1,3}", text) and int(text) > 0 else None


def _student_age_cell(raw: dict) -> list[dict]:
    """
    Full Time Student Required (If yes, specify Age Up to), Dentologie's
    BOT-CDQ-024 on the Orthodontics tab: the Toolkit's stated student age
    limit, read as Jefferson's copy reads it (12/17). Blank when not stated.
    """
    from ...prefill import STUDENT_AGE_ROW
    age = _student_age(raw)
    if not age:
        return []
    return [{"code": STUDENT_AGE_ROW, "column": "ageLimit", "value": age, "level": "plan",
             "source": "age_limitations.studentMaxAgeLimit",
             "label": "Full Time Student Required (If yes, specify Age Up to)"}]


# A covered D1206 / D1208 whose Toolkit rules state no age limit fills Age
# Limit 99, the form's "no age limit" (AI Extension Findings 12/03, Apps
# 350005 / 350035: left blank). A stated age, and a code at 0% / Not Covered
# (the shared engine gives it 0), are left alone.
_NO_AGE_LIMIT_CODES = ("D1206", "D1208")
# The sealant and space maintainer age cells this form has: 99 where the website
# says "no age limitation" (user 12/23, every client; sabrina/toolkit_no_age.py).
_NO_AGE_STATED_ROWS = {"D1351": ("D1351",), "D1510": ("D1510",)}


def _fluoride_no_age_limit(values: dict) -> list[dict]:
    out = []
    for code in _NO_AGE_LIMIT_CODES:
        key = code.lower()
        pct = str(values.get(key) or "").strip()
        m = re.search(r"\d+(?:\.\d+)?", pct)
        if not m or float(m.group()) <= 0 or re.search(r"not\s*covered", pct, re.IGNORECASE):
            continue
        if str(values.get(f"{key}__age") or "").strip():
            continue
        out.append({"code": code, "column": "ageLimit", "value": "99", "level": "plan",
                    "source": f"{key}__age", "label": f"{code} · Age Limit"})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  WHAT THE WEBSITE STATES (Affinity's 12/23 readings, Dentologie 12/24)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/24 (Dentologie; Affinity 12/23): yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

# The Toolkit's own prep / seat reading (Pearl Street's 12/22).
FORM_ONLY_SPEC += [
    {"key": "q_major_paid_on", "label": "Major services paid on (Prep / Seat)", "kind": "text",
     "section": "Clauses", "portal": "_toolkit_major_payment_timing"},
]


def _tk_results(raw: dict) -> dict:
    search = ((raw.get("coverages") or {}).get("procedure_code_search") or {})
    return {str(r.get("procedureCode") or "").upper(): r for r in search.get("results") or []
            if isinstance(r, dict)}


def _tk_lines(result, *keys) -> str:
    return " ".join(str(x) for k in keys for x in (result or {}).get(k) or [] if x)


def _tk_pct(value) -> float | None:
    text = str(value or "").strip()
    if re.search(r"not\s*covered", text, re.IGNORECASE):
        return 0.0
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group()) if m else None


def _tk_plan_limitations(raw: dict) -> list[str]:
    out = []
    for rec in (raw.get("exclusions_and_limitations") or {}).get("records") or []:
        if isinstance(rec, dict):
            out += [str(x) for x in rec.get("exclusionsAndLimitations") or [] if x]
    return out


def _tk_subscriber_ortho_age(raw: dict) -> str | None:
    """orthoAgeLimitConfig's subscriberMaxAge for the export's network, less one
    ("subscriberMaxAge 19, Birth Day" is "covered for age 18 and under"); 99+ →
    99 (NAL); 0 or 1 (no subscriber ortho) → nothing (Marquee's 12/16)."""
    info = raw.get("ortho_information") or {}
    configs = [c for c in info.get("orthoAgeLimitConfig") or [] if isinstance(c, dict)]
    network = str(raw.get("selected_network") or info.get("network") or "").strip().lower()
    config = next((c for c in configs if network and network in
                   [str(n).strip().lower() for n in c.get("networks") or []]), configs[0] if configs else None)
    try:
        top = int(str((config or {}).get("subscriberMaxAge")).strip())
    except (TypeError, ValueError):
        return None
    if top >= 99:
        return "99"
    return str(top - 1) if top > 1 else None


def _fill_report_1223(view: dict, values: dict) -> list[dict]:
    """
    The 12/23 Toolkit fill report:
      * INS PLAN NAME: the client benefit information's product (Marquee's).
      * ROLLOVER MAX: the "Maximum (Carryover)" row's individual amount.
      * PRE-AUTH REQUIRED?: claim reminders' "Pre-treatment Estimates are not
        required, but recommended" → Suggested; "… are required" → Yes;
        "… not required" → No.
      * $/% and ORTHO-AMOUNT-OR-PERCENT PAID ON INITIAL INSTALL: initialPayType
        Percentage → "%" and initialPaymentPercent (Marquee's).
      * Subscriber Age Limit?: subscriberMaxAge less one (Marquee's).
      * Full Time Student / Dependent Age Limit: Age Limitations'
        studentMaxAgeLimit / childMaxAgeLimit.
      * D4910_Shared_Freq_Prophy: D4910's limitation gives periodontal
        prophylaxes "additional" to the cleanings' limit → No.
      * Composite(resin)Fillings_posteriorTeeth?: "Composite resin …
        restorations on a posterior tooth is not covered" → No.
      * Waiting Period: (ortho): every covered ortho code's waiting period
        "N/A" → No (Jefferson's 12/14 reading).
      * Dentures/Partial Dentures frequency: the plan's "Full and partial
        dentures are limited to once in a ten year period" when no denture
        code is in the Toolkit's list.
    """
    from ...portals.delta_toolkit import _frequency_from_text
    from ...prefill import (ORTHO_INITIAL_FIELD, ORTHO_MAX_UNIT_FIELD, ROLLOVER_FIELD, plan_age_cells,
                            subscriber_age_cell)
    raw = values.get("_raw") or {}
    results = _tk_results(raw)
    out = []

    def field(name, value, source, label, level="plan"):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    def question(key, value, source):
        if value in ("Yes", "No"):
            out.append({"question": key, "value": value, "level": "plan", "source": source})

    benefit = (raw.get("more_information") or {}).get("client_benefit_information") or {}
    field("insuranceDetails.planName", str((benefit.get("display_fields") or {}).get("product") or "").strip(),
          "client_benefit_information.product", "INS Plan Name")

    for row in (raw.get("maximums_and_deductibles") or {}).get("rows") or []:
        if isinstance(row, dict) and "carryover" in str(row.get("type") or "").lower():
            amount = (row.get("individual") or {}).get("amount") if isinstance(row.get("individual"), dict) else None
            if isinstance(amount, (int, float)) and amount >= 0:
                field(ROLLOVER_FIELD, f"{amount:g}", "maximums_and_deductibles (Maximum (Carryover))",
                      "Rollover Max $")
            break

    for message in (raw.get("claim_reminders") or {}).get("messages") or []:
        text = str(message or "").lower()
        if "pre-treatment estimate" not in text and "pretreatment estimate" not in text:
            continue
        if re.search(r"not\s+required,?\s+but\s+(?:are\s+)?recommended", text):
            field("insuranceDetails.preAuthRequired", "Suggested", "claim_reminders", "Pre-Auth Required?")
        elif re.search(r"\bnot\s+required\b", text):
            field("insuranceDetails.preAuthRequired", "No", "claim_reminders", "Pre-Auth Required?")
        elif re.search(r"\bare\s+required\b", text):
            field("insuranceDetails.preAuthRequired", "Yes", "claim_reminders", "Pre-Auth Required?")
        break

    ortho = (_tk_pct(values.get("ortho_coverage")) or 0) > 0
    if ortho:
        age = _tk_subscriber_ortho_age(raw)
        if age:
            out += subscriber_age_cell(age, "ortho_information.orthoAgeLimitConfig.subscriberMaxAge")
        sched = (raw.get("ortho_information") or {}).get("orthoPaymentSchedule") or {}
        pay = (sched.get("initialPayType") or {}) if isinstance(sched, dict) else {}
        if str(pay.get("value") or "").strip().lower() == "percentage" or \
                str(pay.get("code") or "").strip().upper() == "P":
            try:
                pct = float(str(sched.get("initialPaymentPercent")).replace("%", "").strip())
            except (TypeError, ValueError):
                pct = None
            if pct and pct > 0:
                field(ORTHO_MAX_UNIT_FIELD, "%", "orthoPaymentSchedule.initialPayType", "$/% (ortho)", "appointment")
                field(ORTHO_INITIAL_FIELD, f"{pct:g}", "orthoPaymentSchedule.initialPaymentPercent",
                      "Ortho Amount or Percent Paid on Initial Install", "appointment")
        covered = [results[c] for c in ("D8010", "D8080", "D8090", "D8040") if c in results
                   and (_tk_pct(results[c].get("percentCovered")) or 0) > 0]
        if covered and all(str(r.get("waitingPeriod") or "").strip().upper() in ("N/A", "NA", "NONE")
                           for r in covered):
            question("ortho_waiting", "No", "D8010 / D8080 / D8090 waiting period")

    ages = ((raw.get("more_information") or {}).get("age_limitations") or {}).get("ageLimitations") or {}
    out += plan_age_cells(ages.get("studentMaxAgeLimit"), ages.get("childMaxAgeLimit"),
                          "age_limitations (studentMaxAgeLimit / childMaxAgeLimit)")

    perio = _tk_lines(results.get("D4910"), "applicable_limitations", "related_limitations")
    if results.get("D4910") and re.search(r"\badditional\s+periodontal\s+(?:prophylax|cleaning|maintenance)",
                                           perio, re.IGNORECASE):
        out.append({"code": "D4910", "column": "covered", "value": "No", "level": "plan",
                    "source": "D4910 limitation (additional periodontal prophylaxes)",
                    "label": "D4910_Shared_Freq_Prophy"})

    plan_lines = _tk_plan_limitations(raw)
    if any(re.search(r"composite[^.]{0,60}posterior\s+tooth[^.]{0,20}\bnot\s+covered", line, re.IGNORECASE)
           for line in plan_lines):
        question("composite_posterior", "No", "exclusions_and_limitations (posterior composites not covered)")

    if not any(c in results for c in ("D5110", "D5120", "D5211", "D5212", "D5213")):
        for line in plan_lines:
            if re.search(r"full\s+and\s+partial\s+dentures", line, re.IGNORECASE):
                freq = _frequency_from_text(line)
                if freq:
                    out.append({"code": "D5110", "column": "frequency", "value": freq, "level": "plan",
                                "source": "exclusions_and_limitations (full and partial dentures)",
                                "label": "Dentures/Partial Dentures · Frequency"})
                break
    return out


_form_only_1216 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1216(view, values) or [])
    try:
        out += _fill_report_1223(view, values)
    except Exception:          # a 12/23 reading must never sink the others
        pass
    return out
