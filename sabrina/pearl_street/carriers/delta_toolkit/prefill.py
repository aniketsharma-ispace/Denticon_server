"""
Delta Dental Office Toolkit's part of the Sabrina Fill Form prefill.

sabrina/pearl_street/prefill.py does the common work and calls these.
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
    out += _fill_report_1216(raw, values)
    out += _website_questions_1222(raw, values)
    out += _tracker_1230(values)
    from ...prefill import FORM_QUESTIONS
    # Smile's 12/21 rule, here since 12/28: No where the plan pays for no tooth
    # replacement.
    if no_tooth_replacement(view, values):
        out.append({"question": FORM_QUESTIONS["missing_tooth"][0], "value": "No", "level": "plan",
                    "source": "no tooth replacement covered", "label": "Does Missing Tooth Clause Apply?"})
    return out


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
#  12/16 FILL REPORT
# ══════════════════════════════════════════════════════════════════════════════

def _results(raw: dict) -> dict:
    search = (raw.get("coverages") or {}).get("procedure_code_search") or {}
    return {str(r.get("procedureCode") or "").upper(): r for r in search.get("results") or []
            if isinstance(r, dict)}


def _pct_covered(value) -> bool | None:
    text = str(value or "").strip()
    if not text:
        return None
    if re.search(r"not\s*covered", text, re.IGNORECASE):
        return False
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group()) > 0 if m else None


def _subscriber_ortho_age(raw: dict) -> str | None:
    """
    The subscriber's ortho age limit: orthoAgeLimitConfig's subscriberMaxAge
    for the export's network, less one ("subscriberMaxAge 19, Birth Day" is
    the page's "covered for age 18 and under"), as Jefferson and Riccobene
    read it. 99 and above is no ceiling (NAL). 0 or 1 (the subscriber has no
    ortho) sends nothing: no age for what is not covered.
    """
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


def _shared_perio_frequency(raw: dict, values: dict) -> list[dict]:
    """
    D4910_Shared_Freq_Prophy · Frequency: D1110's, where D4910 states no
    frequency of its own and the Toolkit's service history for D4910 is
    exactly D1110's (fill report, 12/16: "D4910 used up by the same two D1110
    dates -> 2X1Year"), the portal's sign that one limit counts both. Any
    other case keeps D4910's own reading (Jefferson's rule, 12/07: D4910
    does not take D1110's frequency by default).
    """
    results = _results(raw)
    perio, prophy = results.get("D4910") or {}, results.get("D1110") or {}
    if [x for x in perio.get("frequency") or [] if x] or not _pct_covered(values.get("d4910")):
        return []
    perio_dates = {d for d in perio.get("utilization_history") or [] if d}
    prophy_dates = {d for d in prophy.get("utilization_history") or [] if d}
    if not perio_dates or perio_dates != prophy_dates:
        return []
    from ...prefill import _frequency
    donor = _frequency(values.get("d1110__freq"))
    if not donor or not re.match(r"\d+X", donor):
        return []
    return [{"code": "D4910", "column": "frequency", "value": donor, "level": "plan", "replace": True,
             "source": "d1110__freq (D4910 history = D1110 history)", "label": "D4910_Shared_Freq_Prophy · Frequency"}]


def _fill_report_1216(raw: dict, values: dict) -> list[dict]:
    """
    Fields Pearl Street's 12/16 Toolkit fill report found blank although the
    export states them: Subscriber Age Limit and D4910_Shared_Freq_Prophy's
    Frequency. Relation to Insured is form_only's and History NH the engine's
    (Smile's port, 12/16).
    """
    from ...prefill import subscriber_age_cell

    out = []
    if _pct_covered(values.get("ortho_coverage")):
        age = _subscriber_ortho_age(raw)
        if age:
            out += subscriber_age_cell(age, "ortho_information.orthoAgeLimitConfig.subscriberMaxAge")
    out += _shared_perio_frequency(raw, values)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/22 — YES/NO ROWS FROM WHAT THE WEBSITE STATES
# ══════════════════════════════════════════════════════════════════════════════
# User 12/22: "fill what the website states for every Pearl carrier". The
# engine reads most rows itself (prefill._website_answers); this carrier's own
# field names / readings for the rest. Items go out under the engine's
# WEBSITE_QUESTIONS keys.

# The Toolkit's own prep / seat reading; its downgrade wording is the code's
# limitation ("Inlays are not covered services and will be optioned to an
# amalgam").
FORM_ONLY_SPEC += [
    {"key": "q_major_paid_on", "label": "Major services paid on (Prep / Seat)", "kind": "text",
     "section": "Clauses", "portal": "_toolkit_major_payment_timing"},
    *[{"key": f"q_alt_{code.lower()}", "label": f"{code} · alternate benefit", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "limitation", code)}
      for code in ("D2620", "D2630", "D2642", "D2643", "D2740")],
]


def _website_questions_1222(raw: dict, values: dict) -> list[dict]:
    """
    Does the Birthday rule apply? (COB payment order "Birthday" → Yes, another
    order → No); D4910_Shared_Freq_Prophy (D4910's service history exactly
    D1110's, the Toolkit's sign that one limit counts both → Yes); Is D8670 …
    adult dentition a covered benefit? (subscriberMaxAge 0 or 1: the
    subscriber has no ortho → No).
    """
    out = []
    order = str(((((raw.get("more_information") or {}).get("cob_information") or {})
                  .get("cobConfig") or {}).get("paymentOrdertype")) or "").strip()
    if order:
        out.append({"question": "birthday_rule", "value": "Yes" if "birthday" in order.lower() else "No",
                    "level": "plan", "source": "cob_information.cobConfig.paymentOrdertype"})
    results = _results(raw)
    perio = {d for d in (results.get("D4910") or {}).get("utilization_history") or [] if d}
    prophy = {d for d in (results.get("D1110") or {}).get("utilization_history") or [] if d}
    if perio and perio == prophy:
        out.append({"code": "Sabrina007", "column": "covered", "value": "Yes", "level": "plan",
                    "source": "D4910 history = D1110 history", "label": "D4910_Shared_Freq_Prophy"})
    info = raw.get("ortho_information") or {}
    configs = [c for c in info.get("orthoAgeLimitConfig") or [] if isinstance(c, dict)]
    if configs and _pct_covered(values.get("ortho_coverage")):
        network = str(raw.get("selected_network") or info.get("network") or "").strip().lower()
        config = next((c for c in configs if network and network in
                       [str(n).strip().lower() for n in c.get("networks") or []]), configs[0])
        try:
            top = int(str(config.get("subscriberMaxAge")).strip())
        except (TypeError, ValueError):
            top = None
        if top is not None and top <= 1:
            out.append({"question": "adult_ortho", "value": "No", "level": "plan",
                        "source": "ortho_information.orthoAgeLimitConfig.subscriberMaxAge"})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/30 — WEB EXTENSION TRACKER (App 337852)
# ══════════════════════════════════════════════════════════════════════════════

# "Make coverages Column, Freq & % Blank": the downgrade rows and "Are crowns
# ( D2740 ) downgraded ?". The Crown D2740 row keeps its Frequency and %.
BLANK_ROWS = ("D2620", "D2630", "D2642", "D2643")
BLANK_QUESTIONS = ("crowns_downgraded",)

# Defaults, whatever the website states. $/% is orthoAmountFlag on the form.
_DEFAULTS_1230 = (
    ("insuranceDetails.timelyfilinglimit", "12 Months / 1 Year", "Timely Filing Limit"),
    ("insuranceDetails.preAuthRequiredAmount", "250", "Pre-Authorize Over"),
    ("insuranceDetails.orthoAmountFlag", "Suggested", "$/%"),
)


def _tracker_1230(values: dict) -> list[dict]:
    """
    The defaults above, and Is this for Bruxism Only?: No when D9944 and D9945
    are both not covered, Yes when both are covered. One of each, or a code the
    website doesn't state: blank (not decided).
    """
    out = [{"name": name, "value": value, "level": "plan", "source": "default (12/30)", "label": label}
           for name, value, label in _DEFAULTS_1230]
    guards = {_pct_covered(values.get(key)) for key in ("d9944", "d9945")}
    if guards in ({True}, {False}):
        out.append({"question": "bruxism_only", "value": "Yes" if guards == {True} else "No",
                    "level": "plan", "source": "D9944 / D9945 coverage"})
    return out
