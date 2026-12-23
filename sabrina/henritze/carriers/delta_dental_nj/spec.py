"""
Henritze Dental Group (Sabrina ClientID 21) — sheet fields for delta_dental_nj.

Generated 12/22/2026 from:
  * the "Henritze Dental" tab of the All Clients Excel: which codes, and which
    of them carry Frequency / Age Restriction / History. Coverage % is on
    every row; and the live form's D2160 row (console list 12/22);
  * the top section of Dentologie's copy of Smile's 10-carrier layer (the
    latest), with Park Place's family deductible rows, read as that copy reads
    this carrier.
  * The labels are the ones Henritze's own Insurance Plan Breakdown prints
    (Mad's PDF of 12/23), with the Excel's and Eastern's wording for the same
    rows as aliases. In Network is read after Payor ID, because the Insurance
    Name itself can end in "In Network" ("Premier In Network").
Each row reads only its own code. Every confirmative (C) question is on the
sheet for the audit only; the Fill Form leaves them blank, but Missing Tooth
(Mad 12/21: every client, every carrier, where the site states it).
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
    {"key": "in_network", "label": "In Network", "after": "Payor ID", "line_start": True, "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In-Network", "In Network?", "IN OR OON", "Participating"]},
    {"key": "oon_benefits", "label": "Does plan has OON Benefits?", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["Does Plan has OON Benefits?", "Out of Network Benefits"]},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Starting Month of Plan Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Starting Month of Plan", "Plan Year Start"]},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "period", "label": "Period", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "yearly_max", "label": "Yearly Maximum", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Annual Maximum", "Yearly Max", "Yearly Maximum"]},
    {"key": "yearly_max_paid", "label": "Paid to Date", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Maximum", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible($)"]},
    {"key": "family_ded_paid", "label": "Paid to Date", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible", "aliases": ["Paid to Date($)", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_max", "label": "Lifetime Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Lifetime Maximum $", "Ortho Maximum"]},
    {"key": "ortho_max_paid", "label": "Paid to Date", "after": "Ortho Lifetime Maximum $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": ["Ortho Deductible Amount", "Orthodontics Deductible Amount"]},
    {"key": "ortho_ded_paid", "label": "Paid to Date", "after": "Ortho Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "aliases": ["Does_Missing_Tooth_Clause_Apply", "Does Missing tooth Clause apply?", "Missing Tooth Clause"]},
    {"key": "major_paid_on", "label": "Are major paid at prep or seat date?", "kind": "text", "section": "Clauses", "portal": None, "aliases": ["Are Major Services Paid on Prep?", "Are Major Services Paid on Prep or Seat date?"], "henritze": "prep_or_seat"},
    {"key": "pre_molars_covered", "label": "Pre-Molars Covered?", "kind": "yesno", "section": "Clauses", "portal": None, "aliases": ["Pre_Molars_Covered"]},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "calendar_fiscal", "label": "Calendar Year/Fiscal Year", "kind": "text", "section": "Insurance", "aliases": ["Calender Year/Fiscal Year", "Calendar/Fiscal Year"], "portal": None},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": None, "aliases": ["Subscriber Age Limit?"]},
    {"key": "dep_age_limit", "label": "Dependent Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": "_ortho_age", "aliases": ["Dependent Age Limit?"]},
    {"key": "d0120", "label": "Periodic Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120")},
    {"key": "d0210", "label": "Full-Mouth Xray D0210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "aliases": ["Full_Mouth_Xray_D0210_D0330", "Full_Mouth_Xray_D0210"]},
    {"key": "d0220", "label": "PAs D0220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220")},
    {"key": "d0274", "label": "Xray Bitewings D0274", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "aliases": ["Xray_Bitewings D0274"]},
    {"key": "d0330", "label": "Panoramic Xray D0330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "aliases": ["Panoramic_Xray_D0330"]},
    {"key": "d0364", "label": "Cone Beam D0364", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0364")},
    {"key": "d0367", "label": "Cone Beam D0367", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0367")},
    {"key": "d0801", "label": "3D Surface Scan D0801", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0801")},
    {"key": "d1110", "label": "Prophylaxis D1110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110")},
    {"key": "d1206", "label": "D1206 - Topical Application Of Fluoride Varnish", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206"), "aliases": ["D1206"]},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351")},
    {"key": "d1352", "label": "Resin Restoration D1352", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1352")},
    {"key": "d1516", "label": "Space Maintainer D1516", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1516")},
    {"key": "d2331", "label": "Anterior composite fillings D2331", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2331")},
    {"key": "d2740", "label": "Crowns D2740", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740")},
    {"key": "d2950", "label": "Core Buildup (D2950) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "aliases": ["Core_Buildup_D2950", "Core Buildup (D2950)"]},
    {"key": "d3221", "label": "D3221", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3221")},
    {"key": "d3310", "label": "Endodontics D3310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310")},
    {"key": "d3330", "label": "Endodontics: Molar D3330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330")},
    {"key": "d3348", "label": "D3348", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3348")},
    {"key": "d3425", "label": "D3425", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3425")},
    {"key": "d4260", "label": "Osseous Surgery D4260", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260")},
    {"key": "d4266", "label": "D4266", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266")},
    {"key": "d4341", "label": "Scaling Root Planing D4341", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341")},
    {"key": "d4346", "label": "Scaling in presence of Gingival Inflammation D4346 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "aliases": ["Full_Mouth_Scaling_After_Oral_Eval_D4346"]},
    {"key": "d4381", "label": "Arestin D4381 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "aliases": ["D4381"]},
    {"key": "d4910", "label": "Perio Maintenance D4910 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "aliases": ["Perio_Maintenance_D4910", "Perio Maintenance D4910"]},
    {"key": "d5110", "label": "Dentures D5110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110")},
    {"key": "d5911", "label": "Maxillofacial Prosthetics D5911", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5911")},
    {"key": "d6010", "label": "Implants D6010", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010")},
    {"key": "d6057", "label": "Implant Abutment D6057", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057")},
    {"key": "d6058", "label": "Implants Crowns D6058", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058")},
    {"key": "d6104", "label": "D6104", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104")},
    {"key": "d7140", "label": "Oral Surgery D7140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140")},
    {"key": "d7220", "label": "Oral Surgery: Impactions D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220")},
    {"key": "d7953", "label": "Bone Graft D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953")},
    {"key": "d2160", "label": "D2160_Amalgam_Three_Surfaces", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "aliases": ["D2160 Amalgam Three Surfaces"]},
    {"key": "ortho_coverage", "label": "Ortho Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_row": "BOT-CDQ-006"},
    {"key": "d8090", "label": "Orthodontics Adult D8090", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8090")},
    {"key": "d9110", "label": "Palliative D9110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110")},
    {"key": "d9230", "label": "Analgesia/Nitrous D9230 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "aliases": ["D9230"]},
    {"key": "d9239", "label": "Intravenous Sedation D9239", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9239")},
    {"key": "d9944", "label": "Occlusal Guard D9944", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944")},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the "Henritze Dental" tab's ticks (and
# D2160, a row of the live form). Coverage %
# is on every row. Ortho's ages are rows of their own (Orthodontics above).
_FREQUENCY_CODES = {"D2160", "D0120", "D0210", "D0220", "D0274", "D0330", "D0364", "D0367", "D0801", "D1110", "D1206", "D1351", "D1352", "D1516", "D2331", "D2740", "D2950", "D4341", "D4346", "D4381", "D4910", "D5110", "D5911", "D6010", "D6057", "D6058", "D6104", "D9110", "D9230", "D9239", "D9944"}

_AGE_LIMIT_CODES = {"D1206", "D1351", "D1352"}

_HISTORY_CODES = {"D0120", "D0210", "D0274", "D0330", "D1110", "D1206", "D1351", "D2950", "D4341", "D4910"}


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
