"""
Delta Dental's part of the Sabrina Fill Form prefill.

sabrina/jefferson/prefill.py does the common work and calls these.
Change Delta Dental here; other carriers have their own carriers/<carrier>/prefill.py.
"""

import json
import re
from datetime import date, datetime, timedelta

from ....smile_delta_rules import EXTRA_WAITING_CODES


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

# Age limits the Jefferson sheet doesn't print but the form has (tracker
# 12/17, App 442126: both blank). The website's "None" is 99, as the reader
# gives D1354's. D4341's goes through the engine's tracker_1217.
FORM_ONLY_SPEC = [
    {"key": "d6010__age", "label": "D6010 · Age Limit", "kind": "agelimit", "section": "Coverage by CDT Code",
     "portal": ("codefield", "age_limit", "D6010", "D6194"), "derived": True, "row_key": "d6010", "aspect": "age"},
    {"key": "qrow__d4341_age", "label": "Scaling Root Planing · Age Limit", "kind": "agelimit",
     "section": "Question rows", "portal": ("codefield", "age_limit", "D4341")},
]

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
    Delta INS has no plan-year field. The benefit limitations say which year a
    limit counts in: "within a calendar year" → Calendar; contract / benefit /
    plan year → Fiscal. Both or neither → left to the user (user decision, 11/26).
    """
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
# Timing option. Wording that names no schedule ("the remaining orthodontic
# benefit will be paid within 12 months") is left to the user.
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
    (Smile's 12/08 rule, here since 12/24).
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
                    "source": "benefits_search limitations", "label": "Calendar/Fiscal Year"})
    out += _findings_1203(raw, values)
    out += _frequency_not_available(values)
    out += _fill_report_1214(raw, values)
    # DD INS tracker observation: these rows keep their other benefit fields,
    # but their Frequency cells are left blank. D1516 uses Jefferson's D1526
    # bilateral-space-maintainer row (and D1516 is also accepted for safety).
    for code in ("D1351", "D1510", "D1516", "D1526", "D1206", "D1208"):
        out.append({"code": code, "column": "frequency", "value": None, "replace": True,
                    "level": "plan", "source": "DD INS tracker observation",
                    "label": f"{code} Frequency"})
    from ...prefill import tracker_1217
    out += tracker_1217(values)
    return out


def bpo_blanks(fields: list, grid: list, questions: list, values: dict):
    """Jefferson DD INS tracker blanks (12/21, App 442126)."""
    dropped = []
    blank_codes = {"D2391", "D2392", "D2393", "D2394"}
    out_grid = []
    for item in grid:
        code = str(item.get("code") or "").upper()
        column = str(item.get("column") or "")
        if code in blank_codes or (code == "D6010" and column == "ageLimit") or (
                code == "D4341" and column in ("quads", "ageLimit")):
            dropped.append({"item": f"{code} {column}", "value": item.get("value"),
                            "why": "left blank (Jefferson DD INS tracker 12/21)"})
        else:
            out_grid.append(item)

    out_questions = []
    blank_questions = {"Pre-MolarsCovered?"}
    for item in questions:
        if item.get("question") in blank_questions:
            dropped.append({"item": item.get("question"), "value": item.get("value"),
                            "why": "left blank (Jefferson DD INS tracker 12/21)"})
        else:
            out_questions.append(item)
    return fields, out_grid, out_questions, dropped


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
#  JEFFERSON DD INS FILL REPORT, 12/14 (appointment 427495, a Dependent)
# ══════════════════════════════════════════════════════════════════════════════
#
# Fields the live form left blank although the export states them. Fill Form
# only: the audit reads none of these, and its readers are left as they are.

# A code Delta answers "N/A" with a limitation saying it is never paid on its
# own: "The post-operative visit is included in the fee for the completed
# service" (D0171), "considered included in overall patient management"
# (D9311), "not separately payable" (D9932–D9935), and "it is not a benefit of
# the member's plan" with another code's benefit applied where the reader has
# no substitute for it (D2520's amalgam benefit). The user (12/14): Not
# Covered, D2520 0. The audit's reader leaves these blank (no level, and none
# of its own "not a benefit of most Delta Dental plans" wordings).
# Only these wordings: "included in the fee for the restoration" when done on
# the same tooth and date (D1354), for another surgery on the same day
# (D7410), or for D0145 under age three (D0601) is a condition, not a refusal.
_NOT_PAYABLE_RE = re.compile(
    r"included\s+in\s+the\s+fee\s+for\s+the\s+completed\s+service"
    r"|included\s+in\s+overall\s+patient\s+management|not\s+separately\s+payable"
    r"|not\s+a\s+benefit\s+of\s+the\s+member'?s\s+plan", re.IGNORECASE)
# A row that states a limit is a benefit, whatever else it says (a
# gingivectomy row: "limited to once within a 3 year period. Gingivectomy …
# is included in the fee for the restoration").
_STATED_LIMIT_RE = re.compile(r"\blimited\s+to\b", re.IGNORECASE)
# Marks a recast entry, for form_only's Frequency NC below.
_NOT_PAYABLE_MARK = "fill_form_not_payable"


def _limitation(entry) -> str:
    return " ".join(str(r.get("limitation") or "") for r in (entry or {}).get("rows") or []
                    if isinstance(r, dict))


def _not_payable(entry: dict) -> bool:
    from ...portals.delta_dental import _DD_ALTERNATE_FOR
    if str(entry.get("benefit_level") or "").strip().upper() not in ("N/A", "NA", ""):
        return False
    # D2391–D2394 are paid at their amalgam's level, which the reader fills in.
    if str(entry.get("code") or "").upper().strip() in _DD_ALTERNATE_FOR:
        return False
    text = _limitation(entry)
    return bool(_NOT_PAYABLE_RE.search(text)) and not _STATED_LIMIT_RE.search(text)


def prefill_export(portal_raw: dict) -> dict:
    """
    The export with each never-paid-on-its-own "N/A" code (above) at 0%, so
    the Fill Form reads it as Not Covered: Percentage 0, History NH and, where
    the row has one, Covered No. Frequency NC is form_only's.
    """
    tabs = portal_raw.get("tabs") if isinstance(portal_raw, dict) else None
    if not isinstance(tabs, dict) or not isinstance(tabs.get("benefits_search"), list):
        return portal_raw
    rows, changed = [], False
    for entry in tabs["benefits_search"]:
        if isinstance(entry, dict) and _not_payable(entry):
            entry = {**entry, "benefit_level": "0%", _NOT_PAYABLE_MARK: True}
            changed = True
        rows.append(entry)
    return {**portal_raw, "tabs": {**tabs, "benefits_search": rows}} if changed else portal_raw


def _pct_stated(value) -> bool | None:
    """True above 0%, False at 0 / Not Covered, None when the portal states nothing."""
    text = str(value or "").strip()
    if not text:
        return None
    return _covered(text)


def _amount(value) -> float:
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(value or ""))
    return float(m.group().replace(",", "")) if m else 0.0


# "two of any oral evaluation procedure", "any two oral evaluation procedures",
# "one of any oral evaluation procedure": one limit for every exam.
_ANY_EXAM_RE = re.compile(r"\bany\s+(?:\w+\s+)?oral\s+evaluation", re.IGNORECASE)
_PROBLEM_FOCUSED_RE = re.compile(r"problem[\s-]+focused", re.IGNORECASE)
_SAME_DAY_EXT_RE = re.compile(r"not\s+a\s+benefit\s+in\s+conjunction\s+with\s+extractions?", re.IGNORECASE)


def _fill_report_1214(raw: dict, values: dict) -> list[dict]:
    """
    The 12/14 DD INS fill report's blank fields:

      * Frequency NC for the never-paid-on-its-own "N/A" codes (prefill_export).
      * INS PLAN NAME: not sent since 12/17 (tracker: "better leave it blank").
      * FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: Delta states whether the
        deductible applies code by code, for the plan's one deductible, so
        where a family deductible is listed the family answers are the
        individual ones (Star's reading on every Delta portal; DD MO 12/14).
      * $/%: "%" (tracker 12/17: "By default keep %"; was "$").
      * Does D0140 share Freq with Routine Exams?: D0140's limit counts "any
        oral evaluation" → Yes; its own "problem focused evaluations" → No.
      * D4910 shared freq with Prophy?: the prophylaxis limit's code list
        ("for codes D1110, D1120, D4346, and D4355") names D4910 → Yes, does
        not → No; else D4910's own list naming D1110.
      * Pre-Molars Covered?: not sent since 12/17 (tracker: "leave it blank").
      * D4266 / D4267 on the same day as extractions: "not a benefit in
        conjunction with extractions" → No.
      * Medical EOB required? (Oral Surgery): the "Removal of Impacted Teeth"
        provision: claims go first to the dental plan → No, to the medical
        plan → Yes.
      * Adult Ortho Coverage: D8090 (adult comprehensive ortho) covered → Yes,
        Not Covered → No.
    """
    from ...prefill import GRID_QUESTIONS, ORTHO_MAX_UNIT_FIELD, _JEFFERSON_CELLS

    out = []

    def field(name, value, level, source, label):
        if value not in (None, ""):
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    def question(key, value, source, label):
        if value and key not in values:
            out.append({"question": GRID_QUESTIONS.get(key, key), "value": value, "level": "plan",
                        "source": source, "label": label})

    tabs = raw.get("tabs") or {}
    entries = {str(e.get("code") or "").upper().strip(): e
               for e in tabs.get("benefits_search") or [] if isinstance(e, dict)}

    for code, entry in entries.items():
        if entry.get(_NOT_PAYABLE_MARK) and (code, "frequency") in _JEFFERSON_CELLS:
            out.append({"code": code, "column": "frequency", "value": "NC", "level": "plan",
                        "source": f"{code} N/A, not paid on its own", "label": f"{code} Frequency"})

    if _amount(values.get("family_ded")) > 0:
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            field(f"insuranceDetails.{name}",
                  {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                  "plan", key, label)

    field(ORTHO_MAX_UNIT_FIELD, "%", "plan", "default (tracker 12/17)", "$/% (ortho)")

    if _pct_stated(values.get("d0140")):
        text = _limitation(entries.get("D0140"))
        share = "Yes" if _ANY_EXAM_RE.search(text) else "No" if _PROBLEM_FOCUSED_RE.search(text) else None
        question("d0120_d0140_share_freq", share, "D0140 limitation", "Does D0140 share Freq with Routine Exams?")

    if _pct_stated(values.get("d4910")):
        prophy, perio = _limitation(entries.get("D1110")), _limitation(entries.get("D4910"))
        listed = re.search(r"for\s+codes?\s+((?:D\d{4}[\s,]*(?:and\s+)?)+)", prophy, re.IGNORECASE)
        own = set(re.findall(r"D\d{4}", perio, re.IGNORECASE))
        share = ("Yes" if "D4910" in listed.group(1).upper() else "No") if listed else \
                (("Yes" if "D1110" in own else "No") if own else None)
        question("prophy_perio_share_freq", share, "D1110 / D4910 limitation", "D4910 shared freq with Prophy?")

    for code, key in (("D4266", "d4266_same_day_ext"), ("D4267", "d4267_same_day_ext")):
        if _pct_stated(values.get(code.lower())) and _SAME_DAY_EXT_RE.search(_limitation(entries.get(code))):
            question(key, "No", f"{code} limitation", f"{code} same day as extractions?")

    provisions = tabs.get("plan_provisions") or []
    for row in (provisions.get("rows") if isinstance(provisions, dict) else provisions) or []:
        if not isinstance(row, dict) or "impacted" not in str(row.get("provision_name") or "").lower():
            continue
        text = str(row.get("description") or "")
        eob = ("Yes" if re.search(r"submitted\s+to\s+your\s+medical\s+plan", text, re.IGNORECASE)
               else "No" if re.search(r"submitted\s+to\s+your\s+dental\s+plan", text, re.IGNORECASE) else None)
        question("MedicalEOBrequired?", eob, "plan_provisions (Removal of Impacted Teeth)", "Medical EOB required?")
        break

    adult = _pct_stated(values.get("d8090"))
    if adult is not None:
        question("adult_ortho_coverage", "Yes" if adult else "No", "D8090 coverage", "Adult Ortho Coverage")
    return out
