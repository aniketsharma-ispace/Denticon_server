"""
Eastern Dental (Sabrina ClientID 23) — sheet fields for delta_dental_nj.

Generated 12/14/2026 (tools: the Eastern schema) from:
  * the "Eastern Dental" tab of the All Clients Excel (88 rows): which codes
    and which columns (Frequency / Age Restriction / History);
  * Eastern's Insurance Plan Breakdown (Aetna KY DHMO sheet, 11/2026). Its top
    section is laid out as Smile Partners' sheet, so those rows are Smile's
    spec rows for this carrier (sabrina/smile_partners/carriers/delta_dental_nj/spec.py), read
    as Smile reads them. `label` is the Benefit Details row as the PDF prints
    it; the Fill Form names each row by its code, `form_row` the others
    (BOT-CDQ-006 Ortho Coverage).
`eastern`: how a reading becomes Eastern's answer (transforms.py).
Rows with portal None are on the sheet for review; no reader states them.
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
    {"key": "cob", "label": "Coordination Of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits", "COB"]},
    {"key": "ortho_max", "label": "Ortho Lifetime Maximum $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Lifetime Maximum", "Lifetime Maximum $"]},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Ortho Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": []},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "calendar_fiscal", "label": "Calender Year/Fiscal Year", "kind": "text", "section": "Insurance", "aliases": ["Calendar Year/Fiscal Year"], "portal": None},
    {"key": "plan_type", "label": "Plan Type", "kind": "text", "section": "Insurance", "line_start": True, "portal": None},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Coverage", "portal": None},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit", "kind": "agelimit", "section": "Orthodontics", "line_start": True, "portal": None},
    {"key": "dep_age_limit", "label": "Dependent Age Limit", "kind": "agelimit", "section": "Orthodontics", "line_start": True, "portal": "_dep_age_limit"},
    {"key": "premolar_composite_downgrade", "label": "Are composites downgraded on premolars?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are composites downgraded on premolars?"},
    {"key": "posterior_composite_downgrade", "label": "Posterior composites Downgraded to Amalgams", "kind": "yesno", "section": "Clauses", "portal": "posterior_composite_downgrade", "form_label": "Posterior composites Downgraded to Amalgams"},
    {"key": "missing_tooth", "label": "Does_Missing_Tooth_Clause_Apply", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "form_label": "Does_Missing_Tooth_Clause_Apply"},
    {"key": "major_paid_on", "label": "Are Major Services Paid on Prep?", "kind": "text", "section": "Clauses", "portal": "_major_paid_on", "form_label": "Are Major Services Paid on Prep?", "eastern": "prep_or_seat"},
    {"key": "pre_molars_covered", "label": "Pre_Molars_Covered", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Pre_Molars_Covered"},
    {"key": "d0120", "label": "Periodic Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "Periodic Exam D0120"},
    {"key": "d0210", "label": "Full_Mouth_Xray_D0210_D0330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full_Mouth_Xray_D0210_D0330"},
    {"key": "d0220", "label": "PAs D0220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220"), "form_label": "PAs D0220"},
    {"key": "d0274", "label": "Xray_Bitewings D0274", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "form_label": "Xray_Bitewings D0274"},
    {"key": "d0330", "label": "Panoramic_Xray_D0330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "Panoramic_Xray_D0330"},
    {"key": "d0364", "label": "Cone Beam D0364", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0364"), "form_label": "Cone Beam D0364"},
    {"key": "d0365", "label": "D0365", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0365"), "form_label": "D0365", "line_start": True},
    {"key": "d0366", "label": "D0366", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0366"), "form_label": "D0366", "line_start": True},
    {"key": "d0367", "label": "Cone Beam D0367", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0367"), "form_label": "Cone Beam D0367"},
    {"key": "d0368", "label": "D0368", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0368"), "form_label": "D0368", "line_start": True},
    {"key": "d0801", "label": "3D Surface Scan D0801", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0801"), "form_label": "3D Surface Scan D0801"},
    {"key": "d1110", "label": "Prophylaxis D1110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "Prophylaxis D1110"},
    {"key": "d1206", "label": "D1206", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206"), "form_label": "D1206", "line_start": True},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351"},
    {"key": "d1352", "label": "Resin Restoration D1352", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1352"), "form_label": "Resin Restoration D1352"},
    {"key": "d1516", "label": "Space Maintainer D1516", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1516"), "form_label": "Space Maintainer D1516"},
    {"key": "d2331", "label": "Anterior composite fillings D2331", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2331"), "form_label": "Anterior composite fillings D2331"},
    {"key": "d2393", "label": "D2393- Posterior Composite", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2393"), "form_label": "D2393- Posterior Composite", "line_start": True},
    {"key": "d2740", "label": "Crowns D2740", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_label": "Crowns D2740"},
    {"key": "d2950", "label": "Core_Buildup_D2950", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "Core_Buildup_D2950"},
    {"key": "d3221", "label": "D3221", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3221"), "form_label": "D3221", "line_start": True},
    {"key": "d3310", "label": "Endodontics D3310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "form_label": "Endodontics D3310"},
    {"key": "d3330", "label": "Endodontics: Molar D3330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "form_label": "Endodontics: Molar D3330"},
    {"key": "d4260", "label": "Osseous Surgery D4260", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "Osseous Surgery D4260"},
    {"key": "d4266", "label": "D4266", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "form_label": "D4266", "line_start": True},
    {"key": "d4341", "label": "Scaling Root Planing D4341", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling Root Planing D4341"},
    {"key": "d4346", "label": "Full_Mouth_Scaling_After_Oral_Eval_D4346", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "Full_Mouth_Scaling_After_Oral_Eval_D4346"},
    {"key": "d4381", "label": "D4381", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "D4381", "line_start": True},
    {"key": "d4910", "label": "Perio_Maintenance_D4910", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "Perio_Maintenance_D4910"},
    {"key": "d5110", "label": "Dentures D5110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110"), "form_label": "Dentures D5110"},
    {"key": "d5911", "label": "Maxillofacial Prosthetics D5911", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5911"), "form_label": "Maxillofacial Prosthetics D5911"},
    {"key": "d6010", "label": "Implants D6010", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "form_label": "Implants D6010"},
    {"key": "d6057", "label": "Implant Abutment D6057", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057"), "form_label": "Implant Abutment D6057"},
    {"key": "d6058", "label": "Implants Crowns D6058", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058"), "form_label": "Implants Crowns D6058"},
    {"key": "d6104", "label": "D6104", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104"), "form_label": "D6104", "line_start": True},
    {"key": "d7140", "label": "Oral Surgery D7140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "Oral Surgery D7140"},
    {"key": "d7220", "label": "Oral Surgery: Impactions D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "Oral Surgery: Impactions D7220"},
    {"key": "d7953", "label": "Bone Graft D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "Bone Graft D7953"},
    {"key": "ortho_coverage", "label": "Ortho Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "Ortho Coverage", "form_row": "BOT-CDQ-006", "line_start": True},
    {"key": "d8090", "label": "Orthodontics Adult D8090", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8090"), "form_label": "Orthodontics Adult D8090"},
    {"key": "d9110", "label": "Palliative D9110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110"), "form_label": "Palliative D9110"},
    {"key": "d9230", "label": "D9230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "D9230", "line_start": True},
    {"key": "d9239", "label": "Intravenous Sedation D9239", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9239"), "form_label": "Intravenous Sedation D9239"},
    {"key": "d9944", "label": "Occlusal Guard D9944", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "Occlusal Guard D9944"},
    {"key": "d2991", "label": "D2991", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2991"), "form_label": "D2991", "line_start": True},
    {"key": "d4355", "label": "Periodontics Debridement D4355", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Periodontics Debridement D4355"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the "Eastern Dental" tab (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0210", "D0220", "D0274", "D0330", "D0364", "D0365", "D0366", "D0367", "D0368", "D0801", "D1110", "D1206", "D1351", "D1352", "D1516", "D2331", "D2393", "D2740", "D2950", "D2991", "D4341", "D4346", "D4355", "D4381", "D4910", "D5110", "D5911", "D6010", "D6057", "D6058", "D6104", "D9110", "D9230", "D9239", "D9944"}

_AGE_LIMIT_CODES = {"D1206", "D1351", "D1352"}

_HISTORY_CODES = {"D0120", "D0210", "D0274", "D0330", "D1110", "D1351", "D2950", "D4341", "D4355", "D4910"}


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
