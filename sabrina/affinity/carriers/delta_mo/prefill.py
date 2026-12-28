"""
Delta Dental of Missouri's part of the Sabrina Fill Form prefill.

sabrina/affinity/prefill.py does the common work and calls these.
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
    A code the DD MO coverage table lists with a blank Frequency cell is read
    as "No Frequency"; the website states no frequency for it, so it fills the
    form's "No Frequency" (user 12/09, Jayarama 362986: the insurance
    representative's answer; it replaces 12/08's "Frequency not available",
    which the Toolkit keeps). DD MO states a
    frequency as a count ("2 per Calendar Year") or leaves it blank, so every
    "No Frequency" here is a blank cell. A stated frequency, NC and any other
    wording go to the shared reading (None).
    """
    text = str(value or "").strip().lower()
    if text in ("no frequency", "frequency not available"):
        return "No Frequency"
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


# member_details.relationship → Smile's RELATION TO INSURED options. A child
# is "Child" as the website says (AI Extension Findings 12/03, Apps 361888 /
# 351496); the panel falls back to "Dependent" on a form without that option.
# "Life Partner" is Spouse (App 360474: left blank).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),
    (r"child|\bson\b|daughter", "Child"),
    (r"dependent|student", "Dependent"),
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



# D1110 / D4910 History (12/02). The audit's own reading now shares the two
# codes' dates both ways whatever their frequency (Sharing Histories sheet,
# portals/delta_mo.py `_MO_SHARED_HISTORY`), so the Fill Form takes each
# code's History from it as is.


def form_only(view: dict, values: dict) -> list[dict]:
    """
    OON Benefits (above), and the Fill Form cells the member details state
    but the sheet doesn't print (11/30): Relation to Insured, Plan Type,
    Calendar/Fiscal Year, Ortho Maximum Covered and Ortho Payment Timing.
    """
    raw = values.get("_raw") or {}
    out = _oon_benefits(raw, values)
    member = raw.get("member_details") or {}
    if not isinstance(member, dict):
        return out

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # RELATION TO INSURED — the member crawled: Self, Spouse, Child or Dependent.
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


# ══════════════════════════════════════════════════════════════════════════════
#  12/23 FILL REPORT — WHAT THE WEBSITE STATES (Affinity)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/23: yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

def _fill_report_1223(view: dict, values: dict) -> list[dict]:
    """
    Member details: INS PLAN NAME (plan_name as printed, Marquee's / Jefferson's
    reading); ORTHO-IS WORK IN PROGRESS COVERED? Yes from "Ongoing orthodontic
    treatment considered …"; Waiting Period: (ortho) No from waiting_period
    "No"; Full Time Student / Dependent Age Limit (full_time_student_covered,
    dependent_age_cutoff); Subscriber Age Limit? from ortho_age ("No age
    limit." → NAL) where ortho is covered.
    """
    from ...prefill import ORTHO_WIP_FIELD, plan_age_cells, subscriber_age_cell
    raw = values.get("_raw") or {}
    member = raw.get("member_details") or {}
    out = []

    def field(name, value, source, label, level="plan"):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    field("insuranceDetails.planName", str(member.get("plan_name") or "").strip(),
          "member_details.plan_name", "INS Plan Name")
    covered = re.search(r"[1-9]", str(values.get("ortho_coverage") or "")) and \
        not re.search(r"not\s*covered", str(values.get("ortho_coverage") or ""), re.IGNORECASE)
    rule = str(member.get("ortho_treatment_rule") or "")
    if covered and re.search(r"ongoing\s+orthodontic\s+treatment\s+(?:is\s+)?considered", rule, re.IGNORECASE):
        field(ORTHO_WIP_FIELD, "Yes", "member_details.ortho_treatment_rule",
              "Ortho - Is Work In Progress Covered?", "appointment")
    if covered and str(member.get("waiting_period") or "").strip().lower() == "no":
        out.append({"question": "ortho_waiting", "value": "No", "level": "plan",
                    "source": "member_details.waiting_period"})
    out += plan_age_cells(member.get("full_time_student_covered"), member.get("dependent_age_cutoff"),
                          "member_details (full_time_student_covered / dependent_age_cutoff)")
    if covered and str(member.get("ortho_age") or "").strip():
        out += subscriber_age_cell(member.get("ortho_age"), "member_details.ortho_age")
    return out


_form_only_1216 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1216(view, values) or [])
    try:
        out += _fill_report_1223(view, values)
    except Exception:          # a 12/23 reading must never sink the others
        pass
    return out


# ── 12/28: crown / bridge downgrade rows (Affinity DD MO report, Caroline Ho) ──
# "Is D2752/D2740 is downgraded for posterior teeth?" and "Is D6752/6740 and
# D6242/D6245 is downgraded to posterior teeth?" were left blank: DD MO has no
# downgrade field, so the engine's reading (_downgrade_answer) never answers.
# DD MO prints a downgrade in the code's other_limitations when there is one
# (D2391 "Covered as amalgam on molars." on 22 of 44 stored scrapes) and has
# never printed anything on these codes. So: every one of the row's codes the
# website lists has a % above 0 and no limitation wording → No. Any wording on
# any of them, none listed, or one the plan doesn't cover (0%: nothing to
# downgrade, as Smile's DD MO reading) → blank (the BPO reads it).

_CROWN_CODES = ("D2740", "D2752")
_BRIDGE_CODES = ("D6740", "D6752", "D6242", "D6245")
_PCT_COLUMNS = ("benefit_pct", "ppo_pct", "premier_pct", "oon_pct")


def _downgrade_no(rows: dict, codes: tuple) -> str | None:
    listed = [rows[c] for c in codes if c in rows]
    if not listed:
        return None
    for row in listed:
        if str(row.get("other_limitations") or "").strip():
            return None
        pct = next((row.get(col) for col in _PCT_COLUMNS if row.get(col) not in (None, "")), None)
        m = re.search(r"\d+(?:\.\d+)?", str(pct if pct is not None else ""))
        if not m or float(m.group()) <= 0:
            return None
    return "No"


def _downgrade_rows_1228(values: dict) -> list[dict]:
    from ...prefill import BRIDGE_DOWNGRADE_ROW, CROWN_DOWNGRADE_ROW
    raw = values.get("_raw") or {}
    levels = raw.get("coverage_levels") or (raw.get("portal_data") or {}).get("coverage_levels") or []
    rows = {}
    for row in levels:
        if isinstance(row, dict) and row.get("listed") and row.get("code"):
            rows.setdefault(str(row["code"]).strip().upper(), row)
    out = []
    for row_code, codes, label in (
            (CROWN_DOWNGRADE_ROW, _CROWN_CODES, "Is D2752/D2740 is downgraded for posterior teeth?"),
            (BRIDGE_DOWNGRADE_ROW, _BRIDGE_CODES,
             "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?")):
        answer = _downgrade_no(rows, codes)
        if answer:
            out.append({"code": row_code, "column": "covered", "value": answer, "level": "plan",
                        "source": "coverage_levels " + " / ".join(codes) + " (listed, no limitation wording)",
                        "label": label})
    return out


_form_only_1223 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1223(view, values) or [])
    try:
        out += _downgrade_rows_1228(values)
    except Exception:          # a 12/28 reading must never sink the others
        pass
    return out
