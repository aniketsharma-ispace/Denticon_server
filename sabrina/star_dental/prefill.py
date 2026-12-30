"""
Star Dental — prefilling Sabrina's Fill Form from a portal export.

Star Dental's own copy of sabrina/smile_partners/prefill.py (one folder per
client: a change here never reaches Smile Partners). Sabrina ClientID 19;
main.py sends a Fill Form here when the page says so.

What differs from Smile Partners, read off Star Dental's Insurance Plan
Breakdown (Material/Sabrinaa Int/stardental.pdf, 11/26):

  * Star's yes/no rows: D0120 and D0140 share freq?, FMX and Pano share
    freq?, Prophy and Perio maintenance share freq?, D9944 Bruxism only?,
    Posterior composite downgrade?, Crown Downgrade based on material?, Are
    major paid at prep or seat date? (GRID_QUESTIONS).
  * D4341's quad count is its own row, "SRP Quads per day?", not a Quads
    column; D0150 freq per provider? sits in the Frequency column.
  * Orthodontics has Subscriber / Dependent Age Limit? rows, a "Coverage" row
    and a separate "Orthodontics Child D8080" row (GRID_ROWS).
  * Rows whose label has no D-code ("Diagnostic: XraysBitewings", "Implant
    Crown 6104") also carry the label as an alias for the panel to try.

Input names are Sabrina's own and assumed to follow the Smile Partners form
(`insuranceDetails.*`, `<GUID>_<code or label>_<column>`). Anything the
panel cannot find on Star's form is listed under Details as "not on this
form", never forced.

The audit already works out, field by field, what the portal says in the
sheet's own words (`carriers/<carrier>/portal.py`). Prefill asks the same
question and skips the comparison: every value the portal states is sent to
the extension with the Fill Form field it belongs in. Every rule fixed for
the audit therefore applies here too, and the two cannot drift apart.

    audit:    portal value  vs  Sabrina sheet value  → match / mismatch
    prefill:  portal value  →   Sabrina Fill Form field

What this module adds is only the last step:

  * FORM_FIELDS maps a spec key to the Fill Form input's `name`.
  * `_form_value` rewrites a value the way the form expects it (1250.00, not
    "1,250.00"; 11/11/2026, not 11/11/26; NC for Not Covered).
  * Each field is tagged `plan` or `appointment`. An existing plan already
    carries the plan-level fields, so the extension fills only appointment
    fields there (met amounts, max used, history dates).

The network the user picked on the form (IN OR OON) decides which benefits
are read, exactly as the sheet's In Network field does for the audit.

Fields the user decides are never filled: In or Out, fee schedule, payer name
and ID (type-to-search, returned as hints), eligibility, mode of verification
and notes. Demographic values are returned as `checks` for the extension to
compare against the page, never to overwrite it.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules


# ══════════════════════════════════════════════════════════════════════════════
#  SPEC KEY → FILL FORM FIELD
# ══════════════════════════════════════════════════════════════════════════════
#
# Field names as Smile Partners' Fill Form names them (read off the live form,
# 11/2026); Star Dental's form is Sabrina's too and assumed to name them the
# same. The benefits grid is not listed here: its inputs are named
# `<GUID>_<CODE>_<column>`, so they are built from the code (`_grid_target`).
#
# level: "plan" fields come with an existing plan; "appointment" fields change
# every visit and are filled for both existing and new plans.

FORM_FIELDS: dict[str, tuple[str, str]] = {
    # ── Insurance details (plan) ─────────────────────────────────────────────
    "plan_year_start": ("insuranceDetails.planMonth",                       "plan"),
    "group_name":      ("insuranceDetails.groupName",                       "plan"),
    "group_number":    ("insuranceDetails.groupNumber",                     "plan"),
    "ded_prev":        ("insuranceDetails.individualDeductibleAppliesPrev", "plan"),
    "ded_diag":        ("insuranceDetails.individualDeductibleAppliesDiag", "plan"),
    "oon_benefits":    ("insuranceDetails.planHasOonBenefits",              "plan"),
    "cob":             ("insuranceDetails.coordinationOfBenefits",          "plan"),
    "indiv_ded":       ("insuranceDetails.individualDeductible",            "plan"),
    "family_ded":      ("insuranceDetails.familyDeductible",                "plan"),
    "yearly_max":      ("insuranceDetails.yearlyMaxAmount",                 "plan"),
    "pct_prev":        ("insuranceDetails.preventive",                      "plan"),
    "pct_basic":       ("insuranceDetails.basic",                           "plan"),
    "pct_major":       ("insuranceDetails.major",                           "plan"),
    "waiting_period":  ("insuranceDetails.waitingPeriodFlag",               "plan"),

    # ── Benefit info (appointment) ───────────────────────────────────────────
    "eff_date":        ("benefitsInfo.effectiveDate",                       "appointment"),
    # Star prints Eligibility Term Date; Smile's form calls it expirationDate.
    "term_date":       ("benefitsInfo.expirationDate",                      "appointment"),
    "indiv_ded_paid":  ("benefitsInfo.individualMetAmount",                 "appointment"),
    "family_ded_paid": ("benefitsInfo.familyMetAmount",                     "appointment"),
    "yearly_max_paid": ("benefitsInfo.yearlyMaxUsed",                       "appointment"),
    "ortho_max":       ("benefitsInfo.orthoMaximumAmount",                  "appointment"),
    "ortho_max_paid":  ("benefitsInfo.orthoUsedAmount",                     "appointment"),
    "ortho_ded":       ("benefitsInfo.orthoDedAmount",                      "appointment"),
    "ortho_ded_paid":  ("benefitsInfo.orthoDedMetAmount",                   "appointment"),
}

# The yes/no questions inside the benefits grid (`<GUID>_<question>_covered`).
# Sabrina names a question row by its label without spaces (Smile Partners:
# "Does Missing Tooth Clause Apply?" → DoesMissingToothClauseApply?), so
# Star's are its sheet labels written that way. The panel matches the end of
# the name and ignores case.
GRID_QUESTIONS: dict[str, str] = {
    "missing_tooth":                 "DoesMissingToothClauseApply?",
    "major_paid_on":                 "Aremajorpaidatpreporseatdate?",
    # The Toolkit's spec names the same question major_payment_timing.
    "major_payment_timing":          "Aremajorpaidatpreporseatdate?",
    "posterior_composite_downgrade": "Posteriorcompositedowngrade?",
    "porcelain_posterior_downgrade": "CrownDowngradebasedonmaterial?",
    "d0120_d0140_share_freq":        "D0120andD0140sharefreq?",
    "fmx_pano_share_freq":           "FMXandPanosharefreq?",
    "prophy_perio_share_freq":       "ProphyandPeriomaintenancesharefreq?",
    "d9944_bruxism_only":            "D9944Bruxismonly?",
    # D4341's quad count: its own row on Star's sheet (Coverage column), not
    # a Quads column as on Smile's. The Toolkit reads it as srp_quads_per_day.
    "srp_quads_per_day":             "SRPQuadsperday?",
    "d4341__age":                    "SRPQuadsperday?",
}

# A question's answer in Star's words: its sheet prints "Seat" / "Prep" where
# the readers (and Smile's form) say "Seat Date" / "Prep Date".
_QUESTION_WORDS: dict[str, dict[str, str]] = {
    "Aremajorpaidatpreporseatdate?": {"seat date": "Seat", "prep date": "Prep"},
}

# Other names a question may have on Star's form (the spec label written the
# Smile way), tried after the one above.
QUESTION_ALIASES: dict[str, list[str]] = {
    "Aremajorpaidatpreporseatdate?":  ["AreMajorServicesPaidonPreporSeatdate?"],
    "Posteriorcompositedowngrade?":   ["ArePosteriorCompositesDowngradedToAmalgam?"],
    "CrownDowngradebasedonmaterial?": ["ArePosteriorCrownsDowngraded?"],
}

# Star's grid rows that are not a CDT code's row: spec key → (row, column).
GRID_ROWS: dict[str, tuple[str, str]] = {
    "d0150_freq_per_provider": ("D0150freqperprovider?", "frequency"),
    # The Toolkit's spec spells the same row d0150_fee_per_provider.
    "d0150_fee_per_provider":  ("D0150freqperprovider?", "frequency"),
    "subscriber_age_limit":    ("SubscriberAgeLimit?",   "ageLimit"),
    "dep_age_limit":           ("DependentAgeLimit?",    "ageLimit"),
    "dependent_age_limit":     ("DependentAgeLimit?",    "ageLimit"),
}


def tracker_1217(values: dict) -> list[dict]:
    """
    Web Extension Tracker, 12/17: what DD INS and the Toolkit fill alike. Their
    form_only adds it. Neither portal states a family maximum or a
    pre-authorization amount, so these are the BPO's standard values: FAMILY
    MAX 0, FAMILY MAX USED 0 and PRE-AUTHORIZE OVER 300.

    SRP Quads per day? no longer gets the tracker's standard 4 for a covered
    D4341 (user 12/21: "Need to be left blank"). The Toolkit also drops a
    same-day count the website states (user 12/23).
    """
    return [{"name": name, "value": value, "level": level, "source": "default (tracker 12/17)", "label": label}
            for name, value, level, label in (
                ("insuranceDetails.familyMaxAmount", "0", "plan", "Family Max"),
                ("benefitsInfo.familyMaxUsed", "0", "appointment", "Family Max Used"),
                ("insuranceDetails.preAuthRequiredAmount", "300", "plan", "Pre-Authorize Over"))]


# The label the operator sees on each row of Star's form, as the panel reads
# it (its Details list: "SRP Quads per day? · Quads"). The panel falls back to
# these when no input is named as above — BPO data check 11/30 (Tyler Wright,
# Cigna): the question rows, Coverage, "Is D8090 … a covered benefit?" and
# Dependent Age Limit? were "not on this form" under the guessed names. `*` is
# anything; case, spaces and punctuation are ignored; a grid cell also needs
# its column. A CDT code's row ends with the code ("Restorative Onlay / Inlay
# D2610", "Adjunct D9630", "D6240").
QUESTION_LABELS: dict[str, list[str]] = {
    "DoesMissingToothClauseApply?":        ["Does Missing Tooth Clause Apply?*"],
    "Aremajorpaidatpreporseatdate?":       ["Are major paid at prep or seat date?*"],
    "Posteriorcompositedowngrade?":        ["Posterior composite downgrade?*"],
    "CrownDowngradebasedonmaterial?":      ["Crown Downgrade based on material?*"],
    "D0120andD0140sharefreq?":             ["D0120 and D0140 share freq?*"],
    "FMXandPanosharefreq?":                ["FMX and Pano share freq?*"],
    "ProphyandPeriomaintenancesharefreq?": ["Prophy and Perio maintenance share freq?*"],
    "D9944Bruxismonly?":                   ["D9944 Bruxism only?*", "Is this for Bruxism Only?*", "*Bruxism only*"],
    "SRPQuadsperday?":                     ["SRP Quads per day?*"],
}
ROW_LABELS: dict[str, list[str]] = {
    "D0150freqperprovider?": ["D0150 freq per provider?*"],
    "SubscriberAgeLimit?":   ["Subscriber Age Limit?*"],
    "DependentAgeLimit?":    ["Dependent Age Limit?*"],
    "Coverage":              ["Coverage"],
    "D8090":                 ["Is D8090*", "*D8090"],
    "D2391":                 ["D2391 Composite Fillings*", "*D2391*"],
    # Rows whose label doesn't end with "D" + code — BPO's check of the live
    # UAT form against the All Clients Excel (30-Nov-2026): "Xray_Bitewings",
    # "Implant Crown 6104", "Implant 6190".
    "D0274":                 ["*D0274", "Xray_Bitewings*"],
    "D6104":                 ["*D6104", "*6104"],
    "D6190":                 ["*D6190", "*6190"],
}


def _form_labels(item: dict) -> list[str]:
    if item.get("question"):
        return QUESTION_LABELS.get(item["question"], [])
    code = str(item.get("code") or "")
    if code in ROW_LABELS:
        return ROW_LABELS[code]
    return [f"*{code}"] if re.fullmatch(r"D\d{4}", code) else []


# Cells Star's form doesn't have, though Star's audit spec reads them: never
# sent, so they aren't listed "not on this form" (11/30 Details list: D1208
# has no History cell; it is not among the blank cells either).
_NOT_ON_FORM = {("D1208", "history")}

# A code row whose label on Star's sheet has no D-code, or another one: the
# row may be named by its label instead. Tried after the code.
GRID_ALIASES: dict[str, list[str]] = {
    # The live form labels the row "Xray_Bitewings" (30-Nov-2026), as
    # Jefferson's, KidsCare's and Marquee's forms do.
    "D0274": ["Xray_Bitewings", "Diagnostic:XraysBitewings"],
    "D2391": ["D2391CompositeFillings"],
    "D6104": ["6104", "ImplantCrown6104"],
    "D6190": ["6190", "Implant6190"],
}

# Orthodontics' "Coverage" row: the plan's ortho %, which the spec reads as
# ortho_coverage (D8080). Star also prints "Orthodontics Child D8080" as a
# row of its own, so both rows get it.
_ORTHO_COVERAGE_ROW = ("Coverage", ["Orthocoverage"])

# Spec aspect → grid column. D4341's "age" row is its quad count, which the
# Fill Form keeps in a column of its own.
_GRID_COLUMN = {"pct": "percentage", "freq": "frequency", "age": "ageLimit", "hist": "history"}

# Read for the extension to check against the page, never filled.
_CHECK_KEYS = ("member_id", "patient_name", "patient_dob", "subscriber_name", "subscriber_dob")

# Shown to the user for the type-to-search fields the extension cannot pick.
_HINT_KEYS = {
    "ins_name":    "PMS Payer Name",
    "payor_id":    "INS E-Claim Payer ID",
    "ins_address": "Insurance address",
    "ins_phone":   "Insurance phone",
}

_NETWORKS = {"in": "In", "out": "Out", "oon": "Out"}

NETWORK_NEEDED = "Choose In or Out of network on the Fill Form first."


def _carrier_vocabulary(portal_raw: dict):
    """The carrier folder's own vocabulary module, or None for the sheet's."""
    try:
        _key, rules = carrier_rules(portal_raw)
        return import_module(f"{rules.__name__}.vocabulary")
    except Exception:
        return None


def carrier_prefill(portal_raw: dict):
    """
    The carrier folder's own prefill module (carriers/<carrier>/prefill.py), or
    None when it has none. Each carrier keeps its Fill Form extras there, so
    people working on different carriers never edit the same file:

      form_only(view, values) -> [field, …]   Relation, Plan Type, … (optional)
                                              values["_raw"] is the export as sent.
                                              An item with "question" goes to the
                                              grid questions, one with "code" and
                                              "column" to the grid; the rest are
                                              plain fields.
      FORM_ONLY_SPEC          [spec row, …]   rows read exactly like the audit's
                                              spec rows but filled only, never
                                              audited: Fill Form cells the sheet
                                              doesn't print (optional)
      waiting_periods(view)   -> [row, …]     Basic / Major rows    (optional)
      scrape_network(raw)     -> "In"/"Out"   the network the scrape was taken
                                              for, when the portal scrapes one
                                              network only (Cigna)   (optional)
      form_frequency(value)   -> str | None   a grid Frequency in the carrier's
                                              own words ("1X60Months" for MetLife's
                                              "1 TIME IN 60 MONTHS"); None falls
                                              back to the shared reading (optional)
    """
    try:
        _key, rules = carrier_rules(portal_raw)
    except Exception:
        return None
    name = f"{rules.__name__}.prefill"
    try:
        return import_module(name)
    except ModuleNotFoundError as e:
        if e.name == name:          # the carrier simply has no prefill file
            return None
        raise


def _hook(module, name):
    fn = getattr(module, name, None) if module else None
    return fn if callable(fn) else None


def scrape_network(portal_raw: dict) -> str | None:
    """
    "In" / "Out" when the scrape was taken for one network only (Cigna), else
    None — the scrape holds both and the user's IN OR OON pick decides.
    """
    reader = _hook(carrier_prefill(portal_raw), "scrape_network")
    if not reader:
        return None
    try:
        found = reader(portal_raw)
    except Exception:
        return None
    return found if found in ("In", "Out") else None


# ══════════════════════════════════════════════════════════════════════════════
#  PORTAL SIDE — the audit's own readers
# ══════════════════════════════════════════════════════════════════════════════

def portal_values(portal_raw: dict, network: str) -> tuple[str, dict, list[dict]]:
    """
    (carrier, {spec key: portal value}, spec) for one network.

    Runs the carrier folder's portal side exactly as the audit does, with
    the network standing in for the sheet's In Network answer. Raises
    ValueError for an export from a portal with no folder, or a bad network.
    """
    net = _NETWORKS.get(str(network or "").strip().lower())
    if not net:
        raise ValueError(NETWORK_NEEDED)

    key, rules = carrier_rules(portal_raw)
    portal = import_module(f"{rules.__name__}.portal")
    spec = import_module(f"{rules.__name__}.spec")._SPEC
    # Fill Form cells the sheet doesn't print: read the same way, never audited.
    extra = getattr(carrier_prefill(portal_raw), "FORM_ONLY_SPEC", None) or []
    spec = list(spec) + [f for f in extra if f["key"] not in {s["key"] for s in spec}]

    # The audit's In Network answer, as the sheet would state it.
    sheet = {"in_network": net}
    for_sheet = getattr(portal, "_portal_for_sheet", None)
    raw = for_sheet(portal_raw, sheet) if for_sheet else portal_raw
    bd = portal._portal_breakdown(raw)
    norm = portal._portal_normalized(raw)
    bd_for_sheet = getattr(portal, "_breakdown_for_sheet", None)
    if bd_for_sheet:
        bd = bd_for_sheet(bd, norm)

    values = {}
    for field in spec:
        try:
            value = portal._portal_value(field, bd, norm, sheet.get(field["key"]))
        except Exception:          # one unreadable field must not sink the rest
            value = None
        if value is not None and str(value).strip() != "":
            values[field["key"]] = str(value).strip()
    # The network-specific view and the export as sent, for the form-only readers below.
    values["_view"] = norm
    values["_raw"] = raw
    return key, values, spec


# ══════════════════════════════════════════════════════════════════════════════
#  FORM-ONLY FIELDS — on the Fill Form but not on the Sabrina sheet
# ══════════════════════════════════════════════════════════════════════════════
#
# The audit never needed these (the sheet doesn't print them), so each carrier
# reads them in its own folder: carriers/<carrier>/prefill.py, form_only().
# A carrier without one simply leaves them to the user.

# ══════════════════════════════════════════════════════════════════════════════
#  WAITING PERIODS — the Period / Months-Years / Applies To rows
# ══════════════════════════════════════════════════════════════════════════════
#
# Only Basic and Major get a waiting period row (business team, 11/2026), each
# read off a representative code; the first code that states one is used.
# Each carrier reads them in carriers/<carrier>/prefill.py, waiting_periods().

_WAITING_CODES = (
    ("Basic", ("D2160", "D2391")),     # amalgam filling, else composite
    ("Major", ("D2740",)),             # crown
)


def _waiting_period(text) -> tuple[str, str] | None:
    """'6 months' → ('6', 'Months'), '1 year' → ('1', 'Years'); None when not stated."""
    m = re.search(r"(\d+)\s*(month|year)", str(text or ""), re.IGNORECASE)
    if not m:
        return None
    return m.group(1), "Months" if m.group(2).lower() == "month" else "Years"


# ══════════════════════════════════════════════════════════════════════════════
#  FORM SIDE — writing a value the way the Fill Form takes it
# ══════════════════════════════════════════════════════════════════════════════

MONEY_CAP = 99999


def _money(value) -> str | None:
    """
    '$1,250.00' → '1250', '$154.37' → '154.37'.

    Sabrina refuses commas and a '.00' on whole amounts (a plan with 50.00 /
    150.00 / 2000.00 would not save), so whole amounts go as plain numbers;
    real cents are kept rather than rounded away.
    """
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", str(value))
    if not m:
        return None
    amount = round(float(m.group(0).replace(",", "")), 2)
    # Portals write "no maximum" as 9999999.99; Sabrina takes 99999 at most
    # (BPO feedback, 11/2026).
    amount = min(amount, MONEY_CAP)
    return str(int(amount)) if amount.is_integer() else f"{amount:.2f}"


def _not_covered(value) -> bool:
    return re.sub(r"[^a-z]", "", str(value).lower()) in ("notcovered", "nc")


def _pct_number(value) -> str | None:
    """'80%' → '80' for the Insurance Details number inputs; Not Covered → '0'."""
    if _not_covered(value):
        return "0"
    m = re.search(r"\d+(?:\.\d+)?", str(value))
    if not m:
        return None
    n = float(m.group(0))
    return str(int(n)) if n.is_integer() else str(n)


def _pct_option(value) -> str | None:
    """'80%' → '80%', '0%' → '0': the grid's Percentage options."""
    n = _pct_number(value)
    if n is None:
        return None
    return "0" if float(n) == 0 else f"{n}%"


def _date(value) -> str | None:
    """'11/11/26' or '2026-11-11' → '11/11/2026'."""
    text = str(value).strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})$", text)
    if m:
        year = m.group(3)
        if len(year) == 2:
            year = "20" + year
        return f"{int(m.group(1)):02d}/{int(m.group(2)):02d}/{year}"
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if m:
        return f"{m.group(2)}/{m.group(3)}/{m.group(1)}"
    return None


def _history(value) -> str | None:
    """
    One or more service dates, or NH. A dash means nothing to fill.

    Cigna's reader lists a code's dates one per line ("06/10/2026\\n01/12/2026"),
    so a new line separates dates too, as on every other client (BPO 12/22,
    Star Cigna: D1110 / D4910 with two or more visits read as no date, NH).
    """
    text = str(value).strip()
    if text.upper() in ("NH", "NO HISTORY"):
        return "NH"
    dates = [_date(d) for d in re.split(r"[,;\n]\s*", text)]
    dates = [d for d in dates if d]
    return ", ".join(dates) if dates else None


_FREQ_WORDS = {
    "NOT COVERED": "NC",
    "NO FREQUENCY": "No Frequency",
    "FREQUENCY NOT AVAILABLE": "No Frequency",
}


def _frequency(value, vocab=None) -> str | None:
    """
    The portal's frequency as the form's option: '2X1Year', 'NC', 'No Frequency'.

    Aetna's reader already speaks the form's words; Cigna's states its own
    ("Twice Per Calendar Year", "Once Per 36 Consecutive Months"), read here by
    the audit's frequency parser — the carrier's own vocabulary module when
    given (Cigna's knows its quirks, e.g. "Once Per Life time"), else the sheet's.
    """
    text = str(value).strip()
    if not text or text in ("—", "-"):
        return None
    if text.upper() in _FREQ_WORDS:
        return _FREQ_WORDS[text.upper()]
    span = re.fullmatch(r"(\d+)X(\d+)(Year|Month|Day)s?", text, re.IGNORECASE)
    if span:
        # "1 Unit, per 999 Months" is the portal's way of saying once per
        # lifetime (BPO feedback, 11/25: D4355 → 1xLifetime).
        months = int(span.group(2)) * {"year": 12, "month": 1, "day": 1 / 30}[span.group(3).lower()]
        return f"{span.group(1)}XLifetime" if months >= 999 else text
    if vocab is None:
        from .sheet import vocabulary as vocab
    _num_frequency = vocab._num_frequency
    _FREQ_NOT_COVERED, _FREQ_UNLIMITED, _FREQ_PREDETERMINATION = (
        vocab._FREQ_NOT_COVERED, vocab._FREQ_UNLIMITED, vocab._FREQ_PREDETERMINATION)
    try:
        parsed = _num_frequency(text)
    except Exception:
        parsed = None
    if parsed == _FREQ_NOT_COVERED:
        return "NC"
    if parsed == _FREQ_UNLIMITED:
        return "No Frequency"
    if parsed == _FREQ_PREDETERMINATION:
        return "Pre-D"
    if parsed and len(parsed) == 2 and isinstance(parsed[0], int):
        count, span = parsed
        if span == "lifetime":
            return f"{count}XLifetime"
        span = int(span)
        return f"{count}X{span // 12}Year" if span % 12 == 0 else f"{count}X{span}Month"
    return text


# Age cells where Cigna's "Exclude after age N" fills the next age, N + 1,
# Star Cigna only: sealant D1351 (BPO 12/24, Prod appt 547573: "Exclude after
# age 13", update 14) and, since user 12/24, fluoride D1206 / D1208 too
# ("Exclude after age 18" → 19). Jefferson Cigna keeps the stated age.
_NEXT_AGE_KEYS = {"d1351__age", "d1206__age", "d1208__age"}


def _age_limit(value, next_age: bool = False) -> str | None:
    """
    An age-limit input: '14'. Cigna states it as 'Exclude after age 18'.

    `next_age` (Star Cigna D1351 / D1206 / D1208, _NEXT_AGE_KEYS): "Exclude
    after age 13" → 14, "Exclude after age 18" → 19.
    """
    text = str(value).strip()
    if re.fullmatch(r"\d+|STR|Pre-D", text):
        return text
    if next_age:
        m = re.search(r"exclude[sd]?\s+after\s+age\s+(\d{1,3})", text, re.IGNORECASE)
        if m:
            return str(int(m.group(1)) + 1)
    m = re.search(r"(?:exclude[sd]?\s+after|to|thru|through|under|up\s+to)\s+age\s+(\d{1,3})",
                  text, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.fullmatch(r"\s*\d{1,3}\s*[-–]\s*(\d{1,3})\s*", text)
    return m.group(1) if m else None


def _yesno(value) -> str | None:
    text = str(value).strip().lower()
    if text in ("yes", "y", "true"):
        return "Yes"
    if text in ("no", "n", "false"):
        return "No"
    return None


# COORDINATION OF BENEFITS is a dropdown: the portal's wording → its option.
# Star's copy of the team rule of 11/26 (RULES.md; Smile Partners has its own).
_COB_OPTIONS = (
    (r"non[\s-]*dup", "Non-Duplicate"),
    (r"carve[\s-]*out", "Carve-Out Clause"),
    (r"maintenance\s+of\s+benefits|\bMOB\b", "Maintenance of Benefits"),
    (r"up\s*to\s+the\s+allowable|allowable", "Upto the Allowable"),
    (r"traditional", "Traditional"),
    (r"standard|primary", "Standard"),
)


def _cob_option(value) -> str | None:
    text = str(value or "").strip()
    return next((option for pattern, option in _COB_OPTIONS
                 if re.search(pattern, text, re.IGNORECASE)), None)


def _form_value(spec_key: str, kind: str, aspect: str | None, value, vocab=None,
                carrier: str | None = None) -> str | None:
    """A portal value rewritten for its Fill Form input, or None to leave it empty."""
    if spec_key == "cob":
        return _cob_option(value)
    if aspect == "hist":
        return _history(value)
    if aspect == "freq":
        return _frequency(value, vocab)
    if aspect == "age":
        return _age_limit(value, next_age=carrier == "cigna" and spec_key in _NEXT_AGE_KEYS)
    if aspect == "pct":
        return _pct_option(value)
    if kind == "money":
        return _money(value)
    if kind == "pct":
        return _pct_number(value)
    if kind == "date":
        return _date(value)
    if kind in ("yesno", "network"):
        return _yesno(value)
    text = str(value).strip()
    return text or None


def _grid_target(field: dict, by_key: dict) -> tuple[str, str] | None:
    """('D0120', 'frequency') for a benefits-grid field, or None."""
    if field.get("section") != "Coverage by CDT Code":
        return None
    parent = by_key.get(field.get("row_key") or field["key"]) or field
    src = parent.get("portal")
    if not (isinstance(src, tuple) and len(src) > 1 and src[0] == "code"):
        return None
    code = str(src[1]).upper()
    aspect = field.get("aspect") or "pct"
    if aspect == "age" and code == "D4341":
        return code, "quads"
    column = _GRID_COLUMN.get(aspect)
    return (code, column) if column else None


# Smile's engine rules the user asked for on this client (12/16): a 0% code's
# frequency is NC, a $0 deductible is met. They came with the DD INS / Toolkit /
# DD MO review, so the other carriers keep their own behaviour.
SMILE_DELTA_CARRIERS = ("delta_dental", "delta_toolkit", "delta_mo")

# MetLife fills by all of Smile's rules too (user 12/17: "make every MetLife of
# every client as Smile Partners"; that morning only its 0% codes did): 0% is
# NC, History NH where the portal gives no date, Age Limit 0 for a Not Covered
# code, a $0 deductible is met. On MetLife only, Smile's 12/08 Prep or Seat
# rule too (_major_not_covered).
SMILE_RULE_CARRIERS = SMILE_DELTA_CARRIERS + ("metlife",)

# "Are major paid at prep or seat date?" blank when Major (D2740) is not
# covered: MetLife (user 12/17, Smile's 12/08 rule) and Cigna (BPO 12/22).
PREP_SEAT_BLANK_CARRIERS = ("metlife", "cigna")

# Age Limit 99 on a covered code whose age the portal doesn't state (BPO 12/22,
# Star Cigna: "If code is covered and no age mentioned, then the age is 99").
COVERED_AGE_99_CARRIERS = ("cigna",)


# ══════════════════════════════════════════════════════════════════════════════
#  PUBLIC ENTRY POINT
# ══════════════════════════════════════════════════════════════════════════════

def build_prefill(portal_raw: dict, network: str) -> dict:
    """
    What the extension fills on Sabrina's Fill Form for this portal export.

    {
      "carrier": "aetna",
      "network": "In",
      "fields": [                       # plain inputs and dropdowns
        {"name": "insuranceDetails.yearlyMaxAmount", "value": "1250.00",
         "level": "plan", "source": "yearly_max"}, …],
      "grid": [                         # one entry per cell of the benefits grid
        {"code": "D0120", "column": "frequency", "value": "2X1Year",
         "level": "plan", "source": "d0120__freq"}, …],
      "questions": [                    # yes/no rows inside the grid
        {"question": "DoesMissingToothClauseApply?", "value": "Yes", …}, …],
      "checks": {"member_id": "W503349657", …},   # compare with the page, don't fill
      "hints":  {"INS E-Claim Payer ID": "60054", …},
    }

    Raises ValueError (→ HTTP 422) for an unsupported portal or no network.
    """
    # A scrape taken for one network (Cigna; Delta Dental and the Toolkit with
    # the network picked before the crawl) brings its own IN OR OON.
    scraped = scrape_network(portal_raw)
    picked = _NETWORKS.get(str(network or "").strip().lower())
    # A scrape holding both networks (Aetna) only suggests one: IN OR OON
    # already set on the form wins, and nothing is refused.
    if scraped and picked and getattr(carrier_prefill(portal_raw), "SCRAPE_HOLDS_BOTH_NETWORKS", False):
        scraped = None
    if scraped:
        if picked and picked != scraped:
            words = {"In": "in-network", "Out": "out-of-network"}
            raise ValueError(
                f"This portal scrape was taken for {words[scraped]} benefits only, but IN OR OON "
                f"on the form says {picked}. Change IN OR OON to {scraped}, or scrape the portal "
                f"again with an {words[picked]} option picked.")
        network = scraped
    carrier, values, spec = portal_values(portal_raw, network)
    by_key = {f["key"]: f for f in spec}
    net = _NETWORKS[str(network).strip().lower()]
    vocab = _carrier_vocabulary(portal_raw)
    hooks = carrier_prefill(portal_raw)
    freq_reader = _hook(hooks, "form_frequency")

    fields, grid, questions = [], [], []

    for field in spec:
        key = field["key"]
        if key not in values:
            continue
        raw = values[key]

        if key in FORM_FIELDS:
            name, level = FORM_FIELDS[key]
            value = _form_value(key, field["kind"], None, raw)
            if value is not None:
                fields.append({"name": name, "value": value, "level": level,
                               "source": key, "label": field["label"]})
            continue

        if key in GRID_QUESTIONS:
            value = _yesno(raw) if field["kind"] == "yesno" else str(raw).strip()
            name = GRID_QUESTIONS[key]
            if value and name in _QUESTION_WORDS:
                value = _QUESTION_WORDS[name].get(value.lower(), value)
            if value:
                item = {"question": name, "value": value,
                        "level": "plan", "source": key, "label": field["label"]}
                if QUESTION_ALIASES.get(name):
                    item["aliases"] = QUESTION_ALIASES[name]
                questions.append(item)
            continue

        if key in GRID_ROWS:
            row, column = GRID_ROWS[key]
            aspect = {"frequency": "freq", "ageLimit": "age"}[column]
            value = _form_value(key, field["kind"], aspect, raw, vocab)
            if value is not None:
                grid.append({"code": row, "column": column, "value": value, "level": "plan",
                             "source": key, "label": field["label"]})
            continue

        target = _grid_target(field, by_key)
        if target:
            code, column = target
            aspect = "pct" if column == "percentage" else field.get("aspect")
            value = None
            if column == "frequency" and freq_reader:
                try:
                    value = freq_reader(raw)
                except Exception:      # the shared reading below still applies
                    value = None
            if value is None:
                value = _form_value(key, field["kind"], aspect, raw, vocab, carrier)
            if value is not None:
                item = {"code": code, "column": column, "value": value,
                        # History changes every visit; the rest is the plan's.
                        "level": "appointment" if column == "history" else "plan",
                        "source": key, "label": field["label"]}
                if GRID_ALIASES.get(code):
                    item["aliases"] = GRID_ALIASES[code]
                grid.append(item)
                if key == "ortho_coverage":
                    row, aliases = _ORTHO_COVERAGE_ROW
                    grid.append(dict(item, code=row, aliases=aliases))

    smile_rules = carrier in SMILE_RULE_CARRIERS
    if smile_rules:
        grid = _zero_percent_not_covered(spec, by_key, grid)
    grid += _no_history(spec, by_key, grid)
    grid = _not_covered_ages(spec, by_key, grid)
    fields += _met_flags(values, zero_is_met=smile_rules)
    grid_hook = _hook(hooks, "adjust_grid")
    if grid_hook:
        grid = grid_hook(grid)
    reader = _hook(hooks, "form_only")
    if reader:
        try:
            extras = reader(values.get("_view") or {}, values) or []
        except Exception:          # a form-only extra must never sink the fill
            extras = []
        for item in extras:
            if item.get("question"):
                # As for a cell below: the carrier's own answer wins over the
                # spec's; a clear directive asks the browser to select blank.
                clear = item.get("clear") is True
                if item.pop("replace", False):
                    questions = [q for q in questions if q["question"] != item["question"]]
                    if item.get("value") in (None, "") and not clear:
                        continue
                questions.append(item)
            elif item.get("code") and item.get("column"):
                # The carrier's own reading wins over the spec's for this cell
                # (no value: the spec's reading is dropped, the cell left blank).
                if item.pop("replace", False):
                    grid = [g for g in grid if (g["code"], g["column"]) != (item["code"], item["column"])]
                if item.get("value") not in (None, ""):
                    grid.append(item)
            else:
                fields = _apply_field_extras(fields, [item])
    if carrier in COVERED_AGE_99_CARRIERS:
        grid = _covered_ages_99(spec, by_key, grid)
    # Major not covered leaves Prep or Seat blank (MetLife 12/17, Cigna 12/22).
    # Cigna (BPO 12/24, appt 441252): also when D2740 wasn't looked up and the
    # coinsurance table has the member paying 100% of Major Restorative.
    major_nc = _major_not_covered(grid) or (
        carrier == "cigna" and not _d2740_stated(grid) and _cigna_major_class_not_covered(portal_raw))
    if carrier in PREP_SEAT_BLANK_CARRIERS and major_nc:
        questions = [q for q in questions if q.get("source") not in _PREP_SEAT_KEYS]
    fields = _relation_self_or_spouse(fields)
    grid = [g for g in grid if (g["code"], g["column"]) not in _NOT_ON_FORM]
    for item in questions + grid:
        labels = _form_labels(item)
        if labels:
            item["form_labels"] = labels

    waiting = []
    wp_reader = _hook(hooks, "waiting_periods")
    if wp_reader:
        try:
            waiting = wp_reader(values.get("_view") or {})
        except Exception:          # never sink the fill
            waiting = []
    if carrier == "delta_dental":
        # Star DD INS leaves the waiting-period answer and all three detail cells blank.
        waiting = []
        fields = [f for f in fields if f["name"] != "insuranceDetails.waitingPeriodFlag"]
    elif waiting:
        # Rows only make sense under "Is there a waiting period = Yes".
        fields = [f for f in fields if f["name"] != "insuranceDetails.waitingPeriodFlag"]
        fields.append({"name": "insuranceDetails.waitingPeriodFlag", "value": "Yes", "level": "plan",
                       "source": "waiting_periods", "label": "Is there a waiting period"})

    checks = {k: values[k] for k in _CHECK_KEYS if k in values}
    hints = {label: values[k] for k, label in _HINT_KEYS.items() if k in values}
    # "Is there a waiting period" answered (Yes with rows, or No): nothing left.
    wait_flag = next((f["value"] for f in fields if f["name"] == "insuranceDetails.waitingPeriodFlag"), None)
    wait_done = bool(waiting) or str(wait_flag or "").strip().lower() == "no"
    # The payer name / ID are offered as "Pick yourself" hints: not again below.
    payer_hinted = "PMS Payer Name" in hints or "INS E-Claim Payer ID" in hints

    return {
        "carrier": carrier,
        "network": net,
        # True: the portal states the network (Cigna) — the extension sets IN OR OON.
        "network_from_scrape": bool(scraped),
        "fields": fields,
        "grid": grid,
        "questions": questions,
        "waiting_periods": waiting,       # [{applies_to, period, unit, source}], plan level
        "checks": checks,
        "hints": hints,
        "left_for_user": [
            *([] if scraped else ["IN OR OON"]), "INS Fee Schedule",
            *([] if payer_hinted else ["PMS Payer Name / INS E-Claim Payer ID"]),
            *([] if wait_done else ["Waiting period details (Period / Applies To)"]),
            "Eligibility", "Mode of verification", "Eligibility notes",
        ],
    }


# "Are Major Services Paid on Prep or Seat date?" and the client's own Prep /
# Seat rows, by the spec key that reads them.
_PREP_SEAT_KEYS = ("major_paid_on", "major_paid_prep", "major_paid_seat")


def _major_not_covered(grid: list) -> bool:
    """
    D2740 filled as NC / 0%: Major is not covered, so Prep or Seat is left blank
    (Smile's rule, BPO feedback 12/08; here for MetLife, user 12/17, and
    Cigna, BPO 12/22).
    """
    return any(g["code"] == "D2740" and str(g.get("value") or "").strip().upper() in
               (("NC",) if g["column"] == "frequency" else ("0", "0%") if g["column"] == "percentage" else ())
               for g in grid)


def _d2740_stated(grid: list) -> bool:
    """D2740's own % or frequency was read (its lookup answered)."""
    return any(g["code"] == "D2740" and g["column"] in ("percentage", "frequency") and g.get("value")
               for g in grid)


def _cigna_major_class_not_covered(portal_raw: dict) -> bool:
    """
    Cigna's coinsurance table: every Major Restorative row has the member
    paying 100% (the plan 0%). Used only when D2740 itself wasn't looked up.
    """
    rows = [r for r in (portal_raw or {}).get("coinsurance") or []
            if isinstance(r, dict) and "major" in str(r.get("category") or "").lower()]
    return bool(rows) and all(re.sub(r"\s", "", str(r.get("patient_pays") or "")) in ("100%", "100")
                              for r in rows)


def _zero_percent_not_covered(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    Frequency "NC" for every code whose Percentage is 0, whatever frequency
    the portal printed for it (user 12/09, BPO appointment 360592: MetLife's
    0% rows D5899, D6010, D6057, D6058, D5995 state frequency "NA" and were
    filled "No Frequency"; here 12/16, the Delta carriers): a 0% code is Not
    Covered, so the rules below treat it as any Not Covered code.
    A code whose row has no Frequency cell (Ortho Coverage) gets none.
    """
    zero = {g["code"] for g in grid
            if g["column"] == "percentage" and str(g["value"]).strip() == "0"}
    if not zero:
        return grid
    out = [{**g, "value": "NC"} if g["column"] == "frequency" and g["code"] in zero else g
           for g in grid]
    done = {g["code"] for g in out if g["column"] == "frequency"}
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "frequency" or target[0] not in zero or target[0] in done:
            continue
        done.add(target[0])
        out.append({"code": target[0], "column": "frequency", "value": "NC", "level": "plan",
                    "source": field["key"], "label": field["label"]})
    return out


def _no_history(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    History "NH" for a code the portal answered but gave no service date for,
    including a Not Covered code (BPO feedback, 11/2026: never leave history
    blank then). A code the scrape has nothing for at all stays blank, so the
    panel lists it to check.
    """
    answered = {g["code"] for g in grid if g["column"] != "history"}
    has_history = {g["code"] for g in grid if g["column"] == "history"}
    out = []
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "history":
            continue
        code = target[0]
        if code in answered and code not in has_history:
            has_history.add(code)
            out.append({"code": code, "column": "history", "value": "NH", "level": "appointment",
                        "source": field["key"], "label": field["label"]})
    return out


def _not_covered_ages(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    Age Limit "0" on every age cell whose code is Not Covered (frequency NC),
    replacing any age the portal printed for it (BPO feedback, 11/25: "update
    age 0 whenever a code is not covered"). Only the age cells the client's
    spec has (D1206, D1208, D1351, D1510, Ortho); D4341's age is Quads.
    """
    not_covered = {g["code"] for g in grid if g["column"] == "frequency" and g["value"] == "NC"}
    if not not_covered:
        return grid
    out = [g for g in grid if not (g["column"] == "ageLimit" and g["code"] in not_covered)]
    done = set()
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "ageLimit" or target[0] not in not_covered or target[0] in done:
            continue
        done.add(target[0])
        out.append({"code": target[0], "column": "ageLimit", "value": "0", "level": "plan",
                    "source": field["key"], "label": field["label"]})
    return out


def _covered_ages_99(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    Age Limit "99" on every age cell whose code is covered (a Percentage above
    0, Frequency not NC) and has no age of its own (BPO 12/22, Star Cigna).
    Not Covered codes keep their 0 (_not_covered_ages); D4341's age is Quads;
    a code with no Percentage (not looked up) stays blank.
    """
    pct = {g["code"]: str(g["value"]).strip() for g in grid if g["column"] == "percentage"}
    not_covered = {g["code"] for g in grid if g["column"] == "frequency" and g["value"] == "NC"}
    has_age = {g["code"] for g in grid if g["column"] == "ageLimit"}
    out = list(grid)
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "ageLimit":
            continue
        code = target[0]
        if code in has_age or code in not_covered or pct.get(code) in (None, "", "0"):
            continue
        has_age.add(code)
        out.append({"code": code, "column": "ageLimit", "value": "99", "level": "plan",
                    "source": f"{field['key']} (covered, no age stated: 99)", "label": field["label"]})
    return out


def _apply_field_extras(fields: list[dict], extras: list[dict]) -> list[dict]:
    """
    form_only's plain fields. One with "replace": True takes the place of the
    field of the same name the spec read (12/09, as Smile's engine); with no
    value, that field is dropped and left blank on the form. The others are
    added.
    """
    for item in extras:
        if item.pop("replace", False):
            fields = [f for f in fields if f["name"] != item["name"]]
            if item.get("value") in (None, ""):
                continue
        fields.append(item)
    return fields


# RELATION TO INSURED (BPO 12/17, Star only, every carrier): "if it's self in
# web capture Self, if it's spouse capture Spouse - if it does not match leave
# blank". A carrier's Child, Dependent or any other relation is not sent.
_RELATIONS_KEPT = {"self": "Self", "spouse": "Spouse"}


def _relation_self_or_spouse(fields: list[dict]) -> list[dict]:
    """Relation to Insured only when the portal's relation is Self or Spouse."""
    out = []
    for f in fields:
        if f["name"] == "demographic.relationToInsured":
            # A carrier's own Child, already checked (Cigna: under 18, user 12/18).
            if f.pop("keep_relation", False):
                out.append(f)
                continue
            kept = _RELATIONS_KEPT.get(str(f.get("value") or "").strip().lower())
            if not kept:
                continue
            f = dict(f, value=kept)
        out.append(f)
    return out


def _met_flags(values: dict, zero_is_met: bool = False) -> list[dict]:
    """
    INDIVIDUAL / FAMILY DEDUCTIBLE MET?, from the deductible and the amount
    met: Yes once the amount met reaches the deductible. `zero_is_met` (the
    Delta carriers, user 12/16, as Smile's 12/07 rule): a $0 deductible is met,
    Yes, whatever the amount met. Elsewhere a $0 deductible is left to the
    user. A deductible not read leaves it blank.
    """
    out = []
    for ded_key, paid_key, name, label in (
            ("indiv_ded", "indiv_ded_paid", "benefitsInfo.individualDeductibleMet",
             "Individual Deductible Met?"),
            ("family_ded", "family_ded_paid", "benefitsInfo.familyDeductibleMet",
             "Family Deductible Met?")):
        ded, paid = _money(values.get(ded_key) or ""), _money(values.get(paid_key) or "")
        if ded is None:
            continue
        if float(ded) <= 0:
            if not zero_is_met:
                continue
            met = "Yes"
        elif paid is None:
            continue
        else:
            met = "Yes" if float(paid) >= float(ded) else "No"
        out.append({"name": name, "value": met,
                    "level": "appointment", "source": f"{ded_key}+{paid_key}", "label": label})
    return out


def member_key(portal_raw: dict) -> tuple[str | None, str | None]:
    """(member ID, patient DOB) the portal states, for matching a stored scrape to a form."""
    from shared.scrape_store import norm_dob
    try:
        _carrier, values, _spec = portal_values(portal_raw, "In")
    except ValueError:
        return None, None
    # norm_dob, not _date: a DOB is in the past, so '02/03/90' is 1990, not 2090.
    # The DOB now decides between family members on one member ID, so the
    # century must be right.
    dob = values.get("patient_dob")
    return values.get("member_id"), norm_dob(dob) or dob

# ── 12/24: DD RI code lookups that all failed (user 12/24, every client) ─────
# Some DD RI scrapes come back with every code lookup NOT COVERED or LOOKUP
# UNAVAILABLE while the same export's benefit table pays (100% / 60% / 50%):
# the lookups failed for that member (6 stored scrapes on 12/23-24, Dentologie's
# Kensington Hatcher report). Filled as they are, every code went 0% / NC /
# age 0 and the "... a Covered Benefit?" answers No. On such an export the fill
# reads it without its code lookups: the code rows and the answers built from
# them stay blank, the plan's own fields and benefit-table readings still
# fill, and the panel lists a "Left for you" line asking for a new scrape.
# Fill Form only: the audits read the export as it is.
_DDRI_PAYING = re.compile(r"\b[1-9]\d*(?:\.\d+)?\s*%")
DDRI_LOOKUPS_FAILED = ("DD RI code rows: the website's code lookups failed for this member "
                       "(every code Not Covered, but the plan's benefit table pays). "
                       "Scrape DD RI again, then Fill.")


def _ddri_failed_holder(portal_raw):
    """The DD RI export (top level or inside portal_data) whose code lookups all failed, else None."""
    if not isinstance(portal_raw, dict):
        return None
    holders = [portal_raw]
    if isinstance(portal_raw.get("portal_data"), dict):
        holders.append(portal_raw["portal_data"])
    for holder in holders:
        if holder.get("ddri_data") is not True:
            continue
        coverage = holder.get("benefit_coverage")
        procedures = coverage.get("procedures") if isinstance(coverage, dict) else None
        if not isinstance(procedures, list) or not procedures:
            return None
        if any(isinstance(p, dict) and str(p.get("coverage_status") or "").strip().upper() == "COVERED"
               for p in procedures):
            return None
        paying = any(isinstance(s, dict) and _DDRI_PAYING.search(str(s.get("covered_at") or ""))
                     for c in holder.get("benefit_categories") or [] if isinstance(c, dict)
                     for s in c.get("services") or [])
        return holder if paying else None
    return None


def _without_ddri_lookups(portal_raw, holder):
    inner = dict(holder, benefit_coverage=dict(holder["benefit_coverage"], procedures=[]))
    return inner if holder is portal_raw else dict(portal_raw, portal_data=inner)


_build_prefill_before_ddri_guard = build_prefill


def build_prefill(portal_raw: dict, network: str) -> dict:
    holder = _ddri_failed_holder(portal_raw)
    if holder is None:
        return _build_prefill_before_ddri_guard(portal_raw, network)
    out = _build_prefill_before_ddri_guard(_without_ddri_lookups(portal_raw, holder), network)
    out["left_for_user"] = [DDRI_LOOKUPS_FAILED, *(out.get("left_for_user") or [])]
    out["ddri_lookups_failed"] = True
    # D4346's "NA" is the DD RI rule for a code the website gave no % for;
    # with every lookup failed the website said nothing, so it stays blank
    # (BPO appointment 398369, 12/28: "NA" where the website says 100%).
    out["grid"] = [x for x in out.get("grid") or []
                   if not (x.get("code") == "D4346" and x.get("column") == "percentage"
                           and x.get("value") == "NA")]
    return out
