# """
# Delta Dental of Rhode Island's part of Star Dental's Sabrina Fill Form prefill.

# sabrina/star_dental/prefill.py does the common work and calls these.
# Change DD RI here; other carriers have their own carriers/<carrier>/prefill.py,
# and Smile Partners has its own copy of this folder.
# """

# import re

# # D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# # builds the plan name from them) but not in Star's audit list, so read here
# # and filled only, never audited. The exact codes' %, put in these breakdown
# # keys by portals/delta_dental_ri.py.
# FORM_ONLY_SPEC = [
#     {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
#      "portal": 'pct_prev'},
#     {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
#      "portal": 'pct_basic'},
#     {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
#      "portal": 'pct_major'},
# ]

# # Relation to Insured in Star's options (Self / Spouse / Child).
# _RELATIONS = (
#     (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
#     (r"spouse|domestic\s+partner", "Spouse"),
#     (r"child|son|daughter|dependent|student", "Child"),
# )

# # The codes each Fill Form waiting-period row is read from, first stated wins
# # (as Smile Partners' DD RI reads them: the portal states a period per code).
# _WAITING_CODES = (
#     ("Basic", ("D2160", "D2391", "D2140", "D2331")),
#     ("Major", ("D2740",)),
# )


# def scrape_network(portal_raw: dict) -> str | None:
#     """
#     The network the export's benefits are for, as the portal states it
#     (`benefit_network_scope`: "In Network" → "In"), so IN OR OON is set from
#     the scrape and an Out pick on in-network figures is refused. None where
#     the export does not say: the user's pick is read as before.
#     """
#     from .rules import _ri_selected_network
#     if not isinstance(portal_raw, dict):
#         return None
#     raw = portal_raw.get("portal_data") if isinstance(portal_raw.get("portal_data"), dict) else portal_raw
#     return {"ppo": "In", "oon": "Out"}.get(_ri_selected_network({"_raw_export": raw}))


# def waiting_periods(view: dict) -> list[dict]:
#     """One row each for Basic and Major, from the first code stating a period ("6 Months")."""
#     from ...prefill import _waiting_period
#     from .rules import _ri_procedure

#     rows = []
#     for applies_to, codes in _WAITING_CODES:
#         for code in codes:
#             found = _waiting_period((_ri_procedure(view or {}, code) or {}).get("waiting_period"))
#             if found:
#                 rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
#                              "source": code})
#                 break
#     return rows


# def form_only(view: dict, values: dict) -> list[dict]:
#     """
#     Star's Fill Form cells the export states that Star's audit list doesn't
#     read: Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan
#     year's start Day, Family Preventative / Diagnostic? and Ortho Maximum
#     Covered, payer details, claims address, and covered-code frequencies the
#     portal does not state.
#     """
#     raw = values.get("_raw") or {}
#     raw = raw.get("portal_data") if isinstance(raw.get("portal_data"), dict) else raw
#     plan = raw.get("plan_details") or {}
#     out = []

#     def add(name, value, level, source, label):
#         if value:
#             out.append({"name": name, "value": value, "level": level,
#                         "source": source, "label": label})

#     # These inputs previously relied on hints, although the portal export has
#     # their values. Keep the hints in the shared prefill as a fallback if a
#     # particular Sabrina field is not present.
#     payer_name = str(plan.get("insurance_name") or "").strip()
#     payer_id = str(plan.get("payor_id") or "").strip()
#     add("PMSPayerName", payer_name, "plan", "plan_details.insurance_name", "PMS Payer Name")
#     if payer_name:
#         out.append({
#             "name": "DentalExchangePayerName",
#             "value": payer_name,
#             "level": "plan",
#             "source": "plan_details.insurance_name",
#             "label": "Dental Exchange Payer Name",
#         })
#     add("insuranceDetails.payerId", payer_id, "plan", "plan_details.payor_id", "INS E-Claim Payer ID")

#     address = str(plan.get("insurance_address") or "").strip()
#     address_match = re.fullmatch(
#         r"(?P<street>.+?),\s*(?P<city>[^,]+),\s*(?P<state>[A-Za-z]{2})\s+"
#         r"(?P<zip>\d{5}(?:-\d{4})?)",
#         address,
#     )
#     if address_match:
#         for key, name, label in (
#             ("street", "insuranceDetails.street1", "STREET1"),
#             ("city", "insuranceDetails.city", "CITY"),
#             ("state", "insuranceDetails.state", "STATE"),
#             ("zip", "insuranceDetails.zip", "Insurance Details - ZIP"),
#         ):
#             add(name, address_match.group(key).strip(), "plan",
#                 "plan_details.insurance_address", label)

#     relation = str((raw.get("patient") or {}).get("relationship") or "")
#     add("demographic.relationToInsured",
#         next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
#         "appointment", "patient.relationship", "Relation to Insured")

#     # Plan Type — the product, "Delta Dental PPO Plus Premier" → PPO. ("National
#     # Coverage", the export's plan_type, is the plan's reach, not its type.)
#     if re.search(r"\bPPO\b", str(plan.get("network_status") or ""), re.I):
#         add("insuranceDetails.planType", "PPO", "plan", "plan_details.network_status", "Plan Type")

#     # Calendar / Fiscal and Day — the benefit year, "01/01/2026 - 12/31/2026":
#     # January 1 to December 31 is Calendar, any other year Fiscal; the day it starts.
#     period = re.findall(r"(\d{1,2})/(\d{1,2})/\d{4}", str(plan.get("calendar_year") or ""))
#     if period:
#         (m1, d1), end = period[0], (period[1] if len(period) > 1 else None)
#         calendar = int(m1) == 1 and int(d1) == 1 and (end is None or (int(end[0]), int(end[1])) == (12, 31))
#         add("insuranceDetails.calendarorfiscal", "Calendar" if calendar else "Fiscal", "plan",
#             "plan_details.calendar_year", "Calendar/Fiscal Year")
#         if 1 <= int(d1) <= 31:
#             add("insuranceDetails.planDay", str(int(d1)), "plan", "plan_details.calendar_year", "Plan Start Day")

#     # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the deductible's exemptions
#     # are stated once for the plan, so the family answers are the individual
#     # ones. Only where the portal lists a family deductible.
#     family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
#     if family and float(family or 0) > 0:
#         for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
#                                  ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
#             answer = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
#             add(f"insuranceDetails.{name}", answer, "plan", key, label)

#     # Ortho Maximum Covered — the orthodontic benefit's wording ("Subject to a
#     # lifetime maximum"): lifetime → Lifetime, a yearly / annual one → Yearly.
#     for category in raw.get("benefit_categories") or []:
#         if not isinstance(category, dict) or "ortho" not in str(category.get("category") or "").lower():
#             continue
#         text = " ".join(str(s.get("frequency_limitations") or "") for s in category.get("services") or []
#                         if isinstance(s, dict)).lower()
#         covered = ("Lifetime" if re.search(r"lifetime\s+max", text)
#                    else "Yearly" if re.search(r"(?:annual|yearly|calendar\s+year)\s+max", text) else None)
#         add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
#             "benefit_categories[ORTHODONTICS].frequency_limitations", "Ortho Maximum Covered")
#         break

#     out += _frequency_not_available(view, values)
#     return out


# _UNAVAILABLE_FREQUENCIES = {
#     "", "-", "—", "n/a", "na", "not available", "frequency not available",
#     "no frequency", "no limitation", "no limitations", "as required",
#     "unlimited", "none", "null", "unknown",
# }


# def _frequency_not_available(view: dict, values: dict) -> list[dict]:
#     """Fill an unavailable frequency only when DD RI explicitly covered the code."""
#     from .spec import _SPEC

#     raw = view.get("_raw_export") or values.get("_raw") or {}
#     if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
#         raw = raw["_raw_export"]
#     if isinstance(raw.get("portal_data"), dict):
#         raw = raw["portal_data"]
#     if not isinstance(raw, dict):
#         return []
#     benefits = raw.get("benefit_coverage") or {}
#     if not isinstance(benefits, dict):
#         return []
#     procedures = {
#         str(row.get("procedure_code") or "").upper(): row
#         for row in benefits.get("procedures") or []
#         if isinstance(row, dict)
#     }

#     output = []
#     for field in _SPEC:
#         if field.get("aspect") != "freq":
#             continue
#         source = field.get("portal")
#         if not (isinstance(source, tuple) and len(source) > 2
#                 and source[0] == "codefield" and source[1] == "frequency_limit"):
#             continue
#         code = str(source[2]).upper()
#         procedure = procedures.get(code)
#         if not procedure or str(procedure.get("coverage_status") or "").strip().lower() != "covered":
#             continue
#         mapped = str(values.get(field["key"]) or "").strip().lower()
#         if field["key"] in values and mapped not in {"no frequency", "frequency not available"}:
#             continue
#         stated = [
#             str(procedure.get(key) or "").strip().lower()
#             for key in ("frequency", "frequency_details", "frequency_limit")
#         ]
#         if any(value not in _UNAVAILABLE_FREQUENCIES for value in stated):
#             continue
#         output.append({
#             "code": code,
#             "column": "frequency",
#             "value": "Frequency not available",
#             "level": "plan",
#             "replace": True,
#             "source": field["key"],
#             "label": field["label"],
#         })
#     return output


"""
Delta Dental of Rhode Island's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change DD RI here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

import re

# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. The exact codes' %, put in these breakdown
# keys by portals/delta_dental_ri.py.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]

# Relation to Insured in Star's options (Self / Spouse / Child).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner", "Spouse"),
    (r"child|son|daughter|dependent|student", "Child"),
)

# The codes each Fill Form waiting-period row is read from, first stated wins
# (as Smile Partners' DD RI reads them: the portal states a period per code).
_WAITING_CODES = (
    ("Basic", ("D2160", "D2391", "D2140", "D2331")),
    ("Major", ("D2740",)),
)

# Every amount cell on Star's Fill Form. Where the portal states no figure the
# cell is filled with 0; where it does, the portal value is left alone.
# (values key, Sabrina field name, level, label)
# NOTE: the field names (2nd column) must match the real Sabrina input names.
_AMOUNT_FIELDS = (
    # Plan section
    ("family_max",      "insuranceDetails.familyMaxAmount",            "plan",        "FAMILY MAX:$"),
    ("indiv_ded",       "insuranceDetails.individualDeductible", "plan",        "INDIVIDUAL DEDUCTIBLE:$"),
    ("family_ded",      "insuranceDetails.familyDeductible",     "plan",        "FAMILY DEDUCTIBLE:$"),
    ("yearly_max",      "insuranceDetails.yearlyMaxAmount",            "plan",        "YEARLY MAX:$"),
    # Benefit Info section
    ("indiv_ded_paid",  "benefitsInfo.individualMetAmount",      "appointment", "INDIVIDUAL MET AMOUNT"),
    ("family_ded_paid", "benefitsInfo.familyMetAmount",          "appointment", "FAMILY MET AMOUNT"),
    ("yearly_max_paid", "benefitsInfo.yearlyMaxUsed",            "appointment", "YEARLY MAX USED"),
    ("family_max_used", "benefitsInfo.familyMaxUsed",            "appointment", "FAMILY MAX USED"),
    ("ortho_ded",       "benefitsInfo.orthoDedAmount",           "appointment", "ORTHODONTICS DED AMOUNT $"),
    ("ortho_ded_paid",  "benefitsInfo.orthoDedMetAmount",        "appointment", "ORTHO DED MET AMOUNT"),
    ("ortho_max",       "benefitsInfo.orthoMaximumAmount",             "appointment", "ORTHO MAXIMUM AMOUNT $"),
    ("ortho_max_paid",  "benefitsInfo.orthoUsedAmount",          "appointment", "ORTHO USED AMOUNT"),
)


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the export's benefits are for, as the portal states it
    (`benefit_network_scope`: "In Network" → "In"), so IN OR OON is set from
    the scrape and an Out pick on in-network figures is refused. None where
    the export does not say: the user's pick is read as before.
    """
    from .rules import _ri_selected_network
    if not isinstance(portal_raw, dict):
        return None
    raw = portal_raw.get("portal_data") if isinstance(portal_raw.get("portal_data"), dict) else portal_raw
    return {"ppo": "In", "oon": "Out"}.get(_ri_selected_network({"_raw_export": raw}))


def waiting_periods(view: dict) -> list[dict]:
    """One row each for Basic and Major, from the first code stating a period ("6 Months")."""
    from ...prefill import _waiting_period
    from .rules import _ri_procedure

    rows = []
    for applies_to, codes in _WAITING_CODES:
        for code in codes:
            found = _waiting_period((_ri_procedure(view or {}, code) or {}).get("waiting_period"))
            if found:
                rows.append({"applies_to": applies_to, "period": found[0], "unit": found[1],
                             "source": code})
                break
    return rows


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Star's Fill Form cells the export states that Star's audit list doesn't
    read: Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan
    year's start Day, Family Preventative / Diagnostic? and Ortho Maximum
    Covered, payer details, claims address, covered-code frequencies the
    portal does not state, codes whose portal lookup was unavailable
    (Frequency NC, Percentage 0), and amounts the portal does not state (0).
    """
    raw = values.get("_raw") or {}
    raw = raw.get("portal_data") if isinstance(raw.get("portal_data"), dict) else raw
    plan = raw.get("plan_details") or {}
    out = []

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level,
                        "source": source, "label": label})

    # These inputs previously relied on hints, although the portal export has
    # their values. Keep the hints in the shared prefill as a fallback if a
    # particular Sabrina field is not present.
    payer_name = str(plan.get("insurance_name") or "").strip()
    payer_id = str(plan.get("payor_id") or "").strip()
    add("PMSPayerName", payer_name, "plan", "plan_details.insurance_name", "PMS Payer Name")
    if payer_name:
        out.append({
            "name": "insuranceDetails.carrierName",
            "value": payer_name,
            "level": "plan",
            "source": "plan_details.insurance_name",
            "label": "Dental Exchange Payer Name",
        })
    add("insuranceDetails.payerId", payer_id, "plan", "plan_details.payor_id", "INS E-Claim Payer ID")

    address = str(plan.get("insurance_address") or "").strip()
    address_match = re.fullmatch(
        r"(?P<street>.+?),\s*(?P<city>[^,]+),\s*(?P<state>[A-Za-z]{2})\s+"
        r"(?P<zip>\d{5}(?:-\d{4})?)",
        address,
    )
    if address_match:
        for key, name, label in (
            ("street", "insuranceDetails.street1", "STREET1"),
            ("city", "insuranceDetails.city", "CITY"),
            ("state", "insuranceDetails.state", "STATE"),
            ("zip", "insuranceDetails.zip", "Insurance Details - ZIP"),
        ):
            add(name, address_match.group(key).strip(), "plan",
                "plan_details.insurance_address", label)

    relation = str((raw.get("patient") or {}).get("relationship") or "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, relation, re.I)), None),
        "appointment", "patient.relationship", "Relation to Insured")

    # Plan Type — the product, "Delta Dental PPO Plus Premier" → PPO. ("National
    # Coverage", the export's plan_type, is the plan's reach, not its type.)
    if re.search(r"\bPPO\b", str(plan.get("network_status") or ""), re.I):
        add("insuranceDetails.planType", "PPO", "plan", "plan_details.network_status", "Plan Type")

    # Calendar / Fiscal and Day — the benefit year, "01/01/2026 - 12/31/2026":
    # January 1 to December 31 is Calendar, any other year Fiscal; the day it starts.
    period = re.findall(r"(\d{1,2})/(\d{1,2})/\d{4}", str(plan.get("calendar_year") or ""))
    if period:
        (m1, d1), end = period[0], (period[1] if len(period) > 1 else None)
        calendar = int(m1) == 1 and int(d1) == 1 and (end is None or (int(end[0]), int(end[1])) == (12, 31))
        add("insuranceDetails.calendarorfiscal", "Calendar" if calendar else "Fiscal", "plan",
            "plan_details.calendar_year", "Calendar/Fiscal Year")
        if 1 <= int(d1) <= 31:
            add("insuranceDetails.planDay", str(int(d1)), "plan", "plan_details.calendar_year", "Plan Start Day")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — the deductible's exemptions
    # are stated once for the plan, so the family answers are the individual
    # ones. Only where the portal lists a family deductible.
    family = re.sub(r"[^\d.]", "", str(values.get("family_ded") or ""))
    if family and float(family or 0) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            answer = {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower())
            add(f"insuranceDetails.{name}", answer, "plan", key, label)

    # Ortho Maximum Covered — the orthodontic benefit's wording ("Subject to a
    # lifetime maximum"): lifetime → Lifetime, a yearly / annual one → Yearly.
    for category in raw.get("benefit_categories") or []:
        if not isinstance(category, dict) or "ortho" not in str(category.get("category") or "").lower():
            continue
        text = " ".join(str(s.get("frequency_limitations") or "") for s in category.get("services") or []
                        if isinstance(s, dict)).lower()
        covered = ("Lifetime" if re.search(r"lifetime\s+max", text)
                   else "Yearly" if re.search(r"(?:annual|yearly|calendar\s+year)\s+max", text) else None)
        add("benefitsInfo.orthoMaximumCovered", covered, "appointment",
            "benefit_categories[ORTHODONTICS].frequency_limitations", "Ortho Maximum Covered")
        break

    out += _frequency_not_available(view, values)
    out += _lookup_unavailable(view, values)
    out += _zero_amounts(values)
    return out


_UNAVAILABLE_FREQUENCIES = {
    "", "-", "—", "n/a", "na", "not available", "frequency not available",
    "no frequency", "no limitation", "no limitations", "as required",
    "unlimited", "none", "null", "unknown",
}


def _procedures_by_code(view: dict, values: dict) -> dict:
    """The export's benefit_coverage procedures, keyed by upper-case CDT code."""
    raw = view.get("_raw_export") or values.get("_raw") or {}
    if raw.get("_ddri") is True and isinstance(raw.get("_raw_export"), dict):
        raw = raw["_raw_export"]
    if isinstance(raw.get("portal_data"), dict):
        raw = raw["portal_data"]
    if not isinstance(raw, dict):
        return {}
    benefits = raw.get("benefit_coverage") or {}
    if not isinstance(benefits, dict):
        return {}
    return {
        str(row.get("procedure_code") or "").upper(): row
        for row in benefits.get("procedures") or []
        if isinstance(row, dict)
    }


def _frequency_not_available(view: dict, values: dict) -> list[dict]:
    """Fill an unavailable frequency only when DD RI explicitly covered the code."""
    from .spec import _SPEC

    procedures = _procedures_by_code(view, values)
    if not procedures:
        return []

    output = []
    for field in _SPEC:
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


def _lookup_unavailable(view: dict, values: dict) -> list[dict]:
    """
    A code the portal could not look up ("LOOKUP UNAVAILABLE") is filled as
    Frequency "NC" and Percentage 0, instead of being left blank.
    """
    from .spec import _SPEC

    procedures = _procedures_by_code(view, values)
    if not procedures:
        return []

    def unavailable(code: str) -> bool:
        row = procedures.get(str(code).upper())
        return bool(row) and "LOOKUP UNAVAILABLE" in str(row.get("coverage_status") or "").upper()

    output = []
    for field in _SPEC:
        source = field.get("portal")
        if not isinstance(source, tuple) or not source:
            continue

        # Frequency row: ("codefield", "frequency_limit", <code>, ...)
        if (field.get("aspect") == "freq" and len(source) > 2
                and source[0] == "codefield" and source[1] == "frequency_limit"):
            code = next((c for c in source[2:] if unavailable(c)), None)
            if code:
                output.append({
                    "code": str(code).upper(),
                    "column": "frequency",
                    "value": "NC",
                    "level": "plan",
                    "replace": True,
                    "source": field["key"],
                    "label": field["label"],
                })

        # Percentage row: ("code", <code>, ...)
        elif field.get("kind") == "pct" and not field.get("derived") and source[0] == "code":
            code = next((c for c in source[1:] if unavailable(c)), None)
            if code:
                output.append({
                    "code": str(code).upper(),
                    "column": "percentage",
                    "value": "0",
                    "level": "plan",
                    "replace": True,
                    "source": field["key"],
                    "label": field["label"],
                })
    return output


def _zero_amounts(values: dict) -> list[dict]:
    """Fill 0 for every amount the portal does not state; stated amounts are left alone."""
    out = []
    for key, name, level, label in _AMOUNT_FIELDS:
        # "$1,500", "0" and "0.00" count as stated; "", "N/A", "-" and a missing key do not.
        if re.sub(r"[^\d.]", "", str(values.get(key) or "")):
            continue
        out.append({"name": name, "value": "0", "level": level,
                    "source": key, "label": label})
    return out