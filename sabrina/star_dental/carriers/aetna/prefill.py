"""
Aetna (ClaimConnect)'s part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change Aetna (ClaimConnect) here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.

form_only answers what Star's audit list has no Aetna reader for, from the
export's own wording (BPO data check 11/27, Stephen Shearin): Relation to
Subscriber, Coordination of Benefits, the three "share freq?" questions and
Ortho Maximum Covered. Filled only, never audited.
"""

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the plan's class percentages, as Smile Partners' spec reads them.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]

# A member's relationship as ClaimConnect words it → Relation to Subscriber,
# in Star's options: Self / Spouse / Child ("Dependent", Smile Partners'
# option, has no match on Star's form — 11/30, as Star's other carriers).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)

# Coverage tiers that cover one person only: the patient is then the insured.
# A tier covering several ("Employee and Spouse", "Family") says who is
# covered, not which of them the patient is.
_ONE_PERSON_TIERS = (
    (r"employee|subscriber|individual|self|member", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|children|dependent", "Child"),
)

# Star's "share freq?" questions → the two codes whose Service Level rows say
# whether they share a frequency ("Shares frequency with D0330,…").
_SHARED = (
    ("D0120andD0140sharefreq?",             "D0120", "D0140", "D0120 and D0140 share freq?"),
    ("FMXandPanosharefreq?",                "D0210", "D0330", "FMX and Pano share freq?"),
    ("ProphyandPeriomaintenancesharefreq?", "D1110", "D4910", "Prophy and Perio maintenance share freq?"),
)


def _export(values: dict) -> dict:
    raw = values.get("_raw") or {}
    for key in ("aetna_data", "portal_data"):
        if isinstance(raw.get(key), dict) and raw[key].get("in_network"):
            return raw[key]
    return raw


def _name(member) -> str:
    return re.sub(r"[^A-Z]", "", str((member or {}).get("name") or "").upper())


def _relation(raw: dict) -> tuple[str | None, str | None]:
    """(Relation to Subscriber, where it was read) for the patient, or (None, None)."""
    def word(text):
        return next((v for pattern, v in _RELATIONS if re.search(pattern, str(text or ""), re.I)), None)

    patient = raw.get("patient") or raw.get("patient_information") or {}
    # 1. The member picked on the eligibility page.
    found = word((raw.get("selected_member") or {}).get("relationship"))
    if found:
        return found, "selected_member.relationship"
    # 2. The patient's own row in the eligibility member list.
    for member in raw.get("eligibility_members") or []:
        if isinstance(member, dict) and _name(member) and _name(member) == _name(patient):
            found = word(member.get("relationship"))
            if found:
                return found, "eligibility_members.relationship"
    # 3. The patient is the subscriber: same name and date of birth.
    subscriber = raw.get("subscriber") or {}
    dob = lambda m: str((m or {}).get("date_of_birth") or "").strip()
    if _name(patient) and _name(patient) == _name(subscriber) and dob(patient) and dob(patient) == dob(subscriber):
        return "Self", "patient = subscriber"
    # 4. A coverage tier that covers one person only.
    tier = str((raw.get("payer") or {}).get("coverage") or "").strip()
    for pattern, value in _ONE_PERSON_TIERS:
        if re.fullmatch(rf"(?:{pattern})(?:\s+only)?", tier, re.I):
            return value, "payer.coverage"
    return None, None


def _cob(raw: dict) -> str | None:
    """COB from the plan remarks ("Standard COB", "Non-duplicating COB")."""
    from ...prefill import _cob_option
    for remark in raw.get("plan_level_remarks") or []:
        for part in str(remark).split(","):
            if re.search(r"\bCOB\b|coordination\s+of\s+benefits", part, re.I):
                option = _cob_option(part)
                if option:
                    return option
    return None


def _service_rows(raw: dict) -> dict:
    """The Service Level rows by code: in-network first, else out-of-network."""
    rows = {}
    for table in ("out_of_network", "in_network"):
        for row in (raw.get(table) or {}).get("service_level_benefits") or []:
            if isinstance(row, dict) and row.get("procedure_code"):
                rows[str(row["procedure_code"]).upper()] = row
    return rows


def _shares_with(row: dict) -> set[str]:
    """The codes a row says it shares its frequency with — nothing else it mentions."""
    text = str(row.get("shares_frequency_with") or "")
    if not text.strip():
        m = re.search(r"shares\s+frequency\s+with\s+([^.;]*)", str(row.get("message") or ""), re.I)
        text = m.group(1) if m else ""
    return set(re.findall(r"\bD\d{4}\b", text.upper()))


def _share_answer(rows: dict, a: str, b: str) -> str | None:
    """Yes when either code's row names the other, No when both rows are listed and neither does."""
    if a not in rows or b not in rows:
        return None
    return "Yes" if b in _shares_with(rows[a]) or a in _shares_with(rows[b]) else "No"


def _ortho_age_rows(view: dict) -> list[dict]:
    """
    Subscriber / Dependent Age Limit? on the Orthodontics tab (Mad 12/23), from
    the D8080 row's own Maximum Age in the picked network:
      99             -> Dependent 99, Subscriber 99
      any other (19) -> Dependent 19, Subscriber blank
      Not Covered, no age stated or no D8080 row -> both blank
    Always replaces the spec's reading of Dependent, which is the plan's
    non-orthodontic dependent age ("CHLD TO 26").
    """
    from .rules import _aetna_row_covered, _aetna_rows
    age = None
    # An Out of Network table can list D8080 twice, one row without an age.
    for row in _aetna_rows(view, "service_level_benefits"):
        if str(row.get("procedure_code") or "").strip().upper() != "D8080" or not _aetna_row_covered(row):
            continue
        m = re.search(r"\d{1,3}", str(row.get("age_limit") or ""))
        if m:
            age = str(int(m.group(0)))
            break
    return [{"code": code, "column": "ageLimit", "value": value, "level": "plan",
             "source": "service_level_benefits[D8080].age_limit", "label": label, "replace": True}
            for code, value, label in (
                ("DependentAgeLimit?", age, "Dependent Age Limit"),
                ("SubscriberAgeLimit?", age if age == "99" else None, "Subscriber Age Limit"))]


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Subscriber, COB, the share-freq questions, Ortho Maximum
    Covered, Plan Type, Calendar/Fiscal Year, Day and Family Preventative /
    Diagnostic? (the last four added 11/30 with the other carriers), and the
    two ortho age rows (12/23).
    """
    raw = _export(values)
    out = _ortho_age_rows(view)

    relation, source = _relation(raw)
    if relation:
        out.append({"name": "demographic.relationToInsured", "value": relation, "level": "appointment",
                    "source": source, "label": "Relation to Subscriber"})

    # Star's sheet: "Is Coordination of Benefits Nonduplication". The spec's
    # own reader answers first, if it ever does for Aetna.
    if not values.get("cob"):
        cob = _cob(raw)
        if cob:
            out.append({"name": "insuranceDetails.coordinationOfBenefits", "value": cob, "level": "plan",
                        "source": "plan_level_remarks", "label": "Coordination of Benefits"})

    rows = _service_rows(raw)
    # An export that states no shared frequency anywhere is silent, not "No".
    if not any(_shares_with(row) for row in rows.values()):
        rows = {}
    for question, a, b, label in _SHARED:
        answer = _share_answer(rows, a, b)
        if answer:
            out.append({"question": question, "value": answer, "level": "plan",
                        "source": f"service_level_benefits[{a},{b}].shares_frequency_with", "label": label})

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    network = raw.get("in_network") or {}

    # Ortho Maximum Covered — the Orthodontics maximum's message ("Lifetime",
    # "Calendar Year"). A form field, as every other carrier fills it (sent as
    # a grid question until 11/30, which Star's form doesn't have).
    for row in network.get("maximums") or []:
        if isinstance(row, dict) and "ortho" in str(row.get("type") or "").lower():
            msg = str(row.get("message") or "").lower()
            add("benefitsInfo.orthoMaximumCovered",
                "Lifetime" if "lifetime" in msg
                else "Yearly" if re.search(r"calendar|benefit year|plan year|year", msg) else None,
                "appointment", "maximums[Orthodontics].message", "Ortho Maximum Covered")
            break

    # Plan Type — Medicare first (a Medicare plan can also call itself PPO),
    # then PPO / Indemnity, as Smile Partners' Aetna copy reads it (11/30).
    from shared.portals.aetna import _aetna_is_medicare_export
    plan_type = str((raw.get("payer") or {}).get("plan_type") or "")
    add("insuranceDetails.planType",
        "Medicare" if _aetna_is_medicare_export(raw)
        else "PPO" if re.search(r"\bPPO\b|preferred provider", plan_type, re.I)
        else "Indemnity" if re.search(r"indemnity", plan_type, re.I) else None,
        "plan", "payer.plan_type", "Plan Type")

    # Calendar / Fiscal and Day — the Maximums / Deductibles messages
    # ("Calendar Year"): a calendar year starts on the 1st. Else a plan year
    # starting in another month is a fiscal one, whose start day Aetna doesn't state.
    messages = " ".join(str(r.get("message") or "") for table in ("maximums", "deductibles")
                        for r in network.get(table) or [] if isinstance(r, dict)).lower()
    if "calendar" in messages:
        add("insuranceDetails.calendarorfiscal", "Calendar", "plan", "maximums.message", "Calendar/Fiscal Year")
        add("insuranceDetails.planDay", "1", "plan", "maximums.message", "Plan Start Day")
    elif "contract year" in messages:
        # "Contract Year" (BPO 12/16): Fiscal.
        add("insuranceDetails.calendarorfiscal", "Fiscal", "plan", "maximums.message", "Calendar/Fiscal Year")
    elif values.get("plan_year_start") and values["plan_year_start"] != "January":
        add("insuranceDetails.calendarorfiscal", "Fiscal", "plan", "plan_year_start", "Calendar/Fiscal Year")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — whether the deductible
    # applies is stated per code, for the plan's one deductible, so the family
    # answers are the individual ones (as Star's Toolkit, 11/30). Only where
    # Aetna lists a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                "plan", key, label)

    # FAMILY MAX / FAMILY MAX USED (BPO 12/17): Aetna's Family maximum where
    # the site lists one, else 0.
    fam_max = next((r for r in network.get("maximums") or []
                    if isinstance(r, dict) and "family" in str(r.get("coverage") or "").lower()
                    and "ortho" not in str(r.get("type") or "").lower()), None)
    from ...prefill import _money
    total = _money((fam_max or {}).get("amount")) if fam_max else None
    used = None
    if total is not None:
        left = _money(fam_max.get("remaining"))
        try:
            used = _money(str(float(total) - float(left))) if left is not None else None
        except ValueError:
            used = None
    out.append({"name": "insuranceDetails.familyMaxAmount", "value": total or "0", "level": "plan",
                "source": "maximums[Family]" if total else "default 0", "label": "FAMILY MAX"})
    out.append({"name": "benefitsInfo.familyMaxUsed", "value": used or "0", "level": "appointment",
                "source": "maximums[Family]" if used else "default 0", "label": "FAMILY MAX USED"})

    # D9944 Bruxism only? (BPO 12/17): Yes when the site covers D9944, No
    # when it lists D9944 as not covered; blank when D9944 isn't on the page.
    d9944 = _service_rows(raw).get("D9944")
    if d9944 is not None:
        from shared.portals.aetna import _aetna_row_covered
        out.append({"question": "D9944Bruxismonly?",
                    "value": "Yes" if _aetna_row_covered(d9944) else "No", "level": "plan",
                    "source": "service_level_benefits[D9944]", "label": "D9944 Bruxism only?"})
    return out


def form_frequency(value) -> str | None:
    """
    Aetna's frequency in days, as the form's option (BPO 12/17, Xray_Bitewings):
    "1 Unit, per 150 Days PER FULL MOUTH." -> 1X150Days. Every other wording
    is left to the shared reading (None).
    """
    from shared.portals.aetna import _aetna_frequency
    text = str(value or "")
    if not re.search(r"\bdays?\b", text, re.I):
        return None
    found = _aetna_frequency(text)
    return found if found and found.endswith("Days") else None


# The In / Out the operator picked on ClaimConnect's benefits page (extension
# 1.66+). The scrape still holds both networks, so this only sets IN OR OON
# when the form has none yet (see build_prefill); "Decide in Sabrina" sends
# nothing and the form asks as before.
SCRAPE_HOLDS_BOTH_NETWORKS = True


def scrape_network(portal_raw: dict) -> str | None:
    if not isinstance(portal_raw, dict):
        return None
    for candidate in (portal_raw, portal_raw.get("aetna_data"), portal_raw.get("portal_data")):
        if isinstance(candidate, dict):
            choice = str(candidate.get("network_choice") or "").strip().title()
            if choice in ("In", "Out"):
                return choice
    return None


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
    """Blank every BLANK_WHEN_NOT_COVERED_ALL code that is Not Covered (every cell)."""
    gone = _not_covered_codes(grid, BLANK_WHEN_NOT_COVERED_ALL)
    return [g for g in grid if g.get("code") not in gone]
