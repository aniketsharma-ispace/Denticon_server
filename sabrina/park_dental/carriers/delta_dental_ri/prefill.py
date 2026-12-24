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
    out += _unstated_ortho_amounts(view, values, out)
    out += _website_questions_1223(view)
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
#  12/24 (Willis's 12/23 fill report readings, ported)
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


def _unstated_ortho_amounts(view: dict, values: dict, done: list) -> list[dict]:
    """
    Smile's DD RI rule (user 12/24, as Willis 12/23, "0 like Smile", as Marquee 12/22): an ortho
    maximum / used / deductible / met the export doesn't give is 0 once its
    table was read (maximums / deductibles), or when the ortho codes are Not
    Covered ("Elective Orthodontic Lifetime Maximum: Not Covered" → 0). An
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


def _q_shares_line(procedures: dict, code_a: str, code_b: str) -> str | None:
    """
    DD RI prints each limit once, on a benefit line ("Oral exam: Twice per
    policy year"), and the export records which line a code's limit is read
    from (frequency_source). Two paid codes on one line share it → Yes; on two
    lines → No (Riccobene's reading, 12/15; Pearl Street 12/22). A code not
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


def _q_any(*answers) -> str | None:
    return "Yes" if "Yes" in answers else "No" if "No" in answers else None


def _sealant_line(view: dict, procedures: dict) -> str | None:
    """The benefit line D1351's limit is read from ("Sealants: For children
    under age 16, once every 36 months on unrestored permanent molars")."""
    source = str((procedures.get("D1351") or {}).get("frequency_source") or "").strip().lower()
    if not source:
        return None
    for category in _raw(view).get("benefit_categories") or []:
        for service in (category or {}).get("services") or [] if isinstance(category, dict) else []:
            if isinstance(service, dict) and str(service.get("procedure") or "").strip().lower() == source:
                return str(service.get("frequency_limitations") or "") or None
    return None


def _website_questions_1223(view: dict) -> list[dict]:
    """The exam, x-ray and prophy sharing rows from the benefit line each code's
    limit is on; D1351 : Teeth covered from the sealant line's own words."""
    from ...prefill import teeth_answer
    procs = _procedures(view)
    out = []
    for key, value, source in (
            ("d0120_share", _q_any(_q_shares_line(procs, "D0120", "D0140"), _q_shares_line(procs, "D0120", "D0150")),
             "D0120 / D0140 / D0150 benefit line"),
            ("d0140_share", _q_any(_q_shares_line(procs, "D0140", "D0120"), _q_shares_line(procs, "D0140", "D0150")),
             "D0140 / D0120 / D0150 benefit line"),
            ("d0210_d0330_share", _q_shares_line(procs, "D0210", "D0330"), "D0210 / D0330 benefit line"),
            ("d4910_share", _q_any(_q_shares_line(procs, "D4910", "D1110"), _q_shares_line(procs, "D4910", "D1120")),
             "D4910 / D1110 / D1120 benefit line"),
            # Park Place's other share rows (12/24).
            ("d4346_share", _q_any(*(_q_shares_line(procs, "D4346", c) for c in ("D1110", "D1120", "D4910"))),
             "D4346 / D1110 / D1120 / D4910 benefit line"),
            ("d4355_share", _q_any(*(_q_shares_line(procs, "D4355", c) for c in ("D1110", "D1120", "D4346", "D4910"))),
             "D4355 / D1110 / D1120 / D4346 / D4910 benefit line"),
            ("d9110_share", _q_any(*(_q_shares_line(procs, "D9110", c) for c in ("D0120", "D0140", "D0150"))),
             "D9110 / D0120 / D0140 / D0150 benefit line"),
            ("d1351_teeth", teeth_answer(_sealant_line(view, procs)), "D1351 benefit line (Sealants)")):
        if value:
            out.append({"question": key, "value": value, "level": "plan", "source": source})
    return out
