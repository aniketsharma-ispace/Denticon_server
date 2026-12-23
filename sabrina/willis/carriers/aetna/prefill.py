"""
Aetna's part of the Sabrina Fill Form prefill.

sabrina/willis/prefill.py does the common work (the audit's readers,
the grid, formats) and calls these for what only Aetna's export can answer.
Change Aetna here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import re

# A member's relationship as ClaimConnect words it → the form's Relation to Insured.
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Dependent"),
)

# Coverage tiers that cover one person only: the patient is then the insured.
# A tier covering several ("Employee and Spouse", "Family") says who is
# covered, not which of them the patient is.
_ONE_PERSON_TIERS = (
    (r"employee|subscriber|individual|self|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|children|dependent", "Dependent"),
)


def _same_person(a: dict, b: dict) -> bool:
    name = lambda m: re.sub(r"[^A-Z]", "", str((m or {}).get("name") or "").upper())
    dob = lambda m: str((m or {}).get("date_of_birth") or "").strip()
    return bool(name(a)) and name(a) == name(b) and bool(dob(a)) and dob(a) == dob(b)


def _relation(raw: dict) -> tuple[str | None, str | None]:
    """
    (Relation to Insured, where it was read) for the patient, or (None, None).

    BPO data check 11/27: Stephen Shearin, the subscriber's spouse, was filled
    as Self — the old reading took the payer's Coverage tier ("Employee and
    Spouse"), which lists who is covered, as the patient's relationship.
    """
    def word(text):
        return next((v for pattern, v in _RELATIONS if re.search(pattern, str(text or ""), re.I)), None)

    patient = raw.get("patient") or raw.get("patient_information") or {}
    # 1. The member picked on the eligibility page (extension, 11/27).
    found = word((raw.get("selected_member") or {}).get("relationship"))
    if found:
        return found, "selected_member.relationship"
    # 2. The patient's own row in the eligibility member list.
    for member in raw.get("eligibility_members") or []:
        if isinstance(member, dict) and re.sub(r"[^A-Z]", "", str(member.get("name") or "").upper()) \
                == re.sub(r"[^A-Z]", "", str(patient.get("name") or "").upper()) != "":
            found = word(member.get("relationship"))
            if found:
                return found, "eligibility_members.relationship"
    # 3. The patient is the subscriber: same name and date of birth.
    if _same_person(patient, raw.get("subscriber") or {}):
        return "Self", "patient = subscriber"
    # 4. A coverage tier that covers one person only.
    tier = str((raw.get("payer") or {}).get("coverage") or "").strip()
    for pattern, value in _ONE_PERSON_TIERS:
        if re.fullmatch(rf"(?:{pattern})(?:\s+only)?", tier, re.I):
            return value, "payer.coverage"
    return None, None


def _cob(raw: dict) -> str | None:
    """
    COORDINATION OF BENEFITS from the plan remarks ("Standard COB",
    "Non-duplicating COB"), as the form's dropdown option (team rule 11/26,
    RULES.md). The audit's COB reader looks for MetLife-style provisions and
    never finds Aetna's, so it was never filled (BPO data check 11/27).
    """
    from ...prefill import _cob_option
    for remark in raw.get("plan_level_remarks") or []:
        for part in str(remark).split(","):
            if re.search(r"\bCOB\b|coordination\s+of\s+benefits", part, re.I):
                option = _cob_option(part)
                if option:
                    return option
    return None


def form_only(view: dict, values: dict) -> list[dict]:
    """Relation to Insured, COB, Plan Type, Calendar/Fiscal Year, Ortho Maximum Covered."""
    from shared.portals.aetna import _aetna_export, _aetna_is_medicare_export, _aetna_rows

    raw = _aetna_export(view) or {}
    payer = raw.get("payer") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    relation, source = _relation(raw)
    add("demographic.relationToInsured", relation, "appointment", source, "Relation to Insured")

    # The spec's own COB reader answers first, if it ever does.
    if not values.get("cob"):
        add("insuranceDetails.coordinationOfBenefits", _cob(raw), "plan",
            "plan_level_remarks", "Coordination of Benefits")

    # Plan Type — Medicare first: a Medicare plan can also call itself PPO.
    plan_type = str(payer.get("plan_type") or "")
    kind = None
    if _aetna_is_medicare_export(raw):
        kind = "Medicare"
    elif re.search(r"\bPPO\b|preferred provider", plan_type, re.IGNORECASE):
        kind = "PPO"
    elif re.search(r"indemnity", plan_type, re.IGNORECASE):
        kind = "Indemnity"
    add("insuranceDetails.planType", kind, "plan", "payer.plan_type", "Plan Type")

    # Calendar / Fiscal — the Maximums / Deductibles messages ("Calendar Year"),
    # else a plan year that starts in another month is a fiscal one.
    messages = " ".join(str(r.get("message") or "") for table in ("maximums", "deductibles")
                        for r in _aetna_rows(view, table)).lower()
    cal = None
    if "calendar" in messages:
        cal = "Calendar"
    elif "contract year" in messages:
        cal = "Fiscal"            # "Contract Year" (BPO 12/16)
    elif values.get("plan_year_start") and values["plan_year_start"] != "January":
        cal = "Fiscal"
    add("insuranceDetails.calendarorfiscal", cal, "plan", "maximums.message", "Calendar/Fiscal Year")

    # Ortho Maximum Covered — the Orthodontics maximum's message. No ortho row,
    # no answer (whether that should still read Lifetime is not confirmed).
    ortho = next((r for r in _aetna_rows(view, "maximums")
                  if "ortho" in str(r.get("type") or "").lower()), None)
    if ortho:
        msg = str(ortho.get("message") or "").lower()
        covered = ("Lifetime" if "lifetime" in msg
                   else "Yearly" if re.search(r"calendar|benefit year|plan year|year", msg) else None)
        add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
            "maximums[Orthodontics].message", "Ortho Maximum Covered")
    out += _website_questions_1223(values)
    return out


def waiting_periods(view: dict) -> list[dict]:
    """Aetna states a waiting period per code in the Service Level table."""
    from shared.portals.aetna import _aetna_row
    from ...prefill import _WAITING_CODES, _waiting_period

    rows = []
    for applies_to, codes in _WAITING_CODES:
        for code in codes:
            found = _waiting_period((_aetna_row(view, code) or {}).get("waiting_period"))
            if found:
                rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
                             "source": code})
                break
    return rows


# The scrape holds both networks' tables, so IN OR OON already set on the
# Sabrina form wins over the operator's crawl-time pick (no refusal).
SCRAPE_HOLDS_BOTH_NETWORKS = True


def scrape_network(portal_raw: dict) -> str | None:
    """
    "In" / "Out" as the operator picked on the patient's benefits page while
    crawling (extension 1.66+), so the fill sets IN OR OON by itself. None for
    older crawls or "Decide in Sabrina": the user picks on the form, as before.
    """
    if not isinstance(portal_raw, dict):
        return None
    for candidate in (portal_raw, portal_raw.get("aetna_data"), portal_raw.get("portal_data")):
        if isinstance(candidate, dict):
            choice = str(candidate.get("network_choice") or "").strip().title()
            if choice in ("In", "Out"):
                return choice
    return None


# Codes left blank on the Fill Form when Aetna marks them Not Covered (BPO
# feedback 12/02 and 12/03, Smile only): no NC, no 0%, no 0 age. Their History
# stays NH, but only for "Fill as Existing plan"; "Fill as New plan" leaves
# History blank too (the cell is sent with existing_only, which the extension
# skips on a new plan).
# Jefferson (12/07): none. That BPO feedback is Smile's; a Not Covered code
# fills 0 / NC as on every carrier.
BLANK_WHEN_NOT_COVERED: tuple[str, ...] = ()


# Aetna, every client (12/22): D1351, D1206 and D1208 fill when covered and
# are left blank when Aetna says Not Covered: no cell of the row is filled
# (Percentage, Frequency, Age Limit, History), In or Out, New or Existing plan.
# A row reads Not Covered when its Frequency is NC, its Percentage 0 or its
# Age Limit "Not Covered".
BLANK_WHEN_NOT_COVERED_ALL: tuple[str, ...] = ("D1206", "D1208", "D1351")


def _not_covered_codes(grid: list[dict], codes) -> set[str]:
    return {g["code"] for g in grid if g.get("code") in codes and (
        (g.get("column") == "frequency" and g.get("value") == "NC")
        or (g.get("column") == "percentage" and str(g.get("value")).strip() in ("0", "0%"))
        or (g.get("column") == "ageLimit" and g.get("value") == "Not Covered"))}


def adjust_grid(grid: list[dict]) -> list[dict]:
    """Blank every BLANK_WHEN_NOT_COVERED_ALL code that is Not Covered (every
    cell). Then blank every BLANK_WHEN_NOT_COVERED code whose frequency is NC,
    except its History (NH), which is kept for an existing plan only."""
    gone = _not_covered_codes(grid, BLANK_WHEN_NOT_COVERED_ALL)
    grid = [g for g in grid if g.get("code") not in gone]
    not_covered = {g["code"] for g in grid
                   if g.get("column") == "frequency" and g.get("value") == "NC"
                   and g.get("code") in BLANK_WHEN_NOT_COVERED}
    out = []
    for g in grid:
        if g.get("code") not in not_covered:
            out.append(g)
        elif g.get("column") == "history":
            out.append({**g, "existing_only": True})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  12/23 — YES/NO ROWS FROM WHAT THE WEBSITE STATES
# ══════════════════════════════════════════════════════════════════════════════
# User 12/23 ("All three from website"): Willis's Coverage-column rows fill
# where the website states them. The engine reads most rows itself
# (prefill._website_answers); this carrier's own field names / readings for
# the rest. Items go out under the engine's WEBSITE_QUESTIONS keys.

# Aetna lists, under each code, the codes it shares its frequency with.
FORM_ONLY_SPEC = [
    {"key": f"q_lim_{code.lower()}", "label": f"{code} · shares frequency with", "kind": "text",
     "section": "Coverage by CDT Code", "portal": ("codefield", "_aetna_shares_frequency_with", code)}
    for code in ("D0120", "D0140", "D0150", "D0210", "D0330", "D1110", "D4346", "D4910")
]


def _website_questions_1223(values: dict) -> list[dict]:
    """
    D1110 or D4346 share freq with D4910 ?: Aetna's own share reading
    (shared/portals/aetna.py `_aetna_share_question`): with D4910, D1110 and
    D4346 all covered, Yes when one's shared-frequency list names another,
    else No (each list names the codes it shares with; D4910's is empty).
    A code not covered or not listed settles nothing.
    """
    from ...prefill import _codes_named, _pct_state
    codes = ("D4910", "D1110", "D4346")
    if not all(_pct_state(values.get(code.lower())) for code in codes):
        return []
    named = {code: _codes_named(values.get(f"q_lim_{code.lower()}")) for code in codes}
    shared = bool(named["D4910"] & {"D1110", "D4346"}) or any("D4910" in named[c] for c in ("D1110", "D4346"))
    return [{"question": "d4910_share", "value": "Yes" if shared else "No", "level": "plan",
             "source": "shares_frequency_with (D4910 / D1110 / D4346)"}]
