"""
Delta Dental of Rhode Island's part of the Sabrina Fill Form prefill.

The shared prefill handles common fields and calls these carrier-specific
readers for DD RI-only form fields, frequencies, and waiting periods.
"""

from calendar import month_name
import re


def form_only(view: dict, values: dict) -> list[dict]:
    """Plan Type, Calendar/Fiscal Year, Ortho Maximum Covered, and the
    "Frequency not available" cells (see _frequency_not_available)."""
    plan = view.get("plan_details") or {}
    financials = view.get("financials") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    product_name = plan.get("product_name") or plan.get("network_status")
    plan_type = None
    for candidate in (product_name, plan.get("plan_type")):
        text = str(candidate or "")
        if re.search(r"\bPPO\b|preferred provider|premier", text, re.IGNORECASE):
            plan_type = "PPO"
            break
        if re.search(r"indemnity", text, re.IGNORECASE):
            plan_type = "Indemnity"
            break
        if re.search(r"\bHMO\b", text, re.IGNORECASE):
            plan_type = "HMO"
            break
        if re.search(r"medicare", text, re.IGNORECASE):
            plan_type = "Medicare"
            break
    add("insuranceDetails.planType", plan_type, "plan",
        "plan_details.network_status", "Plan Type")

    calendar_or_fiscal = None
    calendar_year = str(plan.get("calendar_year") or "").strip()
    year_end = re.search(r"(\d{1,2})/(\d{1,2})/\d{4}\s*$", calendar_year)
    if year_end:
        calendar_or_fiscal = (
            "Calendar"
            if (int(year_end.group(1)), int(year_end.group(2))) == (12, 31)
            else "Fiscal"
        )
    else:
        month = str(values.get("plan_year_start") or "").strip()
        if month.lower() == "january":
            calendar_or_fiscal = "Calendar"
        elif month.lower() in {name.lower() for name in month_name[1:]}:
            calendar_or_fiscal = "Fiscal"
    add("insuranceDetails.calendarorfiscal", calendar_or_fiscal, "plan",
        "plan_details.plan_year_start", "Calendar/Fiscal Year")

    add("benefitsInfo.orthoMaximumCovered", _ortho_maximum_covered(financials),
        "appointment", "financials.maximums", "Ortho Maximum Covered")

    out += _frequency_not_available(view, values)
    out += _not_covered_cells(view, values)
    out += _no_ortho_amounts(view, values)
    out += _unstated_ortho_amounts(view, values, out)
    return out


def _amount_above_zero(value) -> bool:
    """A stated money amount above $0 ("2,500.00", "$1,000"). "Not Covered", "N/A",
    "Unlimited" and blanks are not amounts."""
    found = re.search(r"\d[\d,]*(?:\.\d+)?", str(value or ""))
    return bool(found) and float(found.group(0).replace(",", "")) > 0


def _ortho_maximum_covered(financials: dict) -> str | None:
    """
    Yearly / Lifetime from an orthodontic maximum the portal states as an amount
    above $0, as for MetLife.

    Left blank when the ortho maximum says "Not Covered" (scrape 449: "Elective
    Orthodontic Lifetime Maximum: Not Covered") or the export has no orthodontic
    maximum at all: covered ortho codes alone do not say which kind of maximum
    the plan has (scrape 376, no maximums table read).
    """
    for row in financials.get("maximums") or []:
        if not isinstance(row, dict):
            continue
        category = str(row.get("category") or "").lower()
        if "ortho" not in category or not _amount_above_zero(row.get("total")):
            continue
        if re.search(r"\b(?:annual|yearly|calendar|policy year)\b", category):
            return "Yearly"
        if "lifetime" in category:
            return "Lifetime"
    return None


_UNAVAILABLE_FREQUENCIES = {
    "", "-", "—", "n/a", "na", "not available", "frequency not available",
    "no frequency", "no limitation", "no limitations", "as required",
    "unlimited", "none", "null", "unknown",
}


def _frequency_not_available(view: dict, values: dict) -> list[dict]:
    """
    "Frequency not available" for a covered DD RI code whose frequency the portal
    does not state (D4355, BPO QA 11/30). An absent procedure row stays blank.

    Each cell replaces the one the spec read for that code ("No Frequency" from
    the audit's reading), so the form gets one frequency per code, not two.
    """
    from .spec import _SPEC
    # Jefferson (12/08): the form-only Frequency cells (D6010, D6056, D6057,
    # D6190) follow the same rule as the sheet's.
    from ...prefill import FORM_ONLY_SPEC

    raw = view.get("_raw_export") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    procedures = {
        str(row.get("procedure_code") or "").upper(): row
        for row in (raw.get("benefit_coverage") or {}).get("procedures") or []
        if isinstance(row, dict)
    }

    output = []
    for field in list(_SPEC) + FORM_ONLY_SPEC:
        if field.get("aspect") != "freq":
            continue
        source = field.get("portal")
        if not (isinstance(source, tuple) and len(source) > 2
                and source[0] == "codefield" and source[1] == "frequency_limit"):
            continue
        code = str(source[2]).upper()
        procedure = procedures.get(code)
        if not procedure or str(procedure.get("coverage_status") or "").strip().lower() != "covered":
            continue
        mapped = str(values.get(field["key"]) or "").strip().lower()
        if field["key"] in values and mapped not in {"no frequency", "frequency not available"}:
            continue
        stated = [
            str(procedure.get(key) or "").strip().lower()
            for key in ("frequency", "frequency_details", "frequency_limit")
        ]
        if any(value not in _UNAVAILABLE_FREQUENCIES for value in stated):
            continue
        output.append({
            "code": code,
            "column": "frequency",
            "value": "Frequency not available",
            "level": "plan",
            "replace": True,
            "source": field["key"],
            "label": field["label"],
        })
    return output


# The codes each Fill Form waiting-period row is read from, first stated wins.
# D2140 / D2331 stand in for Basic when the crawl did not look up D2160 / D2391.
_DDRI_WAITING_CODES = (
    ("Basic", ("D2160", "D2391", "D2140", "D2331")),
    ("Major", ("D2740",)),
)


def waiting_periods(view: dict) -> list[dict]:
    """DD RI states a waiting period per code ('6 Months'); one row each for Basic and Major."""
    from ...prefill import _waiting_period
    from .portal import _procedure

    rows = []
    for applies_to, codes in _DDRI_WAITING_CODES:
        for code in codes:
            found = _waiting_period((_procedure(view or {}, code) or {}).get("waiting_period"))
            if found:
                rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
                             "source": code})
                break
    return rows

# ══════════════════════════════════════════════════════════════════════════════
#  12/16 FILL REPORT
# ══════════════════════════════════════════════════════════════════════════════

def _raw(view: dict) -> dict:
    """The DD RI export as the extension sent it."""
    raw = view.get("_raw_export") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    return raw


def _procedures(view: dict) -> dict:
    """The export's procedure rows by code."""
    return {
        str(row.get("procedure_code") or "").upper(): row
        for row in (_raw(view).get("benefit_coverage") or {}).get("procedures") or []
        if isinstance(row, dict)
    }


def _not_covered_cells(view: dict, values: dict) -> list[dict]:
    """
    Jefferson's DD RI reading (12/15), the export's own words: Frequency NC
    on a NOT COVERED code (D6058, whose frequency the scraper wrote as
    "Frequency not available"), and Percentage 0 on a LOOKUP UNAVAILABLE code
    whose frequency reads NC (D9223, D9610, D3220, D9910). Fill report, 12/16.
    Only where the audit read nothing for the cell.
    """
    from .spec import _SPEC
    from ...prefill import FORM_ONLY_SPEC

    procedures = _procedures(view)
    out, done = [], set()
    for field in list(_SPEC) + FORM_ONLY_SPEC:
        source = field.get("portal")
        if field.get("section") not in ("Coverage by CDT Code", "Paired rows") \
                or not (isinstance(source, tuple) and len(source) > 1):
            continue
        if field.get("aspect") == "freq" and source[0] == "codefield" and source[1] == "frequency_limit":
            code, column = str(source[2]).upper(), "frequency"
        elif field.get("kind") == "pct" and not field.get("aspect") and source[0] == "code":
            code, column = str(source[1]).upper(), "percentage"
        else:
            continue
        procedure = procedures.get(code)
        if not procedure or (code, column) in done:
            continue
        mapped = str(values.get(field["key"]) or "").strip().lower()
        if mapped and mapped not in ("frequency not available", "no frequency"):
            continue
        status = str(procedure.get("coverage_status") or "").strip().lower()
        stated_nc = str(procedure.get("frequency") or "").strip().upper() in {"NC", "N/C"}
        if column == "frequency" and status in {"not covered", "not-covered"}:
            value = "NC"
        elif column == "percentage" and status == "lookup unavailable" and stated_nc and not mapped:
            value = "0"
        else:
            continue
        done.add((code, column))
        out.append({"code": code, "column": column, "value": value, "level": "plan", "replace": True,
                    "source": field["key"], "label": field["label"]})
    return out


def _unstated_ortho_amounts(view: dict, values: dict, done: list) -> list[dict]:
    """
    Smile's DD RI rule (user 12/22, "0 like Smile"): an ortho maximum / used /
    deductible / met the export doesn't give is 0 once its table was read
    (maximums / deductibles), or when the ortho codes are Not Covered. An
    unlimited maximum is not 0; a table the crawl never read says nothing.
    """
    from ...prefill import _money
    from .portal import _is_not_covered, _procedure

    have = {item.get("name") for item in done}
    ortho = [_procedure(view, code) for code in ("D8080", "D8090", "D8010")]
    covered = any(str((p or {}).get("coverage_status") or "").strip().casefold() == "covered" for p in ortho)
    not_covered = not covered and any(_is_not_covered(p) for p in ortho)
    tables = _raw(view).get("financials") or {}
    out = []
    for key, table, name, label in (
        ("ortho_max", "maximums", "benefitsInfo.orthoMaximumAmount", "Lifetime Maximum $"),
        ("ortho_max_paid", "maximums", "benefitsInfo.orthoUsedAmount", "Ortho Used Amount"),
        ("ortho_ded", "deductibles", "benefitsInfo.orthoDedAmount", "Orthodontics Ded Amount $"),
        ("ortho_ded_paid", "deductibles", "benefitsInfo.orthoDedMetAmount", "Ortho Ded Met Amount"),
    ):
        value = values.get(key)
        text = str(value or "").strip().casefold()
        if name in have or _money(value) is not None or re.search(
                r"\b(?:unlimited|no\s+(?:(?:annual|lifetime)\s+)?maximum|no\s+limit)\b", text):
            continue
        if not (tables.get(table) or not_covered):
            continue
        out.append({"name": name, "value": "0", "level": "appointment", "source": key, "label": label})
    return out


def _no_ortho_amounts(view: dict, values: dict) -> list[dict]:
    """
    LIFETIME MAXIMUM / ORTHO USED AMOUNT 0 where the plan has no ortho: no
    orthodontic maximum row, and every ortho code the export lists (D8010,
    D8080, D8090, …) NOT COVERED (fill report, 12/16: "no orthodontic maximum
    row … D8010, D8080 and D8090 are all NOT COVERED -> 0"). Only where the
    audit read nothing for the field.
    """
    raw = _raw(view)
    if any(isinstance(r, dict) and "ortho" in str(r.get("category") or "").lower()
           for r in (raw.get("financials") or {}).get("maximums") or []):
        return []
    ortho = [p for code, p in _procedures(view).items() if code.startswith("D80")]
    if not ortho or any(str(p.get("coverage_status") or "").strip().lower() not in ("not covered", "not-covered")
                        for p in ortho):
        return []
    return [{"name": name, "value": "0", "level": "appointment",
             "source": "financials.maximums (no ortho row) + D80xx NOT COVERED", "label": label}
            for key, name, label in (("ortho_max", "benefitsInfo.orthoMaximumAmount", "Lifetime Maximum $"),
                                     ("ortho_max_paid", "benefitsInfo.orthoUsedAmount", "Ortho Used Amount"))
            if not str(values.get(key) or "").strip()]


# ══════════════════════════════════════════════════════════════════════════════
#  WHAT THE WEBSITE STATES (Affinity's 12/23 readings, Dentologie 12/24)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/24 (Dentologie; Affinity 12/23): yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

def _q_shares_line(procedures: dict, code_a: str, code_b: str) -> str | None:
    """
    DD RI prints each limit once, on a benefit line ("Oral exam: Twice per
    calendar year"), and the export records which line a code's limit is read
    from (frequency_source). Two paid codes on one line share it → Yes; on two
    lines → No (Riccobene's reading 12/15, Pearl Street's 12/22). A code not
    paid, or with no line, settles nothing.
    """
    from .portal import _pays
    a, b = procedures.get(code_a), procedures.get(code_b)
    if not (a and b and _pays(a.get("coverage_percentage")) and _pays(b.get("coverage_percentage"))):
        return None
    line_a, line_b = (str(p.get("frequency_source") or "").strip().lower() for p in (a, b))
    if not line_a or not line_b:
        return None
    return "Yes" if line_a == line_b else "No"


def _services(raw: dict):
    for cat in raw.get("benefit_categories") or []:
        for svc in (cat or {}).get("services") or [] if isinstance(cat, dict) else []:
            if isinstance(svc, dict):
                yield cat, svc


def _fill_report_1223(view: dict, values: dict) -> list[dict]:
    """
    SHARED WITH D0120 OR D0150? and D4910_Shared_Freq_Prophy from the benefit
    line each code's limit is on; Sealants Pre Molar Only / Exclude Wisdom from
    the Sealants line ("… on unrestored permanent molars"); Oral Surgery Under
    Medical First? Yes where the oral surgery line pays only "when not covered
    by a patient's medical plan"; Dependent Age Limit from dependent_age_limit
    ("… until the end of the month that they turn 26" → 26); Subscriber Age
    Limit? from the scraper's ortho age (99 = no ortho age, PR #93 review →
    NAL), as Eastern's DD RI.
    """
    from ...prefill import (plan_age_cells, pre_molars_covered, sealant_exclude_wisdom, sealant_premolar_only,
                            subscriber_age_cell)
    from .portal import _field_value
    raw = _raw(view)
    procs = _procedures(view)
    out = []

    def question(key, value, source):
        if value in ("Yes", "No"):
            out.append({"question": key, "value": value, "level": "plan", "source": source})

    question("d0140_shared", _q_shares_line(procs, "D0150", "D0140") or _q_shares_line(procs, "D0120", "D0140"),
             "D0150 / D0120 / D0140 benefit line")
    prophy = _q_shares_line(procs, "D1110", "D4910")
    if prophy:
        out.append({"code": "D4910", "column": "covered", "value": prophy, "level": "plan",
                    "source": "D1110 / D4910 benefit line", "label": "D4910_Shared_Freq_Prophy"})
    for cat, svc in _services(raw):
        name = str(svc.get("procedure") or "")
        if re.fullmatch(r"\s*sealants?\s*", name, re.IGNORECASE):
            text = str(svc.get("frequency_limitations") or "")
            question("sealant_premolar", sealant_premolar_only(text), "benefit_categories (Sealants)")
            question("sealant_wisdom", sealant_exclude_wisdom(text), "benefit_categories (Sealants)")
            # Dentologie 12/24: Pre-Molars Covered? from the same line ("… on
            # unrestored permanent molars" → No).
            question("pre_molars", pre_molars_covered(text), "benefit_categories (Sealants)")
        if re.search(r"oral\s+surgery", name, re.IGNORECASE) and \
                re.search(r"when\s+not\s+covered\s+by\s+(?:a|the)\s+patient'?s\s+medical\s+plan", name, re.IGNORECASE):
            question("os_medical_first", "Yes", "benefit_categories (oral surgery when not covered by medical)")
    m = re.search(r"turn\s+(\d{1,3})", str(raw.get("dependent_age_limit") or ""), re.IGNORECASE)
    out += plan_age_cells(None, m and m.group(1), "dependent_age_limit")
    # Jefferson's / Eastern's reading: no ortho age (the scraper's 99) with
    # adult ortho (D8090) paid → 99 → NAL; anything else is left to the user.
    age = str(_field_value({"portal": "_subscriber_age"}, raw) or "").strip()
    if age:
        out += subscriber_age_cell(age, "plan_details.orthodontic_age_limit (none) + D8090 paid")
    return out


_form_only_1216 = form_only


def form_only(view: dict, values: dict) -> list[dict]:
    out = list(_form_only_1216(view, values) or [])
    try:
        out += _fill_report_1223(view, values)
    except Exception:          # a 12/23 reading must never sink the others
        pass
    return out
