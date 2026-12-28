"""
Delta Dental Office Toolkit's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change the Toolkit here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

import re

from ....smile_delta_rules import shared_perio_frequency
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


# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the exact code's %; a Not Covered
# code gives 0.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
]


# The Toolkit's relationship words → Star's RELATION TO INSURED options.
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)


def form_frequency(value) -> str | None:
    """
    A covered code whose frequency the Toolkit doesn't state is read as
    "Frequency not available", and the form has that option: fill it as is,
    not as "No Frequency" (AI Automation QA 1, 12/01; same as Smile Partners).
    "No Frequency" stays for a code the Toolkit says has no limit. None hands
    every other value to the shared reading.
    """
    if str(value or "").strip().lower() == "frequency not available":
        return "Frequency not available"
    return None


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
    Star's Fill Form cells the Toolkit export states but Star's sheet doesn't
    print (11/30): Plan Type, Calendar/Fiscal Year and Ortho Maximum Covered (as
    Smile Partners' copy reads them), plus two cells only Star's form has —
    the plan year's start Day and Family Preventative / Diagnostic?.
    """
    raw = values.get("_raw") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # RELATION TO INSURED — the member picked in All Family Members
    # (member_details.selectedMember.relationship), in Star's options: Self,
    # Spouse, Child (11/30: Spouse patient left blank). Anything else is left.
    picked = (raw.get("member_details") or {}).get("selectedMember") or {}
    relation = str(picked.get("relationship") or "").strip()
    relation = next((option for pattern, option in _RELATIONS if re.search(pattern, relation, re.I)), None)
    add("demographic.relationToInsured", relation, "appointment",
        "member_details.selectedMember.relationship", "Relation to Insured")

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
    md = raw.get("maximums_and_deductibles") or {}
    period = str(md.get("accumulationPeriodType") or "").lower()
    # A period named without a year ("Benefit Period") is read off the general
    # maximum's dates: 01/01 – 12/31 is Calendar, any other start is Fiscal
    # (App 366225, 12/10: 04/01/2026 – 03/31/2027 was left blank).
    cal = "Calendar" if "calendar" in period else ("Fiscal" if "year" in period else None)
    if cal is None:
        cal = _calendar_from_dates((raw.get("maximums_and_deductibles") or {}).get("rows") or [])
    add("insuranceDetails.calendarorfiscal", cal, "plan",
        "maximums_and_deductibles.accumulationPeriodType", "Calendar/Fiscal Year")

    rows = [r for r in (md.get("rows") or []) if isinstance(r, dict)]

    # Day — the plan year's start day, from the general maximum's benefit
    # period ("from": "01/01/2026" → 1). PLAN START MONTH is filled already.
    general = [r for r in rows if str(r.get("type") or "").lower() == "maximum"
               and "ortho" not in str(r.get("category") or "").lower()]
    for r in general or rows:
        m = re.match(r"\s*\d{1,2}/(\d{1,2})/\d{2,4}", str(r.get("from") or ""))
        if m and 1 <= int(m.group(1)) <= 31:
            add("insuranceDetails.planDay", str(int(m.group(1))), "plan",
                "maximums_and_deductibles.rows.from", "Plan Start Day")
            break

    # Ortho Maximum Covered — the Orthodontic maximum row: lifetime → Lifetime,
    # otherwise Yearly.
    ortho = [r for r in rows if str(r.get("type") or "").lower() == "maximum"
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

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the Toolkit prints one
    # deductible row with an individual and a family amount and one list of
    # exempt services, so the family answers are the individual ones. Only
    # when the plan has a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            answer = str(values.get(key) or "").strip().lower()
            answer = {"yes": "Yes", "no": "No"}.get(answer)
            add(f"insuranceDetails.{name}", answer, "plan", key, label)

    # "Is D8090 … a covered benefit?": only its Percentage is filled. The
    # Yes/No is left blank (tracker 12/17, user: "Keep it blank").
    out += _tracker_rows(raw, values)
    # D1351 Age Limit 99 for "no age, frequency, or time limitations" too (user
    # 12/23, every client); the reader already gives 99 for "no age limitation".
    out += _no_age_stated(raw, values, {"D1351": ("D1351",)})
    from ...prefill import _frequency
    out += shared_perio_frequency(raw, values, _frequency)      # Pearl Street's rule, here since 12/28
    return out


# What replaces a missing tooth: complete and partial dentures, implants, pontics.
_TOOTH_REPLACEMENT = ("d5110", "d5120", "d5130", "d5140", "d5211", "d5212", "d5213", "d5214",
                      "d5225", "d5226", "d5282", "d5283", "d6010", "d6240", "d6245")


def _pays_nothing(value) -> bool:
    return bool(re.fullmatch(r"not\s*covered|nc|0+(?:\.0+)?\s*%?", str(value or "").strip(), re.I))


def _tracker_rows(raw: dict, values: dict) -> list[dict]:
    """
    Web Extension Tracker, 12/17 (App 529010), besides the engine's defaults:

      * D0220 / D0230 / D0240 with no frequency on the website: "No Frequency"
        ("as per team"), and D2140 / D2331 / D2391 too (user 12/22); every
        other code keeps "Frequency not available".
      * D0150 freq per provider? with none stated: "Frequency not available".
      * Does Missing Tooth Clause Apply?: No where the plan covers no tooth
        replacement. The website prints the sentence that answers it only for a
        plan that does, so its absence read Yes (Smile's 12/04 finding).
      * D2610 the website calls "Optional": Frequency and Percentage are always
        Pre-D (user 12/23), whatever % it inherits or frequency it states.
      * SRP Quads per day?: always left blank (user 12/23), also where the
        website states a same-day count.
      * Crown Downgrade based on material?: left blank.
    """
    from ...prefill import GRID_QUESTIONS, tracker_1217
    out = tracker_1217(values)

    def unstated(key):
        return str(values.get(key) or "").strip().lower() == "frequency not available"

    def cell(code, value, source, label):
        out.append({"code": code, "column": "frequency", "value": value, "replace": True,
                    "level": "plan", "source": source, "label": label})

    for code in ("D0220", "D0230", "D0240", "D2140", "D2331", "D2391"):
        if unstated(f"{code.lower()}__freq"):
            cell(code, "No Frequency", f"{code.lower()}__freq", f"{code} Frequency")
    if unstated("d0150_fee_per_provider"):
        cell("D0150freqperprovider?", "Frequency not available", "d0150_fee_per_provider", "D0150 freq per provider?")

    results = ((raw.get("coverages") or {}).get("procedure_code_search") or {}).get("results") or []
    inlay = next((r for r in results if isinstance(r, dict) and r.get("procedureCode") == "D2610"), {})
    if str(inlay.get("percentCovered") or "").strip().lower() == "optional":
        cell("D2610", "Pre-D", "D2610 Optional", "D2610 Frequency")
        out.append({"code": "D2610", "column": "percentage", "value": "Pre-D", "replace": True,
                    "level": "plan", "source": "D2610 Optional", "label": "D2610 Percentage"})

    replacement = [values[c] for c in _TOOTH_REPLACEMENT if c in values]
    if replacement and all(_pays_nothing(v) for v in replacement) and (
            str(values.get("missing_tooth") or "").strip().lower() == "yes"):
        out.append({"question": GRID_QUESTIONS["missing_tooth"], "value": "No", "replace": True, "level": "plan",
                    "source": "no tooth replacement covered", "label": "Does Missing Tooth Clause Apply?"})
    out.append({"question": GRID_QUESTIONS["porcelain_posterior_downgrade"], "value": None, "replace": True})
    out.append({"question": GRID_QUESTIONS["srp_quads_per_day"], "value": None, "replace": True})
    return out
