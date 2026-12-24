"""
Park Place Dental (Sabrina ClientID 27) — prefilling Sabrina's Fill
Form from a portal export.

The carrier layer is Smile Partners' (its 10 carriers), copied into
sabrina/park_dental and kept apart; rules marked shared and portal readings
stay, Smile's own business decisions are dropped. What the carriers read goes
through `_to_park` onto Park Place's rows (FORM_GRID / FORM_QUESTIONS,
from the live form's inputs, console list of 12/21), or is dropped and listed under
`not_on_park_form` where Park Place's form has no such row or column.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules
from .sheet.spec import _SPEC as _SHEET_SPEC
from .transforms import park_value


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
    # DOES PLAN HAS OON BENEFITS?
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
    # ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT (Park Place's form, 12/21).
    "ortho_ded":       ("benefitsInfo.orthoDedAmount",                      "appointment"),
    "ortho_ded_paid":  ("benefitsInfo.orthoDedMetAmount",                   "appointment"),
}

# Not on Park Place's form (console list 12/21): a plan Diagnostic %, Plan
# Day, an ORTHO-PAYMENT TIMING field (Park asks it in the grid's Covered
# column; since 12/24 sent there as a question, WEBSITE_QUESTIONS), and the
# family deductible Yes/Nos. ORTHO MAXIMUM COVERED (Lifetime / Yearly) is on
# the form but is a confirmative answer the Excel doesn't ask for: left blank,
# as on Marquee and Willis (12/24: what the input takes is not confirmed).
_NOT_ON_FORM_FIELDS = {
    "insuranceDetails.diagnostic",
    "insuranceDetails.planDay",
    "insuranceDetails.orthoPaymentTiming",
    "benefitsInfo.orthoMaximumCovered",
    "insuranceDetails.familyDeductibleAppliesPrev",
    "insuranceDetails.familyDeductibleAppliesDiag",
}
_FIELD_RENAMES: dict[str, str] = {}

FIELD_LABELS: dict[str, list[str]] = {
    "insuranceDetails.planHasOonBenefits":          ["DOES PLAN HAS OON BENEFITS?*", "*PLAN HAS OON BENEFITS*"],
    "insuranceDetails.planType":                    ["PLAN TYPE"],
    "insuranceDetails.familyDeductibleAppliesPrev": ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"],
    "insuranceDetails.familyDeductibleAppliesDiag": ["FAMILY DIAGNOSTIC?*"],
}

# Read for the form only (the sheet doesn't print them).
FORM_ONLY_SPEC: list[dict] = [
    {"key": "pct_prev",  "label": "Preventative (D0120)", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_basic", "label": "Basic (D2160)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160")},
    {"key": "pct_major", "label": "Major (D2740)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
    {"key": "cob",       "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions",
     "portal": "_cob"},
    # Scaling Root Planing's Quads column: the quad count each carrier reads.
    {"key": "d4341__quads", "label": "Scaling Root Planing · Quads", "kind": "agelimit",
     "section": "Coverage by CDT Code", "portal": "_d4341_quads",
     "derived": True, "row_key": "d4341", "aspect": "age"},
    {"key": "pct_prev_class",  "label": "Preventive class %", "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_prev"},
    {"key": "pct_basic_class", "label": "Basic class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_basic"},
    {"key": "pct_major_class", "label": "Major class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_major"},
]

# ── Yes/No rows from what the website states (user 12/24) ─────────────────────
# "Both from website" (Dentologie, Park Place; as Willis / Chord / Affinity
# 12/23): Madhu's 12/21 build left every Covered-column (C) row blank but
# Missing Tooth and Preventative Included in Yearly Max. Read here as the
# audit reads a field, never audited. A carrier's own FORM_ONLY_SPEC entry of
# the same key comes first (Aetna's shared-frequency lists, UCCI's alternate
# benefit, DD NJ's missing tooth, the Toolkit's prep / seat). Nothing here
# answers a row the website doesn't state; `_website_answers` turns them into
# the form's rows.
_SHARE_CODES = ("D0120", "D0140", "D0150", "D1110", "D1120", "D4346", "D4355", "D4910", "D9110")
FORM_ONLY_SPEC += [
    {"key": "q_missing_tooth",     "label": "Does Missing Tooth Clause Apply?", "kind": "yesno",
     "section": "Clauses", "portal": "missing_tooth"},
    {"key": "q_prev_in_max",       "label": "Preventative Included in Yearly Max?", "kind": "yesno",
     "section": "Clauses", "portal": "_prev_in_max"},
    {"key": "q_major_paid_on",     "label": "Major services paid on (Prep / Seat)", "kind": "text",
     "section": "Clauses", "portal": "_major_paid_on"},
    {"key": "q_composites_downgraded", "label": "Posterior composites downgraded", "kind": "yesno",
     "section": "Clauses", "portal": "posterior_composite_downgrade"},
    {"key": "q_alt_d2391", "label": "D2391 · alternate benefit", "kind": "text",
     "section": "Coverage by CDT Code", "portal": ("codefield", "alternate_benefit", "D2391")},
    # The limitation each carrier prints under a code: which codes share its
    # frequency.
    *[{"key": f"q_lim_{code.lower()}", "label": f"{code} · limitation", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "limitation", code)}
      for code in _SHARE_CODES],
    # D1351 Sealants · History: the live form has the cell, the Excel ticks no
    # History for D1351 (so the specs, which the audit reads, don't). Fill Form
    # only (12/24 fill reports: Toolkit "no service dates -> NH", Cigna / UCCI /
    # Aetna blank): the website's dates; NH on the Smile-rule carriers.
    {"key": "d1351__hist", "label": "D1351 Sealants · History", "kind": "history",
     "section": "Coverage by CDT Code", "portal": ("codefield", "late_date_of_service", "D1351"),
     "derived": True, "row_key": "d1351", "aspect": "hist"},
]


def _squash(label: str) -> str:
    """A label as Sabrina names its input: 'Is this for Bruxism Only?' → 'IsthisforBruxismOnly?'."""
    return re.sub(r"\s+", "", str(label))


# ══════════════════════════════════════════════════════════════════════════════
#  PARK PLACE'S GRID (the live Fill Form, 12/21: console list of every input;
#  one grid, no speciality tabs)
# ══════════════════════════════════════════════════════════════════════════════
#
# Input row name → (form label, its columns). Every code row is named by its
# code. The columns are the form's own. Since 12/24 (user, Park Place fill
# reports): the Covered-column (C) rows fill from what the website states
# (FORM_QUESTIONS / WEBSITE_QUESTIONS below); the rows that name several codes
# ("D7310,D7311,D7320,D7321", "D7953/D6104", "D7961/D7962") fill when the codes
# agree (_RANGE_ROWS below); Ortho Coverage takes D8080's % (`_website_answers`).
# Ortho - Age limit is the plan's orthodontic age (GRID_ROWS below).
FORM_GRID: dict[str, tuple[str, set[str]]] = {
    "D0120":  ("D0120 Periodic Exam", {"frequency", "percentage", "history"}),
    "D0140":  ("D0140 Limited Exam", {"frequency", "percentage", "history"}),
    "D0150":  ("D0150 Comprehensive Exam", {"frequency", "percentage", "history"}),
    "D0220":  ("D0220 Pa first", {"frequency", "percentage"}),
    "D0210":  ("D0210 Full-Mouth Xray", {"frequency", "percentage", "history"}),
    "D0330":  ("D0330 Panoramic Xray", {"frequency", "percentage", "history"}),
    "D0274":  ("D0274 Xray_Bitewings", {"frequency", "percentage", "history"}),
    "D0364":  ("D0364 Cone beam", {"frequency", "percentage"}),
    "D1110":  ("D1110 Prophy", {"frequency", "percentage"}),
    "D1208":  ("D1208 Fluoride", {"frequency", "percentage", "ageLimit", "history"}),
    "D1351":  ("D1351 Sealants", {"frequency", "percentage", "ageLimit", "history"}),
    "D1510":  ("D1510 Space Maintainer", {"frequency", "percentage"}),
    "D2331":  ("D2331 Resin Composite Two Surfaces Anterior", {"frequency", "percentage"}),
    "D2391":  ("D2391 Composite Fillings", {"frequency", "percentage"}),
    "D2740":  ("D2740 Crowns", {"frequency", "percentage"}),
    "D5110":  ("D5110 Dentures", {"frequency", "percentage"}),
    "D2950":  ("D2950 Core Build Up", {"frequency", "percentage"}),
    "D3310":  ("D3310 Endo", {"percentage"}),
    "D3330":  ("D3330 Endo Molar", {"percentage"}),
    "D4260":  ("D4260 Perio", {"percentage"}),
    "D4266":  ("D4266 Guided tissue regeneration", {"percentage"}),
    "D4341":  ("D4341 Scaling Root Planing", {"frequency", "percentage", "quads"}),
    "D4346":  ("D4346 Gingival Therapy", {"frequency", "percentage"}),
    "D4355":  ("D4355 Debridement", {"frequency", "percentage"}),
    "D4381":  ("D4381 Arestin", {"frequency", "percentage"}),
    "D4910":  ("D4910 Perio Maintenance", {"frequency", "percentage"}),
    "D5510":  ("D5510 Prosthodontics Repair/Reline", {"frequency", "percentage"}),
    "D5911":  ("D5911 Maxillofacial Prosthetics", {"percentage"}),
    "D6010":  ("D6010 Implants", {"frequency", "percentage"}),
    "D6058":  ("D6058 Abutment-supported porcelain/ceramic crown", {"frequency", "percentage"}),
    "D6190":  ("D6190 Surgical Implants", {"percentage"}),
    "D7140":  ("D7140 Oral Surgery", {"percentage"}),
    "D7220":  ("D7220", {"percentage"}),
    "D7230":  ("D7230", {"percentage"}),
    "D7240":  ("D7240", {"percentage"}),
    "D7280":  ("D7280", {"percentage"}),
    "D7283":  ("D7283", {"percentage"}),
    "D7950":  ("D7950", {"percentage"}),
    "D7952":  ("D7952", {"percentage"}),
    "D7971":  ("D7971", {"percentage"}),
    "D9110":  ("D9110 Adjunct Palliative Exam", {"frequency", "percentage"}),
    "D9222":  ("D9222 Deep sedation/General Anesthesia", {"frequency", "percentage"}),
    "D9944":  ("D9944 Occlusal Guard", {"frequency", "percentage"}),
    "Ortho-Agelimit": ("Ortho - Age limit", {"ageLimit"}),
    # Ortho Coverage: D8080's % (12/24; the row names no code of its own).
    "OrthoCoverage":  ("Ortho Coverage", {"percentage"}),
}
CODE_TO_ROW: dict[str, str] = {}

# Rows that name several codes (user 12/24, "When codes agree", as Chord
# 12/23): never filled from one code's own reading; a cell fills when every
# listed code the website gives says the same, a code it doesn't give is
# passed over, codes that differ leave it blank; Not Covered on all → 0.
# Keys are the console list's row names (Madhu's 12/21 notes); the panel finds
# each by its label (the reports print "D7310, D7311, D7320, D7321",
# "D7953 / D6104", "D7961 / D7962"; the BPO breakdown "D7961_D7962").
# row → (label, codes, columns, labels to find it by)
_RANGE_ROWS: dict[str, tuple[str, tuple[str, ...], tuple[str, ...], list[str]]] = {
    "D7310,D7311,D7320,D7321": ("D7310, D7311, D7320, D7321", ("D7310", "D7311", "D7320", "D7321"),
                                ("percentage",), ["D7310*D7311*D7320*D7321*", "D7310*"]),
    "D7953/D6104": ("D7953 / D6104", ("D7953", "D6104"), ("percentage",), ["D7953*D6104*", "D7953*"]),
    "D7961/D7962": ("D7961 / D7962", ("D7961", "D7962"), ("percentage",), ["D7961*D7962*", "D7961*"]),
}
for _row, (_label, _codes, _cols, _labels) in _RANGE_ROWS.items():
    FORM_GRID[_row] = (_label, set(_cols))
for _code in sorted({c for _l, codes, _c, _x in _RANGE_ROWS.values() for c in codes}):
    FORM_ONLY_SPEC.append({"key": f"rng_{_code.lower()}", "label": f"{_code} (range row)", "kind": "pct",
                           "section": "Range rows", "portal": ("code", _code)})

# DOES MISSING TOOTH CLAUSE APPLY? (a Covered-column row of the grid, console
# list 12/21): the portal's own answer, read as Smile reads it for each carrier
# (Mad 12/21: every client, every carrier where the site states it). Every
# other question stays blank, but Preventative Included in Yearly Max.
FORM_QUESTIONS: dict[str, tuple[str, str]] = {
    "missing_tooth": ("DoesMissingToothClauseApply?", "Does Missing Tooth Clause Apply?"),
    # Preventative Included in Yearly Max? (Mad 12/21: fill it too): the
    # carrier's own reading, as Smile reads it; blank where the site is silent.
    "prev_in_max":   ("PreventativeIncludedinYearlyMax?", "Preventative Included in Yearly Max?"),
}
# The other Covered-column (C) rows of Park Place's grid (the BPO breakdown,
# tests/fixtures/park_place_ucci_1221.txt). Madhu's 12/21 build left them
# blank; since 12/24 (user: "Both from website") each fills where the
# carrier's website states it, as on Willis (12/23). Their input names are not
# known, so each goes under its label without spaces and the panel finds it by
# its label. Values are the breakdown's: Yes / No, Crowns Pay On "Seat" /
# "Prep", Ortho Payment Timing as the carrier names it ("Quarterly").
# key → (label, labels to find it by).
WEBSITE_QUESTIONS: dict[str, tuple[str, list[str]]] = {
    "crowns_pay_on":        ("Crowns Pay On", ["Crowns Pay On*"]),
    "d2391_downgrade":      ("D2391 Composite Fillings downgraded to Amalgam", ["D2391*downgraded to Amalgam*"]),
    "d4346_share":          ("D4346 Gingival Therapy - Share Freq?", ["D4346*Share Freq*"]),
    "d4355_share":          ("D4355 Debridement Share Freq", ["D4355*Share Freq*"]),
    "d4910_share":          ("D4910 Shares frequency with Prophy?", ["D4910*Shares frequency with Prophy*"]),
    "d9110_share":          ("D9110 share freq with / other exams?", ["D9110*share freq*"]),
    "ortho_payment_timing": ("Ortho Payment Timing", ["Ortho Payment Timing*"]),
}
WEBSITE_QUESTION_NAMES: dict[str, str] = {k: _squash(label) for k, (label, _l) in WEBSITE_QUESTIONS.items()}
GRID_QUESTIONS: dict[str, str] = {k: name for k, (name, _l) in FORM_QUESTIONS.items()}
QUESTION_LABELS: dict[str, list[str]] = {name: [label + "*"] for name, label in FORM_QUESTIONS.values()}
QUESTION_LABELS.update({WEBSITE_QUESTION_NAMES[k]: labels for k, (_l, labels) in WEBSITE_QUESTIONS.items()})
QUESTION_ALIASES: dict[str, list[str]] = {}
_SMILE_QUESTIONS: dict[str, str] = {}
COVERED_BENEFIT_QUESTIONS: dict[str, tuple[str, tuple[str, ...]]] = {}
COVERED_ROWS: tuple = ()
COVERAGE_CELLS: dict[str, list[str]] = {}

# Grid rows that are not a code's row: spec key → (row, column).
GRID_ROWS: dict[str, tuple[str, str]] = {
    "ortho_coverage__age": ("Ortho-Agelimit", "ageLimit"),
}

# ORTHO-PAYMENT TIMING: Park asks it in the grid's Covered column, a
# confirmative (C) answer: blank.
ORTHO_PAYMENT_OPTIONS: tuple = ()

_ORTHO_COVERAGE_KEY = "ortho_coverage"
ROW_LABELS: dict[str, list[str]] = {}
GRID_ALIASES: dict[str, list[str]] = {}
for _row, (_label, _cols) in FORM_GRID.items():
    ROW_LABELS[_row] = [_label.rstrip(":") + "*"]
    if not re.fullmatch(r"D\d{4}", _row):
        GRID_ALIASES.setdefault(_row, []).append(_squash(_label))


# The range rows are found by the labels in _RANGE_ROWS.
for _row, (_label, _codes, _cols, _labels) in _RANGE_ROWS.items():
    ROW_LABELS[_row] = list(_labels)
    GRID_ALIASES.pop(_row, None)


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


def _row_age(value) -> str | None:
    """
    Subscriber / Dependent Age Limit?: no age ceiling is NAL, as Jefferson's
    breakdown prints it (99 / 999 → NAL); a stated age as it is.
    """
    text = str(value).strip()
    if re.fullmatch(r"9{2,3}", text) or re.search(r"no\s+age\s+limit|^none$", text, re.IGNORECASE):
        return "NAL"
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
# frequency is NC, a $0 deductible is met, and the blanks fill as Smile's
# (History NH, Age 0). They came with the DD INS / Toolkit / DD MO review, so
# the other carriers keep their own behaviour.
SMILE_DELTA_CARRIERS = ("delta_dental", "delta_toolkit", "delta_mo")

# MetLife fills by all of Smile's rules too (user 12/17: "make every MetLife of
# every client as Smile Partners"; that morning only its 0% codes did): 0% is
# NC, History NH where the portal gives no date, Age Limit 0 for a Not Covered
# code, a $0 deductible is met. On MetLife only, Smile's 12/08 Prep or Seat
# rule too (_major_not_covered).
SMILE_RULE_CARRIERS = SMILE_DELTA_CARRIERS + ("metlife",)

# DD RI: a $0 deductible is met too (user 12/24, as Willis / Affinity 12/23,
# with the family deductible 3 x individual: "a $0 deductible reads Met?
# Yes"). Only that rule; DD RI keeps filling only what the website states.
ZERO_IS_MET_CARRIERS = SMILE_RULE_CARRIERS + ("delta_dental_ri",)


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

    # Madhu's 12/14 build filled only what the portal states. Since 12/16 (user)
    # the three Delta carriers fill as Smile, and MetLife since 12/17: NC for a
    # 0% code, "NH" where the portal gives no date, Age Limit "0" for a Not
    # Covered code. The other carriers still fill only what the portal states.
    smile_rules = carrier in SMILE_RULE_CARRIERS
    if smile_rules:
        grid = _zero_percent_not_covered(spec, by_key, grid)
        grid += _no_history(spec, by_key, grid)
        grid = _not_covered_ages(spec, by_key, grid)
        grid = _ortho_not_covered_age(by_key, grid)
    fields += _met_flags(values, zero_is_met=carrier in ZERO_IS_MET_CARRIERS)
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

    grid += _range_cells(values)
    fields, grid, questions = _website_answers(values, fields, grid, questions)
    fields, grid, questions, dropped = _to_park(fields, grid, questions)
    questions, grid = _covered_answers(questions, grid)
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
        # What a carrier read that Park Place's form has no row for (not sent).
        "not_on_park_form": dropped,
        "left_for_user": [
            *([] if scraped else ["IN OR OON"]), "INS Fee Schedule",
            *([] if payer_hinted else ["Dental Exchange Payer Name / INS E-Claim Payer ID"]),
            *([] if wait_done else ["Waiting period details (Period / Applies To)"]),
            "Eligibility", "Mode of verification", "Eligibility notes",
        ],
    }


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
        out.append({"code": target[0], "column": "ageLimit", "value": "0", "level": "plan",
                    "source": field["key"], "label": field["label"]})
    return out


def _ortho_not_covered_age(by_key: dict, grid: list) -> list[dict]:
    """
    The form's ortho age row reads "0" when Ortho Coverage (D8080) is 0: Smile's
    age cell for not-covered ortho (user 12/16). That cell is a row of its own
    here, so _not_covered_ages doesn't reach it. Only a form whose row takes
    the portal's ortho age.
    """
    # Park Place: the row is "Ortho - Age limit", read by ortho_coverage__age.
    age_key = "ortho_coverage__age" if "ortho_coverage__age" in GRID_ROWS else "dep_age_limit"
    age = by_key.get(age_key) or {}
    if age.get("portal") != "_ortho_age" or age_key not in GRID_ROWS:
        return grid
    ortho = next((t[0] for t in (_grid_target(by_key[k], by_key) for k in ("ortho_coverage", "d8080")
                                 if k in by_key) if t), None)
    if not any(g["code"] == ortho and g["column"] == "percentage" and str(g["value"]).strip() == "0"
               for g in grid):
        return grid
    cell = GRID_ROWS[age_key]
    return [g for g in grid if (g["code"], g["column"]) != cell] + [
        {"code": cell[0], "column": cell[1], "value": "0", "level": "plan",
         "source": "ortho coverage (Not Covered)", "label": age.get("form_label") or age["label"]}]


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

def _to_park(fields: list, grid: list, questions: list) -> tuple[list, list, list, list]:
    """
    What the carrier layer (Smile's) sent, onto Park Place's Fill Form:

      * a code's row as the form names it (Park Place: every row by its code);
      * Smile's question names → Park Place's (Prep or Seat → CDQ1101);
      * on a row of the form, only the columns it has (D0120 has no %);
      * anything else Park Place's form has no row for is left out and listed.

    The spec's own reading comes first; a later one for the same cell is dropped.
    """
    dropped = []

    def drop(item, why):
        dropped.append({"item": item.get("name") or item.get("question")
                        or f'{item.get("code")} {item.get("column")}', "value": item.get("value"), "why": why})

    out_fields, seen = [], set()
    for f in fields:
        if f["name"] in _FIELD_RENAMES:
            f = dict(f, name=_FIELD_RENAMES[f["name"]])
        if f["name"] in _NOT_ON_FORM_FIELDS:
            drop(f, "not on Park Place's form")
        elif f["name"] not in seen:
            seen.add(f["name"])
            out_fields.append(f)

    known = set(GRID_QUESTIONS.values()) | set(COVERED_BENEFIT_QUESTIONS) | set(WEBSITE_QUESTION_NAMES.values())
    out_q, seen = [], set()
    for q in questions:
        # Park Place has no ORTHO-PAYMENT TIMING field (no options): since 12/24
        # Ortho Payment Timing goes out as its grid row (WEBSITE_QUESTIONS), whose
        # name happens to be "OrthoPaymentTiming" too.
        if q["question"] == "OrthoPaymentTiming" and ORTHO_PAYMENT_OPTIONS:
            v = str(q.get("value") or "").strip()
            hit = next((o for o in ORTHO_PAYMENT_OPTIONS if o.lower() == v.lower()), None)
            if hit and "insuranceDetails.orthoPaymentTiming" not in {f["name"] for f in out_fields}:
                out_fields.append({"name": "insuranceDetails.orthoPaymentTiming", "value": hit, "level": "plan",
                                   "source": q.get("source"), "label": "ORTHO-PAYMENT TIMING",
                                   "field_labels": FIELD_LABELS["insuranceDetails.orthoPaymentTiming"]})
            else:
                drop(q, "not one of ORTHO-PAYMENT TIMING's options")
            continue
        name = _SMILE_QUESTIONS.get(q["question"], q["question"])
        item = dict(q, question=name)
        if name == "CDQ1101":
            value = park_value({"park": "prep_or_seat"}, q.get("value"))
            if not value:
                drop(q, "not Prep or Seat")
                continue
            item.update(value=value, label=FORM_QUESTIONS["major_paid_on"][1])
        if name not in known:
            drop(q, "not on Park Place's form")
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
            drop(g, "no such row on Park Place's grid")
            continue
        # A row naming several codes takes only what they agree on (_range_cells).
        if row in _RANGE_ROWS and not g.get("range"):
            drop(g, "a row naming several codes: filled only when they agree")
            continue
        if g["column"] not in FORM_GRID[row][1]:
            drop(g, "no such column on this row of Park Place's grid")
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
    Yes/No rows Park Place's form asks that the portal answers through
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


# ══════════════════════════════════════════════════════════════════════════════
#  12/24 — YES/NO ROWS FROM WHAT THE WEBSITE STATES, ROWS NAMING SEVERAL CODES
# ══════════════════════════════════════════════════════════════════════════════
# Willis's 12/23 readings (sabrina/willis/prefill.py), on Park Place's own rows
# and values. Kept apart on purpose (one folder per client).

def _downgrade_answer(value, coverage) -> str | None:
    """A code downgraded?: the code's own downgrade wording (`_alternate_answer`);
    else No when the carrier lists the code (a downgrade field / limitation came
    back) and the website gives it a % or Not Covered, so its listing carries no
    downgrade (Pearl's 12/16 fill reports: "50%, no alternate benefit listed on
    the code -> No"). A carrier with no downgrade field, or a code the website
    doesn't list → None."""
    answer = _alternate_answer(value)
    if answer:
        return answer
    if value is None or not str(value).strip() or str(value).strip() in ("None", "N/A", "NA"):
        return None
    return "No" if _pct_state(coverage) is not None else None


def _alternate_answer(value) -> str | None:
    """A code's alternate benefit (downgrade) in the website's words → Yes / No:
    "True" / "* Yes" / "Alternate Benefit Provision ~ … ~ Will Apply" → Yes;
    "No" (DD RI's Alternate Benefit column) / "No Alternate Benefit" → No; no
    mention → None."""
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    if not text:
        return None
    if "no alternate benefit" in text or re.search(r"alternate benefit[^,\]']*will not apply", text):
        return "No"
    if re.search(r"alternate benefit[^,\]']*will apply", text):
        return "Yes"
    if re.search(r"\boptioned to\b|\balternate benefit\b|\bdowngrade", text):
        return "Yes"
    text = text.lstrip("* ").strip()
    if text in ("true", "yes", "y"):
        return "Yes"
    if text in ("no", "n"):
        return "No"
    return None


_CODE_OR_RANGE = re.compile(r"\bD(\d{4})\s*[-–]\s*D?(\d{4})\b|\bD(\d{4})\b", re.IGNORECASE)
_GROUP_WORDS = re.compile(r"\b(?:any|either|examinations|evaluations|procedures|prophylax[ie]s|cleanings)\b",
                          re.IGNORECASE)


def _codes_named(text) -> set[str]:
    """The CDT codes a limitation names, ranges spelled out ("D0120-D0180").
    Inside DD NJ's "Similar Procedures:" list a code may lose its D ("0120")."""
    text = str(text or "")
    for listed in re.findall(r"similar\s+procedures:\s*-?\s*([^|]*)", text, re.IGNORECASE):
        text += " " + re.sub(r"(?<![\dA-Za-z])(\d{4})\b", r"D\1", listed)
    codes = set()
    for m in _CODE_OR_RANGE.finditer(text):
        if m.group(1):
            low, high = int(m.group(1)), int(m.group(2))
            if 0 <= high - low <= 200:
                codes |= {f"D{n:04d}" for n in range(low, high + 1)}
        else:
            codes.add(f"D{m.group(3)}")
    return codes


def _shares_answer(text_a, text_b, code_a: str, code_b: str) -> str | None:
    """
    Whether two codes share one frequency, from the limitation the website
    prints under each: Yes when either names the other (DD NJ "Similar
    Procedures: D0120-D0180", Aetna's shared-frequency list) or both carry the
    same group limit (Toolkit "Oral examinations … are payable twice per
    calendar year"); No when each names other codes but not this one; None
    otherwise (nothing stated).
    """
    named_a, named_b = _codes_named(text_a), _codes_named(text_b)
    if code_b in named_a or code_a in named_b:
        return "Yes"
    if named_a - {code_a} and named_b - {code_b}:
        return "No"
    a = re.sub(r"\s+", " ", str(text_a or "")).strip().lower()
    b = re.sub(r"\s+", " ", str(text_b or "")).strip().lower()
    if not a or not b:
        return None
    first = lambda t: re.split(r"(?<=[.!?])\s", t)[0]
    for x, y in ((a, b), (b, a)):
        head = first(x)
        if _GROUP_WORDS.search(head) and (y.startswith(head) or head == first(y)):
            return "Yes"
    return None


def _shares_any(lim: dict, code: str, others: tuple[str, ...]) -> str | None:
    """Does <code> share its frequency with any of `others`: Yes when one pair
    does, No when the website answers No for a pair and Yes for none."""
    answers = [_shares_answer(lim.get(code), lim.get(other), code, other) for other in others]
    return "Yes" if "Yes" in answers else "No" if "No" in answers else None


# "Full mouth x-rays (which include bitewing x-rays) or a panorex are payable
# once in any three year period" (Toolkit), "Frequency includes panoramic
# x-ray" (DD NJ, D0210) / "Frequency includes full mouth series FMX" (D0330).
_XRAY_TOGETHER = (
    re.compile(r"\b(?:includ\w*|or)\s+(?:an?\s+|the\s+)?(?:\w+\s+){0,2}?(?:panoramic|panorex|pano)\b", re.IGNORECASE),
    re.compile(r"\b(?:includ\w*|or)\s+(?:an?\s+|the\s+)?(?:\w+\s+){0,2}?(?:full[\s-]*mouth|fmx|complete\s+series)",
               re.IGNORECASE),
)


def _xray_share(d0210, d0330) -> str | None:
    """D0210 and D0330 shares Freq?: Yes when D0210's limitation counts a
    panoramic film in its frequency, or D0330's counts a full mouth series."""
    if _XRAY_TOGETHER[0].search(str(d0210 or "")) or _XRAY_TOGETHER[1].search(str(d0330 or "")):
        return "Yes"
    return None


def teeth_answer(text) -> str | None:
    """
    D1351 : Teeth covered, from the sealant limitation's own words, as one of
    the breakdown's options: all (permanent) teeth → All Teeth; molars only →
    Permanent Molars; premolars / bicuspids only → Pre-Molars. Premolars and
    molars together (Toolkit "permanent bicuspids and first and second
    permanent molars") match no option: blank (Willis Toolkit fill report 12/23,
    needs a decision). "Not covered" / nothing stated → None.
    """
    clause = str(text or "")
    if re.search(r"\ball\s+(?:permanent\s+)?teeth\b|\bany\s+(?:permanent\s+)?tooth\b", clause, re.IGNORECASE):
        return "All Teeth"
    premolars = re.search(r"pre-?\s*molars?|bicuspids?", clause, re.IGNORECASE)
    molars = re.search(r"\bmolars?\b", re.sub(r"pre-?\s*molars?", " ", clause, flags=re.IGNORECASE), re.IGNORECASE)
    if premolars and molars:
        return None
    if molars:
        return "Permanent Molars"
    if premolars:
        return "Pre-Molars"
    return None


# "Age limitations: - From age 14" (DD NJ), "age 14 and over", "14 and older".
_MIN_AGE_RE = re.compile(r"\bfrom\s+age\s+(\d{1,2})\b|\bage\s+(\d{1,2})\s+and\s+(?:over|older|up)\b"
                         r"|\b(\d{1,2})\s+(?:years?\s+)?and\s+(?:over|older)\b|\bminimum\s+age\W+(\d{1,2})\b",
                         re.IGNORECASE)


def min_age(*texts) -> str | None:
    """D1110 : Min Age: a minimum age the website states for D1110."""
    for text in texts:
        m = _MIN_AGE_RE.search(str(text or ""))
        if m:
            return next(g for g in m.groups() if g)
    return None


def _range_cells(values: dict) -> list[dict]:
    """
    The _RANGE_ROWS cells (user 12/24, as Chord 12/23): the % every code of the
    row the website gives states alike (Not Covered → 0); a code it doesn't
    give is passed over; codes that differ leave the cell blank.
    """
    out = []
    for row, (label, codes, columns, _labels) in _RANGE_ROWS.items():
        got, sources = [], []
        for code in codes:
            key = f"rng_{code.lower()}"
            value = _pct_option(values.get(key) or "") if values.get(key) not in (None, "") else None
            if value:
                got.append(value)
                sources.append(key)
        if got and all(v == got[0] for v in got):
            out.append({"code": row, "column": "percentage", "value": got[0], "level": "plan", "range": True,
                        "source": " = ".join(sources), "label": f"{label} · percentage",
                        "form_labels": list(ROW_LABELS[row])})
    return out


def _website_answers(values: dict, fields: list, grid: list, questions: list) -> tuple[list, list, list]:
    """
    Park Place's Covered-column (C) rows and the Ortho Coverage cell, from what
    the website states (user 12/24, "Both from website"); a row it doesn't
    state stays blank. A carrier's own answer (its form_only, sent under a
    WEBSITE_QUESTIONS key, or OrthoPaymentTiming) comes first.

      * Does Missing Tooth Clause Apply? / Preventative Included in Yearly
        Max?: the spec's own reading (Madhu 12/21), else the carrier's clause /
        prev-in-max reading.
      * Crowns Pay On: the paid-on reading (seat / completion / delivery →
        Seat; prep → Prep).
      * D2391 Composite Fillings downgraded to Amalgam: the posterior-composite
        reading, else D2391's own alternate benefit (`_downgrade_answer`).
      * D4346 / D4355 Share Freq, D4910 Shares frequency with Prophy?, D9110
        share freq with other exams: the codes' limitations naming each other
        or one group limit (`_shares_any`); some carriers answer their own way.
      * Ortho Payment Timing: the carrier's reading, only when D8080 is covered.
      * Ortho Coverage (grid): D8080's %.
    """
    for q in questions:
        key = "ortho_payment_timing" if q.get("question") == "OrthoPaymentTiming" else q.get("question")
        if key in WEBSITE_QUESTION_NAMES:
            q["question"] = WEBSITE_QUESTION_NAMES[key]
            q["label"] = WEBSITE_QUESTIONS[key][0]
            if key == "crowns_pay_on":      # a carrier's "Seat Date" / "Prep Date"
                q["value"] = park_value({"park": "prep_or_seat"}, q.get("value")) or q.get("value")
    asked = {q["question"] for q in questions}

    def ask(key, value, source):
        name = WEBSITE_QUESTION_NAMES[key]
        value = str(value or "").strip()
        if value and name not in asked:
            asked.add(name)
            questions.append({"question": name, "value": value, "level": "plan", "source": source,
                              "label": WEBSITE_QUESTIONS[key][0]})

    for key, source in (("missing_tooth", "q_missing_tooth"), ("prev_in_max", "q_prev_in_max")):
        name, label = FORM_QUESTIONS[key]
        answer = _yesno(values.get(source) or "")
        if answer and name not in asked:
            asked.add(name)
            questions.append({"question": name, "value": answer, "level": "plan", "source": source,
                              "label": label})

    paid_on = str(values.get("q_major_paid_on") or "").lower()
    ask("crowns_pay_on", "Seat" if re.search(r"seat|completion|deliver", paid_on)
        else "Prep" if "prep" in paid_on else None, "q_major_paid_on")

    pct = {g["code"]: g["value"] for g in grid if g["column"] == "percentage"}
    ask("d2391_downgrade",
        _yesno(values.get("q_composites_downgraded") or "")
        or _downgrade_answer(values.get("q_alt_d2391"), pct.get("D2391")),
        "q_composites_downgraded / D2391 alternate benefit")

    lim = {code: values.get(f"q_lim_{code.lower()}") for code in _SHARE_CODES}
    ask("d4346_share", _shares_any(lim, "D4346", ("D1110", "D1120", "D4910")),
        "D4346 / D1110 / D1120 / D4910 limitations")
    ask("d4355_share", _shares_any(lim, "D4355", ("D1110", "D1120", "D4346", "D4910")),
        "D4355 / D1110 / D1120 / D4346 / D4910 limitations")
    ask("d4910_share", _shares_any(lim, "D4910", ("D1110", "D1120")), "D4910 / D1110 / D1120 limitations")
    ask("d9110_share", _shares_any(lim, "D9110", ("D0120", "D0140", "D0150")),
        "D9110 / D0120 / D0140 / D0150 limitations")
    # The spec's own reading only for a plan whose D8080 is covered, as the
    # carriers' own readings (form_only) ask.
    ask("ortho_payment_timing", values.get("ortho_payment_timing") if _pct_state(pct.get("D8080")) else None,
        "ortho_payment_timing")

    cells = {(g["code"], g["column"]) for g in grid}
    if ("OrthoCoverage", "percentage") not in cells and pct.get("D8080") not in (None, ""):
        grid.append({"code": "OrthoCoverage", "column": "percentage", "value": pct["D8080"], "level": "plan",
                     "source": "D8080 %", "label": "Ortho Coverage"})
    return fields, grid, questions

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
