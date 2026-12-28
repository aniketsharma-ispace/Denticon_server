"""
Riccobene Brush and Floss (Sabrina ClientID 17) — prefilling Sabrina's Fill
Form from a portal export.

The carrier layer is Smile Partners' (its 10 carriers), copied into
sabrina/riccobene and kept apart; rules marked shared and portal readings
stay, Smile's own business decisions are dropped. What the carriers read goes
through `_to_riccobene` onto Riccobene's rows (FORM_GRID / FORM_QUESTIONS,
from the live form's inputs on 12/14), or is dropped and listed under
`not_on_riccobene_form` where Riccobene's form has no such row or column.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules
from .sheet.spec import _SPEC as _SHEET_SPEC
from .transforms import riccobene_value


# ══════════════════════════════════════════════════════════════════════════════
#  SPEC KEY → FILL FORM FIELD
# ══════════════════════════════════════════════════════════════════════════════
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
    # DOES THE PLAN HAS OON COVERAGE?
    "oon_benefits":    ("insuranceDetails.planHasOonBenefits",              "plan"),
    # Coordination of Benefits: the dropdown, from the portal's COB rule.
    "cob":             ("insuranceDetails.coordinationOfBenefits",          "plan"),
    "indiv_ded":       ("insuranceDetails.individualDeductible",            "plan"),
    "family_ded":      ("insuranceDetails.familyDeductible",                "plan"),
    "yearly_max":      ("insuranceDetails.yearlyMaxAmount",                 "plan"),
    # PREVENTIVE(D0120)% / Diagnostic / Basic (D2160) / Major (D2740).
    # insuranceDetails.diagnostic is assumed by analogy with the other three.
    "pct_prev":        ("insuranceDetails.preventive",                      "plan"),
    "pct_diag":        ("insuranceDetails.diagnostic",                      "plan"),
    "pct_basic":       ("insuranceDetails.basic",                           "plan"),
    "pct_major":       ("insuranceDetails.major",                           "plan"),
    "waiting_period":  ("insuranceDetails.waitingPeriodFlag",               "plan"),

    # ── Benefit info (appointment) ───────────────────────────────────────────
    "eff_date":        ("benefitsInfo.effectiveDate",                       "appointment"),
    # EXPIRATION DATE (the sheet's Eligibility Term Date).
    "term_date":       ("benefitsInfo.expirationDate",                      "appointment"),
    "indiv_ded_paid":  ("benefitsInfo.individualMetAmount",                 "appointment"),
    "family_ded_paid": ("benefitsInfo.familyMetAmount",                     "appointment"),
    "yearly_max_paid": ("benefitsInfo.yearlyMaxUsed",                       "appointment"),
    # Lifetime Maximum $ / ORTHO USED AMOUNT. 
    "ortho_max":       ("benefitsInfo.orthoMaximumAmount",                  "appointment"),
    "ortho_max_paid":  ("benefitsInfo.orthoUsedAmount",                     "appointment"),
    # ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT (Riccobene's form, 12/14).
    "ortho_ded":       ("benefitsInfo.orthoDedAmount",                      "appointment"),
    "ortho_ded_paid":  ("benefitsInfo.orthoDedMetAmount",                   "appointment"),
}

# Not on Riccobene's form: the plan Diagnostic % (kept on the grid's
# "Diagnostic" row).
_NOT_ON_FORM_FIELDS = {
    "insuranceDetails.diagnostic",
}

FIELD_LABELS: dict[str, list[str]] = {
    "insuranceDetails.planHasOonBenefits":          ["DOES THE PLAN HAS OON COVERAGE?*", "*PLAN HAS OON COVERAGE*"],
    # "IS IT A PPO/INDEMNITY/HMO PLAN?" on the 12/28 form (DD INS / DD NJ
    # reports: blank while the server sent PPO).
    "insuranceDetails.planType":                    ["PLAN TYPE", "IS IT A PPO/INDEMNITY/HMO PLAN?*"],
    "insuranceDetails.familyDeductibleAppliesPrev": ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"],
    "insuranceDetails.familyDeductibleAppliesDiag": ["FAMILY DIAGNOSTIC?*"],
    # INS PLAN NAME (DD MO / Toolkit fill reports, 12/15); the name is Jefferson's guess.
    "insuranceDetails.planName":                    ["INS PLAN NAME*"],
}

# The ortho "$/%" (DD MO / Toolkit fill reports, 12/15). As on Jefferson's
# form (12/14), the input's name is not known; the panel finds it by its "$/%"
# label, a label of symbols only.
ORTHO_MAX_UNIT_FIELD = "benefitsInfo.orthoMaximumUnit"
FIELD_LABELS[ORTHO_MAX_UNIT_FIELD] = ["$/%"]

# POLICY NUMBER (DD NJ fill report, 12/15). The input's name is not known; the
# panel finds it by its label.
POLICY_NUMBER_FIELD = "insuranceDetails.policyNumber"
FIELD_LABELS[POLICY_NUMBER_FIELD] = ["POLICY NUMBER*"]

# Read for the form only (the sheet doesn't print them).
FORM_ONLY_SPEC: list[dict] = [
    {"key": "pct_prev",  "label": "Preventative (D0120)", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "Basic (D2160)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160", "D2140")},
    {"key": "pct_major", "label": "Major (D2740)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
    {"key": "cob",       "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions",
     "portal": "_cob"},
    # Scaling Root Planing's Quads column: the quad count each carrier reads.
    {"key": "d4341__quads", "label": "Scaling Root Planing · Quads", "kind": "agelimit",
     "section": "Coverage by CDT Code", "portal": "_d4341_quads",
     "derived": True, "row_key": "d4341", "aspect": "age"},
    # Frequency on rows the Excel gives a % only (the live form has the column).
    *[{"key": f"{code.lower()}__freq", "label": f"{code} · Frequency", "kind": "frequency",
       "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", code),
       "derived": True, "row_key": code.lower(), "aspect": "freq"}
      for code in ("D7921", "D7953")],
    {"key": "pct_prev_class",  "label": "Preventive class %", "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_prev"},
    {"key": "pct_basic_class", "label": "Basic class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_basic"},
    {"key": "pct_major_class", "label": "Major class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_major"},
    # D2930/D2931 (12/16 DD INS fill report: 1X24Months, 80%, age 16 left
    # blank). The All Clients Excel's Riccobene row 60 asks for its Frequency,
    # Coverage % and Age Restriction; Madhu's own-code sweep (ea0830e, 12/15)
    # set the spec row's portal to None, so it was never read. Read here for
    # the form only (the audit keeps his row): D2930, else D2931.
    {"key": "d2930_form", "label": "D2930/D2931", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D2930", "D2931")},
    *[{"key": f"d2930_form__{aspect}", "label": f"D2930/D2931 · {title}", "kind": kind,
       "section": "Coverage by CDT Code", "portal": ("codefield", field, "D2930", "D2931"),
       "derived": True, "row_key": "d2930_form", "aspect": aspect}
      for aspect, title, kind, field in (("freq", "Frequency", "frequency", "frequency_limit"),
                                         ("age", "Age Limit", "agelimit", "age_limit"))],
]


def _squash(label: str) -> str:
    """A label as Sabrina names its input: 'Is this for Bruxism Only?' → 'IsthisforBruxismOnly?'."""
    return re.sub(r"\s+", "", str(label))


# ══════════════════════════════════════════════════════════════════════════════
#  RICCOBENE'S GRID (the live Fill Form, 12/14: console list of the General
#  Breakdown tab's inputs, and screenshots of Endodontics / Periodontics /
#  Oral Surgery / Orthodontics)
# ══════════════════════════════════════════════════════════════════════════════
#
# Input row name → (form label, its columns). Rows whose input name the list
# didn't give (the other four tabs) are named by their code, as on the
# General Breakdown tab, and found by label when that name misses.
FORM_GRID: dict[str, tuple[str, set[str]]] = {
    # General Breakdown
    "Diagnostic":  ("Diagnostic", {"percentage"}),
    "D4381":       ("Arestin D4381 %", {"frequency", "percentage"}),
    "D4355":       ("Full mouth debridement D4355", {"frequency", "percentage"}),
    "D4346":       ("Scaling in presence of Gingival Inflammation D4346 %", {"frequency", "percentage"}),
    "D9230":       ("Analgesia/Nitrous D9230 %", {"frequency", "percentage"}),
    "D9944":       ("Occlusal Guard D9944", {"frequency", "percentage"}),
    "D9945":       ("Occlusal Guard D9945", {"frequency", "percentage"}),
    "D0120":       ("Periodic Exam D0120", {"frequency", "history"}),
    "D0140":       ("Limited Exam D0140", {"frequency", "history"}),
    "CDQ1811":     ("Full-Mouth Xray D0210", {"frequency", "percentage", "history"}),
    "D0330":       ("Panoramic Xray D0330:", {"frequency", "history"}),
    "D0274":       ("Xray_Bitewings", {"frequency", "percentage", "history"}),
    "D0367":       ("D0367", {"frequency", "percentage"}),
    "D1120":       ("D1120", {"frequency", "percentage"}),
    "D1208":       ("D1208", {"frequency", "percentage", "ageLimit"}),
    "D1351":       ("Sealants D1351", {"frequency", "ageLimit", "history"}),
    "D1516":       ("D1516", {"frequency", "percentage"}),
    "D2331":       ("D2331", {"frequency", "percentage"}),
    "D1206":       ("D1206 - Topical Application Of Fluoride Varnish", {"frequency", "percentage", "ageLimit"}),
    # Frequency too: the Excel row "Scaling Root Planing D4341/D4342" has it,
    # and the DD RI fill report (12/15) found the form's Frequency cell blank.
    "D4341":       ("Scaling Root Planing", {"frequency", "percentage", "quads", "history"}),
    "D4910":       ("Perio Maintenance D4910 %", {"covered", "frequency", "percentage"}),
    "D9310":       ("Consultation D9310", {"frequency", "percentage", "history"}),
    "D2950":       ("Core Buildup (D2950) %", {"frequency", "percentage", "history"}),
    "D9110":       ("D9110", {"frequency", "percentage"}),
    "D9239":       ("D9239", {"frequency", "percentage"}),
    "D9243":       ("D9243", {"frequency", "percentage"}),
    "D0272":       ("Child Bitewings", {"frequency"}),
    "D2930":       ("D2930/D2931", {"frequency", "percentage", "ageLimit"}),
    "CDQ9898":     ("Sealants – Is there a separate age for the 1st", {"ageLimit"}),
    "CDQ9899":     ("Sealants – Is there a separate age for the 2nd", {"ageLimit"}),
    "D1110":       ("D1110", {"frequency", "percentage", "history"}),
    "D2740":       ("D2740", {"frequency", "percentage"}),
    "D4342":       ("D4342", {"frequency", "percentage"}),
    "D0220":       ("D0220", {"frequency", "percentage"}),
    # Endodontics
    "D3330": ("D3330", {"frequency", "percentage"}),
    "D3310": ("D3310", {"frequency", "percentage"}),
    "D7921": ("D7921", {"frequency", "percentage"}),
    # Periodontics (D5911: "Leave It As Blank, update by the Client": not sent)
    "D4260": ("D4260", {"frequency", "percentage"}),
    "D6010": ("D6010", {"frequency", "percentage"}),
    "D5110": ("D5110", {"frequency", "percentage"}),
    "D6056": ("D6056", {"frequency", "percentage"}),
    "D6240": ("D6240", {"frequency", "percentage"}),
    # Oral Surgery
    "D7140": ("D7140", {"frequency", "percentage"}),
    "D7210": ("D7210", {"percentage"}),
    "D7220": ("D7220", {"frequency", "percentage"}),
    "D7953": ("D7953", {"frequency", "percentage"}),
    # Orthodontics
    "Coverage":            ("Coverage", {"percentage"}),
    "SubscriberAgeLimit?": ("Subscriber Age Limit?", {"ageLimit"}),
    "DependentAgeLimit?":  ("Dependent Age Limit?", {"ageLimit"}),
    "D8090":               ("Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?",
                            {"covered", "frequency"}),
}
# A code whose row the form names otherwise ("CDQ1811" is Full-Mouth Xray D0210;
# the form's "D0210" input is the D0210/D0330 shared-frequency question).
CODE_TO_ROW = {"D0210": "CDQ1811"}

# Riccobene's Yes/No (and Prep/Seat, Lifetime/Yearly) rows: spec key → (input
# name, form label). Names from the console list; the last three are on tabs
# the list didn't cover, so named by label and found by it.
FORM_QUESTIONS: dict[str, tuple[str, str]] = {
    "missing_tooth":                 ("BOT-CDQ-007", "Does Missing Tooth Clause Apply?"),
    "major_paid_on":                 ("CDQ1101", "Are major paid at prep or seat date?"),
    "pre_molars_covered":            ("BOT-CDQ-017", "Pre-Molars Covered?"),
    "d9944_bruxism_only":            ("CDQ1710", "D9944 Is this for Bruxism only?"),
    "prev_in_max":                   ("CDQ1711", "Preventive applies to the max"),
    "ded_lifetime_yearly":           ("Sabrina025", "Deductible Lifetime or Yearly?"),
    "d4910_d1110_share_freq":        ("CDQ0722", "D4910/D1110 share frequency?"),
    "d0140_d0160_share_freq":        ("CDQ1714", "D0140/D0160 share frequency?"),
    "d0210_d0330_share_freq":        ("D0210", "D0210/D0330 shared frequency?"),
    "posterior_composite_downgrade": ("D2391", "Posterior composite D2391"),
    "covered_as_major":              ("IfYesCoveredasMajor?", "If Yes Covered as Major?"),
    "medical_eob_oral_surgery":      ("IsaMedicalEOBRequiredtoProcessOralSurgeryClaims",
                                      "Is a Medical EOB Required to Process Oral Surgery Claims"),
}
GRID_QUESTIONS: dict[str, str] = {k: name for k, (name, _l) in FORM_QUESTIONS.items()}
QUESTION_LABELS: dict[str, list[str]] = {name: [label + "*"] for name, label in FORM_QUESTIONS.values()}
QUESTION_ALIASES: dict[str, list[str]] = {}
# Smile's names for the same questions, as a carrier's own hook may send them.
_SMILE_QUESTIONS = {
    "AreMajorServicesPaidonPreporSeatdate?": "CDQ1101",
    "DoesMissingToothClauseApply?":          "BOT-CDQ-007",
    "IsthisforBruxismOnly?":                 "CDQ1710",
}

# Answered from what the portal states for the codes: Yes above 0%, No when
# every code stated is Not Covered / 0.
COVERED_BENEFIT_QUESTIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    "IsOrthodonticsaCoveredBenefit?": ("Is Orthodontics a Covered Benefit?", ("Coverage", "D8080", "D8090")),
}
for _name, (_label, _codes) in COVERED_BENEFIT_QUESTIONS.items():
    QUESTION_LABELS[_name] = [_label + "*", "*" + re.sub(r"^Is\s+|\?$", "", _label) + "*"]
# Rows whose covered column is their own %: D8090 (Orthodontics), D4910.
COVERED_ROWS = ("D8090",)
COVERAGE_CELLS: dict[str, list[str]] = {"D4910": ["Perio Maintenance D4910*"]}

# Grid rows that are not a code's row: spec key → (row, column).
GRID_ROWS: dict[str, tuple[str, str]] = {
    "subscriber_age_limit": ("SubscriberAgeLimit?", "ageLimit"),
    "dep_age_limit":        ("DependentAgeLimit?",  "ageLimit"),
    "dependent_age_limit":  ("DependentAgeLimit?",  "ageLimit"),
    "sealant_age_first":    ("CDQ9898", "ageLimit"),
    "sealant_age_second":   ("CDQ9899", "ageLimit"),
}

_ORTHO_COVERAGE_KEY = "ortho_coverage"
ROW_LABELS: dict[str, list[str]] = {}
GRID_ALIASES: dict[str, list[str]] = {"Coverage": ["Orthocoverage"]}
for _row, (_label, _cols) in FORM_GRID.items():
    ROW_LABELS[_row] = [_label.rstrip(":") + "*"]
    if not re.fullmatch(r"D\d{4}", _row):
        GRID_ALIASES.setdefault(_row, []).append(_squash(_label))
ROW_LABELS["D8090"] = ["Is D8090*", "*D8090*"]


def _form_labels(item: dict) -> list[str]:
    """The row's labels for the panel to try when no input is named as guessed."""
    if item.get("question"):
        return QUESTION_LABELS.get(item["question"], [])
    code = str(item.get("code") or "")
    labels = list(ROW_LABELS.get(code) or [])
    if re.fullmatch(r"D\d{4}", code):
        for extra in (code, f"*{code}", f"{code}*"):
            if extra not in labels:
                labels.append(extra)
    return labels

# Spec aspect → grid column. D4341's "age" row is its quad count, which the
# Fill Form keeps in a column of its own.
_GRID_COLUMN = {"pct": "percentage", "freq": "frequency", "age": "ageLimit", "hist": "history"}

# Read for the extension to check against the page, never filled.
_CHECK_KEYS = ("member_id", "patient_name", "patient_dob", "subscriber_name", "subscriber_dob")

# Shown to the user for the type-to-search fields the extension cannot pick.
_HINT_KEYS = {
    "ins_name":    "Dental Exchange Payer Name",
    "payor_id":    "INS E-Claim Payer ID",
    "ins_address": "E Claim Mailing address (STREET1)",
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
      adjust_grid(grid)       -> grid         carrier-only grid rules (optional)
      scrape_network(raw)     -> "In"/"Out"   the network the scrape was taken
                                              for, when the portal scrapes one
                                              network only (Cigna)   (optional)
      prefill_export(raw)     -> raw          the export recast into the shape the
                                              audit's readers take, when the
                                              extension exports a newer shape the
                                              audit has not caught up with (DD MO
                                              1.67 single-network)   (optional)
      form_frequency(value)   -> str | None   a grid Frequency in the carrier's
                                              own words ("1X60Months" for MetLife's
                                              "1 TIME IN 60 MONTHS"); None falls
                                              back to the shared reading (optional)
      unusable(raw)           -> str | None   why this export cannot fill the form
                                              at all (Guardian's answer with no
                                              benefits in it); the fill is refused
                                              with that message (optional)

    A form_only grid item with "replace": True takes the place of the cell the
    spec read for the same code and column, instead of being added beside it.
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
    hooks = carrier_prefill(portal_raw)
    # A newer export the audit's readers don't take yet, recast for them (DD MO 1.67).
    recast = _hook(hooks, "prefill_export")
    if recast:
        portal_raw = recast(portal_raw)
    # Fill Form cells the sheet doesn't print: read the same way, never audited.
    extra = list(getattr(hooks, "FORM_ONLY_SPEC", None) or []) + FORM_ONLY_SPEC
    # SRP Quads: the quad count by the reader this carrier's "Restricts to
    # only 2 quads per day?" uses (the Toolkit has its own), before that
    # question turns it into Yes / No.
    srp = next((s for s in spec if s["key"] == "srp_two_quads"), None)
    for f in extra:
        if f["key"] == "d4341__quads" and srp and srp.get("portal"):
            f = dict(f, portal=srp["portal"])
        if f["key"] not in {s["key"] for s in spec}:
            spec = list(spec) + [f]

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
    # A plan percentage read off its code first (the Excel names the code),
    # then off the plan's class.
    for pct_key in ("pct_prev", "pct_basic", "pct_major"):
        if pct_key not in values and f"{pct_key}_class" in values:
            values[pct_key] = values[f"{pct_key}_class"]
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
    """One or more service dates, or NH. A dash means nothing to fill."""
    text = str(value).strip()
    if text.upper() in ("NH", "NO HISTORY"):
        return "NH"
    # Cigna gives several visits one per line ("08/04/2026\n01/28/2026");
    # other portals separate them with commas.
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
        # Keep the unit the portal states (BPO feedback, 12/02): Cigna's
        # "Once Per 36 Consecutive Months" is 1X36Months, not 1X3Year.
        if re.search(r"\bmonths?\b", text, re.IGNORECASE) or span % 12:
            return f"{count}X{span}Months"
        return f"{count}X{span // 12}Year"
    return text


def _age_limit(value) -> str | None:
    """An age-limit input: '14'. Cigna states it as 'Exclude after age 18'."""
    text = str(value).strip()
    if re.fullmatch(r"\d+|STR|Pre-D|NAL", text):
        return text
    m = re.search(r"(?:exclude[sd]?\s+after|to|thru|through|under|up\s+to)\s+age\s+(\d{1,3})",
                  text, re.IGNORECASE)
    if m:
        return m.group(1)
    m = re.fullmatch(r"\s*\d{1,3}\s*[-–]\s*(\d{1,3})\s*", text)
    return m.group(1) if m else None


# Riccobene's Subscriber / Dependent Age Limit? option for no age ceiling. The
# form refused "NAL" (Cigna and DD RI fill reports, 12/15: "DependentAgeLimit
# = NAL was not accepted. Pick the form's 'No Age Limit' option by hand").
NO_AGE_LIMIT = "No Age Limit"


def _row_age(value) -> str | None:
    """
    Subscriber / Dependent Age Limit?: no age ceiling is the form's "No Age
    Limit" option (99 / 999 too); a stated age as it is.
    """
    text = str(value).strip()
    if re.fullmatch(r"9{2,3}", text) or re.search(r"no\s+age\s+limit|^none$|^NAL$", text, re.IGNORECASE):
        return NO_AGE_LIMIT
    return _age_limit(text)


def _yesno(value) -> str | None:
    text = str(value).strip().lower()
    if text in ("yes", "y", "true"):
        return "Yes"
    if text in ("no", "n", "false"):
        return "No"
    return None


# COORDINATION OF BENEFITS is a dropdown: the portal's wording → its option.
# A plain "always the primary plan" / standard rule is Standard (user, 11/26).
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
    for pattern, option in _COB_OPTIONS:
        if re.search(pattern, text, re.IGNORECASE):
            return option
    return None


def _form_value(spec_key: str, kind: str, aspect: str | None, value, vocab=None) -> str | None:
    """A portal value rewritten for its Fill Form input, or None to leave it empty."""
    if aspect == "hist":
        return _history(value)
    if aspect == "freq":
        return _frequency(value, vocab)
    if aspect == "age":
        return _age_limit(value)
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
    if spec_key == "cob":
        return _cob_option(value)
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
    # A row of its own on the form ("Diagnostic", the ortho "Coverage").
    code = parent.get("form_row") or str(src[1]).upper()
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
    refusal = _hook(carrier_prefill(portal_raw), "unusable")
    reason = refusal(portal_raw) if refusal else None
    if reason:
        raise ValueError(reason)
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

        if key in GRID_ROWS:
            row, column = GRID_ROWS[key]
            value = _row_age(raw)
            if value is not None:
                grid.append({"code": row, "column": column, "value": value, "level": "plan",
                             "source": key, "label": field.get("form_label") or field["label"]})
            continue

        if key in GRID_QUESTIONS:
            value = _yesno(raw) if field["kind"] == "yesno" else str(raw).strip()
            if value:
                questions.append({"question": GRID_QUESTIONS[key], "value": value,
                                  "level": "plan", "source": key,
                                  "label": field.get("form_label") or field["label"]})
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
                value = _form_value(key, field["kind"], aspect, raw, vocab)
            if value is not None:
                grid.append({"code": code, "column": column, "value": value,
                             # History changes every visit; the rest is the plan's.
                             "level": "appointment" if column == "history" else "plan",
                             "source": key, "label": field["label"]})

    smile_rules = carrier in SMILE_RULE_CARRIERS
    if smile_rules:
        grid = _zero_percent_not_covered(spec, by_key, grid)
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
                questions.append(item)
            elif item.get("code") and item.get("column"):
                # The carrier's own reading wins over the spec's for this cell
                # (no value: the spec's reading is dropped, the cell left blank).
                if item.pop("replace", False):
                    grid = [g for g in grid if (g["code"], g["column"]) != (item["code"], item["column"])]
                    if item.get("value") in (None, ""):
                        continue
                grid.append(item)
            else:
                fields = _apply_field_extras(fields, [item])

    # Riccobene's own conventions (12/15). Madhu's 12/14 build filled only what
    # the export states, with no NH and no Age 0. Riccobene's breakdown sheet
    # (Aetna, verified 12/14) writes NH on covered codes with no visit, and the
    # 12/15 fill reports (DD MO, Toolkit, DD RI, DD NJ, Cigna) ask for these.
    grid += _no_history(spec, by_key, grid)
    grid = _not_covered_ages(spec, by_key, grid)
    fields = _family_mirrors(fields)
    questions += _plan_questions(values, fields, grid, questions)
    grid = _adult_ortho(grid)

    # MetLife (user 12/17, Smile's 12/08 rule): Major not covered leaves Prep or Seat blank.
    if carrier == "metlife" and _major_not_covered(grid):
        questions = [q for q in questions if q.get("source") not in _PREP_SEAT_KEYS]
    fields, grid, questions, dropped = _to_riccobene(fields, grid, questions)
    questions, grid = _covered_answers(questions, grid)
    if carrier == "delta_dental":
        questions = _fixed_dollar_covered(questions, portal_raw)
    fields, not_sent = _ortho_covered_field(fields, questions)
    dropped += not_sent
    for item in grid + questions:
        item.setdefault("form_labels", _form_labels(item))
        # Sabrina may name a row by its label rather than its code ("Xray_Bitewings").
        if item.get("code") in GRID_ALIASES:
            item.setdefault("aliases", GRID_ALIASES[item["code"]])
    # A question may be a plain field on the live form ("DOES MISSING TOOTH
    # CLAUSE APPLY?", 12/11): tried by its label there too, after the grid.
    for item in questions:
        if item.get("form_labels"):
            item.setdefault("field_labels", item["form_labels"])
    for f in fields:
        if f["name"] in FIELD_LABELS:
            f.setdefault("field_labels", FIELD_LABELS[f["name"]])
    # 12/28 Cigna fill report: "Calender/Fiscal" had no "Calendar" option
    # while UCCI's "Fiscal" landed; the form spells it as its label does.
    for f in fields:
        if f["name"] == "insuranceDetails.calendarorfiscal" and f.get("value") == "Calendar":
            f.setdefault("option_fallback", "Calender")

    waiting = []
    wp_reader = _hook(hooks, "waiting_periods")
    if wp_reader:
        try:
            waiting = wp_reader(values.get("_view") or {})
        except Exception:          # never sink the fill
            waiting = []
    if waiting:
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
    payer_hinted = "Dental Exchange Payer Name" in hints or "INS E-Claim Payer ID" in hints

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
        # What a carrier read that Riccobene's form has no row for (not sent).
        "not_on_riccobene_form": dropped,
        "left_for_user": [
            *([] if scraped else ["IN OR OON"]), "INS Fee Schedule",
            *([] if payer_hinted else ["Dental Exchange Payer Name / INS E-Claim Payer ID"]),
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
    (Smile's rule, BPO feedback 12/08; here for MetLife, user 12/17).
    """
    return any(g["code"] == "D2740" and str(g.get("value") or "").strip().upper() in
               (("NC",) if g["column"] == "frequency" else ("0", "0%") if g["column"] == "percentage" else ())
               for g in grid)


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
    History "NH" for a covered code the portal answered but gave no service
    date for (Riccobene's sheet: "Limited Exam D0140 2X1Year NH"; DD MO and
    Toolkit fill reports, 12/15). A Not Covered code takes none (the sheet's
    "Consultation D9310 NC 0" has no History), and a code the scrape has
    nothing for at all stays blank, so the panel lists it to check.
    """
    answered = {g["code"] for g in grid if g["column"] != "history"}
    not_covered = {g["code"] for g in grid
                   if (g["column"] == "frequency" and g["value"] == "NC")
                   or (g["column"] == "percentage" and str(g["value"]).strip() == "0")}
    has_history = {g["code"] for g in grid if g["column"] == "history"}
    out = []
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "history":
            continue
        code = target[0]
        if code in answered and code not in not_covered and code not in has_history:
            has_history.add(code)
            out.append({"code": code, "column": "history", "value": "NH", "level": "appointment",
                        "source": field["key"], "label": field["label"]})
    return out


# Riccobene's Age Limit for a Not Covered code (DD NJ fill report, 12/15:
# "D1208 Age Limit: Not Covered", D1206 and D1351 too, left blank when sent
# "0", Smile's BPO answer).
NOT_COVERED_AGE = "Not Covered"


def _not_covered_ages(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    Age Limit "Not Covered" on every age cell whose code is Not Covered
    (frequency NC), replacing any age the portal printed for it (as Smile's BPO
    feedback, 11/25, which writes 0 there). Only the age cells the client's
    spec has (D1206, D1208, D1351, D1510, Ortho); D4341's age is Quads.

    A row with no Frequency cell (Ortho Coverage, D8080) says Not Covered by
    its Percentage "0" alone (Cigna U80013272201, 12/02: Ortho Coverage 0,
    Age Limit left blank).
    """
    not_covered = {g["code"] for g in grid if g["column"] == "frequency" and g["value"] == "NC"}
    with_frequency = {g["code"] for g in grid if g["column"] == "frequency"}
    not_covered |= {g["code"] for g in grid
                    if g["column"] == "percentage" and str(g["value"]).strip() == "0"
                    and g["code"] not in with_frequency}
    if not not_covered:
        return grid
    out = [g for g in grid if not (g["column"] == "ageLimit" and g["code"] in not_covered)]
    done = set()
    for field in spec:
        target = _grid_target(field, by_key)
        if not target or target[1] != "ageLimit" or target[0] not in not_covered or target[0] in done:
            continue
        done.add(target[0])
        out.append({"code": target[0], "column": "ageLimit", "value": NOT_COVERED_AGE, "level": "plan",
                    "source": field["key"], "label": field["label"]})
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


_FAMILY_MIRRORS = (
    ("insuranceDetails.individualDeductibleAppliesPrev", "insuranceDetails.familyDeductibleAppliesPrev",
     "Family Preventative?"),
    ("insuranceDetails.individualDeductibleAppliesDiag", "insuranceDetails.familyDeductibleAppliesDiag",
     "Family Diagnostic?"),
)


def _family_mirrors(fields: list[dict]) -> list[dict]:
    """
    FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?: the portals state once whether
    the deductible applies to preventive / diagnostic work, for the plan's
    deductible, so the family answers are the individual ones (DD MO, Toolkit,
    DD RI and DD NJ fill reports, 12/15: "same as IND"). A carrier's own
    family answer (Cigna's, from the family deductible's classes) is kept.
    """
    by_name = {f["name"]: f for f in fields}
    out = list(fields)
    for ind, fam, label in _FAMILY_MIRRORS:
        src = by_name.get(ind)
        if src and fam not in by_name and src.get("value") in ("Yes", "No"):
            out.append({"name": fam, "value": src["value"], "level": src.get("level", "plan"),
                        "source": f'{src.get("source")} (same as individual)', "label": label})
    return out


def premolar_answer(text: str, covered: bool | None) -> str | None:
    """
    Pre-Molars Covered? from what a portal says about sealants: Not Covered →
    No; a limitation naming bicuspids / premolars → Yes; one naming molars
    only ("first and second permanent molars") → No; nothing said → None.
    """
    if covered is False:
        return "No"
    text = str(text or "")
    if re.search(r"pre-?\s*molar|bicuspid", text, re.IGNORECASE):
        return "Yes"
    if re.search(r"\bmolars?\b", text, re.IGNORECASE):
        return "No"
    return None


def _plan_questions(values: dict, fields: list[dict], grid: list[dict], questions: list[dict]) -> list[dict]:
    """
    Two questions every carrier's figures answer (12/15 fill reports):

      * Deductible Lifetime or Yearly?: a deductible above $0 on a plan with a
        plan year (Calendar / Fiscal or the start month read) → Yearly. A
        carrier stating a lifetime deductible answers it itself.
      * If Yes Covered as Major?: periodontal surgery (D4260) at the Basic %
        and not the Major % → No; at the Major % and not the Basic % → Yes;
        Basic and Major the same, or D4260 not covered → left blank.
    """
    asked = {q["question"] for q in questions}
    names = {f["name"] for f in fields}
    out = []

    def ask(key, value, source, label):
        name = GRID_QUESTIONS[key]
        if value and name not in asked:
            out.append({"question": name, "value": value, "level": "plan", "source": source,
                        "label": label})

    deductibles = [_money(values.get(k) or "") for k in ("indiv_ded", "family_ded")]
    if (any(d is not None and float(d) > 0 for d in deductibles)
            and names & {"insuranceDetails.calendarorfiscal", "insuranceDetails.planMonth"}):
        ask("ded_lifetime_yearly", "Yearly", "deductible above $0 on a plan year",
            FORM_QUESTIONS["ded_lifetime_yearly"][1])

    pct = {g["code"]: g["value"] for g in grid if g["column"] == "percentage"}
    surgery = _pct_number(pct.get("D4260") or "")
    basic, major = _pct_number(values.get("pct_basic") or ""), _pct_number(values.get("pct_major") or "")
    if surgery and float(surgery) > 0 and basic is not None and major is not None and basic != major:
        answer = "Yes" if surgery == major else "No" if surgery == basic else None
        ask("covered_as_major", answer, "D4260 % vs Basic (D2160) / Major (D2740) %",
            FORM_QUESTIONS["covered_as_major"][1])
    return out


def _adult_ortho(grid: list[dict]) -> list[dict]:
    """
    "Is D8090 Comprehensive orthodontic treatment of the adult dentition a
    covered benefit?" (the D8090 row's covered column), from D8090's % before
    Riccobene's grid drops it (its row has no % column): Not Covered / 0 → No;
    covered → Yes, unless the ortho age stops before adulthood (Subscriber Age
    Limit? if read, else Dependent Age Limit?, under 19 or "Not Covered": DD MO
    "Dependents through age 18." → No). A carrier's own answer is kept.
    """
    if any((g["code"], g["column"]) == ("D8090", "covered") for g in grid):
        return grid
    state = _pct_state(next((g["value"] for g in grid
                             if g["code"] == "D8090" and g["column"] == "percentage"), None))
    if state is None:
        return grid
    if state:
        ages = {g["code"]: str(g["value"]).strip() for g in grid if g["column"] == "ageLimit"
                and g["code"] in ("SubscriberAgeLimit?", "DependentAgeLimit?")}
        age = ages.get("SubscriberAgeLimit?") or ages.get("DependentAgeLimit?")
        if age == NOT_COVERED_AGE or (age and re.fullmatch(r"\d{1,3}", age) and int(age) < 19):
            state = False
    return grid + [{"code": "D8090", "column": "covered", "value": "Yes" if state else "No", "level": "plan",
                    "source": "D8090 % and the ortho age limit", "label": "D8090 covered benefit?"}]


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

# ══════════════════════════════════════════════════════════════════════════════
#  JEFFERSON'S FORM — the last step
# ══════════════════════════════════════════════════════════════════════════════

def _to_riccobene(fields: list, grid: list, questions: list) -> tuple[list, list, list, list]:
    """
    What the carrier layer (Smile's) sent, onto Riccobene's Fill Form:

      * a code's row as the form names it (D0210 → CDQ1811);
      * Smile's question names → Riccobene's (Prep or Seat → CDQ1101);
      * on a row of the form, only the columns it has (D0120 has no %);
      * anything else Riccobene's form has no row for is left out and listed.

    The spec's own reading comes first; a later one for the same cell is dropped.
    """
    dropped = []

    def drop(item, why):
        dropped.append({"item": item.get("name") or item.get("question")
                        or f'{item.get("code")} {item.get("column")}', "value": item.get("value"), "why": why})

    out_fields, seen = [], set()
    for f in fields:
        # ORTHO MAXIMUM COVERED: Yes / No, set after this by _ortho_covered_field.
        if f["name"] in _NOT_ON_FORM_FIELDS:
            drop(f, "not on Riccobene's form")
        elif f["name"] not in seen:
            seen.add(f["name"])
            out_fields.append(f)

    known = set(GRID_QUESTIONS.values()) | set(COVERED_BENEFIT_QUESTIONS)
    out_q, seen = [], set()
    for q in questions:
        name = _SMILE_QUESTIONS.get(q["question"], q["question"])
        item = dict(q, question=name)
        if name == "CDQ1101":
            value = riccobene_value({"riccobene": "prep_or_seat"}, q.get("value"))
            if not value:
                drop(q, "not Prep or Seat")
                continue
            item.update(value=value, label=FORM_QUESTIONS["major_paid_on"][1])
        if name not in known:
            drop(q, "not on Riccobene's form")
        elif name not in seen:
            seen.add(name)
            out_q.append(item)

    out_g, seen = [], set()
    for g in grid:
        row = CODE_TO_ROW.get(g["code"], g["code"])
        g = dict(g, code=row)
        if g.get("column") == "quads" and not re.fullmatch(r"\d", str(g.get("value") or "").strip()):
            drop(g, "not a quad count")
            continue
        if row not in FORM_GRID:
            drop(g, "no such row on Riccobene's grid")
            continue
        if g["column"] not in FORM_GRID[row][1]:
            drop(g, "no such column on this row of Riccobene's grid")
            continue
        cell = (row, g["column"])
        if cell not in seen:
            seen.add(cell)
            out_g.append(g)
    return out_fields, out_g, out_q, dropped


def _pct_state(value) -> bool | None:
    """True for a covered %, False for Not Covered / 0, None when unreadable."""
    text = str(value or "").strip()
    if not text:
        return None
    if _not_covered(text):
        return False
    n = _pct_number(text)
    return None if n is None else float(n) > 0


def _covered_answers(questions: list, grid: list) -> tuple[list, list]:
    """
    Yes/No rows Riccobene's form asks that the portal answers through
    coverage: "Is Orthodontics / Endodontic Treatment / Periodontic Treatment
    / Oral Surgery a Covered Benefit?", and the covered column of the D8080
    and D8090 rows. Yes when any of the codes is covered above 0%, No when
    every code the portal states is Not Covered / 0. A carrier's own answer
    is kept.
    """
    pct = {g["code"]: g["value"] for g in grid if g["column"] == "percentage"}
    asked = {q["question"] for q in questions}
    for name, (label, codes) in COVERED_BENEFIT_QUESTIONS.items():
        if name in asked:
            continue
        states = [_pct_state(pct[c]) for c in codes if c in pct]
        states = [x for x in states if x is not None]
        if not states:
            continue
        questions.append({"question": name, "value": "Yes" if any(states) else "No", "level": "plan",
                          "source": "coverage " + "/".join(c for c in codes if c in pct), "label": label,
                          "form_labels": QUESTION_LABELS[name]})
    have = {(g["code"], g["column"]) for g in grid}
    for code in COVERED_ROWS:
        state = _pct_state(pct.get(code))
        if state is None or (code, "covered") in have:
            continue
        grid.append({"code": code, "column": "covered", "value": "Yes" if state else "No", "level": "plan",
                     "source": f"{code.lower()} coverage", "label": f"{code} covered benefit?"})
    for code, labels in COVERAGE_CELLS.items():
        state = _pct_state(pct.get(code))
        if state is None or (code, "covered") in have:
            continue
        item = {"code": code, "column": "covered", "value": "Yes" if state else "No", "level": "plan",
                "source": f"{code.lower()} coverage", "label": f"{code} Coverage"}
        item["form_labels"] = labels + [x for x in _form_labels(item) if x not in labels]
        grid.append(item)
    return questions, grid


# ORTHO MAXIMUM COVERED (BENEFIT INFO). Riccobene's form offers Yes / No there
# (DD INS fill report, 12/16: "the form only offers Yes / No here -> Yes; the
# server sends 'Yearly'"), as on Jefferson's form (12/15). The 12/15 DD MO,
# Toolkit and DD RI reports asked for "Lifetime", which the form cannot take.
ORTHO_COVERED_FIELD = "benefitsInfo.orthoMaximumCovered"
ORTHO_COVERED_QUESTION = "IsOrthodonticsaCoveredBenefit?"


def _ortho_covered_field(fields: list, questions: list) -> tuple[list, list]:
    """
    ORTHO MAXIMUM COVERED as the Yes / No the form offers: the answer to "Is
    Orthodontics a Covered Benefit?" (Yes above 0%, No when every ortho code
    stated is Not Covered / 0). A carrier's Lifetime / Yearly is not sent
    (listed, with why); with no ortho answer the field is left blank.
    """
    answer = next((q["value"] for q in questions
                   if q.get("question") == ORTHO_COVERED_QUESTION and q.get("value") in ("Yes", "No")), None)
    out, not_sent, own = [], [], None
    for f in fields:
        if f["name"] != ORTHO_COVERED_FIELD:
            out.append(f)
        elif f.get("value") in ("Yes", "No"):
            own = f
        else:
            not_sent.append({"item": f["name"], "value": f.get("value"),
                             "why": "ORTHO MAXIMUM COVERED takes Yes / No on Riccobene's form"})
    if answer:
        out.append({"name": ORTHO_COVERED_FIELD, "value": answer, "level": "appointment",
                    "source": ORTHO_COVERED_QUESTION, "label": "Ortho Maximum Covered"})
    elif own:
        out.append(own)
    return out, not_sent


# ── 12/23: DD INS fixed-dollar plans (user 12/23: every client) ─────────────
# On a fixed-dollar plan ("table of allowance") a code's level is a dollar
# amount, which states no percentage, so it reads blank (carriers/delta_dental/
# portal.py). A "... a Covered Benefit?" No read from the other codes alone (the
# Not Covered / N/A ones) says nothing then: it is dropped when any of the
# question's codes has a dollar allowance on the website.
_DOLLAR_LEVEL = re.compile(r"^\$\s*[\d,]+(?:\.\d+)?$")


def _dollar_codes(portal_raw) -> set:
    """The codes a DD INS fixed-dollar plan pays a dollar allowance for (none on other plans)."""
    from .carriers.delta_dental.portal import _fixed_dollar_plan
    if not _fixed_dollar_plan(portal_raw):
        return set()
    out = set()
    stack = [portal_raw]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            code, level = x.get("code"), x.get("benefit_level")
            if isinstance(code, str) and isinstance(level, str) and _DOLLAR_LEVEL.match(level.strip()):
                out.add(code.strip().upper())
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
    return out


def _fixed_dollar_covered(questions: list, portal_raw) -> list:
    dollar = _dollar_codes(portal_raw)
    if not dollar:
        return questions
    return [q for q in questions
            if not (q["question"] in COVERED_BENEFIT_QUESTIONS and q.get("value") == "No"
                    and str(q.get("source") or "").startswith("coverage ")
                    and dollar & set(COVERED_BENEFIT_QUESTIONS[q["question"]][1]))]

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
    return out
