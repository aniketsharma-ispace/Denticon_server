"""
Delta Dental of Missouri's part of the Sabrina Fill Form prefill.

sabrina/smile_partners/prefill.py does the common work and calls these.
Change DD MO here; other carriers have their own carriers/<carrier>/prefill.py.

Since extension 1.67 (11/27) the DD MO pop-up picks PPO, Premier or
Non-participating before the crawl, as DD Toolkit and DD INS do, and the export
holds that network's figures only:

    network_choice     "ppo" | "premier" | "oon"
    selected_network   "PPO Dentist" | "Premier Dentist" | "Nonparticipating Dentist"
    networks_paying    the networks the plan pays any sheet code above 0% under
    coverage_levels[]  benefit_pct + deductible_applies (the picked network's)
    maximum_and_deductible   the picked network's accumulators

The audit (portals/delta_mo.py) reads both shapes since 11/27 (user decision:
fix the audit before shipping extension 1.69): `benefit_pct` and
`deductible_applies` on a single-network export, the three columns on an older
one. The prefill still recasts a single-network export into the older columns
(prefill_export below); the audit reads the recast rows the same way, so the
fill is unchanged. An older export is left exactly as it is.
"""

import re

_SCRAPE_NETWORK = {"ppo": "In", "premier": "In", "oon": "Out"}


def _choice(portal_raw) -> str:
    """The network picked before the crawl, or "" for an export from before 1.67."""
    if not isinstance(portal_raw, dict):
        return ""
    value = str(portal_raw.get("network_choice") or "").strip().lower()
    return value if value in _SCRAPE_NETWORK else ""


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under: PPO and Premier are "In",
    Non-participating is "Out". None for an older export holding every
    network, which the user's IN OR OON pick reads as before.
    """
    return _SCRAPE_NETWORK.get(_choice(portal_raw))


def form_frequency(value) -> str | None:
    """
    A code the DD MO coverage table lists (covered) with a blank Frequency
    cell is read as "No Frequency"; the website states no frequency for it, so
    fill the form's "Frequency not available" option instead (12/02, as the
    Toolkit 12/01). A stated frequency, NC and any other wording go to the
    shared reading (None).
    """
    text = str(value or "").strip().lower()
    if text in ("no frequency", "frequency not available"):
        return "Frequency not available"
    return None


def prefill_export(portal_raw: dict) -> dict:
    """
    A single-network export in the columns the audit's readers take.

    With IN OR OON set from the scrape, the reader takes the In figures from
    `ppo_pct` and the Out figures from `oon_pct`, and the deductible flag from
    `ppo_deductible_applies`. The picked network's figures go there, so a
    Premier export fills the form with the Premier percentages (the reader's
    In column) — nothing of another network is made up. Maximums and
    deductibles are already the picked network's, under the same names.
    """
    choice = _choice(portal_raw)
    if not choice:
        return portal_raw
    column = "oon_pct" if choice == "oon" else "ppo_pct"
    rows = []
    for row in portal_raw.get("coverage_levels") or []:
        if isinstance(row, dict) and row.get("listed") and "benefit_pct" in row:
            row = {**row, column: row.get("benefit_pct"),
                   "ppo_deductible_applies": row.get("deductible_applies")}
        rows.append(row)
    return {**portal_raw, "coverage_levels": rows}


# member_details.relationship → Smile's RELATION TO INSURED options.
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Dependent"),
)

# member_details.ortho_pay_cycle → the form's Ortho Payment Timing option.
_ORTHO_TIMING = {
    "monthly": "Monthly", "quarterly": "Quarterly",
    "semi-annual": "Semi Yearly", "semiannual": "Semi Yearly", "semi annual": "Semi Yearly",
    "semi yearly": "Semi Yearly", "semi-yearly": "Semi Yearly",
    "annual": "Yearly", "annually": "Yearly", "yearly": "Yearly",
    "one time": "One Time", "lump sum": "One Time",
}


def _oon_benefits(raw: dict, values: dict) -> list[dict]:
    """
    OON Benefits for an in-network export, from `networks_paying`. Since
    11/27 the audit's own reader (portal._portal_oon_benefits) answers it the
    same way, so this only fires when that reader has no answer. An Out
    export states its own percentages, and an older export all three, so the
    audit's answer stands for those.
    """
    if "oon_benefits" in values or _choice(raw) not in ("ppo", "premier"):
        return []
    paying = raw.get("networks_paying")
    if not isinstance(paying, list):
        return []
    return [{"name": "insuranceDetails.planHasOonBenefits",
             "value": "Yes" if "oon" in paying else "No",
             "level": "plan", "source": "networks_paying", "label": "OON Benefits"}]



# D1110 / D4910 History on the Fill Form (12/02, QA: "D1110 & D4910 Shares
# Freq But missed to capture History"; user decision). When the coverage table
# lists both codes with the same stated frequency, the plan counts cleanings and
# perio maintenance together: each code's History is every date either carries,
# newest first. Fill Form only: the audit keeps the team rule (11/10) that
# D4910 keeps its own dates, since the sheets keep D4910 NH.
_CLEANING_PAIR = ("D1110", "D4910")
_DATE_RE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")


def _cleaning_frequencies_match(raw: dict) -> bool:
    freq = {}
    for row in raw.get("coverage_levels") or []:
        if isinstance(row, dict) and row.get("listed"):
            code = str(row.get("code") or "").upper().strip()
            if code in _CLEANING_PAIR:
                freq[code] = " ".join(str(row.get("frequency") or "").lower().split())
    first, second = (freq.get(c, "") for c in _CLEANING_PAIR)
    return bool(first) and first == second


def _shared_cleaning_history(raw: dict, values: dict) -> list[dict]:
    if not _cleaning_frequencies_match(raw):
        return []
    dates = []
    for code in _CLEANING_PAIR:
        for m in _DATE_RE.finditer(str(values.get(f"{code.lower()}__hist") or "")):
            if m.group(0) not in dates:
                dates.append(m.group(0))
    dates.sort(key=lambda d: (d[6:], d[:2], d[3:5]), reverse=True)
    value = ", ".join(dates) or "NH"
    return [{"code": code, "column": "history", "value": value, "level": "appointment",
             "source": "d1110__hist + d4910__hist", "label": f"{code} History",
             "replace": True} for code in _CLEANING_PAIR]


def form_only(view: dict, values: dict) -> list[dict]:
    """
    OON Benefits (above), and the Fill Form cells the member details state
    but the sheet doesn't print (11/30): Relation to Insured, Plan Type,
    Calendar/Fiscal Year, Ortho Maximum Covered and Ortho Payment Timing.
    D1110 / D4910 History shared when both state the same frequency (12/02).
    """
    raw = values.get("_raw") or {}
    out = _oon_benefits(raw, values) + _shared_cleaning_history(raw, values)
    member = raw.get("member_details") or {}
    if not isinstance(member, dict):
        return out

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # RELATION TO INSURED — the member crawled: Self, Spouse, or Dependent for a child.
    relation = str(member.get("relationship") or "").strip()
    add("demographic.relationToInsured",
        next((option for pattern, option in _RELATIONS if re.search(pattern, relation, re.I)), None)
        if relation else None,
        "appointment", "member_details.relationship", "Relation to Insured")

    # PLAN TYPE — "Delta Dental (PPO)" → PPO. Any other program is left to the user.
    if re.search(r"\bPPO\b", str(member.get("program_type") or ""), re.I):
        add("insuranceDetails.planType", "PPO", "plan", "member_details.program_type", "Plan Type")

    # CALENDAR/FISCAL YEAR — "Calendar Year 01/01" → Calendar; any other year → Fiscal.
    cycle = str(member.get("benefit_cycle") or "").lower()
    add("insuranceDetails.calendarorfiscal",
        "Calendar" if "calendar" in cycle else ("Fiscal" if "year" in cycle else None),
        "plan", "member_details.benefit_cycle", "Calendar/Fiscal Year")

    # ORTHO MAXIMUM COVERED — an orthodontic lifetime maximum → Lifetime (a
    # yearly one → Yearly). No ortho maximum, no answer.
    md = raw.get("maximum_and_deductible") or {}
    ortho = [k for k, v in md.items() if "orthodontic" in k and "maximum" in k
             and isinstance(v, dict) and v.get("amount") not in (None, "")]
    if ortho:
        add("benefitsInfo.orthoMaximumCovered",
            "Lifetime" if any("lifetime" in k for k in ortho) else "Yearly",
            "appointment", "maximum_and_deductible", "Ortho Maximum Covered")

    # Ortho Payment Timing — the ortho pay cycle, only when the plan covers ortho.
    if str(member.get("has_ortho") or "").strip().lower() == "yes":
        timing = _ORTHO_TIMING.get(str(member.get("ortho_pay_cycle") or "").strip().lower())
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "member_details.ortho_pay_cycle", "label": "Ortho Payment Timing"})
    return out
