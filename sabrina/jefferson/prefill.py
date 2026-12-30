"""
Jefferson Dental & Orthodontics — prefilling Sabrina's Fill Form from a
portal export.

Sabrina ClientID 11; main.py sends a Fill Form here when the page says so.

Rebuilt 12/07 on Smile Partners' engine and carrier layer (all 10 payers:
Aetna, Cigna, Delta Dental INS, DD NJ, DD RI, DD MO, DD Toolkit, Guardian,
MetLife, UCCI), so every carrier's portal is read as Smile's copy reads it,
minus Smile's own business decisions (RULES.md, "Jefferson"). Jefferson's own
form is the target: everything a carrier hook sends in Smile's names goes
through `_to_jefferson` onto Jefferson's rows, or is dropped where Jefferson's
form has no such row.

Jefferson's form, as Aniket mapped the live Fill Form against the "Jefferson
Dental" tab of the All Clients Excel (12/03/2026), and as its Insurance Plan
Breakdown prints it (Austin, 11/25/2026):

  * Every grid row and question is named in the sheet's spec by `form_label`
    (carriers/<carrier>/spec.py): the Excel label, or Aniket's form label
    where the two differ ("Limited Exam D0140", "Xray_Bitewings", "Fluoride
    D1206", "Replacement Frequency:Crown", "D4910_Shared_Freq_Prophy", …).
    The panel finds a row by that label when no input is named as guessed.
  * Not on Jefferson's form, so never sent: Calendar/Fiscal Year, Plan Start
    Day, a plan Diagnostic % field, the ortho deductible and its met amount,
    Insurance Phone (_NOT_ON_FORM_FIELDS). PLAN TYPE and FAMILY PREVENTATIVE?
    / FAMILY DIAGNOSTIC? are on the live form (Cigna fill report, 12/11) and
    are sent.
  * On the form only (no Excel row): Pre-Molars Covered?, D1354 / D2991
    Coverage, Amalgam D2194, Inlay D2520, D4921, D5940, Consultation D9311,
    D8040, "-or- Seat?", the D2740 → D2791 downgrade, Waiting Period:Months,
    Full time student required; D6057 / D6190 / D7310 / D8220 / D8680 % and
    D6010 / D6056 / D6057 / D6190 Frequency (DD NJ / DD RI tests, 12/08).
    Filled where a portal states them.
  * Major services are two Yes/No rows: "Are Major Services Paid on Prep?"
    and "-or- Seat?".
  * Orthodontics: a "Coverage" row (the plan's ortho %), D8080 and D8090 rows
    with a covered Yes/No, "Is Orthodontics a Covered Benefit?", Subscriber /
    Dependent Age Limit? rows.
  * Scaling Root Planing (D4341) has Age Limit and Quads columns: the quad
    count goes in Quads, as on Smile's and Star's forms. Neither SRP row has a
    Yes/No cell (Cigna fill report, 12/11).
  * Plan percentages: PREVENTIVE(D0120)%, Basic (D2160), Major (D2740), read
    from those codes (FORM_ONLY_SPEC). The live form has no plan Diagnostic %:
    D0220's % goes on the "PAs - D0220 and D0230 % ?" row, with its
    Frequency and History.

Input names are Sabrina's own and assumed to follow Star's and Smile's forms
(`insuranceDetails.*`, `<GUID>_<code or label>_<column>`); the row labels
above are the fallback. Plain fields and questions also carry `field_labels`:
the label the live form prints beside the input ("DOES THE PLAN HAS OON
COVERAGE?"), which the panel tries when no input has the name (extension
1.89). Anything the panel cannot find on Jefferson's form is listed under
Details as "not on this form", never forced.

The audit already works out, field by field, what the portal says in the
sheet's own words (`carriers/<carrier>/portal.py`). Prefill asks the same
question and skips the comparison: every value the portal states is sent to
the extension with the Fill Form field it belongs in. Every rule fixed for
the audit therefore applies here too, and the two cannot drift apart.

    audit:    portal value  vs  Sabrina sheet value  → match / mismatch
    prefill:  portal value  →   Sabrina Fill Form field

Fields the user decides are never filled: In or Out, fee schedule, payer name
and ID (type-to-search, returned as hints), eligibility, mode of verification
and notes. Demographic values are returned as `checks` for the extension to
compare against the page, never to overwrite it.
"""

from __future__ import annotations

import re
from importlib import import_module

from .carriers import carrier_rules
from .sheet.spec import _SPEC as _SHEET_SPEC
from .transforms import jefferson_value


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
    # Lifetime Maximum $ / ORTHO USED AMOUNT. No ortho deductible on Jefferson's form.
    "ortho_max":       ("benefitsInfo.orthoMaximumAmount",                  "appointment"),
    "ortho_max_paid":  ("benefitsInfo.orthoUsedAmount",                     "appointment"),
    # "Is Orthodontics a Lifetime or Yearly Benefit?" (NJ's reader states it).
    "ortho_lifetime_or_yearly": ("benefitsInfo.orthoMaximumCovered",          "appointment"),
}

# On every carrier's Fill Form but not Jefferson's (Aniket, 12/03: "In the
# Excel but not on the Sabrina form", and fields the form has no row for).
# A carrier hook copied from Star may still read them; they are dropped here.
# 12/11 (Cigna fill report, U77755134 01): PLAN TYPE, FAMILY PREVENTATIVE? and
# FAMILY DIAGNOSTIC? are on the live form and are sent now; the plan
# Diagnostic % (insuranceDetails.diagnostic) is not on it ("not on this form",
# and no blank field for it), so D0220's % goes on the PAs row only.
_NOT_ON_FORM_FIELDS = {
    "insuranceDetails.calendarorfiscal",
    "insuranceDetails.planDay",
    "insuranceDetails.diagnostic",
    "benefitsInfo.orthoDedAmount",
    "benefitsInfo.orthoDedMetAmount",
}

# The label the live form prints beside a plain field whose input name isn't
# known (Cigna fill report, 12/11: "Does Plan has OON Benefits?" was "not on
# this form" while "DOES THE PLAN HAS OON COVERAGE?" stayed blank). Sent as
# `field_labels`; the panel tries them when no input has the field's name
# (`*` = anything).
FIELD_LABELS: dict[str, list[str]] = {
    "insuranceDetails.planHasOonBenefits":          ["DOES THE PLAN HAS OON COVERAGE?*", "*PLAN HAS OON COVERAGE*"],
    "insuranceDetails.planType":                    ["PLAN TYPE"],
    "insuranceDetails.familyDeductibleAppliesPrev": ["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"],
    "insuranceDetails.familyDeductibleAppliesDiag": ["FAMILY DIAGNOSTIC?*"],
    # INS PLAN NAME (DD MO fill report, 12/14); the input's name is a guess.
    "insuranceDetails.planName":                    ["INS PLAN NAME*"],
}

# The ortho maximum's "$/%" (DD INS / Toolkit fill reports, 12/14: "$/% (ortho)
# … ortho lifetime maximum $2,000 -> $"). The input's name is not known; the
# panel finds it by its "$/%" label, a label of symbols only.
ORTHO_MAX_UNIT_FIELD = "benefitsInfo.orthoMaximumUnit"
FIELD_LABELS[ORTHO_MAX_UNIT_FIELD] = ["$/%"]

# Sabrina's Ortho Maximum Covered input (`benefitsInfo.orthoMaximumCovered`)
# IS the ORTHO MAXIMUM COVERED dropdown (Lifetime / Yearly) on Jefferson's
# form, as on Smile's and Star's. Jefferson Cigna fill, 12/22: the panel
# found it by the label "Ortho Maximum Covered" and filled Lifetime; the
# "Is Orthodontics a Covered Benefit?" Yes then sent to the same input was
# "kept existing (Lifetime (portal: Yes))", and that question's own row was
# "not on this form". This reverses the 12/15 reading (UCCI report), which
# took the input for "Is Orthodontics a Covered Benefit?". The carrier's
# Lifetime / Yearly goes to it by name; a Yes / No never does
# (`_ortho_covered_field`).
ORTHO_COVERED_FIELD = "benefitsInfo.orthoMaximumCovered"
ORTHO_COVERED_QUESTION = "IsOrthodonticsaCoveredBenefit?"
FIELD_LABELS[ORTHO_COVERED_FIELD] = ["Ortho Maximum Covered*", "Ortho Max Covered*", "*Ortho Maximum Covered*"]
MISSING_TOOTH_FIELD = "insuranceDetails.missingTooth"     # the live form's input (console, 12/18)

# Read for the form only (the sheet doesn't print them): the plan percentages
# by their codes, as the Excel names them, and the COB dropdown.
FORM_ONLY_SPEC: list[dict] = [
    {"key": "pct_prev",  "label": "Preventative (D0120)", "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0120")},
    {"key": "pct_diag",  "label": "Diagnostics(D0220)",   "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D0220", "D0230")},
    {"key": "pct_basic", "label": "Basic (D2160)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2160", "D2140")},
    {"key": "pct_major", "label": "Major (D2740)",        "kind": "pct", "section": "Plan Provisions",
     "portal": ("code", "D2740")},
    {"key": "cob",       "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions",
     "portal": "_cob"},
    # On the "Jefferson Dental" tab and the Fill Form but not printed on the
    # breakdown, so filled and never audited (Coverage % only, as the tab says).
    {"key": "d6056", "label": "D6056", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D6056"), "form_label": "D6056"},
    {"key": "d6069", "label": "D6069", "kind": "pct", "section": "Coverage by CDT Code",
     "portal": ("code", "D6069"), "form_label": "D6069"},
    # Rows of the live form the "Jefferson Dental" tab doesn't list (they are
    # on the older "Jefferson " tab), seen on the PERIODONTICS, ORAL SURGERY
    # and ORTHODONTICS tabs in the DD NJ / DD RI tests (12/08): filled where a
    # portal states the code, never audited.
    *[{"key": code.lower(), "label": code, "kind": "pct", "section": "Coverage by CDT Code",
       "portal": ("code", code), "form_label": code}
      for code in ("D6057", "D6190", "D7310", "D8220", "D8680")],
    *[{"key": f"{code.lower()}__freq", "label": f"{code} · Frequency", "kind": "frequency",
       "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", code),
       "derived": True, "row_key": code.lower(), "aspect": "freq"}
      # D6100's Frequency: DD MO fill report, 12/14 (left blank beside its %).
      for code in ("D6010", "D6056", "D6057", "D6190", "D4921", "D6100")],
    # Columns the live form has on rows whose Excel row is a % only (Cigna
    # fill report, 12/11): PAs - D0220 and D0230 Frequency / History, D4921
    # Frequency (above), and Scaling Root Planing's Quads (the quad count each
    # carrier reads for "Restricts to only 2 quads per day?").
    {"key": "d0220__freq", "label": "PAs - D0220 and D0230 · Frequency", "kind": "frequency",
     "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", "D0220", "D0230"),
     "derived": True, "row_key": "d0220", "aspect": "freq"},
    {"key": "d0220__hist", "label": "PAs - D0220 and D0230 · History", "kind": "history",
     "section": "Coverage by CDT Code", "portal": ("codefield", "late_date_of_service", "D0220", "D0230"),
     "derived": True, "row_key": "d0220", "aspect": "hist"},
    {"key": "d4341__quads", "label": "Scaling Root Planing · Quads", "kind": "agelimit",
     "section": "Coverage by CDT Code", "portal": "_d4341_quads",
     "derived": True, "row_key": "d4341", "aspect": "age"},
    # The plan's class percentages, for a plan whose portal lists no D0120 /
    # D2160 / D2740 (Aetna's co-insurance table): what Star's form gets.
    {"key": "pct_prev_class",  "label": "Preventive class %", "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_prev"},
    {"key": "pct_basic_class", "label": "Basic class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_basic"},
    {"key": "pct_major_class", "label": "Major class %",      "kind": "pct", "section": "Plan Provisions",
     "portal": "pct_major"},
    # Service dates of the codes behind the question rows' History cells
    # (QUESTION_ROW_CELLS), read as each carrier reads a code's history. Not a
    # grid cell of their own: D4381's row has no History column.
    *[{"key": f"qrow__{code.lower()}_hist", "label": f"{code} · History (question row)", "kind": "history",
       "section": "Question rows", "portal": ("codefield", "late_date_of_service", code)}
      for code in ("D4381", "D4910", "D1110")],
]


def _squash(label: str) -> str:
    """A label as Sabrina names its input: 'Is this for Bruxism Only?' → 'IsthisforBruxismOnly?'."""
    return re.sub(r"\s+", "", str(label))


# ── The grid's yes/no questions (`<GUID>_<question>_covered`) ────────────────
# Every question on Jefferson's sheet, named by its form label without spaces
# and found by that label as a fallback (`*`: anything after it).
_SHEET_QUESTIONS = {f["key"]: f for f in _SHEET_SPEC
                    if f["section"] == "Clauses" and f.get("kind") in ("yesno", "text") and f.get("form_label")
                    # Printed as a question on the sheet, but it is Sabrina's Ortho
                    # Maximum Covered field (FORM_FIELDS), which the carriers fill.
                    and f["key"] != "ortho_lifetime_or_yearly"}

# Questions that are a cell on a code's row rather than a row of their own
# (the Excel's Confirmative column on that code): spec key → (code, column).
# The live form has no such cell on either SRP row (Cigna fill report, 12/11:
# both "not on this form"); the quad count goes in D4341's Quads column
# (FORM_ONLY_SPEC, d4341__quads). These Yes/No answers stay the audit's, and
# on the form they are dropped as cells Jefferson's grid doesn't have.
QUESTION_CELLS: dict[str, tuple[str, str]] = {
    "srp_two_quads":   ("D4341", "covered"),
    "d4342_two_quads": ("D4342", "covered"),
}

GRID_QUESTIONS: dict[str, str] = {
    key: _squash(f["form_label"]) for key, f in _SHEET_QUESTIONS.items() if key not in QUESTION_CELLS
}
# Spec keys a carrier's own spec may use for the same question.
GRID_QUESTIONS.update({
    "missing_tooth": "DoesMissingToothClauseApply?",
    "d9944_bruxism_only": "IsthisforBruxismOnly?",
})
QUESTION_LABELS: dict[str, list[str]] = {
    _squash(f["form_label"]): [f["form_label"] + "*"] for k, f in _SHEET_QUESTIONS.items()
    if k not in QUESTION_CELLS
}
QUESTION_LABELS["DoesMissingToothClauseApply?"] = ["Does Missing Tooth Clause Apply?*"]
# The live form's own wording, where it differs from the Excel's (DD NJ / DD RI
# tests, 12/08): "D4910 shared freq with Prophy?", "ORTHODONTICS A COVERED
# BENEFIT?". Tried after the labels above.
_QUESTION_FALLBACKS: dict[str, list[str]] = {
    "D4910_Shared_Freq_Prophy": ["D4910 shared freq*", "*D4910*share*Prophy*"],
    "DoesMissingToothClauseApply?": ["*Missing Tooth Clause*"],
    "IsArestinCoveredSameDayasSRPs?": ["*Arestin*Same Day*SRP*"],
    "IsArestinCoveredSameDayasD4910?": ["*Arestin*Same Day*D4910*"],
    "DoesitshareFreqwithRoutineExams?": ["*share Freq with Routine Exam*"],
}
for _name, _labels in _QUESTION_FALLBACKS.items():
    QUESTION_LABELS[_name] = QUESTION_LABELS.get(_name, []) + _labels
QUESTION_ALIASES: dict[str, list[str]] = {}
_QUESTION_WORDS: dict[str, dict[str, str]] = {}

# Questions the sheet doesn't print as such, answered from what the portal
# states for their codes: question → (label, codes). Yes when any of the codes
# is covered above 0%, No when every code the portal states is Not Covered / 0.
COVERED_BENEFIT_QUESTIONS: dict[str, tuple[str, tuple[str, ...]]] = {
    "IsOrthodonticsaCoveredBenefit?":       ("Is Orthodontics a Covered Benefit?",
                                             ("Coverage", "D8080", "D8090")),
    "IsEndodonticTreatmentaCoveredBenefit?": ("Is Endodontic Treatment a Covered Benefit?",
                                             ("D3310", "D3320", "D3330", "D3346", "D3347")),
    "IsPeriodonticTreatmentaCoveredBenefit?": ("Is Periodontic Treatment a Covered Benefit?",
                                             ("D4240", "D4249", "D4260", "D4261", "D4263", "D4264", "D4266")),
    "IsOralSurgeryaCoveredBenefit?":        ("Is Oral Surgery a Covered Benefit?",
                                             ("D7140", "D7210", "D7220", "D7230", "D7240", "D7250")),
    # The same reading for two rows of the live form left blank (Cigna fill
    # report, 12/11): D2391–D2394 are the posterior composites, D2740 the
    # porcelain / ceramic crown. Whether either is downgraded is its own row.
    "AreCompositeFillingsCoveredonPosteriorTeeth?": ("Are Composite Fillings Covered on Posterior Teeth?",
                                             ("D2391", "D2392", "D2393", "D2394")),
    "Ceramic/PorcelainCrownsCovered?":      ("Ceramic / Porcelain Crowns Covered?", ("D2740",)),
}
# Found by the label, and by its middle where the form drops "Is" (the DD RI
# test, 12/08, saw "ORTHODONTICS A COVERED BENEFIT?" as "not on this form").
for _name, (_label, _codes) in COVERED_BENEFIT_QUESTIONS.items():
    QUESTION_LABELS[_name] = [_label + "*", "*" + re.sub(r"^Is\s+|\?$", "", _label) + "*"]
# Rows whose covered Yes/No column is their own percentage (Excel: Coverage %
# and a Confirmative question on the same row).
COVERED_ROWS = ("D8080", "D8090")
# More rows with a Yes/No cell beside their Frequency / % (Cigna fill report,
# 12/11: "D1354 Coverage", "D2991 Coverage", "D4921 Gingival Irrigation",
# "D9932" … "D9935" left blank): the same reading, Yes above 0%, No at 0 /
# Not Covered. Code → the row labels to try first.
COVERAGE_CELLS: dict[str, list[str]] = {
    "D1354": ["D1354 Coverage*"],
    "D2991": ["D2991 Coverage*"],
    "D4921": ["D4921 Gingival Irrigation*"],
    "D9932": [], "D9933": [], "D9934": [], "D9935": [],
    # DD MO fill report, 12/14: "D4910 covered? Yes", "D8040 covered? No",
    # and D0140's row on the ORAL SURGERY tab ("D0140 Yes, 100%").
    "D4910": [], "D8040": [], "D0140": [],
}

# The SPECIALITIES tabs' code rows (user 12/23, appt 433150, UAT and Prod:
# "each and every code … should be filled: coverage, frequency, percentage";
# every patient, every carrier). The Excel lists a % only for them, so their
# Frequency and History stayed blank: Endo, Perio and Oral Surgery rows get
# them; the ORTHODONTICS rows have none (D8040's, Cigna fill report 12/11).
# A cell a form doesn't have is skipped by the panel.
# Not their Yes/No (BPO 12/24, appt 457849): on these rows it is a question
# of its own ("D4266 / D4267 be done on the same day as extractions", "Are
# Bonegraft covered on teeth 1,16,17,32 (D7953)"), not "is the code covered";
# filled from the code's % on 12/23, it is left blank again.
SPECIALTY_CODES: dict[str, tuple[str, ...]] = {
    "ENDODONTICS":  ("D3310", "D3320", "D3330", "D3332", "D3346", "D3347"),
    "PERIODONTICS": ("D4240", "D4249", "D4260", "D4261", "D4263", "D4264", "D4266", "D4267"),
    "ORAL SURGERY": ("D7140", "D7210", "D7220", "D7230", "D7240", "D7250", "D7310", "D7510",
                     "D7953", "D7960"),
    "ORTHODONTICS": ("D8040", "D8080", "D8090", "D8220", "D8680"),
}
_SPECIALTY_FREQ_HIST = [c for tab in ("ENDODONTICS", "PERIODONTICS", "ORAL SURGERY") for c in SPECIALTY_CODES[tab]]
_spec_aspects = {(f.get("row_key") or f["key"], f.get("aspect") or "pct") for f in list(_SHEET_SPEC) + FORM_ONLY_SPEC}
for _code in _SPECIALTY_FREQ_HIST:
    _row = _code.lower()
    if (_row, "freq") not in _spec_aspects:
        FORM_ONLY_SPEC.append({"key": f"{_row}__freq", "label": f"{_code} · Frequency", "kind": "frequency",
                               "section": "Coverage by CDT Code", "portal": ("codefield", "frequency_limit", _code),
                               "derived": True, "row_key": _row, "aspect": "freq"})
    if (_row, "hist") not in _spec_aspects:
        FORM_ONLY_SPEC.append({"key": f"{_row}__hist", "label": f"{_code} · History", "kind": "history",
                               "section": "Coverage by CDT Code", "portal": ("codefield", "late_date_of_service", _code),
                               "derived": True, "row_key": _row, "aspect": "hist"})

# Questions on the live form that no sheet row names, answered by a carrier's
# form_only (DD MO fill report, 12/14): name → the labels to find them by.
FORM_ONLY_QUESTIONS: dict[str, list[str]] = {
    # PERIODONTICS tab, under "Is Periodontic Treatment a Covered Benefit?".
    "IfYesCoveredasMajor?": ["If Yes Covered as Major?*"],
    # ORAL SURGERY tab (DD INS fill report, 12/14: "Medical EOB required? …
    # impacted-teeth claims go to the dental plan first -> No").
    "MedicalEOBrequired?": ["Medical EOB required*", "*Medical EOB*"],
}
QUESTION_LABELS.update(FORM_ONLY_QUESTIONS)

# Jefferson's grid rows that are not a CDT code's row: spec key → (row, column).
GRID_ROWS: dict[str, tuple[str, str]] = {
    "subscriber_age_limit": ("SubscriberAgeLimit?", "ageLimit"),
    "dep_age_limit":        ("DependentAgeLimit?",  "ageLimit"),
    "dependent_age_limit":  ("DependentAgeLimit?",  "ageLimit"),
}

# Code rows by their form label (the panel's fallback), and the label written
# Sabrina's way as another input name to try. The ortho "Coverage" row is its
# own row on Jefferson's form, not D8080's.
_SHEET_ROWS = {f["key"]: f for f in _SHEET_SPEC
               if f["section"] == "Coverage by CDT Code" and not f.get("derived")}
_ORTHO_COVERAGE_KEY = "ortho_coverage"
ROW_LABELS: dict[str, list[str]] = {
    "SubscriberAgeLimit?": ["Subscriber Age Limit?*"],
    "DependentAgeLimit?":  ["Dependent Age Limit?*"],
    "Coverage":            ["Coverage"],
}
GRID_ALIASES: dict[str, list[str]] = {"Coverage": ["Orthocoverage"]}
for _key, _f in _SHEET_ROWS.items():
    if _key == _ORTHO_COVERAGE_KEY:
        continue
    _code = _f["portal"][1]
    _form = _f.get("form_label") or _code
    ROW_LABELS[_code] = [_form, f"*{_code}"] if _form.upper() != _code else [f"*{_code}"]
    if _form.upper() != _code:
        GRID_ALIASES[_code] = [_squash(_form)]
# "Full time student required (if yes, specify age up to)", ORTHODONTICS tab
# (Toolkit, tracker 12/17). The input's name as Marquee's live form has it.
STUDENT_AGE_ROW = "BOT-CDQ-024"
ROW_LABELS[STUDENT_AGE_ROW] = ["Full time student required*"]
ROW_LABELS["D8090"] = ["Is D8090*", "*D8090"]
ROW_LABELS["D8080"] = ["Is D8080*", "D8080*", "*D8080"]
# Star's form, whose rows Jefferson's shares, names these by the bare number
# ("Implant Crown 6104", "Implant 6190"; BPO, 30-Nov-2026).
for _code, _names in (("D6104", ["6104", "ImplantCrown6104"]), ("D6190", ["6190", "Implant6190"])):
    GRID_ALIASES[_code] = GRID_ALIASES.get(_code, []) + _names
# D0140's copy on the ORAL SURGERY tab is named <GUID>_CDQ601_<column>
# (console on the live form, 12/18: its Covered filled by label, its
# Percentage stayed blank).
GRID_ALIASES["D0140"] = GRID_ALIASES.get("D0140", []) + ["CDQ601"]

# Question rows with a code's cell beside their Yes/No (DD RI and UCCI fill
# reports, 12/15: "Is Arestin Covered Same Day as SRPs? · History",
# "D4910_Shared_Freq_Prophy · History", "Do Partial Dentures share frequency
# with Dentures? · Percentage" left blank). Each is the cell of the codes the
# question is about: (question, column, codes). A shared-frequency History cell
# pools dates only when its answer is Yes; otherwise it uses the first code.
# Dates are newest first, or NH when no date is available.
QUESTION_ROW_CELLS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    (GRID_QUESTIONS["arestin_same_day_srp"],    "history",    ("D4381",)),
    (GRID_QUESTIONS["prophy_perio_share_freq"], "history",    ("D4910", "D1110")),
    (GRID_QUESTIONS["partials_share_freq"],     "percentage", ("D5211",)),
)

# The "PAs - D0220 and D0230 % ?" row's Percentage, found by its label only.
# D0220's own % cell went somewhere else on the live form: three fill reports
# (Cigna 12/11, DD RI and UCCI 12/15) had the row's Frequency and History
# filled from D0220 and its Percentage blank, with D0220's % never "not on
# this form". This second copy of D0220's % has a name no input has, so the
# panel looks for it by the row's label (the visible row only).
PAS_ROW = "PAs-D0220andD0230%?"
PAS_ROW_LABELS = ["PAs - D0220 and D0230 %*", "PAs*D0220*D0230*"]


def _form_labels(item: dict) -> list[str]:
    """
    The row's labels for the panel to try when no input is named as guessed.

    A code's row is tried by its form label, then by the code wherever a label
    puts it: last ("Amalgam D2194"), first ("D0220 and D0230 (PAs)", "D7140 –
    Extraction …", "D4910 Perio Maintenance"), or as the bare number ("Implant
    6190"). The DD NJ / DD RI tests (12/08) found rows of the first kind blank
    under the Excel's wording.
    """
    if item.get("question"):
        return QUESTION_LABELS.get(item["question"], [])
    code = str(item.get("code") or "")
    labels = list(ROW_LABELS.get(code) or [])
    if re.fullmatch(r"D\d{4}", code):
        for extra in (f"*{code}", f"{code}*", f"*{code[1:]}"):
            if extra not in labels:
                labels.append(extra)
    return labels


# Cells Jefferson's form doesn't have, though a carrier's spec may read them:
# "not on this form" on the live form while the row's other cells filled and
# nothing on the row was left blank (Cigna fill report, 12/11).
_NOT_ON_FORM: set[tuple[str, str]] = {
    ("D2520", "history"), ("D5940", "history"), ("D6250", "history"), ("D9311", "history"),
    ("D9230", "frequency"), ("D8040", "frequency"), ("D8040", "history"),
}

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

# BPO, 12/17 (Jefferson only): left blank by default, every carrier. MetLife
# may fill an explicit Self or Spouse relationship (user observation, 12/21).
#   * RELATION TO INSURED: blank by default, and listed in `keep_blank` so the
#     panel doesn't infer "Self". Jefferson MetLife may send explicit Self or
#     Spouse (user observation, 12/21).
#   * D2391 – D2394 – Composite / Resin Fillings: no cell of that row is sent
#     ("Fillings" stays D2160's row). "Are Composite Fillings Covered on
#     Posterior Teeth?" is still answered from D2391's %, before the row goes.
#   * Scaling Root Planing Quads: only a same-day quad limit the page states
#     (the Toolkit's "two quadrants per day"). Every other carrier's 4 is a
#     standard (Cigna / Aetna / UCCI team rules, MetLife "covered", Guardian /
#     DD NJ "per quadrant", the DD RI scraper's fixed "4"), not the portal's.
#
# Web Extension Tracker, 12/17 (user: "Yes", "Use 2"): on DD INS and the
# Toolkit the composite row is filled and SRP Quads is 2 (tracker_1217). The
# two blanks stay for every other carrier.
KEEP_BLANK_FIELDS = ("demographic.relationToInsured",)
_BLANK_ROWS = ("D2391", "D2392", "D2393", "D2394")
_TRACKER_CARRIERS = ("delta_dental", "delta_toolkit")
# The covered Yes/No of these rows is left blank until operations confirm it
# (tracker 12/17; user: "Keep it blank"); the Percentage still fills.
_COVERED_BLANK = {"delta_dental": ("D8090",), "delta_toolkit": ("D8090", "D8040")}


def tracker_1217(values: dict) -> list[dict]:
    """
    Web Extension Tracker, 12/17: what DD INS and the Toolkit fill alike. Their
    form_only adds it. Neither portal states a family maximum or a
    pre-authorization rule, so those four are the BPO's standard values.

      * FAMILY MAX 0, FAMILY MAX USED 0, PRE-AUTH REQUIRED? Suggested,
        PRE-AUTHORIZE OVER 300.
      * Scaling Root Planing: Age Limit as the portal states it, 99 where it
        states none, 0 when Not Covered; Quads 2 when covered, unless the
        Toolkit page states its own count.
    """
    out = [{"name": name, "value": value, "level": level, "source": "default (tracker 12/17)", "label": label}
           for name, value, level, label in (
               ("insuranceDetails.familyMaxAmount", "0", "plan", "Family Max"),
               ("benefitsInfo.familyMaxUsed", "0", "appointment", "Family Max Used"),
               ("insuranceDetails.preAuthRequired", "Suggested", "plan", "Pre-Auth Required?"),
               ("insuranceDetails.preAuthRequiredAmount", "300", "plan", "Pre-Authorize Over"))]
    covered = _pct_state(values.get("d4341"))
    if covered is None:
        return out
    age = _age_limit(values.get("qrow__d4341_age") or "") or "99"
    out.append({"code": "D4341", "column": "ageLimit", "value": age if covered else "0", "level": "plan",
                "source": "d4341 age limit", "label": "Scaling Root Planing · Age Limit"})
    stated = values.get("_toolkit_stated_quads")
    if not stated:
        out.append({"code": "D4341", "column": "quads", "value": "2" if covered else None, "replace": True,
                    "level": "plan", "source": "default (tracker 12/17)", "label": "Scaling Root Planing · Quads"})
    return out

_METLIFE_BLANK_QUESTION_KEYS = {
    "crowns_downgraded_molars",
    "d0120_d0140_share_freq",
    "premolar_sealants",
    "posterior_composites_covered",
    "posterior_composite_downgrade",
    "composite_downgrade_molars",
    "ceramic_crowns_covered",
    "porcelain_posterior_downgrade",
}
_METLIFE_BLANK_QUESTIONS = {
    GRID_QUESTIONS[key] for key in _METLIFE_BLANK_QUESTION_KEYS
}
_METLIFE_BLANK_ROWS = {"D4910", "D0220"}
_METLIFE_BLANK_CELLS = {("DIAGNOSTIC", "percentage"), ("D4921", "covered")}
_METLIFE_LOGICAL_QUESTION_ROWS = {"D9932", "D9933", "D9934", "D9935"}


def _bpo_blanks(fields: list, grid: list, carrier: str) -> tuple[list, list, list]:
    """Drop what the BPO leaves blank on Jefferson's form (12/17); (fields, grid, dropped)."""
    dropped = []
    out_fields = []
    metlife_blank_fields = {
        "insuranceDetails.planType",
        "demographic.relationToInsured",
    }
    for f in fields:
        if carrier == "metlife" and f["name"] in metlife_blank_fields:
            dropped.append({"item": f["name"], "value": f.get("value"),
                            "why": "left blank (Jefferson / MetLife instruction)"})
        elif f["name"] in KEEP_BLANK_FIELDS:
            dropped.append({"item": f["name"], "value": f.get("value"), "why": "left blank (BPO 12/17)"})
        else:
            out_fields.append(f)
    out_grid = []
    for g in grid:
        if carrier in _TRACKER_CARRIERS:
            out_grid.append(g)
            continue
        if g["code"] in _BLANK_ROWS:
            why = "left blank (BPO 12/17)"
        elif (g["code"], g["column"]) == ("D4341", "quads"):
            why = "a standard quad count, not the portal's (BPO 12/17: blank)"
        else:
            out_grid.append(g)
            continue
        dropped.append({"item": f'{g["code"]} {g["column"]}', "value": g.get("value"), "why": why})
    return out_fields, out_grid, dropped


# Always blank on Jefferson's form, every carrier, every patient, UAT and Prod
# (user 12/24, after BPO 12/24 appt 457849: "for each and every application
# ID / patients … should not take any yes / no values, it should remain blank
# only"). No requirement states them. The carriers' own answers (Delta MO /
# Toolkit / MetLife Adult Ortho Coverage, If Yes Covered as Major?) and the
# engine's readings from the codes' % are dropped, and the panel empties a
# value the form already holds (`clear`). The codes' %, frequency and
# history are kept; Is Orthodontics a Covered Benefit? is not in the list.
ALWAYS_BLANK_QUESTIONS: dict[str, str] = {
    "IsEndodonticTreatmentaCoveredBenefit?": "Is Endodontic Treatment a Covered Benefit?",
    "IsPeriodonticTreatmentaCoveredBenefit?": "Is Periodontic Treatment a Covered Benefit?",
    "IfYesCoveredasMajor?": "If Yes Covered as Major?",
    "D4266bedoneonthesamedayasextractions": "D4266 be done on the same day as extractions",
    "IsOralSurgeryaCoveredBenefit?": "Is Oral Surgery a Covered Benefit?",
    "AreBonegraftcoveredonteeth1,16,17,32(D7953)": "Are Bonegraft covered on teeth 1,16,17,32 (D7953)",
    "AdultOrthoCoverage": "Adult Ortho Coverage",
}
# The Yes/No cell of these rows: D4266's and D7953's are the two questions
# above on the live form; D8040 Limited ortho, Is D8080 / Is D8090 … a covered
# benefit?
ALWAYS_BLANK_CELLS: dict[tuple[str, str], str] = {
    ("D4266", "covered"): "D4266 be done on the same day as extractions",
    ("D7953", "covered"): "Are Bonegraft covered on teeth 1,16,17,32 (D7953)",
    ("D8040", "covered"): "D8040 - Limited orthodontic treatment of the adult dentition",
    ("D8080", "covered"): "Is D8080 Comprehensive orthodontic treatment of the adolescent dentition a covered benefit?",
    ("D8090", "covered"): "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?",
}


def _always_blank(grid: list, questions: list, carrier: str | None = None) -> tuple[list, list, list, list]:
    """Drop ALWAYS_BLANK_*; (grid, questions, dropped, clear items for the panel)."""
    why = "always blank on Jefferson's form (user 12/24)"
    blank_cells = dict(ALWAYS_BLANK_CELLS)
    if carrier == "metlife":
        for code in ("D8040", "D8080", "D8090"):
            blank_cells.pop((code, "covered"), None)
    dropped = [{"item": f'{g["code"]} {g["column"]}', "value": g.get("value"), "why": why}
               for g in grid if (g["code"], g["column"]) in blank_cells]
    dropped += [{"item": q["question"], "value": q.get("value"), "why": why}
                for q in questions if q["question"] in ALWAYS_BLANK_QUESTIONS]
    grid = [g for g in grid if (g["code"], g["column"]) not in blank_cells]
    questions = [q for q in questions if q["question"] not in ALWAYS_BLANK_QUESTIONS]
    clear = [{"question": name, "label": label, "source": why}
             for name, label in ALWAYS_BLANK_QUESTIONS.items()]
    for (code, column), label in blank_cells.items():
        item = {"code": code, "column": column, "label": label, "source": why}
        if code in GRID_ALIASES:
            item["aliases"] = GRID_ALIASES[code]
        clear.append(item)
    return grid, questions, dropped, clear


def _metlife_jefferson_blanks(grid: list, questions: list) -> tuple[list, list, list]:
    """Leave the specifically marked Jefferson/MetLife questions and rows empty."""
    dropped = []
    out_grid = []
    for cell in grid:
        code = str(cell.get("code") or "").upper()
        if code in _METLIFE_BLANK_ROWS or code == str(PAS_ROW).upper():
            dropped.append({"item": f'{code} {cell.get("column")}', "value": cell.get("value"),
                            "why": "left blank (Jefferson / MetLife instruction)"})
        elif (code, cell.get("column")) in _METLIFE_BLANK_CELLS:
            dropped.append({"item": f'{code} {cell.get("column")}', "value": cell.get("value"),
                            "why": "left blank (Jefferson / MetLife instruction)"})
        elif code in _METLIFE_LOGICAL_QUESTION_ROWS and cell.get("column") == "covered":
            dropped.append({"item": f'{code} covered', "value": cell.get("value"),
                            "why": "logical question left blank (Jefferson / MetLife instruction)"})
        else:
            out_grid.append(cell)

    out_questions = []
    for question in questions:
        if question.get("question") in _METLIFE_BLANK_QUESTIONS:
            dropped.append({"item": question.get("question"), "value": question.get("value"),
                            "why": "left blank (Jefferson / MetLife instruction)"})
        else:
            out_questions.append(question)
    return out_grid, out_questions, dropped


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

        if key in QUESTION_CELLS:
            code, column = QUESTION_CELLS[key]
            value = _yesno(raw)
            if value:
                grid.append({"code": code, "column": column, "value": value, "level": "plan",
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
        if target and (field.get("row_key") or key) == _ORTHO_COVERAGE_KEY:
            target = ("Coverage", target[1])     # its own row on Jefferson's form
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
    if carrier in COVERED_AGE_99_CARRIERS:
        grid = _covered_ages_99(spec, by_key, grid)

    # MetLife (user 12/17, Smile's 12/08 rule): Major not covered leaves Prep or Seat blank.
    if carrier == "metlife" and _major_not_covered(grid):
        questions = [q for q in questions if q.get("source") not in _PREP_SEAT_KEYS]
    fields, grid, questions, dropped = _to_jefferson(fields, grid, questions)
    questions, grid = _covered_answers(questions, grid, _COVERED_BLANK.get(carrier, ()))
    if carrier == "delta_dental":
        questions = _fixed_dollar_covered(questions, portal_raw)
    grid += _question_row_cells(values, grid, questions)
    fields, not_sent = _ortho_covered_field(fields, questions)
    # DOES MISSING TOOTH CLAUSE APPLY? is the plain dropdown
    # insuranceDetails.missingTooth (Cigna fill, 12/18: blank when looked
    # up by its label): the question's answer goes to it by name too.
    missing = next((q for q in questions if q["question"] == "DoesMissingToothClauseApply?"
                    and q.get("value") in ("Yes", "No")), None)
    if missing and not any(f["name"] == MISSING_TOOTH_FIELD for f in fields):
        fields.append({"name": MISSING_TOOTH_FIELD, "value": missing["value"], "level": "plan",
                       "source": missing.get("source"), "label": "Does Missing Tooth Clause Apply?"})
    dropped += not_sent
    fields, grid, blanked = _bpo_blanks(fields, grid, carrier)
    dropped += blanked
    # A carrier's own BPO blanks (Cigna, 12/18).
    blank_hook = _hook(hooks, "bpo_blanks")
    if blank_hook:
        fields, grid, questions, blanked = blank_hook(fields, grid, questions, values)
        dropped += blanked
    if carrier == "metlife":
        grid, questions, blanked = _metlife_jefferson_blanks(grid, questions)
        dropped += blanked
    grid, questions, blanked, always_clear = _always_blank(grid, questions, carrier)
    dropped += blanked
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
    # Questions the panel empties even when the form holds a value (Cigna's
    # Is this for Bruxism Only?, user 12/23). Never also sent with a value.
    clear = []
    clear_hook = _hook(hooks, "clear_on_form")
    if clear_hook:
        try:
            clear = [dict(c, value="", clear=True, level="plan") for c in clear_hook(values) or []]
        except Exception:          # never sink the fill
            clear = []
    # Jefferson's always-blank questions and cells (user 12/24), every carrier.
    have = {c.get("question") or (c.get("code"), c.get("column")) for c in clear}
    clear += [dict(c, value="", clear=True, level="plan") for c in always_clear
              if (c.get("question") or (c["code"], c["column"])) not in have]
    if clear:
        cleared = {c["question"] for c in clear if c.get("question")}
        cleared_cells = {(c["code"], c["column"]) for c in clear if c.get("code")}
        questions = [q for q in questions if q["question"] not in cleared]
        grid = [g for g in grid if (g["code"], g["column"]) not in cleared_cells]
        for c in clear:
            c.setdefault("form_labels", _form_labels(c))
            if c.get("question"):
                c.setdefault("field_labels", c["form_labels"])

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
    relation_filled = any(f["name"] == "demographic.relationToInsured" for f in fields)

    return {
        "carrier": carrier,
        "network": net,
        # True: the portal states the network (Cigna) — the extension sets IN OR OON.
        "network_from_scrape": bool(scraped),
        "fields": fields,
        "grid": grid,
        "questions": questions,
        # Questions the panel empties on the form (value "", clear: True).
        "clear": clear,
        "waiting_periods": waiting,       # [{applies_to, period, unit, source}], plan level
        "checks": checks,
        "hints": hints,
        # What a carrier read that Jefferson's form has no row for (not sent).
        "not_on_jefferson_form": dropped,
        # Fields the panel must not fill on its own either (BPO 12/17).
        "keep_blank": list(dict.fromkeys([
            *[name for name in KEEP_BLANK_FIELDS
              if name != "demographic.relationToInsured" or not relation_filled],
            *(["insuranceDetails.planType"] if carrier == "metlife" else []),
            *(["demographic.relationToInsured"] if carrier == "metlife" else []),
        ])),
        "left_for_user": [
            *([] if relation_filled else ["Relation to Insured"]),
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


# Age Limit 99 on a covered code whose age the portal doesn't state (Jefferson
# Cigna BPO 12/22: "If code is covered and no age mentioned, then the age is 99").
COVERED_AGE_99_CARRIERS = ("cigna",)


def _covered_ages_99(spec: list, by_key: dict, grid: list) -> list[dict]:
    """
    Age Limit "99" on every age cell of the spec (D1206, D1208, D1351, D1354,
    D2991, D8090) whose code is covered (a Percentage above 0, Frequency not
    NC) and has no age of its own. Not Covered codes keep their 0
    (_not_covered_ages); a code with no Percentage (not looked up, a failed
    lookup) stays blank. Cigna's own age rows (D4341, D4921, D6010) are read
    in its form_only.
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

def _jefferson_cells() -> set[tuple[str, str]]:
    """Every (row, column) on Jefferson's grid, from its sheet spec and form-only rows."""
    cells = set()
    by_key = {f["key"]: f for f in list(_SHEET_SPEC) + FORM_ONLY_SPEC}
    for f in list(_SHEET_SPEC) + [r for r in FORM_ONLY_SPEC if r["section"] == "Coverage by CDT Code"]:
        if f["section"] != "Coverage by CDT Code":
            continue
        parent = by_key.get(f.get("row_key") or f["key"]) or f
        src = parent.get("portal")
        if not (isinstance(src, tuple) and len(src) > 1 and src[0] == "code"):
            continue
        row = "Coverage" if parent["key"] == _ORTHO_COVERAGE_KEY else str(src[1]).upper()
        column = _GRID_COLUMN.get(f.get("aspect") or "pct")
        if f.get("aspect") == "age" and row == "D4341":
            column = "quads"                     # as _grid_target sends it
        if column:
            cells.add((row, column))
    cells |= {(c, "covered") for c in (*COVERED_ROWS, *COVERAGE_CELLS)} | set(GRID_ROWS.values())
    # The Subscriber Age Limit? row's Yes/No (Adult Ortho Coverage; DD MO fill
    # report, 12/14: "subscriber / adult not covered (No)").
    cells.add(("SubscriberAgeLimit?", "covered"))
    # D8040's Age Limit (Toolkit fill report, 12/14: "D8040 covered? / age
    # limit  Yes / 98"); only a carrier's form_only fills it.
    cells.add(("D8040", "ageLimit"))
    # Age Limits the Excel doesn't list (tracker 12/17): Scaling Root Planing's,
    # beside its Quads, D6010's and the full-time student row's.
    cells |= {("D4341", "ageLimit"), ("D6010", "ageLimit"), (STUDENT_AGE_ROW, "ageLimit")}
    # D4921 Gingival Irrigation's Age Limit (user 12/18).
    cells.add(("D4921", "ageLimit"))
    # D6069 is a MetLife-only form row, including its Frequency cell.
    cells.add(("D6069", "frequency"))
    # The question rows' code cells and the PAs row's Percentage (fill
    # reports, 12/15; `_question_row_cells`).
    cells |= {(question, column) for question, column, _codes in QUESTION_ROW_CELLS}
    cells.add((PAS_ROW, "percentage"))
    return cells - _NOT_ON_FORM


_JEFFERSON_CELLS = _jefferson_cells()
_JEFFERSON_QUESTIONS = set(GRID_QUESTIONS.values()) | set(COVERED_BENEFIT_QUESTIONS) | set(FORM_ONLY_QUESTIONS)

# Smile's names for questions Jefferson asks another way, or not at all.
_SMILE_PREP_OR_SEAT = ("AreMajorServicesPaidonPreporSeatdate?",)


def _to_jefferson(fields: list, grid: list, questions: list) -> tuple[list, list, list, list]:
    """
    What the carrier layer (Smile's) sent, onto Jefferson's Fill Form:

      * "Are Major Services Paid on Prep or Seat date?" → Jefferson's two rows,
        "Are Major Services Paid on Prep?" and "-or- Seat?".
      * D4341 Quads (a number) stays a number in D4341's Quads column (12/11:
        the live form has that column and no Yes/No cell on the SRP rows).
      * Anything Jefferson's form has no row for (Calendar/Fiscal, Plan Day,
        Ortho Payment Timing, perio maintenance after SRP, D8080 Age Limit,
        codes not on Jefferson's grid, …) is left out and listed.

    The spec's own reading comes first; a carrier's extra for the same cell or
    question is kept only when the spec read nothing there.
    """
    dropped = []

    def drop(item, why):
        dropped.append({"item": item.get("name") or item.get("question")
                        or f'{item.get("code")} {item.get("column")}', "value": item.get("value"), "why": why})

    out_fields, seen = [], set()
    for f in fields:
        if f["name"] in _NOT_ON_FORM_FIELDS:
            drop(f, "not on Jefferson's form")
        elif f["name"] not in seen:
            seen.add(f["name"])
            out_fields.append(f)

    out_q, seen = [], set()
    for q in questions:
        items = [q]
        if q["question"] in _SMILE_PREP_OR_SEAT:
            items = []
            for how, name, label in (("prep", "AreMajorServicesPaidonPrep?", "Are Major Services Paid on Prep?"),
                                     ("seat", "-or-Seat?", "-or- Seat?")):
                value = jefferson_value({"jefferson": how}, q.get("value"))
                if value:
                    items.append(dict(q, question=name, value=value, label=label))
        for item in items:
            if item["question"] not in _JEFFERSON_QUESTIONS:
                drop(item, "not on Jefferson's form")
            elif item["question"] not in seen:
                seen.add(item["question"])
                out_q.append(item)

    out_g, seen = [], set()
    for g in grid:
        if g.get("column") == "quads" and not re.fullmatch(r"\d", str(g.get("value") or "").strip()):
            drop(g, "not a quad count")
            continue
        cell = (g["code"], g["column"])
        if cell not in _JEFFERSON_CELLS:
            drop(g, "no such cell on Jefferson's grid")
        elif cell not in seen:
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


def _covered_answers(questions: list, grid: list, blank: tuple = ()) -> tuple[list, list]:
    """
    Yes/No rows Jefferson's form asks that the portal answers through
    coverage: "Is Orthodontics / Endodontic Treatment / Periodontic Treatment
    / Oral Surgery a Covered Benefit?", and the covered column of the D8080
    and D8090 rows. Yes when any of the codes is covered above 0%, No when
    every code the portal states is Not Covered / 0. A carrier's own answer
    is kept. The covered column of the codes in `blank` is left empty.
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
        if state is None or (code, "covered") in have or code in blank:
            continue
        grid.append({"code": code, "column": "covered", "value": "Yes" if state else "No", "level": "plan",
                     "source": f"{code.lower()} coverage", "label": f"{code} covered benefit?"})
    for code, labels in COVERAGE_CELLS.items():
        state = _pct_state(pct.get(code))
        if state is None or (code, "covered") in have or code in blank:
            continue
        item = {"code": code, "column": "covered", "value": "Yes" if state else "No", "level": "plan",
                "source": f"{code.lower()} coverage", "label": f"{code} Coverage"}
        item["form_labels"] = labels + [x for x in _form_labels(item) if x not in labels]
        grid.append(item)
    return questions, grid


def _date_key(date: str) -> tuple[str, str, str]:
    """'07/09/2026' → ('2026', '07', '09'), for newest-first order."""
    return date[6:10], date[0:2], date[3:5]


def _question_row_cells(values: dict, grid: list, questions: list) -> list[dict]:
    """
    The code cells on the question rows (QUESTION_ROW_CELLS), and the PAs
    row's Percentage (PAS_ROW), from the cells the grid already has for those
    codes. A code with no History cell of its own (D4381) is read from the
    `qrow__<code>_hist` form-only reading. Nothing is sent for a code the
    portal did not answer.
    """
    have = {(g["code"], g["column"]): g["value"] for g in grid}
    answered = {g["code"] for g in grid if g["column"] != "history"}
    question_answers = {q["question"]: q.get("value") for q in questions}
    out = []

    def dates_of(code):
        value = have.get((code, "history"))
        if value is None:
            value = _history(values[f"qrow__{code.lower()}_hist"]) if f"qrow__{code.lower()}_hist" in values else None
        return [d.strip() for d in str(value or "").split(",") if re.fullmatch(r"\s*\d{2}/\d{2}/\d{4}\s*", d)]

    for question, column, codes in QUESTION_ROW_CELLS:
        if (question, column) in have or codes[0] not in answered:
            continue
        if column == "history":
            history_codes = codes
            if (question == GRID_QUESTIONS["prophy_perio_share_freq"]
                    and question_answers.get(question) != "Yes"):
                history_codes = codes[:1]
            dates = sorted({d for code in history_codes for d in dates_of(code)},
                           key=_date_key, reverse=True)
            value = ", ".join(dates) if dates else "NH"
        else:
            value = have.get((codes[0], column))
            if value in (None, ""):
                continue
        out.append({"code": question, "column": column, "value": value,
                    "level": "appointment" if column == "history" else "plan",
                    "source": "/".join(codes) + f" {column}", "label": f"{question} · {column}",
                    "form_labels": QUESTION_LABELS.get(question, [])})

    pas = have.get(("D0220", "percentage"))
    if pas not in (None, "") and (PAS_ROW, "percentage") not in have:
        out.append({"code": PAS_ROW, "column": "percentage", "value": pas, "level": "plan",
                    "source": "d0220", "label": "PAs - D0220 and D0230 % ? · Percentage",
                    "form_labels": PAS_ROW_LABELS})
    return out


def _ortho_covered_field(fields: list, questions: list) -> tuple[list, list]:
    """
    ORTHO_COVERED_FIELD is the ORTHO MAXIMUM COVERED dropdown (12/22): it
    gets the carrier's Lifetime / Yearly, by name (its label as a fallback).
    A Yes / No meant for "Is Orthodontics a Covered Benefit?" is never sent
    there; that question keeps its own row. With no Lifetime / Yearly the
    field is left blank.
    """
    out, dropped = [], []
    for f in fields:
        if f["name"] != ORTHO_COVERED_FIELD:
            out.append(f)
        elif f.get("value") in ("Lifetime", "Yearly"):
            out.append(dict(f, label="Ortho Maximum Covered"))
        else:
            dropped.append({"item": f["name"], "value": f.get("value"),
                            "why": "ORTHO MAXIMUM COVERED takes Lifetime / Yearly on Jefferson's form"})
    return out, dropped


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
    # D4346's "NA" is the DD RI rule for a code the website gave no % for;
    # with every lookup failed the website said nothing, so it stays blank
    # (BPO appointment 398369, 12/28: "NA" where the website says 100%).
    out["grid"] = [x for x in out.get("grid") or []
                   if not (x.get("code") == "D4346" and x.get("column") == "percentage"
                           and x.get("value") == "NA")]
    return out
