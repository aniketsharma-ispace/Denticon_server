"""
Delta Dental of Rhode Island's part of the Sabrina Fill Form prefill.

The shared prefill handles common fields and calls these carrier-specific
readers for DD RI-only form fields, frequencies, and waiting periods.
"""

from calendar import month_name
import re


_DIAGNOSTIC_CODES = {
    "D0120", "D0140", "D0150", "D0180", "D0210", "D0220",
    "D0230", "D0240", "D0272", "D0274", "D0277", "D0330",
}


def form_only(view: dict, values: dict) -> list[dict]:
    """DD RI-only form values not represented by the shared prefill spec."""
    plan = view.get("plan_details") or {}
    financials = view.get("financials") or {}
    patient = view.get("patient") or {}
    out = []

    from .rules import ddri_export
    raw = ddri_export(view)

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    relationship = str(patient.get("relationship") or "").strip()
    relation = None
    for pattern, option in (
        (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
        (r"spouse|domestic\s+partner", "Spouse"),
        (r"child|son|daughter|dependent|student", "Dependent"),
    ):
        if re.search(pattern, relationship, re.IGNORECASE):
            relation = option
            break
    add("demographic.relationToInsured", relation, "appointment",
        "patient.relationship", "Relation to Insured")

    if str(values.get("ded_diag") or "").strip().casefold() == "varies":
        diagnostic_answers = [
            service.get("deductible_applies")
            for category in raw.get("benefit_categories") or []
            if isinstance(category, dict)
            and "diagnostic" in str(category.get("category") or "").casefold()
            for service in category.get("services") or []
            if isinstance(service, dict)
        ]
        diagnostic_answers.extend(
            procedure.get("deductible_applies")
            for procedure in (raw.get("benefit_coverage") or {}).get("procedures") or []
            if isinstance(procedure, dict)
            and str(procedure.get("procedure_code") or "").upper() in _DIAGNOSTIC_CODES
        )
        if any(str(answer or "").strip().casefold() in {"yes", "y", "true"}
               for answer in diagnostic_answers):
            add("insuranceDetails.individualDeductibleAppliesDiag", "Yes", "plan",
                "diagnostic services with deductible_applies=Yes", "IND DIAGNOSTIC?")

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

    add("benefitsInfo.orthoMaximumCovered",
        _ortho_maximum_covered(
            financials,
            raw.get("financials") or {},
            raw.get("benefit_categories") or [],
        ),
        "appointment", "financials.maximums", "Ortho Maximum Covered")

    from ...prefill import _age_limit, _money
    from .portal import _is_not_covered, _procedure

    ortho_procedures = [_procedure(view, code) for code in ("D8080", "D8090", "D8010")]
    has_ortho_coverage = any(
        str((procedure or {}).get("coverage_status") or "").strip().casefold() == "covered"
        for procedure in ortho_procedures
    )
    ortho_not_covered = not has_ortho_coverage and any(
        _is_not_covered(procedure) for procedure in ortho_procedures
    )
    tables = raw.get("financials") or {}

    # Default missing numeric amounts only; an unlimited maximum is not zero.
    # A table the crawl never read (scrapes 376 / 664: no maximums at all, not
    # even the annual one, with ortho covered at 50%) says nothing, unless the
    # ortho codes themselves are Not Covered (review 12/07).
    for key, table, name, label in (
        ("ortho_max", "maximums", "benefitsInfo.orthoMaximumAmount", "Ortho Maximum Amount"),
        ("ortho_max_paid", "maximums", "benefitsInfo.orthoUsedAmount", "Ortho Used Amount"),
        ("ortho_ded", "deductibles", "benefitsInfo.orthoDedAmount", "Ortho Deductible Amount"),
        ("ortho_ded_paid", "deductibles", "benefitsInfo.orthoDedMetAmount", "Ortho Deductible Met Amount"),
    ):
        value = values.get(key)
        text = str(value or "").strip().casefold()
        if _money(value) is not None or re.search(
            r"\b(?:unlimited|no\s+(?:(?:annual|lifetime)\s+)?maximum|no\s+limit)\b",
            text,
        ):
            continue
        if not (tables.get(table) or ortho_not_covered):
            continue
        add(name, "0", "appointment", key, label)
    age_limit = None
    shared_age_limit = None
    if has_ortho_coverage:
        plan_age = str(plan.get("orthodontic_age_limit") or "").strip()
        shared_age_limit = (
            _age_limit(plan_age)
            if plan_age.casefold() not in {"99", "n/a", "na", "not available"}
            else None
        )
        age_sources = [plan_age]
        age_sources.extend(
            procedure.get("age_limit")
            for procedure in ortho_procedures
            if procedure
        )
        for age_source in age_sources:
            age_text = str(age_source or "").strip()
            if not age_text or age_text.casefold() in {"99", "n/a", "na", "not available"}:
                continue
            age_limit = _age_limit(age_text)
            if not age_limit:
                match = re.search(r"\bunder\s+the\s+age\s+of\s+(\d{1,3})\b",
                                  age_text, re.IGNORECASE)
                age_limit = match.group(1) if match else None
            if age_limit:
                break
    if age_limit and not shared_age_limit:
        out.append({
            "code": "D8080",
            "column": "ageLimit",
            "value": age_limit,
            "level": "plan",
            "source": (
                "plan_details.orthodontic_age_limit or "
                "benefit_coverage.procedures.age_limit"
            ),
            "label": "Ortho Coverage · Age Limit",
        })

    out += _frequency_not_available(view, values)
    # Existing-plan fills overwrite these cells only when they are appointment-level.
    out.append({
        "code": "D4341",
        "column": "quads",
        "value": "--Select--",
        "replace": True,
        "level": "plan",
        "source": "d4341_quads",
        "label": "D4341 Scaling Root Planing · Quads",
    })
    return out


def adjust_grid(grid: list[dict]) -> list[dict]:
    """DD RI does not map D4346 benefits to the gingivectomy row."""
    for column in ("percentage", "frequency"):
        row = next(
            (
                item for item in grid
                if item.get("code") == "D4346" and item.get("column") == column
            ),
            None,
        )
        if row is None:
            grid.append({
                "code": "D4346",
                "column": column,
                "value": "NA" if column == "percentage" else "Frequency not available",
                "level": "plan",
                "source": "d4346",
                "label": "D4346 Gingival Inflammation",
            })
        elif column == "frequency":
            row["value"] = "Frequency not available"
            row["level"] = "plan"
        else:
            row["level"] = "plan"
    return grid


def _amount_above_zero(value) -> bool:
    """A stated money amount above $0 ("2,500.00", "$1,000"). "Not Covered", "N/A",
    "Unlimited" and blanks are not amounts."""
    found = re.search(r"\d[\d,]*(?:\.\d+)?", str(value or ""))
    return bool(found) and float(found.group(0).replace(",", "")) > 0


def _ortho_maximum_covered(
    financials: dict, source_financials: dict | None = None,
    benefit_categories: list[dict] | None = None,
) -> str | None:
    """
    Prefer the maximums table, then explicit orthodontic benefit text.

    Sabrina exposes this as a dropdown with no zero option. The numeric maximum
    fields default to zero separately when the portal has no amount.
    """
    maximums = (
        (source_financials or {}).get("maximums")
        or financials.get("maximums")
        or []
    )
    for row in maximums:
        if not isinstance(row, dict):
            continue
        category = str(row.get("category") or "").lower()
        if "ortho" not in category:
            continue
        total = row.get("total")
        if not _amount_above_zero(total):
            continue
        if re.search(r"\b(?:annual|yearly|calendar|policy year)\b", category):
            return "Yearly"
        if "lifetime" in category:
            return "Lifetime"

    for category in benefit_categories or []:
        if not isinstance(category, dict) or "ortho" not in str(
            category.get("category") or ""
        ).casefold():
            continue
        for service in category.get("services") or []:
            if not isinstance(service, dict):
                continue
            details = " ".join(
                str(service.get(key) or "")
                for key in ("frequency_limitations", "description", "notes")
            )
            if re.search(r"\blifetime\s+maximum\b", details, re.IGNORECASE):
                return "Lifetime"
            if re.search(
                r"\b(?:annual|yearly)\s+maximum\b|"
                r"\b(?:calendar|policy)\s+year\s+maximum\b",
                details,
                re.IGNORECASE,
            ):
                return "Yearly"
    return None


_UNAVAILABLE_FREQUENCIES = {
    "", "-", "—", "n/a", "na", "not available", "frequency not available",
    "no frequency", "no limitation", "no limitations",
    "unlimited", "none", "null", "unknown",
}


def _frequency_not_available(view: dict, values: dict) -> list[dict]:
    """
    "Frequency not available" for a covered DD RI code whose frequency the portal
    does not state (D4355, BPO QA 11/30). An absent procedure row stays blank.

    Each cell replaces the one the spec read for that code ("No Frequency" from
    the audit's reading), so the form gets one frequency per code, not two.
    """
    from ...prefill import FORM_ONLY_SPEC
    from .spec import _SPEC

    raw = view.get("_raw_export") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    procedures = {
        str(row.get("procedure_code") or "").upper(): row
        for row in (raw.get("benefit_coverage") or {}).get("procedures") or []
        if isinstance(row, dict)
    }

    output = []
    for field in _SPEC + FORM_ONLY_SPEC:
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
