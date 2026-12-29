"""
Delta Dental's part of the Sabrina Fill Form prefill.

sabrina/marquee/prefill.py does the common work and calls these.
Change Delta Dental here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import json
import re
from datetime import date, datetime, timedelta

from ....smile_delta_rules import EXTRA_WAITING_CODES, adult_ortho_no_age_limit, every_service_date


def scrape_network(portal_raw: dict) -> str | None:
    """
    The network the crawl ran under. Since 10/16 the extension's pop-up picks
    PPO, Premier or Out of Network before the procedure-code search, and only
    that network is searched (`tabs.benefits_search_selected`): PPO and
    Premier are "In", Out of Network is "Out". None for an export made before
    the pop-up, which the user's IN OR OON pick reads as before.
    """
    from .rules import _dd_selected_network
    return {"ppo": "In", "premier": "In", "oon": "Out"}.get(_dd_selected_network(portal_raw))


# ══════════════════════════════════════════════════════════════════════════════
#  FILL FORM CELLS THE AUDIT DOESN'T READ (11/26 review, DDINS QA sheet)
# ══════════════════════════════════════════════════════════════════════════════

# "Calendar Individual Maximum Accumulation period for this program
# (1/1/2026 - 12/31/2026)", "Contract Family Deductible … (7/1/2026 - 6/30/2027)".
_YEAR_PERIOD_RE = re.compile(r"^\s*(calendar|contract|benefit|plan|policy|fiscal)\b.*?\(\d{1,2}/\d{1,2}/\d{4}",
                             re.IGNORECASE)
_CALENDAR_RE = re.compile(r"\bcalendar\s+year\b", re.IGNORECASE)
_FISCAL_RE = re.compile(r"\b(?:contract|benefit|plan|policy|fiscal)\s+year\b", re.IGNORECASE)


def _plan_type(raw: dict) -> str | None:
    """
    The member's plan ("Delta Dental PPO") → PPO, and "DPO", Delta Dental's name
    for its PPO in Texas (user 12/22). Other products are left to the user.
    """
    plans = [str((raw.get("primary_patient") or {}).get("plan") or "")]
    plans += [str(m.get("plan") or "") for m in ((raw.get("tabs") or {}).get("family_members") or [])
              if isinstance(m, dict)]
    return "PPO" if any(re.search(r"\b(?:PPO|DPO)\b", p, re.IGNORECASE) for p in plans) else None


def _calendar_or_fiscal(raw: dict) -> str | None:
    """
    [Smile 12/07, here 12/16, user] The Overview's maximum / deductible
    accumulation period decides first, as on Star (11/30): "Calendar Individual Maximum …
    (1/1/2026 - 12/31/2026)" → Calendar; contract / benefit / plan / policy /
    fiscal → Fiscal. A plan whose limitations say both "calendar year" and
    "contract period" was left blank before.

    Without a period, the benefit limitations say which year a limit counts
    in: "within a calendar year" → Calendar; contract / benefit / plan year →
    Fiscal. Both or neither → left to the user (user decision, 11/26).
    """
    overview = (raw.get("tabs") or {}).get("overview") or {}
    rows = [r for key in ("maximums", "deductibles") for r in (overview.get(key) or [])
            if isinstance(r, dict)]
    for row in rows:
        period = _YEAR_PERIOD_RE.search(str(row.get("type") or ""))
        if period:
            return "Calendar" if period.group(1).lower() == "calendar" else "Fiscal"
    text = json.dumps((raw.get("tabs") or {}).get("benefits_search") or {})
    cal, fis = bool(_CALENDAR_RE.search(text)), bool(_FISCAL_RE.search(text))
    if cal != fis:
        return "Calendar" if cal else "Fiscal"
    return None



# ── Frequency not available (12/02, as DD MO 12/02 and the Toolkit 12/01) ────
# A code the portal lists as covered whose limitation states no frequency
# ("Benefit is limited by other services performed on same date") gets no
# Frequency from the audit's reader, so the form's cell stayed blank. It fills
# "Frequency not available". A limitation saying there is no frequency limit
# still fills "No Frequency"; a code at 0% / Not Covered is left alone.
_PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%?")


def _covered(value) -> bool:
    text = str(value or "").strip()
    if not text or re.search(r"not\s*covered|^nc$", text, re.IGNORECASE):
        return False
    m = _PCT_RE.search(text)
    return bool(m) and float(m.group(1)) > 0


def _frequency_not_available(values: dict) -> list[dict]:
    from importlib import import_module
    spec = list(import_module(f"{__package__}.spec")._SPEC) + list(globals().get("FORM_ONLY_SPEC") or [])
    by_key = {f["key"]: f for f in spec}
    out = []
    for field in spec:
        key = field["key"]
        if field.get("aspect") != "freq" and not key.endswith("__freq"):
            continue
        if str(values.get(key) or "").strip():
            continue
        parent = by_key.get(field.get("row_key") or key[: -len("__freq")]) or {}
        src = parent.get("portal")
        if not (isinstance(src, tuple) and len(src) > 1 and src[0] == "code"):
            continue
        if not _covered(values.get(parent["key"])):
            continue
        code = str(src[1]).upper()
        out.append({"code": code, "column": "frequency", "value": "Frequency not available",
                    "level": "plan", "source": key, "label": f"{code} Frequency"})
    return out


# ── AI Extension Findings 12/03 (Apps 363880, 353217, 351299) ───────────────

# primary_patient's "Member type" → Smile's RELATION TO INSURED options (as the
# other Smile carriers: a child is Dependent).
_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"spouse|domestic\s+partner|life\s+partner", "Spouse"),
    (r"child|\bson\b|daughter|dependent|student", "Dependent"),
)

# The "Orthodontic Payment" provision's wording → the form's Ortho Payment
# Timing option. Wording that names no schedule is left to the user.
_ORTHO_TIMING = (
    # "orthodontic payments will be made on a payment-in-full basis until the
    # plan maximum has been reached" is One Time (user 12/11, Smile; the
    # same wording table is on Jefferson).
    (r"lump\s*sum|one\s+(?:time\s+)?payment|single\s+payment|paid\s+in\s+full"
     r"|payment[\s-]+in[\s-]+full", "One Time"),
    (r"semi[\s-]*annual|semi[\s-]*yearly|every\s+six\s+months", "Semi Yearly"),
    (r"quarterly|every\s+three\s+months", "Quarterly"),
    (r"monthly|each\s+month|every\s+month", "Monthly"),
    (r"\bannual(?:ly)?\b|\byearly\b|once\s+a\s+year", "Yearly"),
    # "The remaining orthodontic benefit will be paid within 12 months" is
    # Yearly (Smile's 12/08 rule, here 12/16, user).
    (r"within\s+(?:12|twelve)\s+months|within\s+(?:one|a|1)\s+year", "Yearly"),
)


def _relation(raw: dict) -> str | None:
    member = str(((raw.get("primary_patient") or {}).get("static_fields") or {}).get("Member type") or "")
    if not member.strip():
        return None
    return next((option for pattern, option in _RELATIONS if re.search(pattern, member, re.IGNORECASE)), None)


def _ortho_covered(values: dict) -> bool | None:
    """Ortho Coverage's %: True above 0, False at 0 / Not Covered, None when not stated."""
    text = str(values.get("ortho_coverage") or "").strip()
    if not text:
        return None
    return _covered(text)


def _ortho_maximum_type(raw: dict) -> str | None:
    """
    A maximum listing Orthodontics: "Lifetime …" → Lifetime, any other → Yearly.
    The plan's calendar maximum often lists every treatment type, Orthodontics
    included, above the lifetime orthodontic maximum: a lifetime row wins
    (12/08, App 357547: Yearly next to a $1,000 lifetime ortho maximum).
    """
    kinds = []
    for row in ((raw.get("tabs") or {}).get("overview") or {}).get("maximums") or []:
        if not isinstance(row, dict):
            continue
        if not any("orthodont" in str(t).lower() for t in row.get("treatment_types") or []):
            continue
        m = re.search(r"\d[\d,]*(?:\.\d+)?", str(row.get("amount") or ""))
        if not m or float(m.group().replace(",", "")) <= 0:
            continue
        kinds.append("Lifetime" if "lifetime" in str(row.get("type") or "").lower() else "Yearly")
    if not kinds:
        return None
    return "Lifetime" if "Lifetime" in kinds else "Yearly"


def _ortho_payment_timing(raw: dict) -> str | None:
    tab = (raw.get("tabs") or {}).get("plan_provisions") or []
    rows = tab.get("rows") if isinstance(tab, dict) else tab
    for row in rows or []:
        if not isinstance(row, dict) or "orthodontic payment" not in str(row.get("provision_name") or "").lower():
            continue
        text = str(row.get("description") or "")
        return next((option for pattern, option in _ORTHO_TIMING if re.search(pattern, text, re.IGNORECASE)), None)
    return None


def _findings_1203(raw: dict, values: dict) -> list[dict]:
    out = []

    def field(name, value, level, source, label):
        out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    relation = _relation(raw)
    if relation:
        field("demographic.relationToInsured", relation, "appointment",
              "primary_patient.static_fields.Member type", "Relation to Insured")

    covered = _ortho_covered(values)
    if covered is False:
        # Ortho not covered: the ortho maximum and amount used are 0, as the
        # audit already says where it reads them (App 363880: left blank).
        for key, name, label in (("ortho_max", "benefitsInfo.orthoMaximumAmount", "Ortho Maximum$"),
                                 ("ortho_max_paid", "benefitsInfo.orthoUsedAmount",
                                  "Orthodontics Used Amount $")):
            if not str(values.get(key) or "").strip():
                field(name, "0", "appointment", "ortho_coverage (Not Covered)", label)
    elif covered:
        kind = _ortho_maximum_type(raw)
        if kind:
            field("benefitsInfo.orthoMaximumCovered", kind, "appointment",
                  "overview.maximums", "Ortho Maximum Covered")
        timing = _ortho_payment_timing(raw)
        if timing:
            out.append({"question": "OrthoPaymentTiming", "value": timing, "level": "plan",
                        "source": "plan_provisions (Orthodontic Payment)", "label": "Ortho Payment Timing"})

    # D4341 Quads: Delta INS never states them; a covered D4341 is 4, as
    # Aetna's standard value (Apps 353217 / 351299). Not covered: left blank.
    # Jefferson (12/07): Smile's default, not applied; quads only where stated.
    if False and _covered(values.get("d4341")) and not str(values.get("d4341__age") or "").strip():
        out.append({"code": "D4341", "column": "quads", "value": "4", "level": "plan",
                    "source": "default (D4341 covered)", "label": "D4341 Quads"})
    return out


def _no_annual_maximum(raw: dict) -> bool:
    """
    True when the Overview lists no annual maximum: its Maximums table was
    read, the tab had loaded (a maximum, deductible or benefits row is there),
    and no maximum other than a lifetime one is listed (the records the audit
    takes the yearly maximum from). A tab that came back empty says nothing.
    """
    overview = (raw.get("tabs") or {}).get("overview") or {}
    maximums = overview.get("maximums")
    if not isinstance(maximums, list):
        return False
    if not any(overview.get(k) for k in ("maximums", "deductibles", "benefits_overview")):
        return False
    return not any(isinstance(r, dict) and "maximum" in str(r.get("type") or "").lower()
                   and "lifetime" not in str(r.get("type") or "").lower() for r in maximums)


def _no_annual_maximum_fields(raw: dict, values: dict) -> list[dict]:
    """
    A plan with no annual maximum (user 12/11, appt 369082: left blank): Yearly
    Max 99999, Yearly Max Used 0 (nothing is used against a maximum the plan
    doesn't have) and Preventative Included in Yearly Max No, as MetLife's
    12/02 / 12/07 rule. Fill Form only; the audit is unchanged. Smile's rule,
    on every client since 12/16 (user).
    """
    from ...prefill import GRID_QUESTIONS
    if "yearly_max" in values or not _no_annual_maximum(raw):
        return []
    out = [{"name": "insuranceDetails.yearlyMaxAmount", "value": "99999", "level": "plan",
            "source": "overview.maximums (no annual maximum)", "label": "Yearly Max($)"}]
    if "yearly_max_paid" not in values:
        out.append({"name": "benefitsInfo.yearlyMaxUsed", "value": "0", "level": "appointment",
                    "source": "overview.maximums (no annual maximum)", "label": "Yearly Max Used"})
    question = GRID_QUESTIONS.get("prev_in_max")      # not every form has it
    if question and "prev_in_max" not in values:
        out.append({"question": question, "value": "No", "level": "plan",
                    "source": "overview.maximums (no annual maximum)",
                    "label": "Preventative Included in Yearly Max?"})
    return out


def _full_history(view: dict) -> list[dict]:
    """Every service date on the website (Smile's 12/23 rule, here since 12/29)."""
    from importlib import import_module
    from ...prefill import _date, _grid_target
    from .rules import _dd_procedure
    return every_service_date(view, import_module(f"{__package__}.spec")._SPEC, _grid_target, _date, _dd_procedure)


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Plan Type and Calendar/Fiscal Year (11/26: both blank on every DDINS new
    plan); Relation to Insured, ortho maximum / used / covered / payment
    timing and D4341 Quads (12/03).
    """
    raw = values.get("_raw") or {}
    out = _no_annual_maximum_fields(raw, values)
    plan_type = _plan_type(raw)
    if plan_type:
        out.append({"name": "insuranceDetails.planType", "value": plan_type, "level": "plan",
                    "source": "primary_patient.plan", "label": "Plan Type"})
    cal = _calendar_or_fiscal(raw)
    if cal:
        out.append({"name": "insuranceDetails.calendarorfiscal", "value": cal, "level": "plan",
                    "source": "overview accumulation period, else benefits_search limitations",
                    "label": "Calendar/Fiscal Year"})
    out += _findings_1203(raw, values)
    out += _frequency_not_available(values)
    out += _fill_report_1216(raw, values)
    out += _full_history(view)
    return out


def _parse_date(text) -> date | None:
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(text or "").strip(), fmt).date()
        except ValueError:
            pass
    return None


def _months_between(begins, ends) -> int | None:
    """12/01/2025 – 08/31/2026 → 9: whole months from the first day to the day after the last."""
    b, e = _parse_date(begins), _parse_date(ends)
    if not b or not e or e < b:
        return None
    after = e + timedelta(days=1)
    months = (after.year - b.year) * 12 + after.month - b.month
    if after.day < b.day:
        months -= 1
    return months if months > 0 else None


def waiting_periods(view: dict) -> list[dict]:
    """
    The Waiting Periods tab: each row's dates and the services it covers. A
    Basic / Major / Endo / Ortho / Perio / O.S row is given when its representative code is listed, even if
    the waiting period has already ended (user decision, 11/26: the plan's
    waiting period is recorded, not only one still running).
    """
    from ...prefill import _WAITING_CODES

    raw = view.get("_raw_export") or {}
    tab = (raw.get("tabs") or {}).get("waiting_periods") or {}
    out = []
    for applies_to, codes in tuple(_WAITING_CODES) + EXTRA_WAITING_CODES:
        for row in tab.get("rows") or []:
            months = _months_between(row.get("waiting_period_begins"), row.get("waiting_period_ends"))
            if not months:
                continue
            listed = " ".join(f"{t.get('treatment_type') or ''} {t.get('procedure_codes') or ''}"
                              for t in row.get("treatments_and_procedures") or [] if isinstance(t, dict))
            code = next((c for c in codes if re.search(rf"\b{c}\b", listed)), None)
            if code:
                out.append({"applies_to": applies_to, "period": str(months), "unit": "Months",
                            "source": f"waiting_periods ({code})"})
                break
    return out


# The Add codes below the grid (D8090, D5995, D6057, D6058, D9310): one not
# covered keeps Frequency NC and Percentage 0, as every other code (AI
# Extension Findings 12/03, Apps 363880 / 353217 / 351299; user 12/03). This
# replaces 11/26's blank Percentage, so the 11/26 `adjust_grid` hook is gone.


# ══════════════════════════════════════════════════════════════════════════════
#  12/16 FILL REPORT
# ══════════════════════════════════════════════════════════════════════════════

def _subscriber(raw: dict) -> dict | None:
    """The family list's member whose Member type is Subscriber."""
    for member in (raw.get("tabs") or {}).get("family_members") or []:
        if not isinstance(member, dict):
            continue
        kind = str((member.get("static_fields") or {}).get("Member type") or "")
        if re.fullmatch(r"\s*subscriber\s*", kind, re.IGNORECASE):
            return member
    return None


def _ortho_no_age_limit(raw: dict) -> bool:
    """
    The "Orthodontic Age Limit" provision says adults have ortho with no age
    limit ("Click here for age limits.;Child and adult ;no age limit").
    """
    tab = (raw.get("tabs") or {}).get("plan_provisions") or []
    rows = tab.get("rows") if isinstance(tab, dict) else tab
    for row in rows or []:
        if not isinstance(row, dict) or "orthodontic age limit" not in str(row.get("provision_name") or "").lower():
            continue
        text = str(row.get("description") or "").lower()
        return bool(re.search(r"\badult", text) and re.search(r"no\s+age\s+limit", text))
    return False


def _fill_report_1216(raw: dict, values: dict) -> list[dict]:
    """
    Fields Marquee's 12/16 DD INS fill report found blank although the export
    states them: INS PLAN NAME, INSURED FIRST / LAST NAME and DOB (the family
    list's Subscriber), and Subscriber Age Limit (NAL when the ortho age
    provision covers adults with no age limit).
    """
    from ...prefill import subscriber_age_cell

    out = []

    def field(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    field("insuranceDetails.planName", str((raw.get("primary_patient") or {}).get("plan") or "").strip(),
          "plan", "primary_patient.plan", "INS Plan Name")

    subscriber = _subscriber(raw)
    if subscriber:
        names = str(subscriber.get("name") or "").split()
        if len(names) >= 2:
            field("demographic.insuredFirstName", names[0], "appointment",
                  "tabs.family_members[Subscriber].name", "Insured First Name")
            field("demographic.insuredLastName", names[-1], "appointment",
                  "tabs.family_members[Subscriber].name", "Insured Last Name")
        dob = str((subscriber.get("static_fields") or {}).get("Date of birth") or "").strip()
        if re.fullmatch(r"\d{2}/\d{2}/\d{4}", dob):
            field("demographic.insuredDob", dob, "appointment",
                  "tabs.family_members[Subscriber].Date of birth", "Insured Dob")

    if _ortho_covered(values) and _ortho_no_age_limit(raw):
        out += subscriber_age_cell("99", "plan_provisions (Orthodontic Age Limit: no age limit)")
    elif _ortho_covered(values) and adult_ortho_no_age_limit(raw):      # Star's reading, 12/29
        out += subscriber_age_cell("99", "benefits_search (D8090 age limits None)")
    return out
