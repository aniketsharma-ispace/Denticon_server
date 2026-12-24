"""
Plum Dental (Sabrina ClientID 10) — sheet fields for delta_dental_nj.

Generated 12/23/2026 from:
  * the "Plum Dental" tab of the All Clients Excel: which codes, and which of
    them carry Frequency / Age Restriction / History;
  * Plum's own Insurance Plan Breakdown (Mad's PDF of 12/23): the labels, and
    which rows print a Percentage;
  * the top section of Henritze's copy of Smile's 10-carrier layer (the
    latest), read as that copy reads this carrier.
sheet_text.py puts the breakdown's own layout into label / value lines first
(the untitled patient line, the On Plan / Used columns, wrapped cells).

Each row reads only its own code. Fillings, Crowns, Bridges and Dentures print
no code: they read D2160, D2740, D6240 and D5110, as Marquee's same rows do (the
form names three of them so). The PA's row reads D0220, else D0230. Ten rows
are on the breakdown and the form but not in the tab (D0364, D0367, D2991,
D4346, D4355, D4921, D9910, D9932, D9934, D9936). Every confirmative (C) question
is on the sheet for the audit only, but Missing Tooth. `omit_from_audit` rows
are read for the Fill Form and not printed on the breakdown.
"""

from __future__ import annotations


_SPEC: list[dict] = [
    {"key": "patient_name", "label": "Patient Name", "kind": "name", "section": "Patient / Subscriber", "portal": "patient_name"},
    {"key": "patient_dob", "label": "Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "patient_dob", "after": "Patient Name"},
    {"key": "member_id", "label": "Member ID#", "kind": "id", "section": "Patient / Subscriber", "portal": "member_id", "aliases": ["Member ID", "Member Id #", "Subscriber ID", "Member/Subscriber ID"]},
    {"key": "subscriber_name", "label": "Subscriber Name", "kind": "name", "section": "Patient / Subscriber", "portal": "subscriber_name"},
    {"key": "subscriber_dob", "label": "Subscriber Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "subscriber_dob"},
    {"key": "relation_to_subscriber", "label": "PT Relation to Subscriber", "kind": "text", "section": "Patient / Subscriber", "portal": "relationship", "aliases": ["Relation to Subscriber"]},
    {"key": "office_name", "label": "OfficeName", "kind": "text", "section": "Office Information", "portal": None, "omit_from_audit": True, "aliases": ["Office Name"]},
    {"key": "provider_name", "label": "Provider Name", "kind": "name", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "appointment_date", "label": "Appointment Date", "kind": "date", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "ins_name", "label": "Insurance Name", "kind": "carrier", "section": "Insurance", "portal": "ins_name", "aliases": ["Insurance Carrier", "Carrier Name"]},
    {"key": "group_name", "label": "Group Name", "kind": "text", "section": "Insurance", "portal": "group_name", "aliases": ["Employer Group", "Employer Name"]},
    {"key": "group_number", "label": "Group Number", "kind": "id", "section": "Insurance", "portal": "group_number", "aliases": ["Group #", "Group No", "Group Num"]},
    {"key": "insurance_phone", "label": "Insurance Phone", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "eligibility_term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date", "aliases": ["Patient Term Date"]},
    {"key": "eligibility_notes", "label": "Eligibility Notes", "kind": "text", "section": "Insurance", "portal": "elig_notes", "omit_from_audit": True},
    {"key": "ins_address", "label": "Insurance Address", "kind": "address", "section": "Insurance", "portal": "ins_address", "aliases": ["Carrier Address", "Claims Address"]},
    {"key": "payor_id", "label": "Payor ID", "kind": "id", "section": "Insurance", "portal": "payor_id", "aliases": ["Payer ID", "Payor Id", "Payer Id"]},
    {"key": "in_network", "label": "Network", "line_start": True, "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In Network"]},
    {"key": "oon_benefits", "label": "Does plan has OON Benefits?", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["Does Plan has OON Benefits?", "Out of Network Benefits"], "omit_from_audit": True},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Plan Year Start month", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Starting Month of Plan Year"]},
    {"key": "yearly_max", "label": "Yearly Max", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Yearly Maximum"]},
    {"key": "yearly_max_paid", "label": "Used: Yearly Max", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid"},
    {"key": "indiv_ded", "label": "Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded"},
    {"key": "indiv_ded_paid", "label": "Used: Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid"},
    {"key": "family_ded", "label": "Family Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded"},
    {"key": "family_ded_paid", "label": "Used: Family Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid"},
    {"key": "carry_over_max", "label": "Carry Over Max", "kind": "money", "section": "Maximums & Deductibles", "portal": None},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"], "omit_from_audit": True},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag", "omit_from_audit": True},
    {"key": "waiting_period", "label": "Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "after": "Coverage Information", "line_start": True},
    {"key": "cob", "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_max", "label": "Lifetime Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max"},
    {"key": "ortho_max_paid", "label": "Paid to Date", "after": "Lifetime Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used"},
    {"key": "ortho_ded", "label": "Ortho Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded"},
    {"key": "ortho_ded_paid", "label": "Paid to Date", "after": "Ortho Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met"},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "aliases": ["Does_Missing_Tooth_Clause_Apply", "Does Missing tooth Clause apply?", "Missing Tooth Clause"]},
    {"key": "major_paid_on", "label": "Are Major Services Paid on Prep Or Seat", "kind": "text", "section": "Clauses", "portal": None, "aliases": ["Are Major Services Paid on Prep or Seat?"], "plum": "prep_or_seat"},
    {"key": "pre_auth", "label": "PreAuthorize over", "kind": "text", "section": "Insurance", "portal": None, "aliases": ["Pre-Authorize over"]},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": None, "aliases": ["Subscriber Age Limit?"]},
    {"key": "dep_age_limit", "label": "Dependent Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": "_ortho_age", "aliases": ["Dependent Age Limit?"]},
    {"key": "d0140_shares_freq", "label": "Does it share Freq with Routine Exams?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "pre_molars_covered", "label": "PreMolars Covered?", "kind": "yesno", "section": "Clauses", "portal": None, "aliases": ["Pre-Molars Covered?"]},
    {"key": "alternate_benefit_composites", "label": "Online benefits states ‘Alternate Benefit May Apply’ for Composite Fillings", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d2391_downgraded", "label": "Are one surface composite fillings downgraded D2391?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d2392_downgraded", "label": "Are two surface composite fillings downgraded D2392?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d2391_d2392_downgraded", "label": "D2391 is downgraded D2392 will be downgraded as well?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "premolar_composites_downgraded", "label": "Are composites downgraded on premolars?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "molar_composites_downgraded", "label": "Are composites downgraded on molars?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d2740_downgraded", "label": "D2740 Downgraded to D2791 or similar?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "ortho_work_in_progress", "label": "Is Work in Progress Covered", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "ortho_waiting_period", "label": "Waiting Period", "kind": "yesno", "section": "Clauses", "portal": None, "after": "Lifetime Maximum", "line_start": True},
    {"key": "d0272", "label": "D0272 Diagnostic", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0272")},
    {"key": "d0120", "label": "Periodic Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "omit_from_audit": True},
    {"key": "d0150", "label": "Comprehensive Exam D0150", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "omit_from_audit": True},
    {"key": "d0140", "label": "Limited Exam D0140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "omit_from_audit": True},
    {"key": "d0274", "label": "D0274 Bitewings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "aliases": ["Xray_Bitewings"], "omit_from_audit": True},
    {"key": "d0220", "label": "D0220 & D0230 PA's", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220", "D0230"), "aliases": ["PAs - D0220 and D0230 % ?"]},
    {"key": "d0364", "label": "D0364 CT Capture Limited View <1 Jaw", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0364")},
    {"key": "d0367", "label": "D0367 CT Capture Both Jaws", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0367")},
    {"key": "d0210", "label": "D0210 Full Mouth Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "aliases": ["Full-Mouth Xray D0210"]},
    {"key": "d0330", "label": "D0330 Panoramic Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "aliases": ["Panoramic Xray D0330"], "omit_from_audit": True},
    {"key": "d1110", "label": "D1110 Prophylaxis", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "aliases": ["Prophylaxis"], "omit_from_audit": True},
    {"key": "d4346", "label": "D4346 Scaling with gingival inflamation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "aliases": ["D4346 Scaling with gingival inflammation"]},
    {"key": "d4355", "label": "D4355 Full Mouth Debridement", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355")},
    {"key": "d4910", "label": "Perio Maintenance D4910 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "aliases": ["Perio Maintenance D4910"]},
    {"key": "d1206", "label": "D1206 Fluoride", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206"), "aliases": ["Fluoride D1206"], "omit_from_audit": True},
    {"key": "d1351", "label": "D1351 Sealants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "aliases": ["Sealants D1351"]},
    {"key": "d4341", "label": "D4341 Scaling & Root Planning", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "aliases": ["D4341 Scaling & Root Planing", "Scaling Root Planing"]},
    {"key": "d4381", "label": "D4381 Arestin", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "aliases": ["Arestin D4381 %"]},
    {"key": "d4921", "label": "D4921 Gingival Irregation - Per Quad", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4921"), "aliases": ["D4921 Gingival Irrigation - Per Quad"]},
    {"key": "d2991", "label": "D2991 Application of Hydroxyapatite Regeneration", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2991")},
    {"key": "d1354", "label": "D1354 Interim Caries Arresting Medicament SDF", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1354")},
    {"key": "d2160", "label": "Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "line_start": True},
    {"key": "d2740", "label": "Crowns", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "aliases": ["Replacement Frequency:Crown"], "line_start": True},
    {"key": "d2950", "label": "Core Buildup (D2950) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950")},
    {"key": "d2920", "label": "Recement Crown D2920", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2920")},
    {"key": "d6240", "label": "Bridges", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6240"), "line_start": True},
    {"key": "d6057", "label": "Implant Abutment (D6057) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057")},
    {"key": "d6058", "label": "Implant Crown/Bridge (D6058) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058")},
    {"key": "d5110", "label": "Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110"), "line_start": True},
    {"key": "d5511", "label": "D5511 Repair broken complete denture base, mandibular", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5511"), "aliases": ["D5511"], "line_start": True},
    {"key": "d5730", "label": "D5730 Reline complete maxillary denture (chairside)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5730"), "aliases": ["D5730"], "line_start": True},
    {"key": "d9932", "label": "D9932 Cleaning/Inspection of Complete Denture", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9932")},
    {"key": "d9934", "label": "D9934 Cleaning/Inspection of Partial Denture", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9934")},
    {"key": "d9936", "label": "D9936 Cleaning and Inspection of Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9936")},
    {"key": "d9910", "label": "D9910 Gluma/Desensitizer per Visit", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9910")},
    {"key": "d9310", "label": "D9310 Consultation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9310"), "aliases": ["Consultation D9310"]},
    {"key": "d9944", "label": "D9944 Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "aliases": ["Occlusal Guard D9944"]},
    {"key": "d9110", "label": "Palliative D9110 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110")},
    {"key": "d9230", "label": "Analgesia/Nitrous D9230 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230")},
    {"key": "d0140_os", "label": "D0140 Limited oral evaluation - problem focused %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "aliases": ["D0140"], "line_start": True},
    {"key": "d7140", "label": "D7140 Extraction, erupted tooth or exposed root %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "aliases": ["D7140"], "line_start": True},
    {"key": "d7210", "label": "D7210 Extraction, erupted tooh requiring removal of bone and//or sectioninng of tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "aliases": ["D7210"], "line_start": True},
    {"key": "d7240", "label": "D7240 Removal of impacted tooth completely bony", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "aliases": ["D7240"], "line_start": True},
    {"key": "d7250", "label": "D7250 Removal of residual tooth roots %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7250"), "aliases": ["D7250"], "line_start": True},
    {"key": "d7510", "label": "D7510 Incision and drainage of abscess intraoral soft tissue %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7510"), "aliases": ["D7510"], "line_start": True},
    {"key": "d7953", "label": "D7953 Bone replacement graft for ridge preservation per site %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "aliases": ["D7953"], "line_start": True},
    {"key": "d7956", "label": "D7956 Guided Tissue Regeneration – Resorbable", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7956"), "aliases": ["D7956"], "line_start": True},
    {"key": "d7961", "label": "D7961 Frenulectomy also known as frenectomy or frenotomy separate procedure not incidental to another procedure %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7961"), "aliases": ["D7961"], "line_start": True},
    {"key": "d0180", "label": "D0180 Comprehensive periodontal evaluation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0180"), "aliases": ["D0180"], "line_start": True},
    {"key": "d4240", "label": "D4240 Gingival flap procedure, including root planning four or more contiguous teeth per quadrant", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4240"), "aliases": ["D4240"], "line_start": True},
    {"key": "d4249", "label": "D4249 Clinical crown lengthening hard tissue", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4249"), "aliases": ["D4249"], "line_start": True},
    {"key": "d4260", "label": "D4260 Osseous surgery, four or more contiguous teeth or tooth bounded spaces per quadrant", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "aliases": ["D4260"], "line_start": True},
    {"key": "d4266", "label": "D4266 Guided tissue regeneration resorbable barrier, per site %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "aliases": ["D4266"], "line_start": True},
    {"key": "d6010", "label": "D6010 Surgical placement of implant body", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "aliases": ["D6010"], "line_start": True},
    {"key": "d6100", "label": "D6100", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6100"), "omit_from_audit": True},
    {"key": "d6104", "label": "D6104 Bone Graft with Implant Placement", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104"), "aliases": ["D6104"], "line_start": True},
    {"key": "d6106", "label": "D6106 Guided Tissue Regeneration – Resorbable", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6106"), "aliases": ["D6106"], "line_start": True},
    {"key": "d4263", "label": "D4263 Bone Replacement Graft Retained Natural Tooth First Site", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4263"), "aliases": ["D4263"], "line_start": True},
    {"key": "d3310", "label": "D3310 Endodontic therapy, anterior tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "aliases": ["D3310"], "line_start": True},
    {"key": "d3330", "label": "D3330 Endodontic therapy, molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "aliases": ["D3330"], "line_start": True},
    {"key": "d3332", "label": "D3332 Incomplete endodontic therapy; inoperable, un restorable or fractured tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3332"), "aliases": ["D3332"], "line_start": True},
    {"key": "d3346", "label": "D3346 Retreatment of previous root canal therapy anterio", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3346"), "aliases": ["D3346"], "line_start": True},
    {"key": "d3348", "label": "D3348 Retreatment of previous root canal therapy molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3348"), "aliases": ["D3348"], "line_start": True},
    {"key": "ortho_coverage", "label": "Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "after": "Lifetime Maximum", "line_start": True, "form_row": "BOT-CDQ-006"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the "Plum Dental" tab's ticks, and the
# live form's columns for the rows the tab leaves out. Ortho's ages are rows of their own (Orthodontics above).
_FREQUENCY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0330", "D0364", "D0367", "D1110", "D1206", "D1351", "D1354", "D2160", "D2740", "D2920", "D2950", "D2991", "D4341", "D4346", "D4355", "D4910", "D4921", "D5110", "D5511", "D5730", "D6057", "D6058", "D6240", "D9110", "D9310", "D9910", "D9932", "D9934", "D9936", "D9944"}

_AGE_LIMIT_CODES = {"D1206", "D1351", "D1354", "D2991"}

_HISTORY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0330", "D1110", "D1206", "D1351", "D4341", "D4346", "D4355", "D4910", "D9310"}


def _aspect_applies(aspect: str, code: str) -> bool:
    if aspect == "age":
        return code in _AGE_LIMIT_CODES
    if aspect == "hist":
        return code in _HISTORY_CODES
    return code in _FREQUENCY_CODES


def _build_aspect_spec() -> list[dict]:
    out = []
    for field in _SPEC:
        if field["section"] != "Coverage by CDT Code":
            continue
        src = field.get("portal")
        if not (isinstance(src, tuple) and src and src[0] == "code"):
            continue
        if field["key"].endswith("_os"):
            continue             # D0140's Oral Surgery row prints its Percentage only
        codes = src[1:]
        primary = codes[0].upper()
        for suffix, title, kind, portal_field in _BENEFIT_ASPECTS:
            if not _aspect_applies(suffix, primary):
                continue
            source = ("codefield", portal_field) + codes
            label = f'{field["label"]} · {title}'
            # The orthodontic age is the plan's, printed as "Ortho - Age limit".
            if suffix == "age" and primary == "D8080":
                source, label = "_ortho_age", "Ortho - Age limit"
            out.append({
                "key":     f'{field["key"]}__{suffix}',
                "label":   label,
                "kind":    kind,
                "section": _ASPECT_SECTION,
                "portal":  source,
                "derived": True,
                "row_key": field["key"],
                "aspect":  suffix,
                "group":   field["key"],
                "group_label": field["label"],
            })
    return out


_SPEC += _build_aspect_spec()


CORE_FIELD_KEYS = tuple(f["key"] for f in _SPEC if not f.get("derived"))


def core_fields(fields: dict) -> dict:
    """Only the values read from a label of their own."""
    return {k: v for k, v in (fields or {}).items() if k in set(CORE_FIELD_KEYS)}


# Fields that drive a claim's financial outcome, surfaced first in the UI.
_CRITICAL_KEYS = {
    "member_id", "group_number", "payor_id", "patient_dob", "subscriber_dob",
    "yearly_max", "yearly_max_paid", "indiv_ded", "indiv_ded_paid",
    "family_ded", "ortho_max", "ortho_max_paid", "in_network", "eff_date",
    "d0120", "d4341", "d2740",
}
