"""
Cigna's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change Cigna here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the exact code's %; a Not Covered code gives 0.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
]


import re

# Relation to Insured in Star's options (Self / Spouse / Child).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|husband|wife", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)

# Star's "share freq?" questions → the two codes Cigna would group.
_SHARED = (
    ("D0120andD0140sharefreq?",             "D0120", "D0140", "D0120 and D0140 share freq?"),
    ("FMXandPanosharefreq?",                "D0210", "D0330", "FMX and Pano share freq?"),
    ("ProphyandPeriomaintenancesharefreq?", "D1110", "D4910", "Prophy and Perio maintenance share freq?"),
)


def _ortho_only(record: dict) -> bool:
    """
    An ortho-only record (classes just 4 / Orthodontics). A plan-wide record that
    also lists Orthodontics (OON 12/18, Thomas Chen: family deductible
    "2,3,4,9", Basic, Major, Orthodontics, Implants) is not ortho-only.
    """
    from ...portals.cigna import _cigna_class_codes
    classes = set(_cigna_class_codes(record))
    if classes:
        return classes <= {"4"}
    parts = [p.strip().lower() for p in str(record.get("classDesc") or "").split(",") if p.strip()]
    return bool(parts) and all("ortho" in p for p in parts)


def _plan_wide_first(records: list[dict]) -> list[dict]:
    """Records that aren't ortho-only, the ones without Orthodontics first."""
    return sorted((r for r in records if not _ortho_only(r)), key=_has_ortho)


def _has_ortho(record: dict) -> bool:
    from ...portals.cigna import _cigna_class_codes
    return "4" in _cigna_class_codes(record) or "ortho" in str(record.get("classDesc") or "").lower()


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the Cigna export states that Star's audit list
    doesn't read (BPO data check 11/30, Tyler Wright: all left blank): Relation
    to Insured, Plan Type, Calendar/Fiscal Year, Day, Family Preventative /
    Diagnostic?, Ortho Maximum Covered (read as Smile's Cigna copy reads them),
    the share-frequency questions, and Dependent Age Limit? as the ortho age.
    """
    from ...portals.cigna import _cigna_class_codes, _cigna_matching_records

    raw = values.get("_raw") or {}
    plan = raw.get("plan_details") or {}
    network = raw.get("selected_network") or plan.get("network") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient card's Relationship. A child-type
    # relation (Child / Son / Daughter / Dependent / Student) is Child only
    # when the patient is under 18 (user 12/18); 18 or over, or no DOB, blank.
    relationship = str((raw.get("patient") or {}).get("relationship") or "")
    relation = next((v for pattern, v in _RELATIONS if re.search(pattern, relationship, re.I)), None)
    if relation == "Child":
        age = _age(raw)
        if age is not None and age < 18:
            # Kept past Star's Self / Spouse-only rule (prefill._relation_self_or_spouse).
            out.append({"name": "demographic.relationToInsured", "value": "Child", "level": "appointment",
                        "source": "patient.relationship + dob (under 18)", "label": "Relation to Insured",
                        "keep_relation": True})
    else:
        add("demographic.relationToInsured", relation, "appointment", "patient.relationship",
            "Relation to Insured")

    # Plan Type — "DENTAL PPO" → PPO, "DENTAL INDEMNITY" → Indemnity.
    plan_type = str(plan.get("plan_type") or (raw.get("summary") or {}).get("plan_type") or "")
    kind = ("PPO" if re.search(r"\bPPO\b|preferred provider", plan_type, re.I)
            else "Indemnity" if re.search(r"indemnity", plan_type, re.I) else None)
    add("insuranceDetails.planType", kind, "plan", "plan_details.plan_type", "Plan Type")

    # Calendar / Fiscal and Day — Plan Renews: "Every Calendar Year" is
    # Calendar, starting on the 1st; another plan year is Fiscal, whose start
    # day Cigna doesn't state.
    renews = str(plan.get("plan_renews") or "").lower()
    if "calendar" in renews:
        add("insuranceDetails.calendarorfiscal", "Calendar", "plan", "plan_details.plan_renews",
            "Calendar/Fiscal Year")
        add("insuranceDetails.planDay", "1", "plan", "plan_details.plan_renews", "Plan Start Day")
    elif "year" in renews:
        add("insuranceDetails.calendarorfiscal", "Fiscal", "plan", "plan_details.plan_renews",
            "Calendar/Fiscal Year")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? (user 12/22): always 0 on the
    # prefill, whatever the Deductible box lists. Replaces the 12/18 reading
    # of the box's classes (class 1 listed → Yes) and the first 12/22 "No"
    # (left "Still blank" on the live form). Found by name, else by label
    # (`field_labels`); a dropdown with no "0" takes "No" (`option_fallback`).
    financials = raw.get("financials") or {}
    for name, label, labels in (("familyDeductibleAppliesPrev", "Family Preventative?",
                                 ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"]),
                                ("familyDeductibleAppliesDiag", "Family Diagnostic?", ["FAMILY DIAGNOSTIC?*"])):
        out.append({"name": f"insuranceDetails.{name}", "value": "0", "option_fallback": "No",
                    "field_labels": labels, "level": "plan", "source": "Cigna: always 0 (user 12/22)",
                    "label": label, "replace": True})

    # INDIVIDUAL / FAMILY DEDUCTIBLE and their met amounts (user 12/22): the
    # portal's amount when it states one; none on the portal → 0. An export
    # that never read the deductibles (no deductible data at all) stays blank.
    # The same for the other amounts (user 12/22: "if in portal there is any
    # number ... prefill, if there is an empty then take 0"): Yearly Max Used,
    # Ortho Maximum / Used, Ortho Deductible / Met. Yearly Max itself is 99999
    # when the portal has none (below).
    from ...prefill import FORM_FIELDS, _money
    for records, keys in (("deductible_records", ("indiv_ded", "indiv_ded_paid", "family_ded", "family_ded_paid",
                                                  "ortho_ded", "ortho_ded_paid")),
                          ("maximum_records", ("yearly_max_paid", "ortho_max", "ortho_max_paid"))):
        if records not in financials:
            continue
        for key in keys:
            if _money(values.get(key) or "") is None:
                name, level = FORM_FIELDS[key]
                out.append({"name": name, "value": "0", "level": level,
                            "source": f"{key}: none on the portal, 0 (user 12/22)",
                            "label": key, "replace": True})

    # Ortho Maximum Covered — Orthodontics under the yearly maximum → Yearly;
    # its own Lifetime maximum → Lifetime.
    ortho = [r for r in _cigna_matching_records(financials.get("maximum_records") or [], network)
             if _has_ortho(r)]
    lifetime = lambda r: (str(r.get("planPeriodCode") or "").upper() == "LFT"
                          or "lifetime" in str(r.get("desc") or "").lower())
    if ortho:
        add("benefitsInfo.orthoMaximumCovered",
            "Yearly" if any(not lifetime(r) for r in ortho) else "Lifetime",
            "appointment", "financials.maximum_records", "Ortho Maximum Covered")

    # Share-frequency questions — Cigna's procedure lookup names the frequency
    # group a code belongs to ("Standard Exam Group": D0150, D0140, D0120). Two
    # codes in one group share their frequency: Yes. Both looked up, neither in
    # the other's group, while the export does state groups: No.
    groups = {}
    for result in (raw.get("procedures") or {}).get("results") or []:
        if isinstance(result, dict) and isinstance(result.get("api_details"), dict):
            code = str(result.get("procedure_code") or "").upper()
            groups[code] = {str(c).upper() for c in result["api_details"].get("procedure_group") or []}
    if any(groups.values()):
        for question, a, b, label in _SHARED:
            if question == "ProphyandPeriomaintenancesharefreq?":
                continue                   # D4910's alternate benefit, below
            if a in groups and b in groups:
                answer = "Yes" if b in groups[a] or a in groups[b] else "No"
                out.append({"question": question, "value": answer, "level": "plan",
                            "source": f"procedures.api_details.procedure_group[{a},{b}]", "label": label})

    # Prophy and Perio maintenance share freq? (BPO 12/18, Prod 567542; user
    # 12/18): left blank for Cigna.
    out.append({"question": "ProphyandPeriomaintenancesharefreq?", "value": None, "replace": True,
                "level": "plan", "source": "BPO 12/18: blank",
                "label": "Prophy and Perio maintenance share freq?"})

    # Ortho age rows (BPO 12/18, Prod 567542; user 12/18), from Cigna's
    # "Ortho Age Limitation":
    #   None / NAL / 99 / No limit -> Dependent 99, Subscriber 99
    #   a number (19)              -> Dependent 19, Subscriber blank
    # (Is D8090 … covered? was Yes / No from it until 12/24: now blank.)
    # No ortho age row: all three left blank. Subscriber was 0 for a number
    # until BPO 12/23 (appt 441252: "Do not update Subscriber age limit 0 when
    # Ortho is covered. Either update the dependent age or leave it completely
    # blank"), as Jefferson since 12/18.
    ortho_age = next((str(row.get("age") or "").strip() for row in raw.get("age_limits") or []
                      if isinstance(row, dict) and "ortho" in str(row.get("type") or "").lower()), "")
    no_limit = re.sub(r"[^a-z0-9]", "", ortho_age.lower()) in ("none", "nal", "99", "nolimit", "nolimitations")
    if no_limit:
        dep, sub = "99", "99"
    elif re.fullmatch(r"\d{1,3}", ortho_age):
        dep, sub = ortho_age, None
    else:
        dep = sub = None
    source = "age_limits[Ortho Age Limitation]"
    for row, value, label in (("DependentAgeLimit?", dep, "Dependent Age Limit"),
                              ("SubscriberAgeLimit?", sub, "Subscriber Age Limit")):
        out.append({"code": row, "column": "ageLimit", "value": value, "level": "plan",
                    "source": source, "label": label, "replace": True})
    # Is D8090 … a covered benefit? (its Yes/No): left blank since BPO 12/24
    # (appt 457849: "How come values are updated for these fields? Is there a
    # requirement provided? or else leave them blank"). Was Yes / No from the
    # ortho age (12/18).
    out.append({"code": "D8090", "column": "covered", "value": None, "level": "plan",
                "source": source + " (BPO 12/24: blank)", "label": "Is D8090 a covered benefit?",
                "replace": True})

    # D9944 Bruxism only? / Is this for Bruxism Only? (user 12/22): always Yes
    # on Cigna. Replaces the 12/18 reading (Yes / No from D9944's lookup,
    # blank when D9944 wasn't looked up: left "Still blank").
    out.append({"question": "D9944Bruxismonly?", "value": "Yes", "replace": True,
                "field_labels": ["D9944 Bruxism only?*", "Is this for Bruxism Only?*", "*Bruxism only*"],
                "level": "plan", "source": "Cigna: always Yes (user 12/22)", "label": "D9944 Bruxism only?"})

    # SRP Quads per day? (BPO 12/18, Prod 567542): left blank for Cigna.
    out.append({"question": "SRPQuadsperday?", "value": None, "replace": True, "level": "plan",
                "source": "BPO 12/18: blank", "label": "SRP Quads per day?"})

    # FAMILY MAX / FAMILY MAX USED (BPO 12/18, UAT 506642): Cigna's family
    # maximum where it lists one, else 0 / 0 (as Star's Aetna and MetLife).
    from ...prefill import MONEY_CAP, _money
    fam = next(iter(_plan_wide_first([r for r in _cigna_matching_records(financials.get("maximum_records") or [], network)
                                      if str(r.get("covers") or "").upper() == "FAM"])), None)
    total = _money(fam.get("amount")) if fam else None
    used = _money(fam.get("met")) if fam and total is not None else None
    out.append({"name": "insuranceDetails.familyMaxAmount", "value": total or "0", "level": "plan",
                "source": "maximum_records[FAM]" if total else "default 0", "label": "FAMILY MAX"})
    out.append({"name": "benefitsInfo.familyMaxUsed", "value": used or "0", "level": "appointment",
                "source": "maximum_records[FAM].met" if used else "default 0", "label": "FAMILY MAX USED"})

    # YEARLY MAX (BPO 12/22): no yearly maximum on the website, or an unlimited
    # one ("Unlimited", "No Maximum"), is 99999, Sabrina's largest amount. A
    # stated amount is read as before (9999999.99 is capped to 99999 by _money).
    # Since BPO 12/24 (appt 441252: "If Yearly Maximum is not available or
    # unlimited, need to update 99999") also when the export has no maximum
    # data at all (was left blank).
    if _money(values.get("yearly_max") or "") is None:
        out.append({"name": "insuranceDetails.yearlyMaxAmount", "value": str(MONEY_CAP), "level": "plan",
                    "source": "no / unlimited yearly maximum: 99999", "label": "Yearly Max",
                    "replace": True})

    # PRE-AUTHORIZE OVER (BPO 12/18, UAT 506642): Predetermination of Benefits,
    # "advised ... when charges exceed $200" → 200. Extension builds from 12/18
    # capture it as notes.predetermination_amount; older scrapes leave it blank.
    pre = _money((raw.get("notes") or {}).get("predetermination_amount") or "")
    add("insuranceDetails.preAuthRequiredAmount", pre, "plan", "notes.predetermination_amount",
        "PRE-AUTHORIZE OVER")

    # Codes the website shows no dental benefit for (BPO 12/23, appt 572925:
    # "D9947 benefit is not available on website but incorrectly updated 'No
    # Frequency' & '60%'"). Cigna's code search flags them msgCode "M" (D9947
    # Sleep Apnea Appliance, D7962) and the website gives no benefit, but the
    # benefits API still answers with the class's coinsurance (Major 40% → 60%,
    # "Not Applicable" → No Frequency). Such a code fills as Not Covered, as
    # Star fills any Not Covered code: Frequency NC, Percentage 0; its other
    # cells are left blank (BPO 12/24, appt 572925: "D9947 benefit is not
    # available on website but currently updating blank, need to update NC &
    # 0%"; UAT and Prod, every patient). History: NC / 0 on 12/23, then blank
    # the same day after a report against NC / 0, now NC / 0 again (12/24).
    for code in _medical_flagged(raw):
        for column, value in (("percentage", "0"), ("frequency", "NC"), ("ageLimit", None),
                              ("history", None), ("covered", None)):
            out.append({"code": code, "column": column, "value": value, "replace": True,
                        "level": "plan", "source": "code search msgCode M: no benefit on the website (NC)",
                        "label": f"{code} · {column}"})
    return out


def _medical_flagged(raw: dict) -> list[str]:
    """The looked-up codes Cigna's code search flags msgCode "M"."""
    return [str(r.get("procedure_code") or "").upper()
            for r in (raw.get("procedures") or {}).get("results") or []
            if isinstance(r, dict) and r.get("procedure_code")
            and str((r.get("api_details") or {}).get("search_msg_code") or "").strip().upper() == "M"]


def _age(raw: dict) -> int | None:
    """The patient's age on the scrape's as-of date (else today), from the DOB."""
    from datetime import date, datetime

    def parse(text):
        for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(str(text or "").strip()[:10], fmt).date()
            except ValueError:
                pass
        return None

    dob = parse((raw.get("patient") or {}).get("dob"))
    if not dob:
        return None
    on = parse((raw.get("summary") or {}).get("as_of_date")) or date.today()
    return on.year - dob.year - ((on.month, on.day) < (dob.month, dob.day))


def _lookup(raw: dict, code: str) -> dict | None:
    """Cigna's lookup of `code`; None when it wasn't looked up or the lookup failed."""
    for result in (raw.get("procedures") or {}).get("results") or []:
        if isinstance(result, dict) and str(result.get("procedure_code") or "").upper() == code:
            if "failed" in str(result.get("benefit_status") or "").lower():
                return None
            return result
    return None


# Cigna's count words ("Once Per 12 Consecutive Months").
_COUNTS = {"once": 1, "twice": 2, "thrice": 3, "one": 1, "two": 2, "three": 3, "four": 4,
           "five": 5, "six": 6}


def form_frequency(value) -> str | None:
    """
    Cigna's frequency in its own span (BPO 12/18, UAT 506642 / Prod 567542;
    user: "don't convert months to years"):
      "Once Per 12 Consecutive Months" -> 1X12Months (was 1X1Year)
      "Once Per 60 Consecutive Months" -> 1X60Months (was 1X5Year)
      "Once Per Life time" / "Once Per Lifetime" -> 1XLifetime (the spaced
      wording matched no option)
      "Twice Per Policy Year" -> 2X1Year (any plan year)
    Anything else (calendar years, Not Covered, ...) is left to the shared
    reading (None).
    """
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    m = re.match(r"(\d+|[a-z]+)(?: times?)? per (.+)$", text)
    if not m:
        return None
    count = int(m.group(1)) if m.group(1).isdigit() else _COUNTS.get(m.group(1))
    if not count:
        return None
    span = m.group(2)
    if re.fullmatch(r"life ?time", span):
        return f"{count}XLifetime"
    months = re.fullmatch(r"(\d+) (?:consecutive )?months?", span)
    if months:
        return f"{count}X{int(months.group(1))}Months"
    if re.fullmatch(r"(?:policy|benefit|plan|contract) year", span):
        return f"{count}X1Year"
    return None


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Cigna's network is picked on the portal
    (Plan View dropdown) before scraping, so the scrape holds that one only:
    TOTAL / ADVANTAGE / ... are "In", Out-of-Network (OONET) is "Out".
    """
    from .portal import _portal_normalized
    from .rules import _cigna_in_network
    return _cigna_in_network(_portal_normalized(portal_raw))
