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


# ══════════════════════════════════════════════════════════════════════════════
#  JEFFERSON AETNA BPO REVIEW, 12/24 (appointment 453750, New Plan)
# ══════════════════════════════════════════════════════════════════════════════

def _stated_age(row: dict | None) -> str | None:
    """A covered row's own age ("Maximum Age: 99" -> "99"), or None."""
    from shared.portals.aetna import _aetna_row_covered
    if not row or not _aetna_row_covered(row):
        return None
    m = re.search(r"\d{1,3}", str(row.get("age_limit") or ""))
    return str(int(m.group(0))) if m else None


def _bpo_453750_cells(view: dict) -> list[dict]:
    """
    Cells the BPO found missing on appointment 453750 (Mad 12/24):

      * Scaling Root Planing (D4341) and D6010 Age Limit: the age Aetna's row
        states ("Maximum Age: 99" -> 99). Not covered, or no age: unchanged.
      * Ortho Subscriber / Dependent Age Limit?, from D8080's own age:
          99             -> Subscriber 99, Dependent 99
          any other (19) -> Dependent 19, Subscriber blank
          D8080 Not Covered / no age / no row -> both blank
        (Star's Aetna rule of 12/23.) Replaces Dependent's NAL, which was the
        plan's general dependent age.
    """
    from shared.portals.aetna import _aetna_row, _aetna_rows

    out = []
    for code, label in (("D4341", "Scaling Root Planing · Age Limit"), ("D6010", "D6010 · Age Limit")):
        age = _stated_age(_aetna_row(view, code))
        if age:
            out.append({"code": code, "column": "ageLimit", "value": age, "level": "plan", "replace": True,
                        "source": f"service_level_benefits[{code}].age_limit", "label": label})

    # An Out of Network table can list D8080 twice, one row without an age.
    ortho_age = next((a for a in (_stated_age(r) for r in _aetna_rows(view, "service_level_benefits")
                                  if str(r.get("procedure_code") or "").strip().upper() == "D8080") if a),
                     None)
    out += [{"code": row, "column": "ageLimit", "value": value, "level": "plan", "replace": True,
             "source": "service_level_benefits[D8080].age_limit", "label": label}
            for row, value, label in (
                ("DependentAgeLimit?", ortho_age, "Dependent Age Limit"),
                ("SubscriberAgeLimit?", ortho_age if ortho_age == "99" else None, "Subscriber Age Limit"))]
    return out


# Left blank (BPO 12/24, Mad: "only these keep blank"): "Incorrectly updated
# as Yes in Column C. Kindly leave Column C blank by default going forward."
# The other Yes/No answers on that review fill as before.
_BLANK_QUESTIONS = (
    "IsD2740(AllCeramic/PorcelainCrown)DowngradedToD2791(BaseMetalCrown)orsimilar?",
    "Ceramic/PorcelainCrownsCovered?", "Ceramic/PorcelainCrownsdowngraded?",
)
# D4910's Yes/No cell: "D4910 - Perio Maintenance - Must Be at Least 90 Days After SRP".
_BLANK_CELLS = {("D4910", "covered")}

# FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? copy IND PREVENTATIVE? / IND DIAGNOSTIC?.
_FAMILY_FROM_IND = (
    ("insuranceDetails.individualDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesPrev",
     "Family Preventative?"),
    ("insuranceDetails.individualDeductibleAppliesDiag", "insuranceDetails.familyDeductibleAppliesDiag",
     "Family Diagnostic?"),
)


def bpo_blanks(fields: list, grid: list, questions: list, values: dict) -> tuple[list, list, list, list]:
    """
    Jefferson's Aetna BPO review of 12/24 (appointment 453750). (fields,
    grid, questions, dropped). Runs last, on Jefferson's names.

      * Blank: D4910's Yes/No (90 days after SRP), the D2740 -> D2791
        downgrade, Ceramic / Porcelain Crowns Covered? and Downgraded?.
      * FAMILY MAX and FAMILY MAX USED: 0 (Aetna lists no family maximum).
      * FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: IND PREVENTATIVE? / IND
        DIAGNOSTIC?'s answers.
    """
    dropped = []

    def drop(item, value):
        dropped.append({"item": item, "value": value, "why": "left blank (Jefferson Aetna BPO 12/24)"})

    out_grid = []
    for g in grid:
        if (g["code"], g["column"]) in _BLANK_CELLS:
            drop(f'{g["code"]} {g["column"]}', g.get("value"))
        else:
            out_grid.append(g)

    out_q = []
    for q in questions:
        if q["question"] in _BLANK_QUESTIONS:
            drop(q["question"], q.get("value"))
        else:
            out_q.append(q)

    by_name = {f["name"]: f for f in fields}
    extra = [("insuranceDetails.familyMaxAmount", "0", "plan", "Family Max", "default 0 (BPO 12/24)"),
             ("benefitsInfo.familyMaxUsed", "0", "appointment", "Family Max Used", "default 0 (BPO 12/24)")]
    for ind, family, label in _FAMILY_FROM_IND:
        value = (by_name.get(ind) or {}).get("value")
        if value:
            extra.append((family, value, "plan", label, f"{ind} (BPO 12/24)"))
    names = {e[0] for e in extra}
    out_fields = [f for f in fields if f["name"] not in names]
    out_fields += [{"name": name, "value": value, "level": level, "source": source, "label": label}
                   for name, value, level, label, source in extra]
    return out_fields, out_grid, out_q, dropped


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, COB, Plan Type, Calendar/Fiscal Year, Ortho Maximum
    Covered, Frequency not available, and the BPO 12/24 age cells.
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
    out += _bpo_453750_cells(view)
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