"""
Affinity Dental (Sabrina ClientID 7) — prefilling Sabrina's Fill
Form from a portal export.

The carrier layer is Smile Partners' (its 10 carriers), copied into
sabrina/affinity and kept apart; rules marked shared and portal readings
stay, Smile's own business decisions are dropped. What the carriers read goes
through `_to_affinity` onto Affinity's rows (FORM_GRID / FORM_QUESTIONS,
from the live form's inputs on 12/14), or is dropped and listed under
`not_on_affinity_form` where Affinity's form has no such row or column.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules
from .sheet.spec import _SPEC as _SHEET_SPEC
from .transforms import affinity_value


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
    # DOES MISSING TOOTH CLAUSE APPLY? (a plain dropdown on Affinity's form):
    # Aetna's own answer from its plan remarks (Mad 12/21: every client, Aetna).
    "missing_tooth":   ("insuranceDetails.missingTooth",                    "plan"),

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
    # ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT (Affinity's form, 12/14).
    "ortho_ded":       ("benefitsInfo.orthoDedAmount",                      "appointment"),
    "ortho_ded_paid":  ("benefitsInfo.orthoDedMetAmount",                   "appointment"),
}

# Not on Affinity's form (console list 12/16): a plan Diagnostic %, Plan Day.
_NOT_ON_FORM_FIELDS = {
    "insuranceDetails.diagnostic",
    "insuranceDetails.planDay",
    # ORTHO-PAYMENT TIMING and IS ORTHODONTICS A COVERED BENEFIT? (Yes / No /
    # NC on Affinity's form) were left blank as confirmative (C) answers until
    # 12/23 (user: "fill what the website states"); both are filled now.
}
# CALENDAR/FISCAL YEAR on Affinity's form is the plan's starting month
# (January … ): the month goes there, Smile's Calendar / Fiscal is left out.
_FIELD_RENAMES: dict[str, str] = {"insuranceDetails.planMonth": "insuranceDetails.calendarorfiscal"}

FIELD_LABELS: dict[str, list[str]] = {
    "insuranceDetails.planHasOonBenefits":          ["DOES PLAN HAS OON BENEFITS?*", "*PLAN HAS OON BENEFITS*"],
    "insuranceDetails.planType":                    ["PLAN TYPE"],
    "insuranceDetails.calendarorfiscal":            ["CALENDAR/FISCAL YEAR*"],
    "insuranceDetails.familyDeductibleAppliesPrev": ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"],
    "insuranceDetails.familyDeductibleAppliesDiag": ["FAMILY DIAGNOSTIC?*"],
    # 12/23 fill reports (user: "fill what the website states", as Pearl
    # Street since 12/22). Input names as Marquee's / Jefferson's forms have
    # them; the panel also finds each by its label.
    "insuranceDetails.planName":                    ["INS PLAN NAME*"],
    "insuranceDetails.orthoPaymentTiming":          ["ORTHO-PAYMENT TIMING*"],
    "benefitsInfo.orthoMaximumCovered":             ["IS ORTHODONTICS A COVERED BENEFIT?*",
                                                     "*ORTHODONTICS A COVERED BENEFIT*"],
    "insuranceDetails.missingTooth":                ["DOES MISSING TOOTH CLAUSE APPLY?*"],
    "insuranceDetails.preAuthRequired":             ["PRE-AUTH REQUIRED?*"],
}
# Fields of Affinity's form whose input names are not known (12/23): the
# panel finds them by their labels. ORTHO-AMOUNT-OR-PERCENT PAID ON INTIAL
# INSTALL (sic) and its "$/%" are Marquee's two fields.
ORTHO_INITIAL_FIELD = "insuranceDetails.orthoInitialPayment"
FIELD_LABELS[ORTHO_INITIAL_FIELD] = ["*Paid on Initial Install*", "*PAID ON INTIAL INSTALL*"]
ORTHO_MAX_UNIT_FIELD = "benefitsInfo.orthoMaximumUnit"
FIELD_LABELS[ORTHO_MAX_UNIT_FIELD] = ["$/%"]
ROLLOVER_FIELD = "insuranceDetails.rolloverMax"
FIELD_LABELS[ROLLOVER_FIELD] = ["ROLLOVER MAX*"]
ORTHO_WIP_FIELD = "insuranceDetails.orthoWorkInProgress"
FIELD_LABELS[ORTHO_WIP_FIELD] = ["ORTHO-IS WORK IN PROGRESS COVERED?*", "*WORK IN PROGRESS COVERED*"]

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

# ── 12/23: rows of the form nothing read before, from what the website states ──
# Replacement Frequency: Crown (D2740's frequency), Dentures/Partial Dentures
# (the first denture code the website states), Posterior Composites (D2391's
# % and frequency), the ortho tab's Dependent Age Limit? (the ortho age each
# carrier reads, as Eastern's form gets it). Never audited.
FORM_ONLY_SPEC += [
    {"key": "crown_row", "label": "Replacement Frequency:Crown", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_row": "CDQ0775"},
    {"key": "crown_row__freq", "label": "Replacement Frequency:Crown · Frequency", "kind": "frequency",
     "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", "D2740"),
     "derived": True, "row_key": "crown_row", "aspect": "freq"},
    {"key": "denture_row", "label": "Dentures/Partial Dentures", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D5110", "D5120", "D5211", "D5212"),
     "form_row": "D5110"},
    {"key": "denture_row__freq", "label": "Dentures/Partial Dentures · Frequency", "kind": "frequency",
     "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", "D5110", "D5120", "D5211", "D5212"),
     "derived": True, "row_key": "denture_row", "aspect": "freq"},
    {"key": "d2391_row", "label": "Posterior Composites (D2391-D2394)", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D2391"), "form_row": "D2391"},
    {"key": "d2391_row__freq", "label": "Posterior Composites (D2391-D2394) · Frequency", "kind": "frequency",
     "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", "D2391"),
     "derived": True, "row_key": "d2391_row", "aspect": "freq"},
    {"key": "ortho_dep_age", "label": "Dependent Age Limit? (ortho)", "kind": "agelimit",
     "section": "Orthodontics", "portal": "_ortho_age"},
]

# ── Yes/No rows from what the website states (user 12/23) ─────────────────────
# "Fill from what each carrier's website states, as Pearl Street": Madhu's 12/16
# build left every confirmative (C) row blank. Read here as the audit reads a
# field, never audited. A carrier's own FORM_ONLY_SPEC entry of the same key
# comes first (Pearl Street's readings: DD NJ's missing tooth, the Toolkit's
# prep / seat and limitations, Cigna / UCCI alternate benefit, Aetna's
# shared-frequency list). `_website_answers` turns them into the form's rows.
FORM_ONLY_SPEC += [
    {"key": "q_missing_tooth",     "label": "Does Missing Tooth Clause Apply?", "kind": "yesno",
     "section": "Clauses", "portal": "missing_tooth"},
    {"key": "q_major_paid_on",     "label": "Major services paid on (Prep / Seat)", "kind": "text",
     "section": "Clauses", "portal": "_major_paid_on"},
    {"key": "q_crowns_downgraded", "label": "Posterior crowns downgraded", "kind": "yesno",
     "section": "Clauses", "portal": "porcelain_posterior_downgrade"},
    {"key": "q_composites_downgraded", "label": "Posterior composites downgraded", "kind": "yesno",
     "section": "Clauses", "portal": "posterior_composite_downgrade"},
    {"key": "q_d2391", "label": "Posterior composites (D2391-D2394) %", "kind": "pct",
     "section": "Coverage by CDT Code", "portal": ("code", "D2391", "D2392", "D2393", "D2394")},
    *[{"key": f"q_{code.lower()}", "label": f"{code} %", "kind": "pct", "section": "Coverage by CDT Code",
       "portal": ("code", code)} for code in ("D8060", "D8080", "D8090")],
    {"key": "q_d4260_freq", "label": "D4260 · frequency", "kind": "frequency", "section": "Coverage by CDT Code",
     "portal": ("codefield", "frequency_limit", "D4260")},
    *[{"key": f"q_alt_{code.lower()}", "label": f"{code} · alternate benefit", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "alternate_benefit", code)}
      for code in ("D2391", "D2740", "D2752", "D6740", "D6752", "D6242", "D6245")],
    *[{"key": f"q_pct_{code.lower()}", "label": f"{code} %", "kind": "pct", "section": "Coverage by CDT Code",
       "portal": ("code", code)} for code in ("D2752", "D6740", "D6752", "D6242", "D6245")],
    # The service dates behind the two downgrade rows' History cells.
    *[{"key": f"q_hist_{code.lower()}", "label": f"{code} · History (downgrade row)", "kind": "history",
       "section": "Question rows", "portal": ("codefield", "late_date_of_service", code)}
      for code in ("D2740", "D2752", "D6740", "D6752", "D6242", "D6245")],
    # The limitation each carrier prints under a code: which codes share its
    # frequency, and D1351's teeth (Aetna / UCCI name their own fields).
    *[{"key": f"q_lim_{code.lower()}", "label": f"{code} · limitation", "kind": "text",
       "section": "Coverage by CDT Code", "portal": ("codefield", "limitation", code)}
      for code in ("D0120", "D0150", "D0140", "D4910", "D1110", "D1351", "D2391")],
]


def _squash(label: str) -> str:
    """A label as Sabrina names its input: 'Is this for Bruxism Only?' → 'IsthisforBruxismOnly?'."""
    return re.sub(r"\s+", "", str(label))


# ══════════════════════════════════════════════════════════════════════════════
#  AFFINITY'S GRID (the live Fill Form, 12/16: console list of every input; no
#  speciality tabs in that list)
# ══════════════════════════════════════════════════════════════════════════════
#
# Input row name → (form label, its columns). Left out: every Covered column
# and every question row (every confirmative (C) answer stays blank), and the
# rows nothing reads from the portal: Replacement Frequency: Crown (no code of
# its own), Dentures/Partial Dentures (one row for several kinds of denture),
# Full Time Student / Dependent Age Limit, SEPARATE Max. Occlusal Guard's
# input is named D9945 but the row is D9944 (its label and the PDF's).
FORM_GRID: dict[str, tuple[str, set[str]]] = {
    "D4381":           ("D4381", {"frequency", "percentage"}),
    "D9230":           ("D9230", {"percentage"}),
    "D4355":           ("Full Mouth Debridement D4355 %", {"frequency", "percentage"}),
    "D0140":           ("Limited Exam D0140", {"frequency", "percentage", "history"}),
    "D2950":           ("Core Buildup (D2950) %", {"percentage"}),
    "D4346":           ("Full Mouth Scaling After Oral Eval D4346", {"percentage"}),
    "D9945":           ("Occlusal Guard D9944", {"frequency", "percentage"}),
    "D0120":           ("Exam D0120", {"frequency", "percentage", "history"}),
    "D1110":           ("Prophy", {"frequency", "history"}),
    "CompExamD0150":   ("Comp Exam D0150", {"frequency", "percentage", "history"}),
    "D0210":           ("Full-Mouth Xray D0210/D0330 (%):", {"frequency", "history"}),
    "D0274":           ("Xray_Bitewings", {"frequency", "history"}),
    "D1351":           ("Sealants D1351", {"frequency", "ageLimit", "history"}),
    "D1208":           ("Fluoride D1208", {"frequency", "ageLimit", "history"}),
    "D4341":           ("Scaling Root Planing", {"frequency", "quads", "history"}),
    # Its Yes/No cell is "D4910_Shared_Freq_Prophy" itself (12/23).
    "D4910":           ("D4910_Shared_Freq_Prophy", {"frequency", "percentage", "history", "covered"}),
    "D9310":           ("Consultation D9310", {"frequency", "percentage"}),
    "D6240":           ("Bridges", {"frequency"}),
    "D2160":           ("Fillings", {"frequency"}),
    "D2954":           ("PreFab Post Core (D2954) %", {"percentage"}),
    "D6010":           ("D6010", {"percentage"}),
    "D6059":           ("D6059%", {"percentage"}),
    "D6013":           ("D6013 (MINI implants) %", {"percentage"}),
    "D6057":           ("D6057 (custom abutment) %", {"percentage"}),
    "D6065":           ("D6065 (implant support PORC-CER) %", {"percentage"}),
    # 12/23 (fill reports; input names from Madhu's 12/16 console list, as
    # test_affinity_1216 names them, and found by label too): Replacement
    # Frequency: Crown, Dentures/Partial Dentures, the plan's Full Time Student
    # and Dependent Age Limit, and the two downgrade questions with their
    # History cells (question rows, named by their labels).
    "CDQ0775":          ("Replacement Frequency:Crown", {"frequency"}),
    "D5110":            ("Dentures/Partial Dentures", {"frequency"}),
    "BOT-CDQ-024":      ("Full Time Student Required (If yes, specify Age Up to).", {"ageLimit"}),
    "BOT-CDQ-005":      ("Dependent Age Limit", {"ageLimit"}),
    # DD NJ fill report, 12/22: "Posterior Composites (D2391-D2394)" Frequency
    # and Percentage (the Excel's "composite Fillings frequency D2391").
    "D2391":            ("Posterior Composites (D2391-D2394)", {"frequency", "percentage"}),
    "IsD2752/D2740isdowngradedforposteriorteeth?":
        ("Is D2752/D2740 is downgraded for posterior teeth?", {"covered", "history"}),
    "IsD6752/6740andD6242/D6245isdowngradedtoposteriorteeth?":
        ("Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?", {"covered", "history"}),
    # ── Speciality tabs (console lists 12/16): each code row named by its code,
    # Percentage only. Blank: each tab's Covered question, D4240's Quads, D4260
    # HOW OFTEN / D4264 HOW MANY SITES, Oral Surgery Under Medical First, the
    # ortho Waiting Period, Full Time Student and the D8060 / D8080 / D8090
    # covered questions.
    "D3310":            ("D3310", {"percentage"}),
    "D3330":            ("D3330", {"percentage"}),
    "D3331":            ("D3331", {"percentage"}),
    "D3346":            ("D3346", {"percentage"}),
    "D3347":            ("D3347", {"percentage"}),
    "D3348":            ("D3348", {"percentage"}),
    "D3220":            ("Pulpal Therapy Anterior Primary (D3220) %", {"percentage"}),
    "D0460":            ("D0460", {"percentage"}),
    "D4240":            ("D4240", {"percentage"}),
    "D4249":            ("D4249", {"percentage"}),
    "D4260":            ("D4260", {"percentage"}),
    "D4263":            ("D4263", {"percentage"}),
    "D4264":            ("D4264", {"percentage"}),
    "D4266":            ("Guided Tissue Regeneration (D4266)%", {"percentage"}),
    "D4921":            ("D4921", {"percentage"}),
    "D7210":            ("D7210", {"percentage"}),
    "D7220":            ("D7220", {"percentage"}),
    "D7230":            ("D7230", {"percentage"}),
    "D7240":            ("D7240", {"percentage"}),
    "D7953":            ("D7953", {"percentage"}),
    "D7241":            ("D7241", {"percentage"}),
    "D7951":            ("D7951", {"percentage"}),
    "D9223":            ("D9223", {"percentage"}),
    "D9243":            ("D9243", {"percentage"}),
    "D7140":            ("D7140", {"percentage"}),
    # Orthodontics: Coverage (D8080's %), Subscriber / Dependent Age Limit?.
    "BOT-CDQ-006":       ("Coverage", {"percentage"}),
    "BOT-CDQ-004":       ("Subscriber Age Limit?", {"ageLimit"}),
    "CDQD774":           ("Dependent Age Limit?", {"ageLimit"}),
}
CODE_TO_ROW: dict[str, str] = {}

# No Yes/No question was filled on Affinity's form until 12/23 (Madhu 12/16:
# every C question blank). Since then (user: "fill from what each carrier's
# website states, as Pearl Street") the rows below are, where the website
# states them; a row it doesn't state stays blank. Their input names are not
# known, so each goes under its label without spaces and the panel finds it
# by its label (the fill reports' wording). key → (label, labels to find it by).
FORM_QUESTIONS: dict[str, tuple[str, str]] = {}
WEBSITE_QUESTIONS: dict[str, tuple[str, list[str]]] = {
    "major_paid_prep":   ("Are Major Services Paid on Prep?", ["Are Major Services Paid on Prep*"]),
    "major_paid_seat":   ("-or- Seat?", ["-or- Seat*"]),
    "d0140_shared":      ("SHARED WITH D0120 OR D0150?", ["SHARED WITH D0120 OR D0150*"]),
    "sealant_premolar":  ("Sealants Pre Molar Only", ["Sealants Pre Molar Only*", "Sealants Pre-Molar Only*"]),
    "sealant_wisdom":    ("Sealants Exclude Wisdom", ["Sealants Exclude Wisdom*"]),
    "composite_posterior": ("Composite(resin)Fillings_posteriorTeeth?",
                            ["Composite(resin)Fillings_posteriorTeeth*", "Composite(resin) Fillings*"]),
    "alt_benefit_composites": ("Alternate benefit for composites on Posterior teeth (Pre-Molars, Molars)",
                               ["Alternate benefit for composites on Posterior teeth*"]),
    "d4260_how_often":   ("D4260 HOW OFTEN CAN BE DONE?", ["D4260 HOW OFTEN CAN BE DONE*"]),
    "os_medical_first":  ("Oral Surgery Under Medical First?", ["Oral Surgery Under Medical First?*"]),
    "ortho_waiting":     ("Waiting Period:", ["Waiting Period:", "Waiting Period"]),
    "d8060_covered":     ("Is D8060 Interceptive orthodontic treatment of the transitional dentition a covered benefit?",
                          ["Is D8060*", "*D8060*covered benefit*"]),
    "d8080_covered":     ("Is D8080 Comprehensive orthodontic treatment of the adolescent dentition a covered benefit?",
                          ["Is D8080*", "*D8080*covered benefit*"]),
    "d8090_covered":     ("Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?",
                          ["Is D8090*", "*D8090*covered benefit*"]),
}
WEBSITE_QUESTION_NAMES: dict[str, str] = {k: _squash(label) for k, (label, _l) in WEBSITE_QUESTIONS.items()}
GRID_QUESTIONS: dict[str, str] = {}
QUESTION_LABELS: dict[str, list[str]] = {WEBSITE_QUESTION_NAMES[k]: labels
                                         for k, (_l, labels) in WEBSITE_QUESTIONS.items()}
QUESTION_ALIASES: dict[str, list[str]] = {}
_SMILE_QUESTIONS: dict[str, str] = {}
# The SPECIALITIES tabs' "… a Covered Benefit?" (12/23, Pearl Street's / Jefferson's
# reading): Yes when any of the codes is covered above 0%, No when every code
# the website states is Not Covered / 0.
COVERED_BENEFIT_QUESTIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    "IsEndodonticTreatmentaCoveredBenefit?": ("Is Endodontic Treatment a Covered Benefit?", ("D3310", "D3330")),
    "IsPeriodonticTreatmentaCoveredBenefit?": ("Is Periodontic Treatment a Covered Benefit?",
                                              ("D4240", "D4249", "D4260", "D4263", "D4264", "D4266")),
    "IsOralSurgeryaCoveredBenefit?": ("Is Oral Surgery a Covered Benefit?",
                                      ("D7140", "D7210", "D7220", "D7230", "D7240")),
}
for _name, (_label, _codes) in COVERED_BENEFIT_QUESTIONS.items():
    QUESTION_LABELS[_name] = [_label + "*", "*" + re.sub(r"^Is\s+|\?$", "", _label) + "*"]
COVERED_ROWS: tuple = ()
COVERAGE_CELLS: dict[str, list[str]] = {}

# Grid rows that are not a code's row: spec key → (row, column).
# The ortho tab's ages. Smile's "dependent age" is the ortho one, so it goes
# there, never to the General Breakdown's (the plan's) Dependent Age Limit.
GRID_ROWS: dict[str, tuple[str, str]] = {
    "subscriber_age_limit": ("BOT-CDQ-004", "ageLimit"),
    "dep_age_limit":        ("CDQD774",     "ageLimit"),
    "dependent_age_limit":  ("CDQD774",     "ageLimit"),
    "ortho_dep_age":        ("CDQD774",     "ageLimit"),
}
SUBSCRIBER_AGE_ROW = "BOT-CDQ-004"
STUDENT_AGE_ROW = "BOT-CDQ-024"
PLAN_DEPENDENT_AGE_ROW = "BOT-CDQ-005"

# ORTHO-PAYMENT TIMING: a carrier's reading, when it is one of the form's options
# (12/23: filled from what the website states; the options are Pearl Street's
# and Marquee's, the same Sabrina dropdown).
ORTHO_PAYMENT_OPTIONS = ("Bill", "Monthly", "Quarterly", "Semi", "Yearly", "OneTime", "STR")
_ORTHO_PAYMENT_NAMES = {"semi yearly": "Semi", "one time": "OneTime", "monthly repetitive": "Monthly"}

_ORTHO_COVERAGE_KEY = "ortho_coverage"
ROW_LABELS: dict[str, list[str]] = {}
GRID_ALIASES: dict[str, list[str]] = {}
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
    # DD RI too (user 12/23: family 3 x individual, "a $0 deductible reads Met?
    # Yes", as on the Smile carriers).
    fields += _met_flags(values, zero_is_met=smile_rules or carrier == "delta_dental_ri")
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

    fields = _family_mirrors(fields)
    fields, grid, questions = _website_answers(values, fields, grid, questions, smile_rules,
                                               freq_reader, vocab)
    fields, grid, questions, dropped = _to_affinity(fields, grid, questions)
    questions, grid = _covered_answers(questions, grid)
    if values.get("q_fixed_dollar") == "Yes":
        # A fixed-dollar plan (DD INS "table of allowance") states no
        # percentages: its covered codes read blank and only codes it doesn't
        # pay read 0, so a No from them alone says nothing (12/23).
        questions = [q for q in questions if not (q["question"] in COVERED_BENEFIT_QUESTIONS
                                                  and q.get("value") == "No"
                                                  and str(q.get("source") or "").startswith("coverage "))]
    # 12/28 (Affinity DD RI / DD MO reports): CDQD774, the ortho tab's
    # "Dependent Age Limit?", is found by its name only. By its label it matched
    # GENERAL BREAKDOWN's "Dependent Age Limit" row (BOT-CDQ-005; the panel drops
    # the "?"), so its NAL landed there and the plan's 26 was then "kept as
    # entered". Without a label it fills on the ortho tab, or stays blank.
    for item in grid:
        if item.get("code") == "CDQD774":
            item["form_labels"] = []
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
        # What a carrier read that Affinity's form has no row for (not sent).
        "not_on_affinity_form": dropped,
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

def _to_affinity(fields: list, grid: list, questions: list) -> tuple[list, list, list, list]:
    """
    What the carrier layer (Smile's) sent, onto Affinity's Fill Form:

      * a code's row as the form names it (Affinity: every row by its code);
      * Smile's question names → Affinity's (Prep or Seat → CDQ1101);
      * on a row of the form, only the columns it has (D0120 has no %);
      * anything else Affinity's form has no row for is left out and listed.

    The spec's own reading comes first; a later one for the same cell is dropped.
    """
    dropped = []

    def drop(item, why):
        dropped.append({"item": item.get("name") or item.get("question")
                        or f'{item.get("code")} {item.get("column")}', "value": item.get("value"), "why": why})

    out_fields, seen = [], set()
    for f in fields:
        if f["name"] == "insuranceDetails.calendarorfiscal":
            drop(f, "CALENDAR/FISCAL YEAR is the starting month on Affinity's form")
            continue
        if f["name"] in _FIELD_RENAMES:
            f = dict(f, name=_FIELD_RENAMES[f["name"]])
        if f["name"] in _NOT_ON_FORM_FIELDS:
            drop(f, "not on Affinity's form")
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
        if name == "CDQ1101":
            value = affinity_value({"affinity": "prep_or_seat"}, q.get("value"))
            if not value:
                drop(q, "not Prep or Seat")
                continue
            item.update(value=value, label=FORM_QUESTIONS["major_paid_on"][1])
        if name not in known:
            drop(q, "not on Affinity's form")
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
            drop(g, "no such row on Affinity's grid")
            continue
        if g["column"] not in FORM_GRID[row][1]:
            drop(g, "no such column on this row of Affinity's grid")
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
    Yes/No rows Affinity's form asks that the portal answers through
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
#  12/23 — YES/NO ROWS AND FIELDS FROM WHAT THE WEBSITE STATES (every carrier)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/23: "fill from what each carrier's website states, as Pearl Street"
# (Pearl Street's 12/22 readings, onto Affinity's rows). A row the website
# doesn't state stays blank.

CROWN_DOWNGRADE_ROW = "IsD2752/D2740isdowngradedforposteriorteeth?"
BRIDGE_DOWNGRADE_ROW = "IsD6752/6740andD6242/D6245isdowngradedtoposteriorteeth?"
_BRIDGE_CODES = ("D6752", "D6740", "D6242", "D6245")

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
    deductible, so the family answers are the individual ones (Toolkit and DD
    RI fill reports, 12/23: "same as IND"; Marquee's / Pearl Street's 12/16
    reading). A carrier's own family answer is kept.
    """
    by_name = {f["name"]: f for f in fields}
    out = list(fields)
    for ind, fam, label in _FAMILY_MIRRORS:
        src = by_name.get(ind)
        if src and fam not in by_name and src.get("value") in ("Yes", "No"):
            out.append({"name": fam, "value": src["value"], "level": src.get("level", "plan"),
                        "source": f'{src.get("source")} (same as individual)', "label": label})
    return out


def _deductible_answer(value) -> str | None:
    """A code's deductible in the website's words → Yes / No (Pearl Street's)."""
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    if not text or text in ("na", "n/a", "-", "—"):
        return None
    if re.search(r"\b(?:does not apply|not apply|no deductible|waived)\b", text) or text in ("no", "n", "false"):
        return "No"
    if re.search(r"\bappl(?:y|ies)\b", text) or text in ("yes", "y", "true", "deductible"):
        return "Yes"
    return None


def _alternate_answer(value) -> str | None:
    """
    A code's alternate benefit (downgrade) in the website's words → Yes / No
    (Pearl Street's reading, 12/22): "True" / "* Yes" / "… Will Apply" /
    "optioned to" / a downgrade → Yes; "No" / "No Alternate Benefit" → No.
    Affinity, 12/23: paid only "the amount … for an amalgam" / "covered as
    amalgam" is the composite's downgrade too (Toolkit / DD MO fill reports).
    """
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    if not text:
        return None
    if "no alternate benefit" in text or re.search(r"alternate benefit[^,\]']*will not apply", text):
        return "No"
    if re.search(r"alternate benefit[^,\]']*will apply", text):
        return "Yes"
    if re.search(r"\boptioned to\b|\balternate benefit\b|\bdowngrade", text):
        return "Yes"
    if re.search(r"(?:paid|pay|covered|benefit)[^.]{0,80}\bamalgam\b", text):
        return "Yes"
    text = text.lstrip("* ").strip()
    if text in ("true", "yes", "y"):
        return "Yes"
    if text in ("no", "n"):
        return "No"
    return None


def _downgrade_answer(value, coverage) -> str | None:
    """Is <code> downgraded?: its own downgrade wording; else No when the carrier
    lists the code (a downgrade field / limitation came back) and gives it a %
    or Not Covered, with no downgrade on it (Pearl Street's 12/22 reading: the
    12/16 UCCI / Toolkit reports' "covered 50%, no downgrade wording -> No").
    No downgrade field, or a code the website doesn't list → None."""
    answer = _alternate_answer(value)
    if answer:
        return answer
    if value is None or not str(value).strip() or str(value).strip() in ("None", "N/A", "NA"):
        return None
    return "No" if _pct_state(coverage) is not None else None


_CODE_OR_RANGE = re.compile(r"\bD(\d{4})\s*[-–]\s*D?(\d{4})\b|\bD(\d{4})\b", re.IGNORECASE)
_GROUP_WORDS = re.compile(r"\b(?:any|either|examinations|evaluations|procedures|prophylax[ie]s|cleanings)\b",
                          re.IGNORECASE)


def _codes_named(text) -> set[str]:
    """The CDT codes a limitation names, ranges spelled out (Pearl Street's)."""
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
    prints under each (Pearl Street's 12/22 reading): Yes when either names the
    other or both carry the same group limit; No when each names other codes
    but not this one; None when nothing is stated.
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


def sealant_premolar_only(text) -> str | None:
    """Sealants Pre Molar Only, from D1351's limitation: molars named → No (the
    Toolkit fill report: "first and second permanent molars" -> No); only
    premolars / bicuspids named → Yes; all permanent teeth → No; nothing
    stated → None."""
    t = re.sub(r"pre-?\s*molars?|bicuspids?", " PREMOLAR ", str(text or ""), flags=re.IGNORECASE)
    if re.search(r"\bmolars?\b", t, re.IGNORECASE):
        return "No"
    if "PREMOLAR" in t:
        return "Yes"
    if re.search(r"all\s+permanent\s+teeth", t, re.IGNORECASE):
        return "No"
    return None


def sealant_exclude_wisdom(text) -> str | None:
    """Sealants Exclude Wisdom, from D1351's limitation: "excluding wisdom" /
    third molars excluded, or only the "first and second … molars" → Yes
    (Toolkit / DD MO fill reports); third molars / wisdom teeth included →
    No; nothing stated → None."""
    t = re.sub(r"\s+", " ", str(text or "")).lower()
    if not t:
        return None
    if re.search(r"exclud\w*\s+(?:the\s+)?(?:wisdom|third\s+molars?)|(?:wisdom\s+teeth|third\s+molars?)\s+"
                 r"(?:are\s+)?(?:not\s+(?:covered|included)|excluded)", t):
        return "Yes"
    if re.search(r"(?:including|includes|and)\s+(?:the\s+)?(?:wisdom\s+teeth|third\s+molars?)", t):
        return "No"
    if re.search(r"first\s+and\s+second\s+(?:[a-z-]+\s+){0,4}molars", t):
        return "Yes"
    return None


def _sorted_dates(dates: list[str]) -> list[str]:
    def key(d):
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})$", d)
        return (m.group(3), m.group(1), m.group(2)) if m else ("", "", "")
    return sorted(set(dates), key=key, reverse=True)


def _row_history(values: dict, codes: tuple, smile_rules: bool) -> str | None:
    """
    A downgrade row's History cell: the service dates of its codes, latest
    first (DD MO fill report, 12/23: "D2740 01/22/2024; D2752 04/14/2026 ->
    04/14/2026, 01/22/2024"); NH where the website shows no history for them
    (DD RI / Toolkit: "no service history -> NH"), and on the Smile-rule
    carriers (Delta, MetLife) wherever a code is answered with no date, as
    their code rows get it.
    """
    dates, nh = [], False
    for code in codes:
        raw = values.get(f"q_hist_{code.lower()}")
        h = _history(raw) if raw not in (None, "") else None
        if h == "NH":
            nh = True
        elif h:
            dates += h.split(", ")
    if dates:
        return ", ".join(_sorted_dates(dates))
    if nh:
        return "NH"
    answered = [values.get("crown_row") if c == "D2740" else values.get(f"q_pct_{c.lower()}") for c in codes]
    if smile_rules and any(_pct_state(v) is not None for v in answered):
        return "NH"
    return None


def _website_answers(values: dict, fields: list, grid: list, questions: list, smile_rules: bool = False,
                     freq_reader=None, vocab=None) -> tuple[list, list, list]:
    """
    Affinity's Yes/No rows and the fields nothing read before, from what the
    website states (user 12/23). A carrier's own answer (its form_only, sent
    under a WEBSITE_QUESTIONS key, a grid cell or a field) comes first.

      * DOES MISSING TOOTH CLAUSE APPLY? (insuranceDetails.missingTooth): the
        carrier's clause reading.
      * Are Major Services Paid on Prep? / -or- Seat?: the paid-on reading
        (Seat Date → No / Yes; Prep Date → Yes / No).
      * IS ORTHODONTICS A COVERED BENEFIT? (benefitsInfo.orthoMaximumCovered,
        Yes / No; a carrier's Lifetime / Yearly is Smile's meaning of that input
        and is never sent): Yes when an ortho code is covered above 0% or an
        ortho maximum above $0 is listed; No when every ortho code stated is
        Not Covered / 0 and no maximum is listed.
      * Is D8060 / D8080 / D8090 … a covered benefit?: the code's own %.
      * Is D2752/D2740 is downgraded for posterior teeth? (its Yes/No cell): the
        posterior-crown reading, else D2740's / D2752's alternate benefit
        (`_downgrade_answer`); its History cell: D2740's and D2752's dates.
      * Is D6752/6740 and D6242/D6245 is downgraded …?: the bridge codes'
        alternate benefit (Yes when any is downgraded); History the same way.
      * Composite(resin)Fillings_posteriorTeeth?: D2391-D2394 covered above 0%
        → Yes, Not Covered / 0 → No; a limitation saying posterior composites
        are "not covered" → No (Toolkit: paid as amalgam).
      * Alternate benefit for composites on Posterior teeth: the posterior
        composite reading, else D2391's downgrade wording.
      * SHARED WITH D0120 OR D0150?: D0140's limitation against D0120's / D0150's
        (`_shares_answer`); DD RI, UCCI and MetLife answer their own way.
      * D4910_Shared_Freq_Prophy (the D4910 row's Yes/No cell): D4910's and
        D1110's limitations; DD RI, UCCI, MetLife and the Toolkit their own way.
      * Sealants Pre Molar Only / Sealants Exclude Wisdom: D1351's limitation.
      * D4260 HOW OFTEN CAN BE DONE?: D4260's stated frequency.
      * Oral Surgery Under Medical First?, Waiting Period: (ortho), ORTHO-IS
        WORK IN PROGRESS COVERED?: only a carrier's own answer.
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

    have = {f["name"] for f in fields}

    def field(name, value, source, label, level="plan"):
        if value not in (None, "") and name not in have:
            have.add(name)
            fields.append({"name": name, "value": value, "level": level, "source": source, "label": label})

    cells = {(g["code"], g["column"]): g["value"] for g in grid}

    def cell(code, column, value, source, label, level="plan"):
        if value not in (None, "") and (code, column) not in cells:
            cells[(code, column)] = value
            grid.append({"code": code, "column": column, "value": value, "level": level,
                         "source": source, "label": label})

    field("insuranceDetails.missingTooth", _yesno(values.get("q_missing_tooth") or ""), "q_missing_tooth",
          "Does Missing Tooth Clause Apply?")

    paid_on = str(values.get("q_major_paid_on") or "").lower()
    if re.search(r"seat|completion|deliver", paid_on):
        ask("major_paid_prep", "No", "q_major_paid_on")
        ask("major_paid_seat", "Yes", "q_major_paid_on")
    elif "prep" in paid_on:
        ask("major_paid_prep", "Yes", "q_major_paid_on")
        ask("major_paid_seat", "No", "q_major_paid_on")

    pct = {g["code"]: g["value"] for g in grid if g["column"] == "percentage"}

    # IS ORTHODONTICS A COVERED BENEFIT? (Yes / No only on this input).
    ortho_states = [_pct_state(v) for v in (pct.get("BOT-CDQ-006"), values.get("q_d8080"),
                                            values.get("q_d8090"), values.get("q_d8060"))]
    ortho_states = [x for x in ortho_states if x is not None]
    ortho_max = _money(next((f["value"] for f in fields if f["name"] == "benefitsInfo.orthoMaximumAmount"), "") or "")
    has_max = ortho_max is not None and float(ortho_max) > 0
    carrier_ortho = next((f for f in fields if f["name"] == "benefitsInfo.orthoMaximumCovered"
                          and f.get("value") in ("Yes", "No")), None)
    fields[:] = [f for f in fields if f["name"] != "benefitsInfo.orthoMaximumCovered"]
    ortho = (carrier_ortho or {}).get("value") or (
        "Yes" if any(ortho_states) or has_max else "No" if ortho_states else None)
    if ortho:
        fields.append({"name": "benefitsInfo.orthoMaximumCovered", "value": ortho, "level": "appointment",
                       "source": (carrier_ortho or {}).get("source") or "ortho codes / ortho maximum",
                       "label": "IS ORTHODONTICS A COVERED BENEFIT?"})
    for code in ("D8060", "D8080", "D8090"):
        state = _pct_state(values.get(f"q_{code.lower()}"))
        if state is not None:
            ask(f"{code.lower()}_covered", "Yes" if state else "No", f"{code} coverage")

    # The two downgrade rows: Yes/No cell and History cell.
    crown = (_yesno(values.get("q_crowns_downgraded") or "")
             or _downgrade_answer(values.get("q_alt_d2740"), values.get("crown_row") or values.get("pct_major"))
             or _downgrade_answer(values.get("q_alt_d2752"), values.get("q_pct_d2752")))
    cell(CROWN_DOWNGRADE_ROW, "covered", crown, "posterior crowns / D2740 / D2752 alternate benefit",
         "Is D2752/D2740 is downgraded for posterior teeth?")
    bridge = [_downgrade_answer(values.get(f"q_alt_{c.lower()}"), values.get(f"q_pct_{c.lower()}"))
              for c in _BRIDGE_CODES]
    cell(BRIDGE_DOWNGRADE_ROW, "covered", "Yes" if "Yes" in bridge else "No" if "No" in bridge else None,
         "D6752 / D6740 / D6242 / D6245 alternate benefit",
         "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?")
    cell(CROWN_DOWNGRADE_ROW, "history", _row_history(values, ("D2740", "D2752"), smile_rules),
         "D2740 / D2752 history", "Is D2752/D2740 is downgraded for posterior teeth? · History", "appointment")
    cell(BRIDGE_DOWNGRADE_ROW, "history", _row_history(values, _BRIDGE_CODES, smile_rules),
         "D6752 / D6740 / D6242 / D6245 history",
         "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth? · History", "appointment")

    composite_text = " ".join(str(values.get(k) or "") for k in ("q_lim_d2391", "q_alt_d2391"))
    if re.search(r"posterior[^.]{0,60}\bnot\s+covered\b", composite_text, re.IGNORECASE):
        ask("composite_posterior", "No", "D2391 limitation (posterior composites not covered)")
    state = _pct_state(values.get("q_d2391"))
    if state is not None:
        ask("composite_posterior", "Yes" if state else "No", "D2391-D2394 coverage")
    ask("alt_benefit_composites",
        _yesno(values.get("q_composites_downgraded") or "")
        or _alternate_answer(values.get("q_alt_d2391")) or _alternate_answer(values.get("q_lim_d2391"))
        or _downgrade_answer(values.get("q_alt_d2391"), values.get("q_d2391")),
        "posterior composites / D2391 alternate benefit")

    lim = {code: values.get(f"q_lim_{code.lower()}") for code in ("D0120", "D0150", "D0140", "D4910", "D1110", "D1351")}
    ask("d0140_shared",
        _shares_answer(lim["D0140"], lim["D0120"], "D0140", "D0120")
        or _shares_answer(lim["D0140"], lim["D0150"], "D0140", "D0150"), "D0140 / D0120 / D0150 limitations")
    cell("D4910", "covered", _shares_answer(lim["D4910"], lim["D1110"], "D4910", "D1110"),
         "D4910 / D1110 limitations", "D4910_Shared_Freq_Prophy")
    ask("sealant_premolar", sealant_premolar_only(lim["D1351"]), "D1351 limitation")
    ask("sealant_wisdom", sealant_exclude_wisdom(lim["D1351"]), "D1351 limitation")

    raw = values.get("q_d4260_freq")
    if raw not in (None, ""):
        how = None
        if freq_reader:
            try:
                how = freq_reader(raw)
            except Exception:
                how = None
        how = how or _frequency(raw, vocab)
        if how and re.match(r"\d+X", str(how)) and WEBSITE_QUESTION_NAMES["d4260_how_often"] not in asked:
            name = WEBSITE_QUESTION_NAMES["d4260_how_often"]
            asked.add(name)
            questions.append({"question": name, "value": how, "level": "plan", "source": "D4260 frequency",
                              "label": WEBSITE_QUESTIONS["d4260_how_often"][0]})
    return fields, grid, questions


def subscriber_age_cell(value, source: str) -> list[dict]:
    """Subscriber Age Limit? (Orthodontics tab) as a carrier reads it: 99 / no
    ceiling → NAL, an age as stated (Marquee's / Pearl Street's)."""
    age = _row_age(value) if value not in (None, "") else None
    if not age:
        return []
    return [{"code": SUBSCRIBER_AGE_ROW, "column": "ageLimit", "value": age, "level": "plan",
             "source": source, "label": "Subscriber Age Limit?"}]


def plan_age_cells(student=None, dependent=None, source: str = "") -> list[dict]:
    """
    GENERAL BREAKDOWN's Full Time Student Required (If yes, specify Age Up to)
    and Dependent Age Limit rows: the plan's own stated eligibility ages (12/23
    fill reports: Toolkit childMaxAgeLimit / studentMaxAgeLimit, DD INS "until
    the day they turn 19 / 25", DD MO dependent_age_cutoff, MetLife's maximum
    child / student age, DD NJ "Through age 26"). An age the website doesn't
    state stays blank.
    """
    out = []
    for row, value, label in ((STUDENT_AGE_ROW, student,
                               "Full Time Student Required (If yes, specify Age Up to). · Age Limit"),
                              (PLAN_DEPENDENT_AGE_ROW, dependent, "Dependent Age Limit · Age Limit")):
        m = re.search(r"\b(\d{1,3})\b", str(value or ""))
        if m and 0 < int(m.group(1)) < 99:
            out.append({"code": row, "column": "ageLimit", "value": m.group(1), "level": "plan",
                        "source": source, "label": label})
    return out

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
