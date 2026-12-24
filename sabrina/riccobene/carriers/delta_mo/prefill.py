"""
Delta Dental of Missouri's part of the Sabrina Fill Form prefill.

sabrina/riccobene/prefill.py does the common work and calls these.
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
    out += _fill_report_1215(raw, values)
    return out


# Codes with an ortho row of their own on Riccobene's form: the report leaves
# their blank Frequency blank ("D8090 frequency" among the fields with no data).
_ORTHO_PREFIX = "D8"


def _pct(value) -> float | None:
    m = re.search(r"\d+(?:\.\d+)?", str(value if value is not None else ""))
    return float(m.group()) if m else None


def _fill_report_1215(raw: dict, values: dict) -> list[dict]:
    """
    Riccobene's DD MO fill report (12/15, appointment 689419), fields left
    blank though the export states them:

      * Day: the benefit cycle's start ("Calendar Year 01/01" → 1), as Star reads it.
      * INS PLAN NAME: member_details.plan_name.
      * $/%: "$" where an orthodontic lifetime maximum is stated in dollars.
      * Frequency "No Frequency" on a covered code the coverage table lists
        with a blank Frequency cell (D0274, D0272, D0220, D9110, D9239, D9243,
        D3330, D3310, D7140, D7220), as Riccobene's sheet writes it. Fill Form
        only: the audit's reader still reads a blank cell as nothing stated.
        Ortho codes are left alone (the report expects D8090's blank).
      * D0140 History: the exam dates D0120 takes (its pair D0150's), when
        D0140 has none of its own ("the D0120 cell already took this date").
      * Pre-Molars Covered?: D1351's limitation ("On first and second
        permanent caries free molars only." → No).
      * Subscriber Age Limit?: "Not Covered" where the ortho age covers
        dependents only ("Dependents through age 18."), the form's Not Covered
        age (DD NJ fill report, 12/15).
    """
    from ...prefill import (GRID_QUESTIONS, NOT_COVERED_AGE, ORTHO_MAX_UNIT_FIELD, _history,
                            premolar_answer)
    from .spec import _FREQUENCY_CODES

    out = []
    member = raw.get("member_details") or {}
    rows = {str(r.get("code") or "").upper(): r for r in raw.get("coverage_levels") or []
            if isinstance(r, dict)}

    def field(name, value, level, source, label):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    turn = re.search(r"\b\d{1,2}/(\d{1,2})\b", str(member.get("benefit_cycle") or ""))
    if turn and 1 <= int(turn.group(1)) <= 31:
        field("insuranceDetails.planDay", str(int(turn.group(1))), "plan", "member_details.benefit_cycle",
              "Day")
    field("insuranceDetails.planName", str(member.get("plan_name") or "").strip(), "plan",
          "member_details.plan_name", "INS Plan Name")

    md = raw.get("maximum_and_deductible") or {}
    ortho_max = (md.get("individual_orthodontic_lifetime_maximum") or {}).get("amount")
    if (_pct(ortho_max) or 0) > 0:
        field(ORTHO_MAX_UNIT_FIELD, "$", "appointment",
              "maximum_and_deductible.individual_orthodontic_lifetime_maximum", "$/% (ortho)")

    for code in sorted(_FREQUENCY_CODES):
        row = rows.get(code)
        if not row or not row.get("listed") or code.startswith(_ORTHO_PREFIX):
            continue
        pct = _pct(row.get("benefit_pct") if "benefit_pct" in row else row.get("ppo_pct"))
        if pct and str(row.get("frequency") or "").strip() == "":
            out.append({"code": code, "column": "frequency", "value": "No Frequency", "level": "plan",
                        "source": "coverage_levels (blank Frequency)", "label": f"{code} · Frequency"})

    exam = _history(values.get("d0120__hist") or "")
    own = _history(values.get("d0140__hist") or "")          # "—" is no date
    if exam and exam != "NH" and own in (None, "NH") and (_pct(values.get("d0140")) or 0) > 0:
        out.append({"code": "D0140", "column": "history", "value": exam, "level": "appointment",
                    "source": "D0120 / D0150 exam dates", "label": "Limited Exam D0140 · History"})

    sealant = rows.get("D1351") or {}
    if sealant.get("listed"):
        covered = (_pct(sealant.get("benefit_pct") if "benefit_pct" in sealant else sealant.get("ppo_pct")) or 0) > 0
        answer = premolar_answer(sealant.get("other_limitations"), covered)
        if answer:
            out.append({"question": GRID_QUESTIONS["pre_molars_covered"], "value": answer, "level": "plan",
                        "source": "D1351 limitation", "label": "Pre-Molars Covered?"})

    if re.search(r"^\s*dependents?\b|\bchildren\b", str(member.get("ortho_age") or ""), re.IGNORECASE):
        out.append({"code": "SubscriberAgeLimit?", "column": "ageLimit", "value": NOT_COVERED_AGE, "level": "plan",
                    "source": "member_details.ortho_age (dependents only)", "label": "Subscriber Age Limit?"})
    return out
