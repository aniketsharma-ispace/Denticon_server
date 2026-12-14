"""
Delta Dental of Missouri's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work and calls these.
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
    out += _fill_report_1214(raw, values, member)
    return out


# ── Jefferson DD MO fill report, 12/14 (appointment 429053) ──────────────────
# Fields the live form left blank although the export states them. Fill Form
# only: the audit reads none of these.

# Periodontal surgery (the user: "perio surgery D4240-D4267 Major 60%").
_PERIO_SURGERY = ("D4240", "D4241", "D4245", "D4249", "D4260", "D4261", "D4263", "D4264",
                  "D4265", "D4266", "D4267")
_POSTERIOR_COMPOSITES = ("D2391", "D2392", "D2393", "D2394")


def _listed_rows(raw: dict) -> dict:
    """The coverage table's listed rows by code."""
    return {str(r.get("code") or "").upper(): r for r in raw.get("coverage_levels") or []
            if isinstance(r, dict) and r.get("listed")}


def _row_pct(row: dict) -> float | None:
    """A row's percentage (the picked network's, or an older export's PPO column)."""
    for key in ("benefit_pct", "ppo_pct"):
        m = re.search(r"\d+(?:\.\d+)?", str(row.get(key) if row.get(key) is not None else ""))
        if m:
            return float(m.group(0))
    return None


def _covered(row) -> bool:
    pct = _row_pct(row) if isinstance(row, dict) else None
    return pct is not None and pct > 0


def _fill_report_1214(raw: dict, values: dict, member: dict) -> list[dict]:
    """
    The 12/14 fill report's blank fields (appointment 429053, Self, a plan
    whose ortho is "Dependents through age 18."):

      * INS PLAN NAME: member_details.plan_name as the website prints it.
      * FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: whether the deductible
        applies is stated code by code for the plan's one deductible, so the
        family answers are the individual ones, where a family deductible is
        listed (Star's reading on every Delta portal).
      * ORTHO USED AMOUNT: the orthodontic lifetime maximum's used amount (0),
        stated even where the maximum itself is blank.
      * Is Orthodontics a Covered Benefit?: the plan's has_ortho (Yes here,
        though this adult member's D8080 is not listed). Adult Ortho Coverage
        and the Subscriber Age Limit? row: No when ortho is for dependents
        only, Yes when there is no age limit.
      * Pre-Molars Covered?: D1351's limitation. "First and second permanent
        molars only" → No; premolars / bicuspids / any tooth named → Yes.
      * Composite / White fillings downgraded to Amalgam on Bicuspids / Molars:
        No when the posterior composites are covered and no limitation says
        "covered as amalgam" (that wording is the audit's Yes, kept).
      * If Yes Covered as Major? (Periodontics): Yes when periodontal surgery
        sits in the Major group, No when every covered one is Basic.
    """
    from sabrina.jefferson.prefill import GRID_QUESTIONS, _money

    out = []
    rows = _listed_rows(raw)

    def field(name, value, level, source, label):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    def question(name, value, source, label):
        if value:
            out.append({"question": name, "value": value, "level": "plan", "source": source, "label": label})

    plan_name = str(member.get("plan_name") or "").strip()
    field("insuranceDetails.planName", plan_name, "plan", "member_details.plan_name", "INS Plan Name")

    md = raw.get("maximum_and_deductible") or {}
    family = md.get("family_regular_deductible") if isinstance(md, dict) else None
    if isinstance(family, dict) and family.get("amount") not in (None, ""):
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            field(f"insuranceDetails.{name}",
                  {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                  "plan", key, label)

    ortho_max = md.get("individual_orthodontic_lifetime_maximum") if isinstance(md, dict) else None
    if "ortho_max_paid" not in values and isinstance(ortho_max, dict) and ortho_max.get("used") is not None:
        field("benefitsInfo.orthoUsedAmount", _money(ortho_max.get("used")), "appointment",
              "maximum_and_deductible.individual_orthodontic_lifetime_maximum.used", "Ortho Used Amount")

    has_ortho = str(member.get("has_ortho") or "").strip().lower()
    if has_ortho in ("yes", "no"):
        question("IsOrthodonticsaCoveredBenefit?", "Yes" if has_ortho == "yes" else "No",
                 "member_details.has_ortho", "Is Orthodontics a Covered Benefit?")
    ortho_age = str(member.get("ortho_age") or "")
    adult = ("No" if has_ortho == "no" or re.search(r"\bdependents?\b", ortho_age, re.I)
             else "Yes" if re.search(r"\bno\s+age\s+limit", ortho_age, re.I) else None)
    if has_ortho in ("yes", "no") and adult:
        question(GRID_QUESTIONS["adult_ortho_coverage"], adult, "member_details.ortho_age", "Adult Ortho Coverage")
        out.append({"code": "SubscriberAgeLimit?", "column": "covered", "value": adult, "level": "plan",
                    "source": "member_details.ortho_age", "label": "Subscriber Age Limit?"})

    sealant = rows.get("D1351")
    if _covered(sealant):
        text = f'{sealant.get("other_limitations") or ""} {sealant.get("frequency") or ""}'
        if re.search(r"pre-?\s*molar|bicuspid|primary|all\s+teeth|any\s+tooth", text, re.I):
            question(GRID_QUESTIONS["premolar_sealants"], "Yes", "D1351 limitation", "Pre-Molars Covered?")
        elif re.search(r"\bmolars?\b", text, re.I):
            question(GRID_QUESTIONS["premolar_sealants"], "No", "D1351 limitation", "Pre-Molars Covered?")

    composites = [rows[c] for c in _POSTERIOR_COMPOSITES if c in rows]
    if ("posterior_composite_downgrade" not in values and composites and all(_covered(r) for r in composites)
            and not any(re.search(r"amalgam", str(r.get("other_limitations") or ""), re.I) for r in composites)):
        for key, label in (("posterior_composite_downgrade", "Composite downgraded to Amalgam on Bicuspids"),
                           ("composite_downgrade_molars", "Composite downgraded to Amalgam on Molars")):
            question(GRID_QUESTIONS[key], "No", "D2391-D2394 covered", label)

    surgery = [rows[c] for c in _PERIO_SURGERY if c in rows and _covered(rows[c])]
    groups = {str(r.get("benefit_group") or "").strip().lower() for r in surgery} - {""}
    if groups:
        question("IfYesCoveredasMajor?", "Yes" if "major" in groups else "No",
                 "benefit_group D4240-D4267", "If Yes Covered as Major?")
    return out
