"""
Delta Dental of Missouri's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change DD MO here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.

Since extension 1.67 (11/27) the DD MO pop-up picks PPO, Premier or
Non-participating before the crawl and the export holds that network's
figures only (`network_choice`, `benefit_pct`, `networks_paying`). Star's
reader (portals/delta_mo.py) reads that shape and the older three-column one
directly, so no recast is needed here.
"""

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. The portal states each code's own %, which
# the translation puts in these breakdown keys.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]

_SCRAPE_NETWORK = {"ppo": "In", "premier": "In", "oon": "Out"}

# Relation to Insured in Star's options (Self / Spouse / Child).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),     # Life Partner: 12/03
    (r"child|son|daughter|dependent|student", "Child"),
)


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under: PPO and Premier are "In",
    Non-participating is "Out". None for an older export holding every
    network, which the user's IN OR OON pick reads as before.
    """
    if not isinstance(portal_raw, dict):
        return None
    return _SCRAPE_NETWORK.get(str(portal_raw.get("network_choice") or "").strip().lower())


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



# D1110 / D4910 History (12/02). The audit's own reading now shares the two
# codes' dates both ways whatever their frequency (Sharing Histories sheet,
# portals/delta_mo.py `_MO_SHARED_HISTORY`), so the Fill Form takes each
# code's History from it as is.
# "Prophy and Perio maintenance share freq?" is still Yes only where the
# coverage table lists both codes with the same stated frequency.
_CLEANING_PAIR = ("D1110", "D4910")


def _cleaning_frequencies_match(raw: dict) -> bool:
    freq = {}
    for row in raw.get("coverage_levels") or []:
        if isinstance(row, dict) and row.get("listed"):
            code = str(row.get("code") or "").upper().strip()
            if code in _CLEANING_PAIR:
                freq[code] = " ".join(str(row.get("frequency") or "").lower().split())
    first, second = (freq.get(c, "") for c in _CLEANING_PAIR)
    return bool(first) and first == second


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the member record states that Star's audit list
    doesn't read: Relation to Insured, Plan Type, Calendar/Fiscal Year, the
    plan year's start Day, Family Preventative / Diagnostic? and Ortho Maximum
    Covered (as Star's Toolkit and Cigna copies read them, 11/30), and
    "Is D8090 … a covered benefit?" from D8090's % (12/01). "Prophy and
    Perio maintenance share freq?" Yes when D1110 and D4910 state the same
    frequency (12/02).
    """
    raw = values.get("_raw") or {}
    member = raw.get("member_details") or {}
    out = []
    if _cleaning_frequencies_match(raw):
        out.append({"question": "ProphyandPeriomaintenancesharefreq?", "value": "Yes",
                    "level": "plan", "source": "coverage_levels.frequency",
                    "label": "Prophy and Perio maintenance share freq?"})

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    relation = str(member.get("relationship") or "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
        "appointment", "member_details.relationship", "Relation to Insured")

    # Plan Type — the program type, "Delta Dental (PPO)" → PPO.
    if re.search(r"\bPPO\b", str(member.get("program_type") or ""), re.I):
        add("insuranceDetails.planType", "PPO", "plan", "member_details.program_type", "Plan Type")

    # Calendar / Fiscal and Day — the benefit cycle, "Calendar Year 01/01": a
    # calendar year is Calendar, any other year Fiscal; the day it turns over.
    cycle = str(member.get("benefit_cycle") or "")
    if re.search(r"calendar", cycle, re.I):
        add("insuranceDetails.calendarorfiscal", "Calendar", "plan", "member_details.benefit_cycle",
            "Calendar/Fiscal Year")
    elif re.search(r"year", cycle, re.I):
        add("insuranceDetails.calendarorfiscal", "Fiscal", "plan", "member_details.benefit_cycle",
            "Calendar/Fiscal Year")
    turn = re.search(r"\b\d{1,2}/(\d{1,2})\b", cycle)
    if turn and 1 <= int(turn.group(1)) <= 31:
        add("insuranceDetails.planDay", str(int(turn.group(1))), "plan", "member_details.benefit_cycle",
            "Plan Start Day")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the portal states whether the
    # deductible applies per code, for the plan's one deductible, so the family
    # answers are the individual ones. Only where there is a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            answer = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
            add(f"insuranceDetails.{name}", answer, "plan", key, label)

    # Ortho Maximum Covered — the accumulator table's orthodontic maximum is a
    # lifetime one (individual_orthodontic_lifetime_maximum); none stated, no
    # answer.
    table = raw.get("maximum_and_deductible")
    ortho = table.get("individual_orthodontic_lifetime_maximum") if isinstance(table, dict) else None
    if isinstance(ortho, dict) and ortho.get("amount") not in (None, "", "SHARED"):
        add("benefitsInfo.orthoMaximumCovered", "Lifetime", "appointment",
            "maximum_and_deductible.individual_orthodontic_lifetime_maximum", "Ortho Maximum Covered")

    # "Is D8090 Comprehensive orthodontic treatment of the adult dentition a
    # covered benefit?" — its Percentage is filled from D8090's %; the Yes/No
    # beside it follows that % (12/01): above 0% Yes, 0% / Not Covered No.
    pct = str(values.get("d8090") or "").strip()
    if re.search(r"not\s*covered", pct, re.I):
        covered = "No"
    else:
        m = re.search(r"(\d+(?:\.\d+)?)", pct)
        covered = None if not m else ("Yes" if float(m.group(1)) > 0 else "No")
    if covered:
        out.append({"code": "D8090", "column": "covered", "value": covered, "level": "plan",
                    "source": "d8090", "label": "Is D8090 a covered benefit?"})
    return out
