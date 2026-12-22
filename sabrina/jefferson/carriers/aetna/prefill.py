"""
Aetna's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work (the audit's readers,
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


# The form's option for a covered code whose frequency Aetna does not state
# (Jefferson only, Mad 12/22: "If frequency is not available in the Aetna
# website - Update - Frequency not available").
FREQUENCY_NOT_AVAILABLE = "Frequency not available"

# What Aetna puts in a covered row's Frequency cell when it states none.
_NO_FREQUENCY_STATED = {"", "-", "\u2014", "\u2013", "n/a", "na", "none",
                        "not applicable", "not available", "no frequency"}


def _frequency_not_available(view: dict, values: dict) -> list[dict]:
    """
    "Frequency not available" for every Frequency cell of a code Aetna covers
    but states no frequency for (its Frequency cell N/A or empty). Until
    12/22 these filled "No Frequency".

    Left as they were: a stated frequency (2X1Year, 1XLifetime, ...), a Not
    Covered code (NC), a code Aetna has no row for or whose row states
    nothing at all (blank), and a row whose own words say it has no limit
    ("Unlimited", "No limit": still "No Frequency").
    """
    from shared.portals.aetna import _aetna_row, _aetna_row_covered
    from ...prefill import FORM_ONLY_SPEC, _grid_target
    from .spec import _SPEC

    spec = list(_SPEC) + [f for f in FORM_ONLY_SPEC if f["key"] not in {s["key"] for s in _SPEC}]
    by_key = {f["key"]: f for f in spec}
    out, done = [], set()
    for field in spec:
        if field.get("aspect") != "freq" or field["key"] not in values:
            continue
        src = field.get("portal")
        if not (isinstance(src, tuple) and len(src) > 2 and src[0] == "codefield"):
            continue
        target = _grid_target(field, by_key)
        if not target or target in done:
            continue
        row = next((r for r in (_aetna_row(view, str(c)) for c in src[2:]) if r), None)
        if not row or not _aetna_row_covered(row):
            continue
        stated = re.sub(r"[\s.]+$", "", str(row.get("frequency") or "").strip()).lower()
        if stated not in _NO_FREQUENCY_STATED:
            continue
        done.add(target)
        out.append({"code": target[0], "column": "frequency", "value": FREQUENCY_NOT_AVAILABLE,
                    "level": "plan", "replace": True, "source": f"{field['key']} (not stated)",
                    "label": field.get("form_label") or field["label"]})
    return out


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, COB, Plan Type, Calendar/Fiscal Year, Ortho Maximum
    Covered, and Frequency not available.
    """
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
    out += _frequency_not_available(view, values)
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