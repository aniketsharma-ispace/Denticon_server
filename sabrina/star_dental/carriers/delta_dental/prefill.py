"""
Delta Dental's part of Star Dental's Sabrina Fill Form prefill.

sabrina/star_dental/prefill.py does the common work and calls these.
Change Delta Dental here; other carriers have their own carriers/<carrier>/prefill.py,
and Smile Partners has its own copy of this folder.
"""

import json
import re
from datetime import date, datetime, timedelta

from ....smile_delta_rules import EXTRA_WAITING_CODES
from decimal import Decimal


# D0120 Preventative / D2160 Basic / D2740 Major %: on Star's Fill Form (Sabrina
# builds the plan name from them) but not in Star's audit list, so read here
# and filled only, never audited. Read from the plan's class percentages, as Smile Partners' spec reads them.
FORM_ONLY_SPEC = [
    {"key": "pct_prev",  "label": "D0120 Preventative", "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_prev'},
    {"key": "pct_basic", "label": "D2160 Basic",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_basic'},
    {"key": "pct_major", "label": "D2740 Major",        "kind": "pct", "section": "Plan Provisions",
     "portal": 'pct_major'},
]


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
#  FILL FORM CELLS STAR'S AUDIT DOESN'T READ (11/30)
# ══════════════════════════════════════════════════════════════════════════════
# Blank on every Star fill from Delta Dental, while Star's Toolkit, Cigna,
# DD MO and DD RI fill them. Read only from what Delta's site states.

# "Calendar Individual Maximum Accumulation period for this program
# (1/1/2026 - 12/31/2026)", "Contract Family Deductible … (7/1/2026 - 6/30/2027)".
_PERIOD_RE = re.compile(r"^\s*(calendar|contract|benefit|plan|policy|fiscal)\b.*?\((\d{1,2})/(\d{1,2})/\d{4}",
                        re.IGNORECASE)
_CALENDAR_RE = re.compile(r"\bcalendar\s+year\b", re.IGNORECASE)
_FISCAL_RE = re.compile(r"\b(?:contract|benefit|plan|policy|fiscal)\s+year\b", re.IGNORECASE)
# Member type → Relation to Insured in Star's options. "Dependent" also covers
# a spouse on Delta's site, so it is left to the user.
_RELATIONS = (
    (r"^\s*(?:subscriber|self|primary)\b", "Self"),
    (r"^\s*spouse\b|domestic\s+partner", "Spouse"),
    (r"^\s*(?:child|son|daughter)\b", "Child"),
)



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


def _frequency_not_available(values: dict, entries: dict | None = None) -> list[dict]:
    from importlib import import_module
    spec = list(import_module(f"{__package__}.spec")._SPEC) + list(globals().get("FORM_ONLY_SPEC") or [])
    by_key = {f["key"]: f for f in spec}
    out = []
    entries = entries or {}
    same_date = "benefit is limited by other services performed on same date"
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
        limitations = " ".join(
            str(row.get("limitation") or "") for row in (entries.get(code) or {}).get("rows") or []
            if isinstance(row, dict))
        value = "1X1Day" if same_date in limitations.lower() else "Frequency not available"
        out.append({"code": code, "column": "frequency", "value": value,
                    "level": "plan", "source": key, "label": f"{code} Frequency"})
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
    Relation to Insured, Plan Type, Calendar/Fiscal Year, the plan year's start
    Day, Family Preventative / Diagnostic? and Ortho Maximum Covered.
    """
    raw = values.get("_raw") or {}
    tabs = raw.get("tabs") or {}
    overview = tabs.get("overview") or {}
    maximums = [r for r in overview.get("maximums") or [] if isinstance(r, dict)]
    deductibles = [r for r in overview.get("deductibles") or [] if isinstance(r, dict)]
    out = _no_annual_maximum_fields(raw, values)

    def add(name, value, level, source, label):
        if value:
            out.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    # Star DD INS: the family deductible is always three times the individual
    # deductible. This overrides either an omitted or incorrect portal family
    # deductible (12/22 observation).
    from ...prefill import _money
    individual = _money(values.get("indiv_ded") or "")
    if individual is not None:
        family = Decimal(individual) * Decimal("3")
        family_text = format(family, "f")
        if "." in family_text:
            family_text = family_text.rstrip("0").rstrip(".")
        out.append({"name": "insuranceDetails.familyDeductible", "value": family_text,
                    "replace": True, "level": "plan",
                    "source": "user observation 12/22/2026: 3 x individual deductible",
                    "label": "Family Deductible($)"})

    fields = (raw.get("primary_patient") or {}).get("static_fields") or {}
    member_type = next((str(v) for k, v in fields.items() if str(k).strip().lower() == "member type"), "")
    add("demographic.relationToInsured",
        next((v for pattern, v in _RELATIONS if re.search(pattern, member_type, re.I)), None),
        "appointment", "primary_patient.static_fields.Member type", "Relation to Insured")

    # Plan Type — the member's plan ("Delta Dental PPO") → PPO, as Smile
    # Partners' copy reads it, and "DPO", Delta Dental's name for its PPO in
    # Texas (user 12/22). Other products are left to the user.
    plans = [str((raw.get("primary_patient") or {}).get("plan") or "")]
    plans += [str(m.get("plan") or "") for m in tabs.get("family_members") or [] if isinstance(m, dict)]
    if any(re.search(r"\b(?:PPO|DPO)\b", p, re.I) for p in plans):
        add("insuranceDetails.planType", "PPO", "plan", "primary_patient.plan", "Plan Type")

    # Calendar / Fiscal and Day — the maximum's / deductible's accumulation
    # period ("Calendar … (1/1/2026 - 12/31/2026)"); without one, the benefit
    # limitations' "within a calendar year" / "contract year", as Smile reads them.
    period = next((m for m in (_PERIOD_RE.search(str(r.get("type") or "")) for r in maximums + deductibles) if m),
                  None)
    if period:
        add("insuranceDetails.calendarorfiscal", "Calendar" if period.group(1).lower() == "calendar" else "Fiscal",
            "plan", "overview accumulation period", "Calendar/Fiscal Year")
        add("insuranceDetails.planDay", str(int(period.group(3))), "plan", "overview accumulation period",
            "Plan Start Day")
    else:
        text = json.dumps(tabs.get("benefits_search") or {})
        cal, fis = bool(_CALENDAR_RE.search(text)), bool(_FISCAL_RE.search(text))
        if cal != fis:
            add("insuranceDetails.calendarorfiscal", "Calendar" if cal else "Fiscal", "plan",
                "benefits_search limitations", "Calendar/Fiscal Year")

    # FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? — whether the deductible applies
    # to preventive / diagnostic work is decided code by code (D0120's, D0220's
    # benefit), for the plan's one deductible, so the family answers are the
    # individual ones (as Star's other carriers, 11/30). Not the deductible's
    # treatment-type list: that is its general scope, which names Diagnostic on
    # plans that waive it for diagnostic codes. Only where Delta lists a
    # family deductible.
    if any(re.search(r"\bfamily\b", str(r.get("type") or ""), re.I) for r in deductibles):
        for key, name, label in (("ded_prev", "familyDeductibleAppliesPrev", "Family Preventative?"),
                                 ("ded_diag", "familyDeductibleAppliesDiag", "Family Diagnostic?")):
            add(f"insuranceDetails.{name}", {"yes": "Yes", "no": "No"}.get(str(values.get(key) or "").strip().lower()),
                "plan", key, label)

    # Ortho Maximum Covered — a lifetime maximum naming Orthodontics (the one
    # whose amount fills Ortho Maximum$) → Lifetime; orthodontics only under a
    # calendar / contract maximum → Yearly.
    ortho = [r for r in maximums if any("orthodont" in str(t).lower() for t in r.get("treatment_types") or [])]
    # Only a maximum the network searched has (12/15, appt 376906: a lifetime
    # ortho maximum for PPO dentists only is not an out-of-network plan's).
    from sabrina.star_dental.portals.delta_dental import _dd_names_network, _dd_network_kind
    network = str(tabs.get("benefits_search_network") or "")
    if (_dd_network_kind(network) and any(r.get("networks") for r in ortho)
            and not _dd_names_network(ortho, network)):
        ortho = []
    kinds = [str(r.get("type") or "").lower() for r in ortho]
    add("benefitsInfo.orthoMaximumCovered",
        "Lifetime" if any("lifetime" in k for k in kinds)
        else "Yearly" if any(re.search(r"calendar|contract|benefit|plan", k) for k in kinds) else None,
        "appointment", "overview.maximums[Orthodontics].type", "Ortho Maximum Covered")
    # "Is D8090 … a covered benefit?": only its Percentage is filled. The
    # Yes/No is left blank (tracker 12/17, user: "Keep it blank").
    out += _tracker_rows(raw, values)
    return out


def _tracker_rows(raw: dict, values: dict) -> list[dict]:
    """
    Web Extension Tracker, 12/17 (App 527432), besides the engine's defaults:

      * D0430 PA-additional row: leave its Frequency blank.
      * D0230: keep the portal Frequency when the portal states it (12/22 observation).
      * D0150 freq per provider?: default to 1XProvider (12/22 observation).
      * D2391-D2394 composite/resin: Percentage and Frequency fill from the portal.
      * Crown Downgrade based on material?: left blank.
      * D8080/D8090 comprehensive orthodontic covered answers: left blank.
      * Subscriber / Dependent Age Limit?: 99 where that class's ortho code
        (D8090 / D8080) is covered, the website gives it age limits "None" and
        the reader found no other age.
    """
    from ...prefill import tracker_1217
    entries = {str(e.get("code") or "").upper().strip(): e
               for e in (raw.get("tabs") or {}).get("benefits_search") or [] if isinstance(e, dict)}

    def text(code, key):
        return " ".join(str(r.get(key) or "") for r in (entries.get(code) or {}).get("rows") or []
                        if isinstance(r, dict)).strip()

    out = tracker_1217(values)
    missing = _frequency_not_available(values, entries)
    pa_codes = {"D0430"}
    out += [item for item in missing if item["code"] not in pa_codes]
    for code in pa_codes:
        out.append({"code": code, "column": "frequency", "value": None, "replace": True,
                    "level": "plan", "source": "tracker 12/21", "label": f"PA - {code} Frequency"})
    out.append({"code": "D0150freqperprovider?", "column": "frequency", "value": "1XProvider",
                "replace": True, "level": "plan", "source": "user observation 12/22/2026",
                "label": "D0150 freq per provider?"})
    # DD INS tracker observation: these rows keep every other benefit field,
    # but their Frequency cells are left blank.
    for code in ("D1351", "D1510", "D1516", "D1206", "D1208"):
        out.append({"code": "D1516" if code == "D1510" else code,
                    "column": "frequency", "value": None, "replace": True,
                    "level": "plan", "source": "DD INS tracker observation",
                    "label": f"{code} Frequency"})
    for code in ("D2391", "D2392", "D2393", "D2394"):
        for column in ("history", "ageLimit", "covered"):
            out.append({"code": code, "column": column, "value": None, "replace": True,
                        "level": "plan", "source": "tracker 12/21", "label": f"{code} {column}"})
    out.append({"question": "CrownDowngradebasedonmaterial?", "value": None, "replace": True,
                "level": "plan", "source": "tracker 12/21", "label": "Crown Downgrade based on material?"})
    for code in ("D8080", "D8090"):
        out.append({"code": code, "column": "covered", "value": None, "replace": True,
                    "level": "plan", "source": "tracker 12/21",
                    "label": f"Is {code} Comprehensive orthodontic treatment a covered benefit?"})
    for key, row, code, pct in (("subscriber_age_limit", "SubscriberAgeLimit?", "D8090", "d8090"),
                                ("dep_age_limit", "DependentAgeLimit?", "D8080", "ortho_coverage")):
        if key not in values and _covered(values.get(pct)) and text(code, "age_limits").lower() == "none":
            out.append({"code": row, "column": "ageLimit", "value": "99", "level": "plan",
                        "source": f"{code} age limits None", "label": "Ortho " + row.replace("AgeLimit?", " Age Limit?")})
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  WAITING PERIODS (ported from Smile's DD INS prefill, 12/02)
# ══════════════════════════════════════════════════════════════════════════════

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
    waiting period is recorded, not only one still running). Ported from
    Smile's DD INS prefill 12/02: Star's fill answered "No" with no rows on
    plans with a Basic or Major waiting period.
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
