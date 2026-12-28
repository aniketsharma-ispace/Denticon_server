"""
Delta Dental Office Toolkit's part of the Sabrina Fill Form prefill.

sabrina/riccobene/prefill.py does the common work and calls these.
Change the Toolkit here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import re

from ....smile_delta_rules import no_tooth_replacement, shared_perio_frequency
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
    out += _fill_report_1215(raw, values)
    from ...prefill import FORM_QUESTIONS
    # Smile's 12/21 rule, here since 12/28: No where the plan pays for no tooth
    # replacement.
    if no_tooth_replacement(view, values):
        out.append({"question": FORM_QUESTIONS["missing_tooth"][0], "value": "No", "level": "plan",
                    "source": "no tooth replacement covered", "label": "Does Missing Tooth Clause Apply?"})
    from ...prefill import _frequency
    out += shared_perio_frequency(raw, values, _frequency)      # Pearl Street's rule, here since 12/28
    return out


_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),
    (r"child|\bson\b|daughter", "Child"),
    (r"dependent|student", "Dependent"),
)

# initialPayType → the ortho "$/%" (Toolkit fill report, 12/15: "Percentage" → %).
_INITIAL_PAY = {"p": "%", "percentage": "%", "a": "$", "amount": "$", "d": "$", "dollar": "$"}


def _results(raw: dict) -> dict:
    search = ((raw.get("coverages") or {}).get("procedure_code_search") or {})
    return {str(r.get("procedureCode") or "").upper(): r for r in search.get("results") or []
            if isinstance(r, dict)}


def _limits(result) -> str:
    return " ".join(str(x) for x in (result or {}).get("applicable_limitations") or [] if x).strip()


def _covered(values: dict, code: str) -> bool | None:
    pct = str(values.get(code.lower()) or "").strip()
    if not pct:
        return None
    if re.search(r"not\s*covered", pct, re.IGNORECASE):
        return False
    # "50%" / "100%": _num refuses the percent sign.
    m = re.search(r"\d+(?:\.\d+)?", pct)
    return float(m.group()) > 0 if m else None


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=\.)\s+", str(text or "")) if s.strip()]


def _prophy_perio_share(results: dict) -> str | None:
    """
    D4910/D1110 share frequency?: one sentence limiting cleanings and
    periodontal maintenance together → Yes; a sentence of its own for
    periodontal prophylaxes ("Prophylaxes (cleanings) are payable twice per
    calendar year." / "Periodontal prophylaxes are payable twice per calendar
    year.") or one granting them on top of the cleanings → No.
    """
    sentences = _sentences(_limits(results.get("D1110")) + " " + _limits(results.get("D4910")))
    perio = [s for s in sentences if re.search(r"periodontal\s+(?:prophylax|maintenance)", s, re.IGNORECASE)]
    cleaning = [s for s in sentences if re.search(r"prophylax|cleaning", s, re.IGNORECASE) and s not in perio]
    if not perio:
        return None
    if cleaning or any(re.search(r"\badditional\b|in\s+addition", s, re.IGNORECASE) for s in perio):
        return "No"
    if any(re.search(r"\bcleanings?\b|(?<!periodontal )prophylax", s, re.IGNORECASE) for s in perio):
        return "Yes"
    return None


def _subscriber_ortho_age(raw: dict) -> str | None:
    """
    The subscriber's ortho age limit: orthoAgeLimitConfig's subscriberMaxAge
    for the export's network, less one ("subscriberMaxAge 26, Birth Day" is the
    page's "covered for age 25 and under"), as Jefferson reads it. On
    Riccobene's form, 99 (no ceiling; Jefferson writes 98) is "No Age Limit"
    and 0 (the subscriber has no ortho) is "Not Covered", as for its other
    carriers.
    """
    from ...prefill import NO_AGE_LIMIT, NOT_COVERED_AGE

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
        return NO_AGE_LIMIT
    return str(top - 1) if top > 1 else NOT_COVERED_AGE


def _fill_report_1215(raw: dict, values: dict) -> list[dict]:
    """
    Riccobene's Toolkit fill report (12/15, appointment 688507), fields left
    blank though the export states them:

      * RELATION TO INSURED: the selected member's relationship ("Spouse").
      * Day: the general maximum's benefit period start ("01/01/2026" → 1), as Star reads it.
      * INS PLAN NAME: Client Benefit Information's product.
      * $/%: the ortho payment schedule's initialPayType ("Percentage" → %).
      * Pre-Molars Covered?: D1351's limitation ("first and second permanent
        molars" → No; bicuspids / premolars → Yes).
      * D0140/D0160 share frequency?: both under one exam limitation (the same
        text on both) → Yes.
      * D0210/D0330 shared frequency?: one limitation naming full mouth x-rays
        and the panorex on both codes → Yes.
      * D4910/D1110 share frequency?: see _prophy_perio_share.
      * Subscriber Age Limit?: orthoAgeLimitConfig's subscriber age (25; 99 →
        No Age Limit, 0 → Not Covered). The engine answers D8090's covered
        column from it.
    """
    from ...prefill import GRID_QUESTIONS, ORTHO_MAX_UNIT_FIELD, premolar_answer

    out = []
    results = _results(raw)

    def field(name, value, level, source, label):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    def question(key, value, source, label):
        if value and key not in values:
            out.append({"question": GRID_QUESTIONS[key], "value": value, "level": "plan",
                        "source": source, "label": label})

    details = raw.get("member_details") or {}
    member = details.get("selectedMember")
    if not isinstance(member, dict):
        member = next((m for m in details.get("members") or [] if isinstance(m, dict) and m.get("selected")), {})
    relationship = str(member.get("relationship") or "")
    field("demographic.relationToInsured",
          next((o for p, o in _RELATIONS if re.search(p, relationship, re.IGNORECASE)), None) if relationship else None,
          "appointment", "member_details.selectedMember.relationship", "Relation to Insured")

    rows = [r for r in ((raw.get("maximums_and_deductibles") or {}).get("rows") or []) if isinstance(r, dict)]
    general = [r for r in rows if str(r.get("type") or "").lower() == "maximum"
               and "ortho" not in str(r.get("category") or "").lower()]
    for r in general or rows:
        m = re.match(r"\s*\d{1,2}/(\d{1,2})/\d{2,4}", str(r.get("from") or ""))
        if m and 1 <= int(m.group(1)) <= 31:
            field("insuranceDetails.planDay", str(int(m.group(1))), "plan", "maximums_and_deductibles.rows.from",
                  "Day")
            break

    benefit = (raw.get("more_information") or {}).get("client_benefit_information") or {}
    field("insuranceDetails.planName", str((benefit.get("display_fields") or {}).get("product") or "").strip(),
          "plan", "client_benefit_information.product", "INS Plan Name")

    sched = (raw.get("ortho_information") or {}).get("orthoPaymentSchedule") or {}
    pay = (sched.get("initialPayType") or {}) if isinstance(sched, dict) else {}
    unit = _INITIAL_PAY.get(str(pay.get("value") or "").strip().lower()) or \
        _INITIAL_PAY.get(str(pay.get("code") or "").strip().lower())
    if _covered(values, "ortho_coverage") and unit:
        field(ORTHO_MAX_UNIT_FIELD, unit, "appointment", "orthoPaymentSchedule.initialPayType", "$/% (ortho)")

    sealed = _covered(values, "d1351")
    if sealed is not None:
        question("pre_molars_covered", premolar_answer(_limits(results.get("D1351")), sealed),
                 "D1351 limitation", "Pre-Molars Covered?")

    exam, other = _limits(results.get("D0140")), _limits(results.get("D0160"))
    if _covered(values, "d0140") and exam and exam == other:
        question("d0140_d0160_share_freq", "Yes", "D0140 / D0160 limitation", "D0140/D0160 share frequency?")

    fmx, pano = _limits(results.get("D0210")), _limits(results.get("D0330"))
    if (fmx and fmx == pano and re.search(r"full\s+mouth|complete\s+series", fmx, re.IGNORECASE)
            and re.search(r"panorex|panoramic", fmx, re.IGNORECASE)):
        question("d0210_d0330_share_freq", "Yes", "D0210 / D0330 limitation", "D0210/D0330 shared frequency?")

    if _covered(values, "d1110") and _covered(values, "d4910"):
        question("d4910_d1110_share_freq", _prophy_perio_share(results), "D1110 / D4910 limitation",
                 "D4910/D1110 share frequency?")

    age = _subscriber_ortho_age(raw)
    if age is not None and _covered(values, "ortho_coverage"):
        out.append({"code": "SubscriberAgeLimit?", "column": "ageLimit", "value": age, "level": "plan",
                    "source": "orthoAgeLimitConfig.subscriberMaxAge", "label": "Subscriber Age Limit?"})
    return out


# A covered D1206 / D1208 whose Toolkit rules state no age limit fills Age
# Limit 99, the form's "no age limit" (AI Extension Findings 12/03, Apps
# 350005 / 350035: left blank). A stated age, and a code at 0% / Not Covered
# (the shared engine gives it 0), are left alone.
_NO_AGE_LIMIT_CODES = ("D1206", "D1208")
# The sealant and space maintainer age cells this form has: 99 where the website
# says "no age limitation" (user 12/23, every client; sabrina/toolkit_no_age.py).
_NO_AGE_STATED_ROWS = {"D1351": ("D1351",)}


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
