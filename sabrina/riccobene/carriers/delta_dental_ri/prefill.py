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
    out += _fill_report_1215(view, values)
    return out


# The patient's relationship as the portal states it (Smile's DD RI reading,
# PR #93): a child / student / dependent is the form's Dependent.
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|\bson\b|daughter|dependent|student", "Dependent"),
)

# Share-frequency questions answered from the benefit line each code's limit is
# read from (Star's DD RI reading): (question key, code, code).
_SHARED_LINE_QUESTIONS = (
    ("d0210_d0330_share_freq", "D0210", "D0330"),
    ("d4910_d1110_share_freq", "D4910", "D1110"),
    ("d0140_d0160_share_freq", "D0140", "D0160"),
)


def _ddri_raw(view: dict) -> dict:
    raw = view.get("_raw_export") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    return raw


def _pays(procedure: dict | None) -> bool | None:
    """Covered above 0% → True; Not Covered / 0% → False; not looked up → None."""
    if not procedure:
        return None
    if "not" in str(procedure.get("coverage_status") or "").lower():
        return False
    m = re.search(r"\d+(?:\.\d+)?", str(procedure.get("coverage_percentage") or ""))
    if not m:
        return None
    return float(m.group()) > 0


def _shares_line(procedures: dict, code_a: str, code_b: str) -> str | None:
    """
    The portal prints each limit once, on a benefit line ("Oral exam: Twice per
    calendar year"), and the export records which line each code's limit is
    read from (`frequency_source`). Two paid codes on one line share it (D0210
    and D0330 on "Complete x-ray series or panoramic film") → Yes; on two lines
    (D1110 "Cleaning", D4910 "Periodontal maintenance following active
    therapy") → No. A code not paid, or with no line, settles nothing.
    """
    a, b = procedures.get(code_a), procedures.get(code_b)
    if not (_pays(a) and _pays(b)):
        return None
    line_a, line_b = (str(p.get("frequency_source") or "").strip().lower() for p in (a, b))
    if not line_a or not line_b:
        return None
    return "Yes" if line_a == line_b else "No"


def _fill_report_1215(view: dict, values: dict) -> list[dict]:
    """
    Riccobene's DD RI fill report (12/15, Brayden Gray), fields left blank
    though the portal states them:

      * RELATION TO INSURED: the patient's relationship ("Dependent").
      * Day: the benefit year's first day ("01/01/2026 - 12/31/2026" → 1), as
        Star reads it.
      * Pre-Molars Covered?: D1351's limitation ("…unrestored permanent
        bicuspids and molars" → Yes).
      * D0210/D0330, D4910/D1110 and D0140/D0160 share frequency?: see
        _shares_line.
    """
    from ...prefill import GRID_QUESTIONS, premolar_answer

    out = []
    raw = _ddri_raw(view)
    procedures = {
        str(row.get("procedure_code") or "").upper(): row
        for row in (raw.get("benefit_coverage") or {}).get("procedures") or []
        if isinstance(row, dict)
    }

    relationship = str((view.get("patient") or raw.get("patient") or {}).get("relationship") or "").strip()
    relation = next((o for p, o in _RELATIONS if re.search(p, relationship, re.IGNORECASE)), None) \
        if relationship else None
    if relation:
        out.append({"name": "demographic.relationToInsured", "value": relation, "level": "appointment",
                    "source": "patient.relationship", "label": "Relation to Insured"})

    plan = view.get("plan_details") or raw.get("plan_details") or {}
    start = re.match(r"\s*\d{1,2}/(\d{1,2})/\d{4}", str(plan.get("calendar_year") or ""))
    if start and 1 <= int(start.group(1)) <= 31:
        out.append({"name": "insuranceDetails.planDay", "value": str(int(start.group(1))), "level": "plan",
                    "source": "plan_details.calendar_year", "label": "Day"})

    def question(key, value, source, label):
        if value and key not in values:
            out.append({"question": GRID_QUESTIONS[key], "value": value, "level": "plan",
                        "source": source, "label": label})

    sealant = procedures.get("D1351")
    covered = _pays(sealant)
    if covered is not None:
        question("pre_molars_covered", premolar_answer((sealant or {}).get("frequency_details"), covered),
                 "D1351 frequency_details", "Pre-Molars Covered?")

    for key, code_a, code_b in _SHARED_LINE_QUESTIONS:
        question(key, _shares_line(procedures, code_a, code_b), f"{code_a} / {code_b} frequency_source",
                 f"{code_a}/{code_b} share frequency?")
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
