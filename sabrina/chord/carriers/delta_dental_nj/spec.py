"""
Chord SDP (Sabrina ClientID 20) — sheet fields for delta_dental_nj.

Generated 12/21/2026 (tools: the Chord schema) from:
  * the "Chord Dental" tab of the All Clients Excel: which codes and which
    columns (Frequency / Age Restriction / History);
  * Chord's Insurance Plan Breakdown (Delta Dental PA, 12/2026). Its top
    section is laid out as Smile Partners' sheet, so those rows are Smile's
    spec rows for this carrier (sabrina/smile_partners/carriers/delta_dental_nj/spec.py), read
    as Smile reads them. `label` is the Benefit Details row as the PDF prints it.
Each row reads only its own code. A row that names a range or several codes
(PA's, composites, Cast Post Core, Pulpotomy, Pulp RCT, Frenectomy, Sedation),
or no code (Diagnostic, the sealant molar ages), has portal None: it is on the
sheet for review and stays blank on the form. Every confirmative (C) question
is on the sheet for the audit only: Chord leaves them blank on the form.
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
    {"key": "in_network", "label": "In Network", "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In-Network", "In Network?", "IN OR OON", "Participating"]},
    {"key": "oon_benefits", "label": "OON Benefits", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["Does Plan has OON Benefits?", "Out of Network Benefits"]},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Starting Month of Plan Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Starting Month of Plan", "Plan Year Start"]},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "period", "label": "Period", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "yearly_max", "label": "Yearly Maximum", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Yearly Max($)", "Annual Maximum", "Yearly Max"]},
    {"key": "yearly_max_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Max($)", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible($)"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible($)"]},
    {"key": "family_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination Of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_max", "label": "Ortho Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": []},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": []},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "ins_plan_name", "label": "Insurance Plan Name", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "calendar_fiscal", "label": "Calendar Year/Fiscal Year", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "missing_tooth", "label": "Does Missing tooth Clause apply?", "kind": "yesno", "section": "Plan Provisions", "portal": None},
    {"key": "waiting_applies_to", "label": "Applies To", "kind": "text", "section": "Plan Provisions", "portal": None},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Plan Provisions", "portal": None},
    {"key": "d1516_teeth", "label": "On which Teeth (Premolars or Molars)?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "On which Teeth (Premolars or Molars)?"},
    {"key": "post_comp_downgrade", "label": "Are Post Comps Downgraded to Amalgam?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are Post Comps Downgraded to Amalgam?"},
    {"key": "diagnostic", "label": "Diagnostic", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Diagnostic", "line_start": True},
    {"key": "d0120", "label": "Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "Exam", "line_start": True},
    {"key": "d0210", "label": "Full-Mouth Xray D0210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full-Mouth Xray D0210"},
    {"key": "pa", "label": "PA's (D0220, D0240)", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "PA's (D0220, D0240)"},
    {"key": "d0272", "label": "Xray Bitewings D0272", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0272"), "form_label": "Xray Bitewings D0272", "aliases": ["Xray_Bitewings D0272"]},
    {"key": "d0330", "label": "Panoramic Xray D0330:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "Panoramic Xray D0330:"},
    {"key": "d0603", "label": "CRA D0603", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0603"), "form_label": "CRA D0603"},
    {"key": "d1110", "label": "Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "Prophy", "line_start": True},
    {"key": "d1206", "label": "Fluoride D1206", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206"), "form_label": "Fluoride D1206"},
    {"key": "d1208", "label": "Fluoride D1208", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208"), "form_label": "Fluoride D1208"},
    {"key": "d1330", "label": "OHI D1330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1330"), "form_label": "OHI D1330"},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351", "line_start": True},
    {"key": "d1351_first", "label": "Sealants D1351 1st molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Sealants D1351 1st molar"},
    {"key": "d1351_second", "label": "Sealants D1351 2nd molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Sealants D1351 2nd molar"},
    {"key": "d1354", "label": "Interim Caries D1354 Freq", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1354"), "form_label": "Interim Caries D1354 Freq"},
    {"key": "d1516", "label": "D1516", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1516"), "form_label": "D1516", "line_start": True},
    {"key": "d1575", "label": "Distal Shoe SM D1575", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1575"), "form_label": "Distal Shoe SM D1575"},
    {"key": "d2160", "label": "Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "form_label": "Fillings", "line_start": True},
    {"key": "d2330", "label": "Anterior composite fillings (D2330-2335)", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Anterior composite fillings (D2330-2335)"},
    {"key": "d2391", "label": "Posterior Composite Fillings (D2391-D2394) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Posterior Composite Fillings (D2391-D2394) %"},
    {"key": "d2991", "label": "D2991", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2991"), "form_label": "D2991", "line_start": True},
    {"key": "crown_freq", "label": "Replacement Frequency:Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_label": "Replacement Frequency:Crown"},
    {"key": "d2929", "label": "Prefabricated Porcelain/ceramic crown- primary tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2929"), "form_label": "Prefabricated Porcelain/ceramic crown- primary tooth", "aliases": ["Prefabricated Porcelain/ceramic crown- primary tooth (D2929)"]},
    {"key": "d2930", "label": "D2930 (Pedo Crowns)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2930"), "form_label": "D2930 (Pedo Crowns)"},
    {"key": "d2933", "label": "D2933", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2933"), "form_label": "D2933", "line_start": True},
    {"key": "d2934", "label": "Prefab Esthetic Coated Stainless Steel Crown (D2934)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2934"), "form_label": "Prefab Esthetic Coated Stainless Steel Crown (D2934)"},
    {"key": "d2952", "label": "Cast Post Core (D2952-2954) CPDO ONLY", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Cast Post Core (D2952-2954) CPDO ONLY"},
    {"key": "d3220", "label": "Pulpotomy (D3220-D3240) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Pulpotomy (D3220-D3240) %"},
    {"key": "d3310", "label": "Pulp RCT Permanent (D3310-D3330) CPDO ONLY", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Pulp RCT Permanent (D3310-D3330) CPDO ONLY"},
    {"key": "d4341", "label": "Scaling & Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling & Root Planing", "line_start": True},
    {"key": "d4355", "label": "Full Mouth Debridement (D4355)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Full Mouth Debridement (D4355)"},
    {"key": "d7140", "label": "D7140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140", "line_start": True},
    {"key": "d7210", "label": "D7210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "form_label": "D7210", "line_start": True},
    {"key": "d7220", "label": "D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "D7220", "line_start": True},
    {"key": "d7240", "label": "D7240", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "form_label": "D7240", "line_start": True},
    {"key": "d7961", "label": "Frenectomry (D7961-D7962)", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Frenectomry (D7961-D7962)", "aliases": ["Frenectomy (D7961-D7962)"]},
    {"key": "d9110", "label": "Palliative Visit (D9110)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110"), "form_label": "Palliative Visit (D9110)"},
    {"key": "d9230", "label": "D9230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "D9230", "line_start": True},
    {"key": "sedation", "label": "Sedation(D9244-D9247)", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Sedation(D9244-D9247)", "aliases": ["Sedation (D9244-D9247)"]},
    {"key": "d9420", "label": "OR Fee D9420", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9420"), "form_label": "OR Fee D9420"},
    {"key": "d9612", "label": "Therapeutic Inj D9612", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9612"), "form_label": "Therapeutic Inj D9612"},
    {"key": "d9920", "label": "Behavior Management (D9920)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9920"), "form_label": "Behavior Management (D9920)"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the Chord sheet (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0210", "D0272", "D0330", "D0603", "D1110", "D1206", "D1208", "D1330", "D1351", "D1354", "D1516", "D1575", "D2160", "D2740", "D2930", "D2933", "D4341", "D9230", "D9420", "D9612", "D9920"}

_AGE_LIMIT_CODES = {"D1206", "D1208", "D1516", "D4341"}

_HISTORY_CODES = {"D0120", "D0210", "D0272", "D0330", "D1110", "D1206", "D1351", "D4341"}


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
