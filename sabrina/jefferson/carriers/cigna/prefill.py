"""
Cigna's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work and calls these.
Change Cigna here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import re


# Read like the spec's rows, filled only; they take the place of the engine's
# row of the same key (sabrina/jefferson/prefill.py FORM_ONLY_SPEC).
FORM_ONLY_SPEC = [
    # D6069 (abutment-supported retainer, PFM): its own answer first. When the
    # lookup gave none (Jefferson Cigna BPO 12/22: "Did not update benefit of
    # D6069": a failed or tooth-refused lookup, or an extension before 1.100,
    # which never searched it), the % of a sibling implant / abutment-supported
    # prosthetic Cigna answered, the same benefit class.
    {"key": "d6069", "label": "D6069", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D6069", "D6068", "D6067", "D6066", "D6065", "D6059"), "form_label": "D6069"},
]


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Cigna's network is picked on the portal
    (Plan View dropdown) before scraping, so the scrape holds that one only:
    TOTAL / ADVANTAGE / ... are "In", Out-of-Network (OONET) is "Out".
    """
    from .portal import _portal_normalized
    from .rules import _cigna_in_network
    return _cigna_in_network(_portal_normalized(portal_raw))


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Plan Type, Calendar/Fiscal Year and Ortho Maximum
    Covered, from the Patient and Plan Detail and Benefit Maximums cards
    (business rules, 11/2026); Family Preventative / Diagnostic? from the
    family deductible and a Not Covered D1510's cells (12/11); since 12/22
    Family Preventative / Diagnostic? are always 0; Is this for Bruxism
    Only? is blank since 12/23 (always Yes 12/22).
    """
    from .rules import _cigna_export
    from ...portals.cigna import _cigna_class_codes, _cigna_matching_records

    raw = _cigna_export(view) or {}
    plan = raw.get("plan_details") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # Relation to Insured — the patient card's Relationship ("Self", "Spouse",
    # "Child"); BPO feedback 11/25: it was never filled for Cigna.
    relationship = str((raw.get("patient") or {}).get("relationship") or "").lower()
    relation = None
    if re.search(r"self|subscriber|employee|member|insured", relationship):
        relation = "Self"
    elif re.search(r"spouse|domestic partner|husband|wife", relationship):
        relation = "Spouse"
    elif re.search(r"child|son|daughter|dependent|student", relationship):
        relation = "Dependent"
    add("demographic.relationToInsured", relation, "appointment",
        "patient.relationship", "Relation to Insured")

    # Plan Type — "DENTAL PPO" / "Preferred Provider Organization-..." -> PPO,
    # "DENTAL INDEMNITY" -> Indemnity.
    plan_type = str(plan.get("plan_type") or (raw.get("summary") or {}).get("plan_type") or "")
    kind = None
    if re.search(r"\bPPO\b|preferred provider", plan_type, re.IGNORECASE):
        kind = "PPO"
    elif re.search(r"indemnity", plan_type, re.IGNORECASE):
        kind = "Indemnity"
    add("insuranceDetails.planType", kind, "plan", "plan_details.plan_type", "Plan Type")

    # Calendar / Fiscal — Plan Renews: "Every Calendar Year" is Calendar; any
    # other plan year ("Every Policy Year", "Plan Year", ...) is Fiscal.
    renews = str(plan.get("plan_renews") or "").lower()
    cal = None
    if "calendar" in renews:
        cal = "Calendar"
    elif "year" in renews:
        cal = "Fiscal"
    add("insuranceDetails.calendarorfiscal", cal, "plan", "plan_details.plan_renews",
        "Calendar/Fiscal Year")

    # Ortho Maximum Covered — Benefit Maximums card:
    #   Orthodontics listed under the yearly maximum (with Basic, Major, ...) -> Yearly;
    #   Orthodontics in its own section with a Lifetime maximum            -> Lifetime.
    network = raw.get("selected_network") or plan.get("network") or {}
    if not isinstance(network, dict):
        network = {}
    records = _safe(_cigna_matching_records, [],
                    (raw.get("financials") or {}).get("maximum_records") or [], network)

    def has_ortho(record):
        return ("4" in _cigna_class_codes(record)
                or "ortho" in str(record.get("classDesc") or "").lower())

    def is_lifetime(record):
        return (str(record.get("planPeriodCode") or "").upper() == "LFT"
                or "lifetime" in str(record.get("desc") or "").lower())

    covered = None
    ortho_records = [r for r in records if isinstance(r, dict) and _safe(has_ortho, False, r)]
    if any(not is_lifetime(r) for r in ortho_records):
        covered = "Yearly"
    elif ortho_records:
        covered = "Lifetime"
    add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
        "financials.maximum_records", "Ortho Maximum Covered")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? (user 12/22): always 0 on the
    # prefill, whatever the Deductible card lists. Replaces the 12/11 reading
    # of the family deductible's classes, and the first 12/22 "No" (left
    # "Still blank" on the live form). A dropdown with no "0" takes "No"
    # (`option_fallback`). (The deductibles and met amounts are already 0
    # when the portal lists none: portal.py _CIGNA_ZERO_WHEN_ABSENT.)
    for name, label in (("familyDeductibleAppliesPrev", "Family Preventative?"),
                        ("familyDeductibleAppliesDiag", "Family Diagnostic?")):
        out.append({"name": f"insuranceDetails.{name}", "value": "0", "option_fallback": "No",
                    "level": "plan", "source": "Cigna: always 0 (user 12/22)", "label": label,
                    "replace": True})

    # Is this for Bruxism Only? (user 12/23, UAT and Prod): left blank on Cigna.
    # Replaces the 12/22 "always Yes". No value + replace: nothing is sent, and
    # any other reading of the question is dropped (also in _BLANK_QUESTIONS).
    # The panel also empties it when the form already holds a value
    # (clear_on_form below).
    out.append({"question": "IsthisforBruxismOnly?", "value": None, "level": "plan",
                "source": "Cigna: blank (user 12/23)", "label": "Is this for Bruxism Only?",
                "replace": True})

    # Each reading on its own (Jefferson Cigna BPO 12/22): the engine drops
    # all of form_only's cells when it raises, so one unreadable corner of an
    # export took ORTHO MAXIMUM COVERED, the ortho ages (Dependent left at the
    # spec's NAL) and the age rows with it.
    for part, args in ((_d1510_not_covered, (raw,)),
                       (_star_bpo_1218, (raw, records, _safe(_ortho_covered, False, raw, values))),
                       (_age_limits_1218, (raw, values)),
                       (_yearly_max_99999, (raw, values))):
        # (_specialties_1223, If Yes Covered as Major? and Adult Ortho Coverage
        # from their codes, 12/23: removed 12/24, both blank again.)
        out += _safe(part, [], *args)
    return out


def clear_on_form(values: dict) -> list[dict]:
    """
    Questions the panel empties on the form, even when they already hold a
    value (user 12/23, UAT and Prod: "Bruxism Only on the form should always
    be blank"; a "Yes" left from an earlier fill or a default stayed, since
    the panel never overwrites a value it didn't write). [{question, label}]
    """
    return [{"question": "IsthisforBruxismOnly?", "label": "Is this for Bruxism Only?",
             "form_labels": ["Is this for Bruxism Only?", "*Bruxism Only*"],
             "source": "Cigna: always blank (user 12/23)"}]


def _safe(fn, default, *args):
    """fn(*args), or `default` when the export trips it up."""
    try:
        return fn(*args)
    except Exception:
        return default


def _ortho_covered(raw: dict, values: dict) -> bool:
    """
    Orthodontics covered on this plan: the Coverage row's % (D8080 / D8090 /
    D8010) above 0, or Cigna's own lookup of D8080 / D8090 covered.
    """
    from ...prefill import _pct_number
    pct = _pct_number(values.get("ortho_coverage") or "")
    if pct is not None and float(pct) > 0:
        return True
    return any(isinstance(r, dict) and r.get("covered") is True
               and str(r.get("procedure_code") or "").upper() in ("D8080", "D8090")
               for r in (raw.get("procedures") or {}).get("results") or [])


def _yearly_max_99999(raw: dict, values: dict) -> list[dict]:
    """
    YEARLY MAX (Jefferson Cigna BPO 12/22): no yearly maximum on the website,
    or an unlimited one ("Unlimited", "No Maximum"), is 99999, Sabrina's
    largest amount. A stated amount is read as before (9999999.99 is capped
    to 99999 by _money). Since BPO 12/24 (appt 441252: "If Yearly Maximum is
    not available or unlimited, need to update 99999") also when the export
    has no maximum data at all (was left blank).
    """
    from ...prefill import MONEY_CAP, _money
    if _money(values.get("yearly_max") or "") is not None:
        return []
    return [{"name": "insuranceDetails.yearlyMaxAmount", "value": str(MONEY_CAP), "level": "plan",
             "source": "no / unlimited yearly maximum: 99999", "label": "Yearly Max", "replace": True}]


# Age Limit cells filled from the code lookup (user 12/18): D1354, Scaling
# Root Planing (D4341), D4921 Gingival Irrigation, D2991, D6010.
_AGE_ROWS = ("D1354", "D4341", "D4921", "D2991", "D6010")


def _age_limits_1218(raw: dict, values: dict) -> list[dict]:
    """
    Covered with an age stated ("Exclude after age 18") → that age; covered
    with no age → 99; Not Covered, or a failed / missing lookup → blank.
    """
    from ...prefill import _age_limit
    results = {str(r.get("procedure_code") or "").upper(): r
               for r in (raw.get("procedures") or {}).get("results") or [] if isinstance(r, dict)}
    out = []
    for code in _AGE_ROWS:
        rec = results.get(code)
        status = str((rec or {}).get("benefit_status") or "").lower()
        covered = rec.get("covered") is True and "failed" not in status if rec else False
        value = (_age_limit(values.get(f"{code.lower()}__age") or "") or "99") if covered else None
        out.append({"code": code, "column": "ageLimit", "value": value, "replace": True, "level": "plan",
                    "source": f"procedures[{code}] age (none stated: 99)" if covered else f"procedures[{code}] not covered",
                    "label": f"{code} · Age Limit"})
    return out


def _star_bpo_1218(raw: dict, max_records: list, ortho_covered: bool = False) -> list[dict]:
    """
    Star's Cigna BPO fixes of 12/18 (UAT 506642, Prod 567542), on the rows
    Jefferson's form has (user 12/18: "Both"):

      * PRE-AUTHORIZE OVER: Predetermination of Benefits ("when charges
        exceed $200" → 200), saved by the extension (1.99 on) as
        notes.predetermination_amount; older scrapes leave it blank.
      * FAMILY MAX / FAMILY MAX USED: Cigna's family maximum where listed,
        else 0 / 0.
      * D4910 shared freq with Prophy?: left blank (Cigna names no frequency
        group for D1110 / D4910; `bpo_blanks`).
      * Ortho age, from "Ortho Age Limitation":
          None / NAL / 99 / No limit -> Dependent 99, Subscriber 99, Subscriber Yes/No Yes
          a number (19)              -> Dependent 19, Subscriber 0,  Subscriber Yes/No No
                                        (Subscriber blank, not 0, when ortho
                                        is covered: BPO 12/22)
          no ortho age row           -> all three left blank
        (Star's D8090 Yes/No and Adult Ortho Coverage: blank on Jefferson,
        BPO 12/18 below. Bruxism Only: blank since 12/23, form_only.)
    Frequencies already stay in Cigna's months on Jefferson (1X12Months,
    1X60Months, 1XLifetime); Relation to Insured and SRP Quads stay blank by
    Jefferson's own BPO 12/17 rule.
    """
    from ...prefill import _money
    from ...portals.cigna import _cigna_class_codes
    out = []

    pre = _money((raw.get("notes") or {}).get("predetermination_amount") or "")
    if pre:
        out.append({"name": "insuranceDetails.preAuthRequiredAmount", "value": pre, "level": "plan",
                    "source": "notes.predetermination_amount", "label": "Pre-Authorize Over"})

    fam = next((r for r in max_records if isinstance(r, dict)
                and str(r.get("covers") or "").upper() == "FAM"
                and "4" not in _cigna_class_codes(r)
                and "ortho" not in str(r.get("classDesc") or "").lower()), None)
    total = _money(fam.get("amount")) if fam else None
    used = _money(fam.get("met")) if fam and total is not None else None
    out.append({"name": "insuranceDetails.familyMaxAmount", "value": total or "0", "level": "plan",
                "source": "maximum_records[FAM]" if total else "default 0", "label": "Family Max"})
    out.append({"name": "benefitsInfo.familyMaxUsed", "value": used or "0", "level": "appointment",
                "source": "maximum_records[FAM].met" if used else "default 0", "label": "Family Max Used"})

    ortho_age = next((str(row.get("age") or "").strip() for row in raw.get("age_limits") or []
                      if isinstance(row, dict) and "ortho" in str(row.get("type") or "").lower()), "")
    if re.sub(r"[^a-z0-9]", "", ortho_age.lower()) in ("none", "nal", "99", "nolimit", "nolimitations"):
        dep, sub, adult = "99", "99", "Yes"
    elif re.fullmatch(r"\d{1,3}", ortho_age):
        # Jefferson Cigna BPO 12/22: "Do not update Subscriber age limit 0
        # when Ortho is covered".
        dep, sub, adult = ortho_age, (None if ortho_covered else "0"), "No"
    else:
        dep = sub = adult = None
    source = "age_limits[Ortho Age Limitation]"
    for row, value, label in (("DependentAgeLimit?", dep, "Dependent Age Limit"),
                              ("SubscriberAgeLimit?", sub, "Subscriber Age Limit")):
        out.append({"code": row, "column": "ageLimit", "value": value, "level": "plan",
                    "source": source, "label": label, "replace": True})
    # Star's "Is D8090 … covered?" answer, on the Subscriber Age Limit? row's
    # Yes/No (user 12/18: "copy these rules from Star").
    out.append({"code": "SubscriberAgeLimit?", "column": "covered", "value": adult, "level": "plan",
                "source": source, "label": "Subscriber Age Limit?", "replace": True})
    return out


def _d1510_not_covered(raw: dict) -> list[dict]:
    """
    D1510 that Cigna answers "Not a covered service" / "No benefits for this
    service": 0, NC and its history (NH without a date), as every other Not
    Covered code on Jefferson's form (Cigna fill report, 12/11: the row was
    left blank). The audit keeps its own rule (rules.py,
    _CIGNA_BLANK_WHEN_NOT_COVERED: nothing to compare). A failed lookup
    ("Benefit lookup failed") says nothing and stays blank.
    """
    from ...prefill import _history
    results = (raw.get("procedures") or {}).get("results") or []
    rec = next((r for r in results if isinstance(r, dict)
                and str(r.get("procedure_code") or "").upper() == "D1510"), None)
    if not rec or rec.get("covered") is not False:
        return []
    said = f'{rec.get("benefit_status") or ""} {rec.get("frequency_limit") or ""}'
    if not re.search(r"not\s+a\s+covered|no\s+benefits?\s+for", said, re.IGNORECASE):
        return []
    dates = (rec.get("api_details") or {}).get("history_dates") or []
    history = _history(", ".join(str(d) for d in dates if d) or rec.get("history_date") or "") or "NH"
    label = "D1510 – Space Maintainer - unilateral – per quad"
    return [{"code": "D1510", "column": column, "value": value, "replace": True,
             "level": "appointment" if column == "history" else "plan",
             "source": "procedures.results[D1510] (Not a covered service)", "label": f"{label} · {name}"}
            for column, value, name in (("percentage", "0", "Percentage"), ("frequency", "NC", "Frequency"),
                                        ("history", history, "History"))]

# ── Jefferson BPO, 12/18 (user's list): Yes/No questions left blank ─────────
# Question rows (their squashed names) and grid cells the BPO wants blank on
# Jefferson's Cigna form. The three posterior composite questions are the one
# exception: answered only when D2391 says "Alternate benefit may apply".
_BLANK_QUESTIONS = (
    "DoesitshareFreqwithRoutineExams?", "Pre-MolarsCovered?",
    "IsArestinCoveredSameDayasD4910?", "IsArestinCoveredSameDayasSRPs?",
    "IsD9310CoveredtheSameDayAsOtherService",
    "D4267bedoneonthesamedayasextractions", "D4266bedoneonthesamedayasextractions",
    "IsD2740(AllCeramic/PorcelainCrown)DowngradedToD2791(BaseMetalCrown)orsimilar?",
    "Ceramic/PorcelainCrownsCovered?", "Ceramic/PorcelainCrownsdowngraded?",
    "DoPartialDenturessharefrequencywithDentures?",
    "AreBonegraftcoveredonteeth1,16,17,32(D6104)",
    "Doesthepatienthavetohaveanimplanttreatmentplanned?(D6104)",
    "IsBonegraftcoveredonsamedayasextraction(D6104)",
    "AreBonegraftcoveredonteeth1,16,17,32(D7953)",
    "Doesthepatienthavetohaveanimplanttreatmentplanned?(D7953)",
    "IsBonegraftcoveredonsamedayasextraction(D7953)",
    # Blank again since BPO 12/24 (appt 457849: "How come values are updated
    # for these fields? Is there a requirement provided? or else leave them
    # blank"): Is Endodontic / Periodontic Treatment / Oral Surgery a Covered
    # Benefit?, If Yes Covered as Major? and Adult Ortho Coverage. Filled from
    # their codes 12/23 (appt 433150); no requirement states them.
    "IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?",
    "IfYesCoveredasMajor?", "IsOralSurgeryaCoveredBenefit?", "AdultOrthoCoverage",
    # Medical EOB: Cigna doesn't state it.
    "MedicalEOBrequired?",
    "WaitingPeriod:", "D4910_Shared_Freq_Prophy",
    # User 12/23, UAT and Prod: blank on Cigna (was always Yes since 12/22).
    "IsthisforBruxismOnly?",
)
# (with "Alternate benefit may apply", without it)
_COMPOSITE_QUESTIONS = {
    "AreCompositeFillingsCoveredonPosteriorTeeth?": ("No", "Yes"),
    "Composite/WhitefillingsdowngradedtoAmalgamonBicuspids": ("Yes", "No"),
    "Composite/WhitefillingsdowngradedtoAmalgamonMolars": ("Yes", "No"),
}
_PREP_SEAT = ("AreMajorServicesPaidonPrep?", "-or-Seat?")
# IND DIAGNOSTIC? is filled (user 12/18: Diagnostic not listed under the
# Deductible card → No), as IND PREVENTATIVE?.
_BLANK_FIELDS: tuple = ()
# Yes/No cells left blank (BPO 12/24, appt 457849, no requirement for them):
#   * D4910 "Perio Maintenance – must be at least 90 days after SRP" (filled
#     from D4910's / D4341's % since 12/22);
#   * D8040 Limited ortho, Is D8080 / Is D8090 … a covered benefit? (from
#     their % since 12/23);
#   * Adult Ortho Coverage's Yes/No on the Subscriber Age Limit? row;
#   * D4266 / D4267 "be done on the same day as extractions" and D7953 "Are
#     Bonegraft covered on teeth 1,16,17,32": these rows' Yes/No (12/23).
# D4381's History on the Arestin row (12/23) is still filled.
_BLANK_CELLS = {
    ("DoPartialDenturessharefrequencywithDentures?", "percentage"),
    ("D4910", "covered"), ("D8040", "covered"), ("D8080", "covered"), ("D8090", "covered"),
    ("SubscriberAgeLimit?", "covered"),
    ("D4266", "covered"), ("D4267", "covered"), ("D7953", "covered"),
}
# Age cells where Cigna's "Exclude after age N" fills N + 1 (user 12/24).
_NEXT_AGE_CODES = ("D1206", "D1208", "D1351")
_BLANK_ROWS = ("D0351", "D2391", "D2392", "D2393", "D2394", "BOT-CDQ-024", "WaitingPeriod:")
_ORTHO_AGE_ROWS = ("DependentAgeLimit?", "SubscriberAgeLimit?")


def bpo_blanks(fields: list, grid: list, questions: list, values: dict) -> tuple[list, list, list, list]:
    """
    Jefferson's Cigna BPO list of 12/18: what stays blank. (fields, grid,
    questions, dropped).

      * Blank: Does it share
        Freq with Routine Exams?; D0351; Pre-Molars Covered?; D2391-D2394;
        both Arestin questions; D9310 same day; D8040's Yes/No;
        D4266 / D4267 same day as extractions; the D2740 downgrade and both
        Ceramic / Porcelain crown questions; Partial Dentures share
        frequency; the six bone graft questions (D6104, D7953);
        Endo / Perio / If Yes Covered as Major / Oral Surgery covered;
        Medical EOB; ortho Waiting Period (and Months); Full time student;
        Adult Ortho Coverage; D8080 and D8090 covered.
      * Are Major Services Paid on Prep? / Seat: blank when D2740 is Not
        Covered ("2740 NC - blank").
      * Blank again since BPO 12/24 (appt 457849, no requirement): D4910's
        Yes/No (filled 12/22), D8040 / D8080 / D8090 Yes/No, the D4266 /
        D4267 / D7953 rows' Yes/No, Endo / Perio / Oral Surgery covered, If
        Yes Covered as Major?, Adult Ortho Coverage (filled 12/23). Is this
        for Bruxism Only?: blank since 12/23.
      * Posterior composites, from a covered D2391: "Alternate benefit may
        apply" → Covered on Posterior Teeth? No, downgraded on Bicuspids Yes,
        on Molars Yes; without it → Yes, No, No (user 12/18). D2391 Not
        Covered or not looked up: all three blank.
    """
    dropped = []

    def drop(item, value, why="left blank (Jefferson Cigna BPO 12/18)"):
        dropped.append({"item": item, "value": value, "why": why})

    out_fields = []
    for f in fields:
        if f["name"] in _BLANK_FIELDS:
            drop(f["name"], f.get("value"))
        else:
            out_fields.append(f)

    out_grid = []
    for g in grid:
        if g["code"] in _BLANK_ROWS or (g["code"], g["column"]) in _BLANK_CELLS:
            drop(f'{g["code"]} {g["column"]}', g.get("value"))
        elif g["code"] in _ORTHO_AGE_ROWS and g["column"] == "ageLimit" \
                and str(g.get("value") or "").strip().upper() == "NAL":
            # No age ceiling is 99 on Cigna (Star's rule, 12/18), never NAL
            # (BPO 12/22: "Dependent Age Limit? updated as NAL").
            out_grid.append(dict(g, value="99", source=f'{g.get("source")} (NAL → 99)'))
        else:
            out_grid.append(g)

    # D4910's Yes/No was answered here from D4910's / D4341's % (user 12/22);
    # blank since BPO 12/24 (_BLANK_CELLS).

    # "Exclude after age N" → N + 1 (user 12/24): fluoride D1206 / D1208
    # ("Exclude after age 18" → 19) and sealant D1351 (13 → 14), as Star's
    # sealant. Other wordings, a plain number and the 99 default are kept.
    for i, g in enumerate(out_grid):
        if g["code"] in _NEXT_AGE_CODES and g["column"] == "ageLimit":
            m = re.search(r"exclude[sd]?\s+after\s+age\s+(\d{1,3})",
                          str(values.get(f'{g["code"].lower()}__age') or ""), re.IGNORECASE)
            if m and str(g.get("value")) == m.group(1):
                out_grid[i] = dict(g, value=str(int(m.group(1)) + 1),
                                   source=f'{g.get("source")} (Exclude after age {m.group(1)} → next age)')

    d2740_nc = any(g["code"] == "D2740" and g["column"] == "frequency" and g.get("value") == "NC" for g in grid) \
        or any(g["code"] == "D2740" and g["column"] == "percentage" and str(g.get("value")) in ("0", "0%")
               for g in grid)
    # BPO 12/24 (appt 441252): D2740 not looked up, but the Major class is not
    # covered (Cigna's coinsurance table: member pays 100%, read as 0%).
    d2740_stated = any(g["code"] == "D2740" and g["column"] in ("percentage", "frequency") and g.get("value")
                       for g in grid)
    if not d2740_stated and str(values.get("pct_major") or "").strip() in ("0", "0%"):
        d2740_nc = True
    # "Yes" / "No" when D2391 is covered (with / without the phrase); "-" or
    # nothing when it's Not Covered or wasn't looked up: all three blank.
    said = str(values.get("posterior_composite_downgrade") or "").strip().lower()
    alt = {"yes": 0, "no": 1}.get(said)
    out_q = []
    for q in questions:
        name = q["question"]
        if name in _BLANK_QUESTIONS or (name in _PREP_SEAT and d2740_nc) \
                or (name in _COMPOSITE_QUESTIONS and alt is None):
            drop(name, q.get("value"))
        elif name in _COMPOSITE_QUESTIONS:
            out_q.append(dict(q, value=_COMPOSITE_QUESTIONS[name][alt], source="D2391 alternate benefit"))
        else:
            out_q.append(q)
    if alt is not None:
        have = {q["question"] for q in out_q}
        out_q += [{"question": name, "value": answers[alt], "level": "plan", "source": "D2391 alternate benefit",
                   "label": name} for name, answers in _COMPOSITE_QUESTIONS.items() if name not in have]
    return out_fields, out_grid, out_q, dropped
