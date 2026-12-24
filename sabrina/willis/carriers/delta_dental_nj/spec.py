"""
Willis Dentistry (Sabrina ClientID 24) — sheet fields for delta_dental_nj.

Generated 12/15/2026 (tools: the Willis schema) from:
  * Willis's Insurance Plan Breakdown (United Concordia, 12/2026) and its
    live Fill Form (console list 12/15): which codes and which columns. Willis
    has no tab in the All Clients Excel. The top section is laid out as Smile
    Partners' sheet, so those rows are Smile's spec rows for this carrier
    (sabrina/smile_partners/carriers/delta_dental_nj/spec.py), read as Smile reads them.
    `label` is the Benefit Details row as the PDF prints it; the Fill Form
    names each row by its code.
Each row reads only its own code. Every confirmative (C) question is on the
sheet for the audit only: Willis leaves them blank on the form.
"""

from __future__ import annotations


_SPEC: list[dict] = [
    {"key": "patient_name", "label": "Patient Name", "kind": "name", "section": "Patient / Subscriber", "portal": "patient_name"},
    {"key": "patient_dob", "label": "Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "patient_dob", "after": "Patient Name"},
    {"key": "member_id", "label": "Member ID#", "kind": "id", "section": "Patient / Subscriber", "portal": "member_id", "aliases": ["Member ID", "Member Id #", "Subscriber ID", "Member/Subscriber ID"]},
    {"key": "subscriber_name", "label": "Subscriber Name", "kind": "name", "section": "Patient / Subscriber", "portal": "subscriber_name"},
    {"key": "subscriber_dob", "label": "Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "subscriber_dob", "after": "Subscriber Name"},
    {"key": "relation_to_subscriber", "label": "Relation to Subscriber", "kind": "text", "section": "Patient / Subscriber", "portal": "relationship"},
    {"key": "ssn", "label": "SSN#", "kind": "id", "section": "Patient / Subscriber", "portal": None, "omit_from_audit": True},
    {"key": "patient_id", "label": "Patient ID", "kind": "id", "section": "Patient / Subscriber", "portal": None, "omit_from_audit": True},
    {"key": "office_name", "label": "Office Name", "kind": "text", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "provider_name", "label": "Provider Name", "kind": "name", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "preferred_provider_name", "label": "Preferred Provider Name", "kind": "name", "section": "Office Information", "portal": None},
    {"key": "chair_provider_name", "label": "Chair Provider Name", "kind": "name", "section": "Office Information", "portal": None},
    {"key": "provider_speciality", "label": "Provider Speciality", "kind": "text", "section": "Office Information", "portal": None, "aliases": ["Provider Specialty"], "omit_from_audit": True},
    {"key": "appointment_date", "label": "Appointment Date", "kind": "date", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "verification_date", "label": "Verification Date", "kind": "date", "section": "Office Information", "portal": None, "omit_from_audit": True},
    {"key": "ins_name", "label": "Insurance Name", "kind": "carrier", "section": "Insurance", "portal": "ins_name", "aliases": ["Insurance Carrier", "Carrier Name"]},
    {"key": "insurance_plan_name", "label": "Insurance Plan Name", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "group_name", "label": "Group Name", "kind": "text", "section": "Insurance", "portal": "group_name", "aliases": ["Employer Group", "Employer Name"]},
    {"key": "group_number", "label": "Group Number", "kind": "id", "section": "Insurance", "portal": "group_number", "aliases": ["Group #", "Group No", "Group Num"]},
    {"key": "fee_schedule", "label": "Fee Schedule", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "insurance_phone", "label": "Insurance Phone", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "eligibility_term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date", "aliases": ["Patient Term Date"]},
    {"key": "eligibility_notes", "label": "Eligibility Notes", "kind": "text", "section": "Insurance", "portal": "elig_notes", "omit_from_audit": True},
    {"key": "plan_category", "label": "PPO / Indemnity / HMO Plan?", "kind": "text", "section": "Insurance", "portal": "plan_type", "omit_from_audit": True},
    {"key": "ins_address", "label": "Insurance Address", "kind": "address", "section": "Insurance", "portal": "ins_address", "aliases": ["Carrier Address", "Claims Address"]},
    {"key": "payor_id", "label": "Payor ID", "kind": "id", "section": "Insurance", "portal": "payor_id", "aliases": ["Payer ID", "Payor Id", "Payer Id"]},
    {"key": "in_network", "label": "In Network", "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In-Network", "In Network?", "Participating"]},
    {"key": "oon_benefits", "label": "OON Benefits", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["OON Benefit", "Out of Network Benefits", "Out-of-Network Benefits"]},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Starting Month of Plan Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Plan Year Start", "Benefit Year Start"]},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "period", "label": "Period", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "yearly_max", "label": "Yearly Max($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Yearly Maximum", "Annual Maximum", "Yearly Max"]},
    {"key": "yearly_max_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Max($)", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible"]},
    {"key": "family_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination Of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": []},
    {"key": "ortho_max", "label": "Ortho Maximum$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Maximum $"]},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": ["Ortho Deductible", "Orthodontics Deductible Amount"]},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "ins_plan_name", "label": "Insurance Plan Name", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "waiting_applies_to", "label": "Applies To", "kind": "text", "section": "Coverage", "line_start": True, "portal": None},
    {"key": "dep_age_limit", "label": "Ortho - Age limit", "kind": "agelimit", "section": "Orthodontics", "portal": "_dep_age_limit"},
    {"key": "missing_tooth", "label": "Does Missing tooth Clause apply?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does Missing tooth Clause apply?"},
    {"key": "prev_in_max", "label": "Preventative Included in Yearly max?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Preventative Included in Yearly max?"},
    {"key": "crowns_pay_on", "label": "Crowns Pay On", "kind": "text", "section": "Clauses", "portal": None, "form_label": "Crowns Pay On", "line_start": True},
    {"key": "d0120_share_freq", "label": "D0120 : Does share freq with other exams", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D0120 : Does share freq with other exams"},
    {"key": "d0140_share_freq", "label": "D0140 : Does share freq with other exams", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D0140 : Does share freq with other exams"},
    {"key": "d0140_same_day", "label": "D0140 : Allows same day treatment with any other codes?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D0140 : Allows same day treatment with any other codes?"},
    {"key": "d0210_d0330_share", "label": "D0210 and D0330 shares Freq?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D0210 and D0330 shares Freq?"},
    {"key": "d1110_min_age", "label": "D1110 : Min Age", "kind": "agelimit", "section": "Clauses", "portal": None, "form_label": "D1110 : Min Age"},
    {"key": "d1351_teeth", "label": "D1351 : Teeth covered", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D1351 : Teeth covered"},
    {"key": "d2391_downgrade", "label": "D2391 Downgrade", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D2391 Downgrade"},
    {"key": "d2740_downgraded", "label": "Is D2740 Downgraded", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D2740 Downgraded"},
    {"key": "srp_after_perio_maint", "label": "How long could it be billed after perio maintenance ?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "How long could it be billed after perio maintenance ?"},
    {"key": "d4910_share_freq", "label": "D1110 or D4346 share freq with D4910 ?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D1110 or D4346 share freq with D4910 ?"},
    {"key": "d9944_bruxism_only", "label": "D9944 : Only Bruxism", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D9944 : Only Bruxism"},
    {"key": "d0120", "label": "D0120 : Periodic Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "D0120 : Periodic Exam"},
    {"key": "d0140", "label": "D0140 : Limited Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "D0140 : Limited Exam"},
    {"key": "d0150", "label": "D0150 Comprehensive Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "form_label": "D0150 Comprehensive Exam"},
    {"key": "d0210", "label": "D0210 : Full-Mouth Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "D0210 : Full-Mouth Xray"},
    {"key": "d0330", "label": "D0330 : Panoramic Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "D0330 : Panoramic Xray"},
    {"key": "d0220", "label": "D0220 : Pa first", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220"), "form_label": "D0220 : Pa first"},
    {"key": "d0230", "label": "D0230 : PA addn\"I", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0230"), "form_label": "D0230 : PA addn\"I"},
    {"key": "d0274", "label": "D0274 : Xray_Bitewings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "form_label": "D0274 : Xray_Bitewings"},
    {"key": "d1110", "label": "D1110 : Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "D1110 : Prophy"},
    {"key": "d1120", "label": "D1120 : Child prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1120"), "form_label": "D1120 : Child prophy"},
    {"key": "d1208", "label": "D1208 : Fluoride", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208"), "form_label": "D1208 : Fluoride"},
    {"key": "d1351", "label": "D1351: Sealants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "D1351: Sealants"},
    {"key": "d1354", "label": "D1354 SDF", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1354"), "form_label": "D1354 SDF"},
    {"key": "d2391", "label": "D2391 : Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2391"), "form_label": "D2391 : Fillings"},
    {"key": "d2740", "label": "D2740 : Crowns", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_label": "D2740 : Crowns"},
    {"key": "d2950", "label": "D2950 : Build Up", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "D2950 : Build Up"},
    {"key": "d3310", "label": "D3310 : Endo", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "form_label": "D3310 : Endo"},
    {"key": "d4260", "label": "D4260 : Perio", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "D4260 : Perio"},
    {"key": "d4341", "label": "D4341 : Scaling Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "D4341 : Scaling Root Planing"},
    {"key": "d4346", "label": "D4346 : Gingival Scalling", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "D4346 : Gingival Scalling"},
    {"key": "d4355", "label": "D4355 : FMD", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "D4355 : FMD"},
    {"key": "d4381", "label": "D4381 : Arestin", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "D4381 : Arestin"},
    {"key": "d4910", "label": "D4910 : Perio Maintenance", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "D4910 : Perio Maintenance"},
    {"key": "d5110", "label": "D5110 : Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110"), "form_label": "D5110 : Dentures"},
    {"key": "d5130", "label": "D5130 : Imm Denture", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5130"), "form_label": "D5130 : Imm Denture"},
    {"key": "d5520", "label": "D5520", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5520"), "form_label": "D5520", "line_start": True},
    {"key": "d6010", "label": "D6010 : Implant", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "form_label": "D6010 : Implant"},
    {"key": "d6058", "label": "D6058 : Implant Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058"), "form_label": "D6058 : Implant Crown"},
    {"key": "d6059", "label": "D6059 : Implant Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6059"), "form_label": "D6059 : Implant Crown"},
    {"key": "d6245", "label": "D6245 : Pontic Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6245"), "form_label": "D6245 : Pontic Crown"},
    {"key": "d6740", "label": "D6740 : Retainer Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6740"), "form_label": "D6740 : Retainer Crown"},
    {"key": "d7140", "label": "D7140 : Oral Surgery", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140 : Oral Surgery"},
    {"key": "d7210", "label": "D7210 surgical extraction", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "form_label": "D7210 surgical extraction"},
    {"key": "d9110", "label": "D9110 : Adjunct Palliative", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110"), "form_label": "D9110 : Adjunct Palliative"},
    {"key": "d9230", "label": "D9230 : Analgesia/Nitrous", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "D9230 : Analgesia/Nitrous"},
    {"key": "d9310", "label": "D9310 : Consultation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9310"), "form_label": "D9310 : Consultation"},
    {"key": "d9944", "label": "D9944 : Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "D9944 : Occlusal Guard"},
    {"key": "d7953", "label": "Bone Graft D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "Bone Graft D7953"},
    {"key": "d0364", "label": "Cone Beam D0364", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0364"), "form_label": "Cone Beam D0364"},
    {"key": "d0367", "label": "Cone Beam D0367", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0367"), "form_label": "Cone Beam D0367"},
    {"key": "d6057", "label": "Implant Abutment D6057", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057"), "form_label": "Implant Abutment D6057"},
    {"key": "d8080", "label": "D8080 : Ortho", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "D8080 : Ortho"},
    {"key": "ortho_coverage", "label": "Ortho Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Ortho Coverage"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the Willis sheet (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0220", "D0230", "D0274", "D0330", "D0364", "D0367", "D1110", "D1120", "D1208", "D1351", "D1354", "D2391", "D2740", "D2950", "D4341", "D4346", "D4355", "D4381", "D4910", "D5110", "D5130", "D5520", "D6010", "D6057", "D6058", "D6059", "D6245", "D6740", "D7210", "D7953", "D9110", "D9230", "D9310", "D9944"}

_AGE_LIMIT_CODES = {"D0364", "D0367", "D1120", "D1208", "D1351", "D6057", "D7953"}

_HISTORY_CODES = {"D0120", "D0210", "D0274", "D0330", "D1110", "D1351"}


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
        codes = src[1:]
        primary = codes[0].upper()
        for suffix, title, kind, portal_field in _BENEFIT_ASPECTS:
            if not _aspect_applies(suffix, primary):
                continue
            out.append({
                "key":     f'{field["key"]}__{suffix}',
                "label":   f'{field["label"]} · {title}',
                "kind":    kind,
                "section": _ASPECT_SECTION,
                "portal":  ("codefield", portal_field) + codes,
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
