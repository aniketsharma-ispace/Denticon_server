"""
Pearl Street Dental Partners (Sabrina ClientID 16) — prefilling Sabrina's Fill
Form from a portal export.

The carrier layer is Smile Partners' (its 10 carriers), copied into
sabrina/pearl_street and kept apart; rules marked shared and portal readings
stay, Smile's own business decisions are dropped. What the carriers read goes
through `_to_pearl_street` onto Pearl Street's rows (FORM_GRID / FORM_QUESTIONS,
from the live form's inputs on 12/14), or is dropped and listed under
`not_on_pearl_street_form` where Pearl Street's form has no such row or column.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules
from .sheet.spec import _SPEC as _SHEET_SPEC
from .transforms import pearl_street_value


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
    # DOES THE PLAN HAS OON BENEFITS? (Pearl Street names it oonBenefits).
    "oon_benefits":    ("insuranceDetails.oonBenefits",                     "plan"),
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
    # ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT (Pearl Street's form, 12/14).
    "ortho_ded":       ("benefitsInfo.orthoDedAmount",                      "appointment"),
    "ortho_ded_paid":  ("benefitsInfo.orthoDedMetAmount",                   "appointment"),
}

# Not on Pearl Street's form: a plan Diagnostic %.
_NOT_ON_FORM_FIELDS = {
    "insuranceDetails.diagnostic",
    # No CALENDAR/FISCAL YEAR on Pearl Street's form.
    "insuranceDetails.calendarorfiscal",
}
# Smile's names for fields Pearl Street's form names otherwise.
_FIELD_RENAMES = {"insuranceDetails.planHasOonBenefits": "insuranceDetails.oonBenefits"}

FIELD_LABELS: dict[str, list[str]] = {
    "insuranceDetails.oonBenefits":                 ["DOES THE PLAN HAS OON BENEFITS?*", "*PLAN HAS OON BENEFITS*"],
    "insuranceDetails.orthoPaymentTiming":          ["ORTHO-PAYMENT TIMING*"],
    "insuranceDetails.planType":                    ["PLAN TYPE"],
    "insuranceDetails.familyDeductibleAppliesPrev": ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"],
    "insuranceDetails.familyDeductibleAppliesDiag": ["FAMILY DIAGNOSTIC?*"],
    # IS ORTHO A COVERED BENEFIT?: Yes / No from what the website states (12/22).
    "benefitsInfo.orthoMaximumCovered":             ["IS ORTHO A COVERED BENEFIT?*"],
}
# EMPLOYER NAME: its input name is not known, so the panel finds it by its
# label. Pearl Street's Excel row: "Employer Name — Need to confirm Group name".
EMPLOYER_FIELD = "insuranceDetails.employerName"
FIELD_LABELS[EMPLOYER_FIELD] = ["EMPLOYER NAME*"]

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
    {"key": "pct_prev_class",  "label": "Preventive class %", "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_prev"},
    {"key": "pct_basic_class", "label": "Basic class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_basic"},
    {"key": "pct_major_class", "label": "Major class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_major"},
    # PAs - D0220 and D0230 % ?: the sheet row names two codes, so its spec row
    # reads nothing (portal None, every carrier). Read here off D0220, else
    # D0230, with its Frequency (12/16 fill reports: blank on every carrier).
    {"key": "pas_d0220_d0230", "label": "PAs - D0220 and D0230 % ?", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D0220", "D0230"), "form_row": "D0220"},
    {"key": "pas_d0220_d0230__freq", "label": "PAs - D0220 and D0230 % ? · Frequency", "kind": "frequency",
     "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", "D0220", "D0230"),
     "derived": True, "row_key": "pas_d0220_d0230", "aspect": "freq"},
]

# Rows naming two codes (or a service on a SPECIALITIES tab), which the sheet's
# spec rows read nothing for (portal None): form row → (its codes, columns).
# Each code is read on its own (the "pair_<code>" rows below, never on the
# grid themselves); a cell is filled when every code that states it says the
# same, and left blank when they differ (12/16 DD MO: D2930 1XLifetime, D2931
# 1X60Months). Endodontics is D3310's; Periodontics the periodontal surgery
# and SRP codes' common % (DD RI: 100% SRP, 80% surgery → blank).
_PAIR_ROWS: tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("D9910",        ("D9910", "D9911"), ("percentage", "frequency")),
    ("D2930",        ("D2930", "D2931"), ("percentage", "frequency", "ageLimit")),
    ("D5110/D5120",  ("D5110", "D5120"), ("percentage", "frequency")),
    ("D5130/D5140",  ("D5130", "D5140"), ("percentage", "frequency")),
    ("D5211/D5212",  ("D5211", "D5212"), ("percentage", "frequency")),
    ("D5225/D5226",  ("D5225", "D5226"), ("percentage", "frequency")),
    ("D5730/D5731",  ("D5730", "D5731"), ("percentage", "frequency")),
    ("D5750/D5751",  ("D5750", "D5751"), ("percentage", "frequency")),
    ("Endodontics",  ("D3310",),         ("percentage", "frequency")),
    ("Periodontics", ("D4260", "D4266", "D4341"), ("percentage",)),
)
_PAIR_SUFFIX = {"percentage": "", "frequency": "__freq", "ageLimit": "__age"}
for _code in sorted({c for _row, _codes, _cols in _PAIR_ROWS for c in _codes}):
    _key = f"pair_{_code.lower()}"
    FORM_ONLY_SPEC.append({"key": _key, "label": f"{_code} (paired row)", "kind": "pct",
                           "section": "Paired rows", "portal": ("code", _code)})
    for _suffix, _source, _kind in (("freq", "frequency_limit", "frequency"), ("age", "age_limit", "agelimit")):
        FORM_ONLY_SPEC.append({"key": f"{_key}__{_suffix}", "label": f"{_code} (paired row) · {_suffix}",
                               "kind": _kind, "section": "Paired rows",
                               "portal": ("codefield", _source, _code),
                               "derived": True, "row_key": _key, "aspect": _suffix})

# ── Yes/No rows from what the website states (user 12/22) ─────────────────────
# "Fill what the website states for every Pearl carrier": Madhu's 12/15 build
# left every confirmative (C) row blank. Read here as the audit reads a field,
# never audited (the sheet's own rows for these questions read nothing). A
# carrier's own FORM_ONLY_SPEC entry of the same key comes first: its own
# field names (Cigna / UCCI alternate benefit, UCCI / DD RI deductible) or its
# own reader (DD NJ's missing tooth, the Toolkit's prep / seat). Nothing here
# answers a row the website doesn't state; `_website_answers` turns them into
# the form's rows.
FORM_ONLY_SPEC += [
    {"key": "q_missing_tooth",     "label": "Does Missing Tooth Clause Apply?", "kind": "yesno",
     "section": "Clauses", "portal": "missing_tooth"},
    {"key": "q_major_paid_on",     "label": "Major services paid on (Prep / Seat)", "kind": "text",
     "section": "Clauses", "portal": "_major_paid_on"},
    {"key": "q_crowns_downgraded", "label": "Posterior crowns downgraded", "kind": "yesno",
     "section": "Clauses", "portal": "porcelain_posterior_downgrade"},
    {"key": "q_d2391", "label": "Posterior composites (D2391-D2394) %", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D2391", "D2392", "D2393", "D2394")},
    {"key": "q_d8090", "label": "D8090 %", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D8090")},
    {"key": "q_d8670", "label": "D8670 %", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D8670")},
    {"key": "q_d0210_ded", "label": "D0210 · deductible", "kind": "text", "section": "Coverage by CDT Code",
     "portal": ("codefield", "deductible", "D0210")},
    *[{"key": f"q_alt_{code.lower()}", "label": f"{code} · alternate benefit", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "alternate_benefit", code)}
      for code in ("D2620", "D2630", "D2642", "D2643", "D2740")],
    # The limitation each carrier prints under a code: which codes share its
    # frequency, and D1351's teeth (Aetna / UCCI name their own fields).
    *[{"key": f"q_lim_{code.lower()}", "label": f"{code} · limitation", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "limitation", code)}
      for code in ("D0120", "D0150", "D0140", "D4910", "D1110", "D1351")],
]


def _squash(label: str) -> str:
    """A label as Sabrina names its input: 'Is this for Bruxism Only?' → 'IsthisforBruxismOnly?'."""
    return re.sub(r"\s+", "", str(label))


# ══════════════════════════════════════════════════════════════════════════════
#  PEARL STREET'S GRID (the live Fill Form, 12/15: console list of the General
#  Breakdown tab's inputs)
# ══════════════════════════════════════════════════════════════════════════════
#
# Input row name → (form label, its columns). Every Covered column is left
# out: on Pearl Street every confirmative (C) question stayed blank (Mad,
# 12/15). Since 12/22 (user: "fill what the website states") the Yes/No cell
# of the rows the fill reports list bare ("D0431", "D1354", "D4381", "PAs -
# D0220 and D0230 % ?", "D4910_Shared_Freq_Prophy", "Are D26xx Downgraded?")
# is filled where the website states it (`covered` below).
FORM_GRID: dict[str, tuple[str, set[str]]] = {
    "Diagnostic"          : ("Diagnostic (D0272)", {"percentage"}),
    "D4355"               : ("Full mouth debridement D4355", {"frequency", "percentage", "history"}),
    "D9230"               : ("Analgesia/Nitrous D9230 %", {"percentage", "ageLimit"}),
    "D9944"               : ("Occlusal Guard D9944", {"frequency", "percentage"}),
    "D9945"               : ("Occlusal Guard D9945", {"frequency", "percentage"}),
    "D0150"               : ("Comprehensive Exam D0150", {"frequency", "percentage", "history"}),
    "D0120"               : ("Periodic Exam D0120", {"frequency", "percentage", "history"}),
    "D0140"               : ("Limited Exam D0140", {"frequency", "percentage", "history"}),
    "D1110"               : ("Prophylaxis D1110", {"frequency", "percentage", "history"}),
    "D0220"               : ("PAs - D0220 and D0230 % ?", {"frequency", "percentage", "covered"}),
    "D0210"               : ("Full-Mouth Xray D0210", {"frequency", "percentage", "history"}),
    "D0330"               : ("Panoramic Xray D0330:", {"frequency", "percentage", "history"}),
    "D0274"               : ("Xray_Bitewings D0274", {"frequency", "percentage", "history"}),
    "D0277"               : ("D0277", {"frequency", "percentage"}),
    "D0431"               : ("D0431", {"frequency", "percentage", "covered"}),
    "D1351"               : ("Sealants D1351", {"frequency", "percentage", "ageLimit", "history"}),
    "D2991"               : ("D2991 Application of hydroxyapatite regeneration medicament", {"frequency", "percentage", "ageLimit"}),
    "D1354"               : ("D1354", {"frequency", "percentage", "covered"}),
    "D1206"               : ("Fluoride D1206", {"frequency", "percentage", "ageLimit", "history"}),
    "D1208"               : ("D1208", {"frequency", "percentage", "ageLimit"}),
    "D1510"               : ("Space Maint D1510", {"frequency", "percentage", "ageLimit"}),
    "D4341"               : ("Scaling Root Planing D4341/D4342", {"frequency", "percentage", "quads", "history"}),
    "Sabrina039"          : ("D4341 Perio Scaling LL", {"history"}),
    "Sabrina040"          : ("D4341 Perio Scaling LR", {"history"}),
    "Sabrina041"          : ("D4341 Perio Scaling UL", {"history"}),
    "Sabrina042"          : ("D4341 Perio Scaling UR", {"history"}),
    "D4910"               : ("Perio Maintenance D4910 %", {"percentage"}),
    "Sabrina007"          : ("D4910_Shared_Freq_Prophy", {"frequency", "history", "covered"}),
    "D4346"               : ("D4346", {"frequency", "percentage", "history"}),
    "D4381"               : ("D4381", {"frequency", "percentage", "covered"}),
    "D2740"               : ("Replacement Frequency:Crown D2740", {"frequency", "percentage"}),
    "D2620"               : ("Are D2620 Downgraded?", {"frequency", "percentage", "covered"}),
    "D2630"               : ("Are D2630 Downgraded?", {"frequency", "percentage", "covered"}),
    "D2642"               : ("Are D2642 Downgraded?", {"frequency", "percentage", "covered"}),
    "D2643"               : ("Are D2643 Downgraded?", {"frequency", "percentage", "covered"}),
    "D2751"               : ("D2751", {"frequency", "percentage", "ageLimit"}),
    "D2950"               : ("Core Buildup (D2950) %", {"frequency", "percentage"}),
    "D6250"               : ("Bridges D6250", {"frequency", "percentage"}),
    "D5110"               : ("Dentures D5110", {"frequency", "percentage"}),
    "Partials"            : ("Partials D5120", {"frequency", "percentage"}),
    "D2160"               : ("Fillings D2160", {"frequency", "percentage"}),
    "D2930"               : ("D2930/D2931", {"frequency", "percentage", "ageLimit"}),
    "D0350"               : ("D0350", {"percentage"}),
    "D9910"               : ("D9910/D9911", {"frequency", "percentage"}),
    "D6010"               : ("D6010", {"frequency", "percentage"}),
    "D6057"               : ("Implant Abutment (D6057) %", {"percentage"}),
    "D6058"               : ("Implant Crown/Bridge (D6058) %", {"frequency", "percentage"}),
    "D6061"               : ("D6061", {"percentage"}),
    "D6104"               : ("D6104", {"percentage"}),
    "D6106"               : ("D6106", {"frequency", "percentage"}),
    "D9239"               : ("D9239", {"frequency", "percentage"}),
    "D9243"               : ("D9243", {"frequency", "percentage"}),
    # The Endodontics / Periodontics / Oral Surgery / Orthodontics tabs (not in
    # the console list): named by their code, columns from the Excel tab;
    # found by label when the name misses.
    "D3310"               : ("D3310", {"percentage"}),
    "D4266"               : ("D4266", {"percentage"}),
    "D4260"               : ("D4260", {"frequency", "percentage"}),
    "D7140"               : ("D7140", {"percentage"}),
    "D7210"               : ("D7210", {"percentage"}),
    "D7220"               : ("D7220", {"percentage"}),
    "D7230"               : ("D7230", {"percentage"}),
    "D7240"               : ("D7240", {"percentage"}),
    "D7953"               : ("D7953", {"percentage"}),
    "D7111"               : ("D7111", {"percentage"}),
    # The ENDODONTICS / PERIODONTICS tabs' service and denture rows (Excel
    # rows 82-87, 96-97; 12/16 DD RI / DD MO / Toolkit / UCCI fill reports).
    # Their input names are not known: no input ends in these names, so the
    # panel finds each row by its label.
    "Endodontics"         : ("Endodontics", {"frequency", "percentage"}),
    "Periodontics"        : ("Periodontics", {"percentage"}),
    "D5110/D5120"         : ("D5110/D5120", {"frequency", "percentage"}),
    "D5130/D5140"         : ("D5130/D5140", {"frequency", "percentage"}),
    "D5211/D5212"         : ("D5211/D5212", {"frequency", "percentage"}),
    "D5225/D5226"         : ("D5225/D5226", {"frequency", "percentage"}),
    "D5730/D5731"         : ("D5730/D5731", {"frequency", "percentage"}),
    "D5750/D5751"         : ("D5750/D5751", {"frequency", "percentage"}),
    "Coverage"            : ("Coverage", {"percentage"}),
    "SubscriberAgeLimit?" : ("Subscriber Age Limit?", {"ageLimit"}),
    "DependentAgeLimit?"  : ("Dependent Age Limit?", {"ageLimit"}),
}
CODE_TO_ROW: dict[str, str] = {}
# One column of a code on a row of its own: D4910's Frequency and History sit
# on the D4910_Shared_Freq_Prophy row (Sabrina007), its % on "Perio
# Maintenance D4910 %" (the Excel's one D4910 row has all three; 12/16 Toolkit
# / UCCI / DD INS fill reports: Sabrina007 blank). Marquee's form does the same.
CELL_TO_ROW: dict[tuple[str, str], str] = {
    ("D4910", "frequency"): "Sabrina007",
    ("D4910", "history"):   "Sabrina007",
}
# The four SRP quadrant History rows (Sabrina039-042): NH on each when D4341's
# History is NH (12/16 DD RI / DD MO / Toolkit / UCCI fill reports). A dated
# D4341 History names no quadrant, so they are left blank then. Cigna: always
# blank (user 12/30: "D4341 Perio Scaling LL / LR / UL / UR - Do not update NH").
SRP_QUADRANT_ROWS = ("Sabrina039", "Sabrina040", "Sabrina041", "Sabrina042")

# DOES MISSING TOOTH CLAUSE APPLY? (input from the console list): Aetna's own
# answer from its plan remarks (Mad 12/21: every client, Aetna); since 12/22
# every carrier that states it.
FORM_QUESTIONS: dict[str, tuple[str, str]] = {
    "missing_tooth": ("CDQ1101", "Does Missing Tooth Clause Apply?"),
}
# The other Yes/No rows of Pearl Street's General Breakdown and SPECIALITIES
# tabs (user 12/22: filled where the website states them; Madhu's 12/15 build
# left them blank). Their input names are not known (only CDQ1101 is), so each
# goes under its label without spaces and the panel finds it by its label (the
# fill reports' wording: the live form reads "DOl5O and D0120 …").
# key → (label, labels to find it by).
WEBSITE_QUESTIONS: dict[str, tuple[str, list[str]]] = {
    "major_paid_prep":  ("Are Major Services Paid on Prep?", ["Are Major Services Paid on Prep*"]),
    "major_paid_seat":  ("-or- Seat?", ["-or- Seat*"]),
    "birthday_rule":    ("Does the Birthday rule apply?", ["Does the Birthday rule apply*"]),
    "exam_share":       ("D0150 and D0120 share the same Freq?",
                         ["*and D0120 share the same Freq*"]),
    "exam_d0140_share": ("Does D0150 / D0120 share frequency with D0140 ?",
                         ["*share frequency with D0140*"]),
    "d0210_deductible": ("Deductible applies to D0210?", ["Deductible applies to D0210*"]),
    "premolars":        ("Pre-Molars Covered?", ["Pre-Molars Covered*", "*Molars Covered*"]),
    "crowns_downgraded": ("Are crowns ( D2740 ) downgraded ?", ["*crowns*D2740*downgraded*"]),
    "posterior_composites": ("Are Composite Fillings Covered on Posterior Teeth?",
                             ["Are Composite Fillings Covered on Posterior Teeth*"]),
    "covered_as_major": ("If Yes Covered as Major?", ["If Yes Covered as Major*"]),
    # The Toolkit's own answer (12/30); no other carrier sends it.
    "bruxism_only":     ("Is this for Bruxism Only?", ["Is this for Bruxism Only*"]),
    "adult_ortho":      ("Is D8670 Comprehensive orthodontic treatment of the adult dentition a covered benefit?",
                         ["*D8670*adult*covered benefit*", "*D8090*adult*covered benefit*"]),
}
WEBSITE_QUESTION_NAMES: dict[str, str] = {k: _squash(label) for k, (label, _l) in WEBSITE_QUESTIONS.items()}
GRID_QUESTIONS: dict[str, str] = {k: name for k, (name, _l) in FORM_QUESTIONS.items()}
QUESTION_LABELS: dict[str, list[str]] = {name: [label + "*"] for name, label in FORM_QUESTIONS.values()}
QUESTION_LABELS.update({WEBSITE_QUESTION_NAMES[k]: labels for k, (_l, labels) in WEBSITE_QUESTIONS.items()})
QUESTION_ALIASES: dict[str, list[str]] = {}
_SMILE_QUESTIONS: dict[str, str] = {}
# Answered from what the website states for the codes (12/22, Jefferson's
# reading): Yes when any of them is covered above 0%, No when every code it
# states is Not Covered / 0.
COVERED_BENEFIT_QUESTIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    "IsEndodonticTreatmentaCoveredBenefit?": ("Is Endodontic Treatment a Covered Benefit?", ("D3310",)),
    "IsPeriodonticTreatmentaCoveredBenefit?": ("Is Periodontic Treatment a Covered Benefit?",
                                              ("D4260", "D4266", "D4341")),
    "IsOralSurgeryaCoveredBenefit?": ("Is Oral Surgery a Covered Benefit?",
                                      ("D7140", "D7210", "D7220", "D7230", "D7240")),
}
for _name, (_label, _codes) in COVERED_BENEFIT_QUESTIONS.items():
    QUESTION_LABELS[_name] = [_label + "*", "*" + re.sub(r"^Is\s+|\?$", "", _label) + "*"]
COVERED_ROWS: tuple = ()
# Rows whose Yes/No cell is whether the code is covered (12/22): Yes above 0%,
# No at 0 / Not Covered. "PAs - D0220 and D0230 % ?" is the D0220 row.
COVERAGE_CELLS: dict[str, list[str]] = {
    "D0431": ["D0431"], "D1354": ["D1354"], "D4381": ["D4381"],
    "D0220": ["PAs - D0220 and D0230 % ?*"],
}

# Grid rows that are not a code's row: spec key → (row, column).
GRID_ROWS: dict[str, tuple[str, str]] = {
    "subscriber_age_limit": ("SubscriberAgeLimit?", "ageLimit"),
    "dep_age_limit":        ("DependentAgeLimit?",  "ageLimit"),
    "dependent_age_limit":  ("DependentAgeLimit?",  "ageLimit"),
}

# ORTHO-PAYMENT TIMING: a carrier's reading, when it is one of the form's options.
ORTHO_PAYMENT_OPTIONS = ("Bill", "Monthly", "Quarterly", "Semi", "Yearly", "OneTime", "STR")
# The carriers' names for two of them (12/16: "Semi Yearly" was dropped).
_ORTHO_PAYMENT_NAMES = {"semi yearly": "Semi", "one time": "OneTime"}

_ORTHO_COVERAGE_KEY = "ortho_coverage"
ROW_LABELS: dict[str, list[str]] = {}
GRID_ALIASES: dict[str, list[str]] = {"Coverage": ["Orthocoverage"]}
for _row, (_label, _cols) in FORM_GRID.items():
    ROW_LABELS[_row] = [_label.rstrip(":") + "*"]
    if not re.fullmatch(r"D\d{4}", _row):
        GRID_ALIASES.setdefault(_row, []).append(_squash(_label))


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
    if key == "metlife":
        financials = ((raw.get("metlife_data") or {}).get("financials") or {})
        family_card = financials.get("deductible_fam") or {}
        family_amount = family_card.get("total") if isinstance(family_card, dict) else None
        if _money(family_amount or "") is None:
            values["family_ded"] = "0"
        else:
            values["family_ded"] = str(family_amount).strip()
    elif key == "delta_dental" and _money(values.get("family_ded") or "") is None:
        values["family_ded"] = "0"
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
    fields += _met_flags(values, zero_is_met=smile_rules)
    grid_hook = _hook(hooks, "adjust_grid")
    if grid_hook:
        grid = grid_hook(grid)
    reader = _hook(hooks, "form_only")
    carrier_cells = []
    if reader:
        try:
            extras = reader(values.get("_view") or {}, values) or []
        except Exception:          # a form-only extra must never sink the fill
            extras = []
        for item in extras:
            if item.get("question"):
                questions.append(item)
            elif item.get("code") and item.get("column"):
                carrier_cells.append(item)
                # The carrier's own reading wins over the spec's for this cell
                # (no value: the spec's reading is dropped, the cell left blank).
                if item.pop("replace", False):
                    grid = [g for g in grid if (g["code"], g["column"]) != (item["code"], item["column"])]
                    if item.get("value") in (None, ""):
                        continue
                grid.append(item)
            else:
                fields = _apply_field_extras(fields, [item])

    pair_cells = _pair_cells(values, freq_reader, vocab, carrier_cells)
    pair_cells = _blank_unavailable_metlife_pair_frequency(carrier, values, pair_cells)
    grid += pair_cells
    # Cigna (user 12/30): the four SRP quadrant History rows stay blank, no NH.
    if carrier != "cigna":
        grid += _srp_quadrants(grid)
    if carrier == "cigna":
        grid += _covered_ages_99(grid)
    fields = _family_mirrors(fields)
    fields += _ortho_amounts(fields, grid, values)
    fields += _employer_name(fields)

    fields, grid, questions = _website_answers(values, fields, grid, questions)
    questions = _invert_metlife_pearl_posterior_composites(carrier, questions)
    fields, grid, questions, dropped = _to_pearl_street(fields, grid, questions)
    questions, grid = _covered_answers(questions, grid)
    if carrier == "delta_dental":
        questions = _fixed_dollar_covered(questions, portal_raw)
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

    fields, grid, questions = _leave_metlife_pearl_fields_blank(carrier, fields, grid, questions)
    # Rows and questions the carrier leaves blank whatever the website states.
    blank_rows = getattr(hooks, "BLANK_ROWS", ())
    blank_questions = {WEBSITE_QUESTION_NAMES[k] for k in getattr(hooks, "BLANK_QUESTIONS", ())}
    blank_cells = set(getattr(hooks, "BLANK_CELLS", ()))
    grid = [g for g in grid if g["code"] not in blank_rows and (g["code"], g["column"]) not in blank_cells]
    questions = [q for q in questions if q["question"] not in blank_questions]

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
        # What a carrier read that Pearl Street's form has no row for (not sent).
        "not_on_pearl_street_form": dropped,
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
    age = by_key.get("dep_age_limit") or {}
    if age.get("portal") != "_ortho_age" or "dep_age_limit" not in GRID_ROWS:
        return grid
    ortho = next((t[0] for t in (_grid_target(by_key[k], by_key) for k in ("ortho_coverage", "d8080")
                                 if k in by_key) if t), None)
    if not any(g["code"] == ortho and g["column"] == "percentage" and str(g["value"]).strip() == "0"
               for g in grid):
        return grid
    cell = GRID_ROWS["dep_age_limit"]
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


# ══════════════════════════════════════════════════════════════════════════════
#  12/16 FILL REPORTS — readings every carrier shares
# ══════════════════════════════════════════════════════════════════════════════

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
    deductible, so the family answers are the individual ones (DD RI, Toolkit
    and UCCI fill reports, 12/16: "same as IND"; Riccobene's reading, 12/15).
    A carrier's own family answer (Cigna's, from the family deductible's
    classes) is kept.
    """
    by_name = {f["name"]: f for f in fields}
    out = list(fields)
    for ind, fam, label in _FAMILY_MIRRORS:
        src = by_name.get(ind)
        if src and fam not in by_name and src.get("value") in ("Yes", "No"):
            out.append({"name": fam, "value": src["value"], "level": src.get("level", "plan"),
                        "source": f'{src.get("source")} (same as individual)', "label": label})
    return out


def _ortho_amounts(fields: list[dict], grid: list[dict], values: dict) -> list[dict]:
    """
    ORTHODONTICS DED AMOUNT / ORTHO DED MET AMOUNT 0 on a plan with no
    deductible at all (individual deductible 0, family 0 or not stated), once
    the export says anything of ortho (the ortho Coverage % is filled, covered
    or 0): Toolkit / UCCI fill reports, 12/16: "no deductible on the plan
    (IND / FAMILY already show 0)". Only where the carrier read nothing.

    Lifetime Maximum / Used 0 for ortho not covered stays with the carriers
    that say the plan has no ortho (DD INS 12/03, DD RI 12/16): an ortho
    Coverage of 0 can also be this patient's age or relationship (DD MO
    "Dependents through age 18" for a spouse), where the plan's maximum is
    not 0.
    """
    have = {f["name"] for f in fields}
    cover = next((g["value"] for g in grid if g["code"] == "Coverage" and g["column"] == "percentage"), None)
    if _pct_state(cover) is None:
        return []
    ind, fam = _money(values.get("indiv_ded") or ""), _money(values.get("family_ded") or "")
    if ind is None or float(ind) != 0 or (fam is not None and float(fam) != 0):
        return []
    return [{"name": name, "value": "0", "level": "appointment", "source": "plan has no deductible",
             "label": label}
            for name, label in (("benefitsInfo.orthoDedAmount", "Orthodontics Ded Amount $"),
                                ("benefitsInfo.orthoDedMetAmount", "Ortho Ded Met Amount"))
            if name not in have]


def _employer_name(fields: list[dict]) -> list[dict]:
    """EMPLOYER NAME: the group name (Pearl Street's Excel: "Need to confirm Group name")."""
    group = next((f for f in fields if f["name"] == "insuranceDetails.groupName"), None)
    if not group or EMPLOYER_FIELD in {f["name"] for f in fields}:
        return []
    return [{"name": EMPLOYER_FIELD, "value": group["value"], "level": "plan",
             "source": f'{group.get("source")} (Employer Name = Group Name)', "label": "Employer Name",
             "field_labels": FIELD_LABELS[EMPLOYER_FIELD]}]


def _pair_cells(values: dict, freq_reader=None, vocab=None, carrier_cells=()) -> list[dict]:
    """
    The _PAIR_ROWS cells: what every code of the row that states it says alike.

    A carrier's own cell for one of the codes (DD RI's "Frequency not available",
    keyed by the code; a blank one leaves the code unread) is that code's
    reading; otherwise the spec's.
    """
    own_cells = {}
    for g in carrier_cells:
        own_cells[(g.get("code"), g.get("column"))] = g
    out = []
    for row, codes, columns in _PAIR_ROWS:
        for column in columns:
            got, sources = [], []
            for code in codes:
                key = f"pair_{code.lower()}{_PAIR_SUFFIX[column]}"
                own = own_cells.get((code, column))
                if own is not None:
                    if own.get("value") not in (None, ""):
                        got.append(own["value"])
                        sources.append(str(own.get("source") or key))
                    continue
                raw = values.get(key)
                if raw in (None, ""):
                    continue
                if column == "percentage":
                    value = _pct_option(raw)
                elif column == "frequency":
                    value = None
                    if freq_reader:
                        try:
                            value = freq_reader(raw)
                        except Exception:  # the shared reading below still applies
                            value = None
                    if value is None:
                        value = _frequency(raw, vocab)
                else:
                    value = _age_limit(raw)
                if value:
                    got.append(value)
                    sources.append(key)
            if got and all(v == got[0] for v in got):
                out.append({"code": row, "column": column, "value": got[0], "level": "plan",
                            "source": " = ".join(sources), "label": f"{FORM_GRID[row][0]} · {column}"})
    return out


# Age Limit 99 for a covered code that states no age (Cigna, user 12/30: "Did
# not update age of D2991, D2930. If age is not available for a covered code,
# update 99"). Every code row with an Age Limit cell; covered = its
# Percentage above 0. A stated age, a Not Covered row (0 / NC) and a code
# not looked up are left as they are.
def _covered_ages_99(grid: list[dict]) -> list[dict]:
    have = {(g["code"], g["column"]) for g in grid}
    out = []
    for row, (label, columns) in FORM_GRID.items():
        if "ageLimit" not in columns or not re.fullmatch(r"D\d{4}", row) or (row, "ageLimit") in have:
            continue
        pct = next((g["value"] for g in grid if g["code"] == row and g["column"] == "percentage"), None)
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*%?\s*", str(pct or ""))
        if m and float(m.group(1)) > 0:
            out.append({"code": row, "column": "ageLimit", "value": "99", "level": "plan",
                        "source": f"covered ({pct}), no age stated → 99", "label": f"{label} · Age Limit"})
    return out


def _srp_quadrants(grid: list[dict]) -> list[dict]:
    """D4341 Perio Scaling LL / LR / UL / UR History: NH when D4341's History is NH."""
    hist = next((g["value"] for g in grid if g["code"] == "D4341" and g["column"] == "history"), None)
    if str(hist or "").strip().upper() != "NH":
        return []
    return [{"code": row, "column": "history", "value": "NH", "level": "appointment",
             "source": "d4341__hist (NH)", "label": f"{FORM_GRID[row][0]} · History"}
            for row in SRP_QUADRANT_ROWS]


def subscriber_age_cell(value, source: str) -> list[dict]:
    """Subscriber Age Limit? as a carrier reads it: 99 / no ceiling → NAL, an age as stated."""
    age = _row_age(value) if value not in (None, "") else None
    if not age:
        return []
    return [{"code": "SubscriberAgeLimit?", "column": "ageLimit", "value": age, "level": "plan",
             "source": source, "label": "Subscriber Age Limit?"}]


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

def _to_pearl_street(fields: list, grid: list, questions: list) -> tuple[list, list, list, list]:
    """
    What the carrier layer (Smile's) sent, onto Pearl Street's Fill Form:

      * a code's row as the form names it (Pearl Street: every row by its code);
      * Smile's question names → Pearl Street's (Prep or Seat → CDQ1101);
      * on a row of the form, only the columns it has (D0120 has no %);
      * anything else Pearl Street's form has no row for is left out and listed.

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
            drop(f, "not on Pearl Street's form")
        elif f["name"] == "benefitsInfo.orthoMaximumCovered" and f.get("value") not in ("Yes", "No"):
            drop(f, "ORTHO MAXIMUM COVERED is Yes / No on Pearl Street's form")
        elif f["name"] not in seen:
            seen.add(f["name"])
            out_fields.append(f)

    known = set(GRID_QUESTIONS.values()) | set(COVERED_BENEFIT_QUESTIONS) | set(WEBSITE_QUESTION_NAMES.values())
    out_q, seen = [], set()
    for q in questions:
        if q["question"] == "OrthoPaymentTiming":
            v = str(q.get("value") or "").strip()
            v = _ORTHO_PAYMENT_NAMES.get(v.lower(), v)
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
        if name == "CDQ1101" and "major_paid_on" in FORM_QUESTIONS:
            value = pearl_street_value({"pearl_street": "prep_or_seat"}, q.get("value"))
            if not value:
                drop(q, "not Prep or Seat")
                continue
            item.update(value=value, label=FORM_QUESTIONS["major_paid_on"][1])
        if name not in known:
            drop(q, "not on Pearl Street's form")
        elif name not in seen:
            seen.add(name)
            out_q.append(item)

    out_g, seen = [], set()
    for g in grid:
        row = CELL_TO_ROW.get((g["code"], g.get("column")), CODE_TO_ROW.get(g["code"], g["code"]))
        g = dict(g, code=row)
        if g.get("column") == "quads" and not re.fullmatch(r"\d", str(g.get("value") or "").strip()):
            drop(g, "not a quad count")
            continue
        if row not in FORM_GRID:
            drop(g, "no such row on Pearl Street's grid")
            continue
        if g["column"] not in FORM_GRID[row][1]:
            drop(g, "no such column on this row of Pearl Street's grid")
            continue
        cell = (row, g["column"])
        if cell not in seen:
            seen.add(cell)
            out_g.append(g)
    return out_fields, out_g, out_q, dropped


# ══════════════════════════════════════════════════════════════════════════════
#  12/22 — YES/NO ROWS FROM WHAT THE WEBSITE STATES (every carrier)
# ══════════════════════════════════════════════════════════════════════════════

def _deductible_answer(value) -> str | None:
    """A code's deductible in the website's words → Yes / No ("Does not apply",
    "No Deductible", "NO" → No; "Applies", "Deductible", "YES" → Yes; "NA" → None)."""
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    if not text or text in ("na", "n/a", "-", "—"):
        return None
    if re.search(r"\b(?:does not apply|not apply|no deductible|waived)\b", text) or text in ("no", "n", "false"):
        return "No"
    if re.search(r"\bappl(?:y|ies)\b", text) or text in ("yes", "y", "true", "deductible"):
        return "Yes"
    return None


def _downgrade_answer(value, coverage) -> str | None:
    """Are <code> Downgraded?: the code's own downgrade wording (`_alternate_answer`);
    else No when the carrier lists the code (a downgrade field / limitation came
    back) and the website gives it a % or Not Covered, so its listing carries no
    downgrade (the 12/16 UCCI / Toolkit fill reports: "50%, no alternate benefit
    listed on the code -> No", "covered 50%, no downgrade wording -> No"). A
    carrier with no downgrade field (Guardian, MetLife, DD MO), or a code the
    website doesn't list → None."""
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
    mention → None. A bare "False" / "[]" / a limitation without downgrade
    wording is the code listed with no downgrade on it: `_downgrade_answer`
    makes that No where the website gives the code a % (the 12/16 fill reports'
    "50%, no alternate benefit listed on the code → No")."""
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
    Procedures: D0120-D0180", Aetna's shared-frequency list, DD INS "for codes
    D1110, D1120 …") or both carry the same group limit (Toolkit "Oral
    examinations … are payable twice per calendar year"; DD INS "two of any
    oral evaluation procedure"); No when each names other codes but not this
    one; None otherwise (nothing stated).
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


def premolar_answer(text) -> str | None:
    """Pre-Molars Covered? from the sealant (D1351) limitation's own words:
    premolars / bicuspids / all permanent teeth named → Yes; molars only →
    No; sealants "Not covered" (DD NJ "Not covered under plan") → No; nothing
    stated → None. D1351 merely at 0% / Not Covered says nothing about
    premolars (it can be an age limit), so it answers nothing."""
    clause = str(text or "")
    if re.search(r"pre-?\s*molars?|bicuspids?|all\s+permanent\s+teeth", clause, re.IGNORECASE):
        return "Yes"
    if re.search(r"\bmolars?\b", clause, re.IGNORECASE):
        return "No"
    if re.search(r"\bnot\s+(?:a\s+)?covered\b", clause, re.IGNORECASE):
        return "No"
    return None


def _website_answers(values: dict, fields: list, grid: list, questions: list) -> tuple[list, list, list]:
    """
    Pearl Street's Yes/No rows, from what the website states (user 12/22, "fill
    what the website states for every Pearl carrier"); a row it doesn't state
    stays blank. A carrier's own answer (its form_only, sent under a
    WEBSITE_QUESTIONS key) comes first.

      * Does Missing Tooth Clause Apply? (CDQ1101): the carrier's clause reading.
      * Are Major Services Paid on Prep? / -or- Seat?: the paid-on reading
        (Seat Date → No / Yes; Prep Date → Yes / No).
      * Are crowns (D2740) downgraded?: the posterior-crown reading, else
        D2740's own alternate benefit.
      * Are Composite Fillings Covered on Posterior Teeth?: D2391-D2394 covered
        above 0% → Yes; Not Covered / 0 → No (Jefferson's reading).
      * Deductible applies to D0210?: D0210's own deductible, else the plan's
        Deductible Applies to Diagnostic (D0210 is a diagnostic x-ray).
      * If Yes Covered as Major?: D4260 at the Major % (Basic differs) → Yes;
        at any other % → No (the fill reports' reading).
      * Is D8670 … adult dentition a covered benefit?: D8090 (else D8670)
        Not Covered / 0 → No; covered → Yes unless the ortho age stops before
        adulthood (Subscriber Age Limit? 0, else Dependent Age Limit? under 19).
        No code read: Subscriber Age Limit? 0 → No.
      * IS ORTHO A COVERED BENEFIT? (benefitsInfo.orthoMaximumCovered): Yes when
        an ortho code is covered above 0% or the plan lists an ortho maximum
        above $0; No when every ortho code stated is Not Covered / 0 and no
        maximum is listed.
      * Are D2620 / D2630 / D2642 / D2643 Downgraded? (the row's Yes/No cell)
        and Are crowns (D2740) downgraded? (after the carrier's crown reading):
        the code's downgrade wording → Yes; listed with none → No
        (`_downgrade_answer`).
      * D0150 and D0120 share the same Freq? / … share frequency with D0140?
        / D4910_Shared_Freq_Prophy (its Yes/No cell): the codes' limitations
        (`_shares_answer`); DD RI, UCCI, MetLife and the Toolkit answer
        their own way (form_only).
      * Pre-Molars Covered?: D1351's limitation (`premolar_answer`).
      * Does the Birthday rule apply?: only a carrier's own answer (Toolkit,
        UCCI).
    """
    for q in questions:
        key = q.get("question")
        if key in WEBSITE_QUESTION_NAMES:
            q["question"] = WEBSITE_QUESTION_NAMES[key]
            q.setdefault("label", WEBSITE_QUESTIONS[key][0])
    asked = {q["question"] for q in questions}

    def ask(key, value, source):
        name = WEBSITE_QUESTION_NAMES[key]
        if value in ("Yes", "No") and name not in asked:
            asked.add(name)
            questions.append({"question": name, "value": value, "level": "plan", "source": source,
                              "label": WEBSITE_QUESTIONS[key][0]})

    if "CDQ1101" not in asked:
        answer = _yesno(values.get("q_missing_tooth") or "")
        if answer:
            asked.add("CDQ1101")
            questions.append({"question": "CDQ1101", "value": answer, "level": "plan",
                              "source": "q_missing_tooth", "label": FORM_QUESTIONS["missing_tooth"][1]})

    paid_on = str(values.get("q_major_paid_on") or "").lower()
    if re.search(r"seat|completion|deliver", paid_on):
        ask("major_paid_prep", "No", "q_major_paid_on")
        ask("major_paid_seat", "Yes", "q_major_paid_on")
    elif "prep" in paid_on:
        ask("major_paid_prep", "Yes", "q_major_paid_on")
        ask("major_paid_seat", "No", "q_major_paid_on")

    pct = {g["code"]: g["value"] for g in grid if g["column"] == "percentage"}
    ask("crowns_downgraded",
        _yesno(values.get("q_crowns_downgraded") or "")
        or _downgrade_answer(values.get("q_alt_d2740"), pct.get("D2740") or values.get("pct_major")),
        "q_crowns_downgraded / D2740 alternate benefit")

    state = _pct_state(values.get("q_d2391"))
    if state is not None:
        ask("posterior_composites", "Yes" if state else "No", "D2391-D2394 coverage")

    ask("d0210_deductible",
        _deductible_answer(values.get("q_d0210_ded")) or _yesno(values.get("ded_diag") or ""),
        "D0210 deductible / Deductible Applies to Diagnostic")

    surgery = _pct_number(pct.get("D4260") or "")
    basic, major = _pct_number(values.get("pct_basic") or ""), _pct_number(values.get("pct_major") or "")
    if surgery and float(surgery) > 0 and major is not None:
        # At the Major % (and Basic differs) → Yes; any other % → No (Pearl
        # Street's Toolkit / UCCI fill reports, 12/16: "Periodontics 85%, Major
        # 50% -> No"). Basic = Major = D4260 says nothing.
        ask("covered_as_major", ("Yes" if basic != major else None) if surgery == major else "No",
            "D4260 % vs Major (D2740) %")

    cells = {(g["code"], g["column"]): g["value"] for g in grid}
    sub_age = str(cells.get(("SubscriberAgeLimit?", "ageLimit")) or "").strip()
    dep_age = str(cells.get(("DependentAgeLimit?", "ageLimit")) or "").strip()
    adult = _pct_state(values.get("q_d8090"))
    if adult is None:
        adult = _pct_state(values.get("q_d8670"))
    if adult is True:
        stops = sub_age == "0" or (not sub_age and (dep_age == "Not Covered"
                                                     or (dep_age.isdigit() and int(dep_age) < 19)))
        ask("adult_ortho", "No" if stops else "Yes", "D8090 / D8670 coverage and the ortho age")
    elif adult is False:
        ask("adult_ortho", "No", "D8090 / D8670 Not Covered")
    elif sub_age == "0":
        ask("adult_ortho", "No", "Subscriber Age Limit? 0")

    ortho_states = [_pct_state(v) for v in (pct.get("Coverage"), pct.get("D8080"), pct.get("D8090"),
                                            values.get("q_d8090"), values.get("q_d8670"))]
    ortho_states = [x for x in ortho_states if x is not None]
    ortho_max = _money(next((f["value"] for f in fields if f["name"] == "benefitsInfo.orthoMaximumAmount"), "") or "")
    has_max = ortho_max is not None and float(ortho_max) > 0
    ortho = "Yes" if any(ortho_states) or has_max else "No" if ortho_states else None
    if ortho:
        fields = [f for f in fields if f["name"] != "benefitsInfo.orthoMaximumCovered"]
        fields.append({"name": "benefitsInfo.orthoMaximumCovered", "value": ortho, "level": "appointment",
                       "source": "ortho codes / ortho maximum", "label": "IS ORTHO A COVERED BENEFIT?"})

    for code in ("D2620", "D2630", "D2642", "D2643"):
        answer = _downgrade_answer(values.get(f"q_alt_{code.lower()}"), pct.get(code))
        if answer and (code, "covered") not in cells:
            grid.append({"code": code, "column": "covered", "value": answer, "level": "plan",
                         "source": f"{code} alternate benefit", "label": f"Are {code} Downgraded?"})

    lim = {code: values.get(f"q_lim_{code.lower()}") for code in ("D0120", "D0150", "D0140", "D4910", "D1110", "D1351")}
    ask("exam_share", _shares_answer(lim["D0120"], lim["D0150"], "D0120", "D0150"), "D0120 / D0150 limitations")
    ask("exam_d0140_share",
        _shares_answer(lim["D0120"], lim["D0140"], "D0120", "D0140")
        or _shares_answer(lim["D0150"], lim["D0140"], "D0150", "D0140"), "D0120 / D0150 / D0140 limitations")
    prophy = _shares_answer(lim["D4910"], lim["D1110"], "D4910", "D1110")
    if prophy and ("Sabrina007", "covered") not in cells:
        grid.append({"code": "Sabrina007", "column": "covered", "value": prophy, "level": "plan",
                     "source": "D4910 / D1110 limitations", "label": "D4910_Shared_Freq_Prophy"})
    ask("premolars", premolar_answer(lim["D1351"]), "D1351 limitation")
    return fields, grid, questions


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
    Yes/No rows Pearl Street's form asks that the portal answers through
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


_METLIFE_PEARL_BLANK_QUESTIONS = {
    _squash("Is this for Bruxism Only?"),
    WEBSITE_QUESTION_NAMES["exam_d0140_share"],
    WEBSITE_QUESTION_NAMES["crowns_downgraded"],
    WEBSITE_QUESTION_NAMES["covered_as_major"],
    WEBSITE_QUESTION_NAMES["d0210_deductible"],
}
_METLIFE_PEARL_BLANK_GRID_ROWS = {"D4341", "D5750/D5751"}
_METLIFE_PEARL_FREQUENCY_UNAVAILABLE = re.compile(r"\bnot\s+available\b|\bN/?A\b", re.IGNORECASE)


def _blank_unavailable_metlife_pair_frequency(carrier: str, values: dict,
                                             pair_cells: list) -> list:
    if carrier != "metlife" or not any(
        _METLIFE_PEARL_FREQUENCY_UNAVAILABLE.search(str(values.get(key) or ""))
        for key in ("pair_d5730__freq", "pair_d5731__freq")
    ):
        return pair_cells
    return [
        item for item in pair_cells
        if not (item.get("code") == "D5730/D5731" and item.get("column") == "frequency")
    ]


def _leave_metlife_pearl_fields_blank(carrier: str, fields: list, grid: list,
                                      questions: list) -> tuple[list, list, list]:
    if carrier != "metlife":
        return fields, grid, questions
    fields = [
        item for item in fields
        if item.get("name") not in {"demographic.relationToInsured", "insuranceDetails.planType"}
    ]
    grid = [item for item in grid
            if not (
                (item.get("code") == "D0220" and item.get("column") == "covered")
                or item.get("code") in _METLIFE_PEARL_BLANK_GRID_ROWS
                or (item.get("code") in SRP_QUADRANT_ROWS and item.get("column") == "history")
            )]
    questions = [
        item for item in questions
        if item.get("question") not in _METLIFE_PEARL_BLANK_QUESTIONS
        and _squash(item.get("label") or "") not in _METLIFE_PEARL_BLANK_QUESTIONS
    ]
    return fields, grid, questions


def _invert_metlife_pearl_posterior_composites(carrier: str, questions: list) -> list:
    if carrier != "metlife":
        return questions
    target = WEBSITE_QUESTION_NAMES["posterior_composites"]
    for item in questions:
        if item.get("question") == target:
            if item.get("value") == "Yes":
                item["value"] = "No"
            elif item.get("value") == "No":
                item["value"] = "Yes"
    return questions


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
