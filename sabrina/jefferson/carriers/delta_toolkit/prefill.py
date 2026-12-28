"""
Delta Dental Office Toolkit's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work and calls these.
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
    # Scaling Root Planing's Age Limit, filled by the engine's tracker_1217.
    {"key": "qrow__d4341_age", "label": "Scaling Root Planing · Age Limit", "kind": "agelimit",
     "section": "Question rows", "portal": ("codefield", "age_limit", "D4341")},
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
    cal = "Calendar" if "calendar" in period else ("Fiscal" if "year" in period else None)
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
    out += _fill_report_1214(raw, values)
    # A same-day quad limit the page states ("two quadrants per day") wins over
    # the standard 2 (tracker 12/17).
    from ...prefill import tracker_1217
    out += tracker_1217({**values, "_toolkit_stated_quads": values.get("d4341__quads")})
    from ...prefill import GRID_QUESTIONS
    # Smile's 12/21 rule, here since 12/28: No where the plan pays for no tooth
    # replacement.
    if no_tooth_replacement(view, values):
        out.append({"question": GRID_QUESTIONS["missing_tooth"], "value": "No", "level": "plan",
                    "source": "no tooth replacement covered", "label": "Does Missing Tooth Clause Apply?"})
    from ...prefill import _frequency
    out += shared_perio_frequency(raw, values, _frequency)      # Pearl Street's rule, here since 12/28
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


# ══════════════════════════════════════════════════════════════════════════════
#  JEFFERSON TOOLKIT FILL REPORT, 12/14 (appointment 429001, a Spouse)
# ══════════════════════════════════════════════════════════════════════════════
#
# Fields the live form left blank although the export states them. Fill Form
# only: the audit reads none of these.

# selectedMember.relationship → the form's RELATION TO INSURED options (as DD
# INS reads its Member type).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),
    (r"child|\bson\b|daughter|dependent|student", "Dependent"),
)
_PERIO_SURGERY = ("D4240", "D4241", "D4245", "D4249", "D4260", "D4261", "D4263", "D4264",
                  "D4265", "D4266", "D4267")
_ORTHO_CODES = ("D8080", "D8090", "D8040")
# D7960 was retired from CDT (now D7961 buccal / labial and D7962 lingual
# frenectomy), so the Toolkit's code list never has it; Jefferson's other
# carriers read D7960 off D7961 / D7962.
_D7960_NOW = ("D7961", "D7962")


def _pct(value) -> float | None:
    """A percentage's number; 0 for Not Covered; None when nothing is stated."""
    text = str(value or "").strip()
    if not text:
        return None
    if re.search(r"not\s*covered|^nc$", text, re.IGNORECASE):
        return 0.0
    m = re.search(r"\d+(?:\.\d+)?", text)
    return float(m.group()) if m else None


def _results(raw: dict) -> dict:
    search = ((raw.get("coverages") or {}).get("procedure_code_search") or {})
    return {str(r.get("procedureCode") or "").upper(): r for r in search.get("results") or []
            if isinstance(r, dict)}


def _limits(result) -> str:
    return " ".join(str(x) for x in (result or {}).get("applicable_limitations") or [] if x)


def _selected_member(raw: dict) -> dict:
    details = raw.get("member_details") or {}
    member = details.get("selectedMember")
    if isinstance(member, dict):
        return member
    return next((m for m in details.get("members") or [] if isinstance(m, dict) and m.get("selected")), {})


def _subscriber_ortho_cap(raw: dict) -> int | None:
    """
    The subscriber's ortho age cap: orthoAgeLimitConfig's subscriberMaxAge for
    the export's network. A cap of 19 covers to the 19th birthday, the page's
    "covered for age 18 and under". 0 when the subscriber has no ortho.
    """
    info = raw.get("ortho_information") or {}
    configs = [c for c in info.get("orthoAgeLimitConfig") or [] if isinstance(c, dict)]
    network = str(raw.get("selected_network") or info.get("network") or "").strip().lower()
    config = next((c for c in configs if network and network in
                   [str(n).strip().lower() for n in c.get("networks") or []]), configs[0] if configs else None)
    if not config:
        return None
    try:
        return max(int(str(config.get("subscriberMaxAge")).strip()), 0)
    except (TypeError, ValueError):
        return None


def _student_age(raw: dict) -> str | None:
    """More Information's Age Limitations: the full-time student's age limit ("26")."""
    ages = ((raw.get("more_information") or {}).get("age_limitations") or {}).get("ageLimitations") or {}
    text = str(ages.get("studentMaxAgeLimit") or "").strip()
    return text if re.fullmatch(r"\d{1,3}", text) and int(text) > 0 else None


def _fill_report_1214(raw: dict, values: dict) -> list[dict]:
    """
    The 12/14 Toolkit fill report's blank fields:

      * RELATION TO INSURED: the selected member's relationship.
      * INS PLAN NAME: not sent since 12/17 (tracker: "better leave it blank").
      * FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: the plan's one deductible
        rule ("does not apply to oral exams, preventive services, X-rays …"),
        so where a family deductible is listed the family answers are the
        individual ones (as DD MO / DD INS, 12/14).
      * $/%: "$" where the plan states an ortho maximum in dollars.
      * D7960: retired from CDT, so never in the Toolkit's code list: D7961 /
        D7962's coverage, 0 when neither is stated.
      * Does D0140 share Freq with Routine Exams?: not sent since 12/17
        (tracker: "Leave it blank till operations Confirmation").
      * Pre-Molars Covered?: D1351's limitation names bicuspids / premolars →
        Yes; molars only ("first permanent molars …; second permanent molars
        …") → No.
      * Do Partial Dentures share frequency with Dentures?: one limit for both
        ("Full and partial dentures are limited to once in a five year
        period") on the complete and the partial denture codes → Yes.
      * If Yes Covered as Major?: covered periodontal surgery at the Major %
        (D2740) and not the Basic % (D2160) → Yes; at the Basic % and not the
        Major % → No; both the same → left blank.
      * Waiting Period: (Orthodontics): every covered ortho code's waiting
        period "N/A" → No.
      * Adult Ortho Coverage and the Subscriber Age Limit? row: D8090 covered
        and the subscriber's ortho past the 19th birthday → Yes (and that age
        on D8090 and D8040); D8090 not covered, or the subscriber's ortho ends
        by 19 → No. Subscriber Age Limit? is the cap itself either way, 19 for
        "age 18 and under" (tracker 12/17), but 98 for a cap of 99 (12/14).
      * Full time student required (age up to): Age Limitations' student age
        (tracker 12/17).
    """
    from ...prefill import GRID_QUESTIONS, ORTHO_MAX_UNIT_FIELD, STUDENT_AGE_ROW

    out = []
    results = _results(raw)

    def field(name, value, level, source, label):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    def question(key, value, source, label):
        if value and key not in values:
            out.append({"question": GRID_QUESTIONS.get(key, key), "value": value, "level": "plan",
                        "source": source, "label": label})

    def cell(code, column, value, source, label):
        if value not in (None, ""):
            out.append({"code": code, "column": column, "value": value, "level": "plan",
                        "source": source, "label": label})

    relationship = str(_selected_member(raw).get("relationship") or "")
    relation = next((option for pattern, option in _RELATIONS
                     if re.search(pattern, relationship, re.IGNORECASE)), None)
    field("demographic.relationToInsured", relation, "appointment",
          "member_details.selectedMember.relationship", "Relation to Insured")

    if (_num(values.get("family_ded")) or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            field(f"insuranceDetails.{name}",
                  {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                  "plan", key, label)

    if (_num(values.get("ortho_max")) or 0) > 0:
        field(ORTHO_MAX_UNIT_FIELD, "$", "plan", "ortho_max (a dollar amount)", "$/% (ortho)")

    not_listed = {str(c).strip().upper() for c in str(
        ((raw.get("coverages") or {}).get("procedure_code_search") or {}).get("codes_not_in_portal") or ""
    ).split(",") if str(c).strip()}
    if "d7960" not in values and "D7960" in not_listed:
        now = [p for p in (_pct(results.get(c, {}).get("percentCovered") or results.get(c, {}).get("status"))
                           for c in _D7960_NOW) if p is not None]
        pct = max(now) if now else 0.0
        cell("D7960", "percentage", f"{pct:g}%" if pct > 0 else "0", "D7961 / D7962 (D7960 retired)",
             "D7960 Frenulectomy")

    sealant = _limits(results.get("D1351"))
    if (_pct(values.get("d1351")) or 0) > 0 and sealant:
        answer = ("Yes" if re.search(r"pre-?\s*molar|bicuspid", sealant, re.IGNORECASE)
                  else "No" if re.search(r"\bmolars?\b", sealant, re.IGNORECASE) else None)
        question("premolar_sealants", answer, "D1351 limitation", "Pre-Molars Covered?")

    full = [_limits(results.get(c)) for c in ("D5110", "D5120") if _limits(results.get(c))]
    partial = [_limits(results.get(c)) for c in ("D5211", "D5212", "D5213") if _limits(results.get(c))]
    if (full and partial and len(set(full + partial)) == 1
            and re.search(r"full\s+and\s+partial\s+dentures", full[0], re.IGNORECASE)
            and re.search(r"\blimited\s+to\b|\bonce\b", full[0], re.IGNORECASE)):
        question("partials_share_freq", "Yes", "D5110 / D5211 limitation",
                 "Do Partial Dentures share frequency with Dentures?")

    surgery = {p for p in (_pct(values.get(c.lower())) for c in _PERIO_SURGERY) if p}
    basic, major = _pct(values.get("pct_basic")), _pct(values.get("pct_major"))
    if len(surgery) == 1 and basic is not None and major is not None and basic != major:
        pct = next(iter(surgery))
        answer = "Yes" if pct == major else "No" if pct == basic else None
        if answer:
            out.append({"question": "IfYesCoveredasMajor?", "value": answer, "level": "plan",
                        "source": "D4240-D4267 % vs Basic / Major %", "label": "If Yes Covered as Major?"})

    covered_ortho = [results[c] for c in _ORTHO_CODES
                     if c in results and (_pct(results[c].get("percentCovered")) or 0) > 0]
    if (_pct(values.get("ortho_coverage")) or 0) > 0 and covered_ortho and all(
            str(r.get("waitingPeriod") or "").strip().upper() in ("N/A", "NA", "NONE")
            for r in covered_ortho):
        question("ortho_waiting_period", "No", "D8080 / D8090 / D8040 waiting period", "Waiting Period:")

    d8090 = _pct(values.get("d8090"))
    cap = _subscriber_ortho_cap(raw)
    age = None if cap is None else str(min(cap, 98))
    adult = None
    if d8090 == 0:
        adult = "No"
    elif d8090 and cap is not None:
        adult = "Yes" if cap > 19 else "No"
    if adult:
        question("adult_ortho_coverage", adult, "D8090 coverage / orthoAgeLimitConfig", "Adult Ortho Coverage")
        cell("SubscriberAgeLimit?", "covered", adult, "D8090 coverage / orthoAgeLimitConfig",
             "Subscriber Age Limit?")
    if d8090 and cap:
        cell("SubscriberAgeLimit?", "ageLimit", age, "orthoAgeLimitConfig.subscriberMaxAge",
             "Subscriber Age Limit?")
    cell(STUDENT_AGE_ROW, "ageLimit", _student_age(raw), "age_limitations.studentMaxAgeLimit",
         "Full time student required (age up to)")
    if adult == "Yes":
        for code in ("D8090", "D8040"):
            if (_pct(values.get(code.lower())) or 0) > 0 and not values.get(f"{code.lower()}__age"):
                cell(code, "ageLimit", age, "orthoAgeLimitConfig.subscriberMaxAge", f"{code} · Age Limit")
    return out
