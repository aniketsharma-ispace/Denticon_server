"""
Park Place Dental (Sabrina ClientID 27) — sheet fields for delta_dental_nj.

Generated 12/21/2026 from:
  * Park Place's Insurance Plan Breakdown (United Concordia, 12/2026): every
    row and its label as the PDF prints it. Its top section is laid out as
    Smile Partners' sheet, so those rows read as Smile's copy of this carrier
    reads them (via sabrina/chord, the latest copy of that layer);
  * the "Park Dental" tab of the All Clients Excel: which codes carry
    Frequency / Age Restriction / History. Coverage % is on every row.
Each row reads only its own code. D7961_D7962 names two codes, so it has portal
None: on the sheet for review, never filled. The Yes/No questions (share
frequency, Crowns Pay On, downgraded to Amalgam)
are on the sheet for the audit; the Fill Form leaves them blank. It fills Missing
Tooth (Mad 12/21: every client, every carrier, where the site states it) and
Preventative Included in Yearly Max (Mad 12/21), where the reader states them.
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
    {"key": "yearly_max", "label": "Yearly Max($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Annual Maximum", "Yearly Max", "Yearly Maximum"]},
    {"key": "yearly_max_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Max($)", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible"]},
    {"key": "family_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination Of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_max", "label": "Ortho Maximum$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Maximum"]},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": ["Orthodontics Deductible Amount"]},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "aliases": ["Does Missing tooth Clause apply?", "Missing Tooth Clause"]},
    {"key": "prev_in_max", "label": "Preventative Included in Yearly Max?", "kind": "yesno", "section": "Clauses", "portal": "_prev_in_max", "aliases": ["Preventive Included in Yearly Max", "Preventative Included in Yearly Max"]},
    {"key": "major_paid_on", "label": "Crowns Pay On", "kind": "text", "section": "Clauses", "portal": None, "aliases": ["Are Major Services Paid on Prep or Seat date?"], "park": "prep_or_seat"},
    {"key": "posterior_composite_downgrade", "label": "D2391 Composite Fillings downgraded to Amalgam", "kind": "yesno", "section": "Clauses", "portal": "posterior_composite_downgrade", "aliases": ["Are Posterior Composites Downgraded to Amalgam", "Posterior Composites Downgraded To Amalgam", "Are Posterior Composites Downgraded To Amalgam?"]},
    {"key": "prophy_perio_share_freq", "label": "D4910 Shares frequency with Prophy?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d4346_share_freq", "label": "D4346 Gingival Therapy - Share Freq?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d4355_share_freq", "label": "D4355 Debridement Share Freq", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d9110_share_freq", "label": "D9110 share freq with / other exams?", "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d0120", "label": "D0120 Periodic Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "aliases": ["Periodic Exam D0120"]},
    {"key": "d0140", "label": "D0140 Limited Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140")},
    {"key": "d0150", "label": "D0150 Comprehensive Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "aliases": ["D0150 Diagnostic Exam"]},
    {"key": "d0220", "label": "D0220 PAs", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220"), "aliases": ["D0220 Pas", "D0220 Pa first"]},
    {"key": "d0210", "label": "D0210 Full-Mouth Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "aliases": ["D0210 FMX"]},
    {"key": "d0330", "label": "D0330 Panoramic Xray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "aliases": ["D0330 Pano"]},
    {"key": "d0274", "label": "D0274 Xray_Bitewings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "aliases": ["D0274 Bitewings"]},
    {"key": "d0364", "label": "D0364 Cone beam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0364"), "aliases": ["D0364"]},
    {"key": "d1110", "label": "D1110 Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "aliases": ["D1110 Adult Prophy"]},
    {"key": "d1208", "label": "D1208 Fluoride", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208")},
    {"key": "d1351", "label": "D1351 Sealants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351")},
    {"key": "d1510", "label": "D1510 Space Maintainer", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1510")},
    {"key": "d2331", "label": "D2331 Resin Composite Two Surfaces Anterior", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2331"), "aliases": ["D2331"]},
    {"key": "d2391", "label": "D2391 Composite Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2391")},
    {"key": "d2740", "label": "D2740 Crowns", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740")},
    {"key": "d5110", "label": "D5110 Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110")},
    {"key": "d2950", "label": "D2950 Core Build Up", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "aliases": ["D2950 Core Buildups"]},
    {"key": "d3310", "label": "D3310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "aliases": ["D3310 Endo", "D3310 Endodontics"]},
    {"key": "d3330", "label": "D3330 Endo Molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "aliases": ["D3330"]},
    {"key": "d4260", "label": "D4260 Perio", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "aliases": ["D4260 Osseous Surgery"]},
    {"key": "d4266", "label": "D4266 Guided tissue regeneration", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "aliases": ["D4266"]},
    {"key": "d4341", "label": "D4341 Scaling Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341")},
    {"key": "d4346", "label": "D4346 Gingival Therapy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "aliases": ["D4346 Gingival Inflammation"]},
    {"key": "d4355", "label": "D4355 Debridement", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "aliases": ["D4355 Full Mouth Debridement"]},
    {"key": "d4381", "label": "D4381 Arestin", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381")},
    {"key": "d4910", "label": "D4910 Perio Maintenance", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910")},
    {"key": "d5510", "label": "D5510 Prosthodontics Repair/Reline", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5510"), "aliases": ["D5510"]},
    {"key": "d5911", "label": "D5911 Maxillofacial Prosthetics", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5911"), "aliases": ["D5911"]},
    {"key": "d6010", "label": "D6010 Implants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010")},
    {"key": "d6058", "label": "D6058 Abutment-supported porcelain/ceramic crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058"), "aliases": ["D6058"]},
    {"key": "d6190", "label": "D6190 Surgical Implants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6190"), "aliases": ["D6190"]},
    {"key": "d7140", "label": "D7140_Ora_Surgery", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "aliases": ["D7140 Oral Surgery", "D7140 Simple Ext"]},
    {"key": "d7220", "label": "D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220")},
    {"key": "d7230", "label": "D7230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230")},
    {"key": "d7240", "label": "D7240", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240")},
    {"key": "d7280", "label": "D7280", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7280")},
    {"key": "d7283", "label": "D7283", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7283")},
    {"key": "d7310", "label": "D7310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7310")},
    {"key": "d7950", "label": "D7950", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7950")},
    {"key": "d7952", "label": "D7952", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7952")},
    {"key": "d7953", "label": "D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953")},
    {"key": "d7961_d7962", "label": "D7961_D7962", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "aliases": ["D7961/D7962"]},
    {"key": "d7971", "label": "D7971", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7971")},
    {"key": "d9110", "label": "D9110 Adjunct Palliative Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110"), "aliases": ["D9110 Palliative Exam"]},
    {"key": "d9222", "label": "D9222 Deep sedation/General Anesthesia", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9222"), "aliases": ["D9222"]},
    {"key": "d9944", "label": "D9944 Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944")},
    {"key": "ortho_coverage", "label": "Ortho Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "aliases": ["Orthodontic Coverage", "Ortho %"]},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# ticks of the "Park Dental" tab. Coverage % is on every row. D8080 is Ortho
# Coverage: its Age Limit is the plan's orthodontic age ("Ortho - Age limit").
_FREQUENCY_CODES = {'D0120', 'D0140', 'D0150', 'D0210', 'D0220', 'D0274', 'D0330', 'D0364', 'D1110', 'D1208', 'D1351', 'D1510', 'D2331', 'D2391', 'D2740', 'D2950', 'D4341', 'D4346', 'D4355', 'D4381', 'D4910', 'D5110', 'D5510', 'D6010', 'D6058', 'D6190', 'D7140', 'D7220', 'D7230', 'D7240', 'D7280', 'D7283', 'D7310', 'D7950', 'D7952', 'D7953', 'D7971', 'D9110', 'D9222', 'D9944'}

_AGE_LIMIT_CODES = {'D1208', 'D1351', 'D8080'}

_HISTORY_CODES = {'D0120', 'D0140', 'D0150', 'D0210', 'D0274', 'D0330', 'D1208', 'D4341'}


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
