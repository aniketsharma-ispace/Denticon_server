"""
Delta Dental of Rhode Island's part of the Sabrina Fill Form prefill.

The shared prefill handles common fields and calls these carrier-specific
readers for DD RI-only form fields, frequencies, and waiting periods.
"""

from calendar import month_name
import re


def form_only(view: dict, values: dict) -> list[dict]:
    """Plan Type, Calendar/Fiscal Year, and Ortho Maximum Covered."""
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

    ortho_categories = [
        str(row.get("category") or "").lower()
        for row in financials.get("maximums") or []
        if isinstance(row, dict) and "ortho" in str(row.get("category") or "").lower()
    ]
    ortho_covered = None
    if any(re.search(r"\b(?:annual|yearly|calendar|policy year)\b", category)
           for category in ortho_categories):
        ortho_covered = "Yearly"
    elif any("lifetime" in category for category in ortho_categories):
        ortho_covered = "Lifetime"
    elif _orthodontic_benefit_covered(view):
        ortho_covered = "Lifetime"
    add("benefitsInfo.orthoMaximumCovered", ortho_covered, "appointment",
        "financials.maximums", "Ortho Maximum Covered")
    return out


_UNAVAILABLE_FREQUENCIES = {
    "", "-", "—", "n/a", "na", "not available", "frequency not available",
    "no frequency", "no limitation", "no limitations", "as required",
    "unlimited", "none", "null", "unknown",
}


def _orthodontic_benefit_covered(view: dict) -> bool:
    procedures = (view.get("benefit_coverage") or {}).get("procedures") or []
    ortho_codes = {"D8010", "D8080", "D8090"}
    if any(
        str(row.get("procedure_code") or "").upper() in ortho_codes
        and str(row.get("coverage_status") or "").strip().lower() == "covered"
        for row in procedures if isinstance(row, dict)
    ):
        return True

    unavailable = {"", "0", "0%", "n/a", "na", "not covered", "none", "unknown"}
    return any(
        "ortho" in str(category.get("category") or "").lower()
        and any(
            str(service.get("coverage") or "").strip().lower() not in unavailable
            for service in category.get("services") or [] if isinstance(service, dict)
        )
        for category in view.get("_normalized_categories") or []
        if isinstance(category, dict)
    )


def grid_only(view: dict, values: dict, spec: list[dict]) -> list[dict]:
    """
    Fill an uncovered frequency cell as Frequency not available when a covered DD RI code
    has no stated frequency. An absent procedure row remains blank.
    """
    raw = view.get("_raw_export") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    procedures = {
        str(row.get("procedure_code") or "").upper(): row
        for row in (raw.get("benefit_coverage") or {}).get("procedures") or []
        if isinstance(row, dict)
    }

    output = []
    for field in spec:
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
