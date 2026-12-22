"""
Dentologie (Sabrina ClientID 18) — sheet fields for delta_dental_nj.

Generated 12/21/2026 from:
  * the "Dentologie" tab of the All Clients Excel and the live Fill Form
    (console list of 12/21, five tabs): which codes, and which of them carry
    Frequency / Age Restriction / History. Coverage % is on every row;
  * the top section of Park Place's copy of Smile's 10-carrier layer (the
    latest, with the Aetna "does not apply" Missing Tooth fix), read as that
    copy reads this carrier.
  * Dentologie's Insurance Plan Breakdown (MetLife, 12/2026): every label as
    the PDF prints it (the audit matches the sheet by them).
Each row reads only its own code. Rows that name several codes (the D2391-D2394
downgrades, the D0220 and D0230 PA's, D4910 combined with D1110) or none have portal None: on the sheet
for review, never filled. Every confirmative (C) question is on the sheet for
the audit only; the Fill Form leaves them blank, but Missing Tooth (Mad 12/21:
every client, every carrier, where the site states it).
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
    {"key": "oon_benefits", "label": "Does plan has OON Benefits?", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["Does Plan has OON Benefits?", "Out of Network Benefits"]},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Starting Month of Plan Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Starting Month of Plan", "Plan Year Start"]},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "period", "label": "Period", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "yearly_max", "label": "Yearly Maximum", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Annual Maximum", "Yearly Max", "Yearly Maximum"]},
    {"key": "yearly_max_paid", "label": "Paid to Date", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Maximum", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_max", "label": "Lifetime Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Maximum"]},
    {"key": "ortho_max_paid", "label": "Ortho Used Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": ["Orthodontics Deductible Amount"]},
    {"key": "ortho_ded_paid", "label": "Ortho Ded Met Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_payment_timing", "label": "Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "aliases": ["Does Missing tooth Clause apply?", "Missing Tooth Clause"]},
    {"key": "major_paid_on", "label": "Are major paid at prep or seat date?", "kind": "text", "section": "Clauses", "portal": None, "aliases": ["Are Major Services Paid on Prep or Seat date?"], "park": "prep_or_seat"},
    {"key": "pre_molars_covered", "label": 'Pre-Molars Covered?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d9945_bruxism_only", "label": 'Is this for Bruxism Only?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d2740_downgrade", "label": 'Is D2740 Downgraded? and to what code?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "endo_covered", "label": 'Is Endodontic Treatment a Covered Benefit?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "perio_covered", "label": 'Is Periodontic Treatment a Covered Benefit?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "oral_surgery_covered", "label": 'Is Oral Surgery a Covered Benefit?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "medical_eob_oral_surgery", "label": 'Is a Medical EOB Required to Process Oral Surgery Claims', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "ortho_covered", "label": 'Is Orthodontics A Covered Benefit?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "d8090_covered", "label": 'Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?', "kind": "yesno", "section": "Clauses", "portal": None},
    {"key": "student_age_limit", "label": 'Full Time Student Age Limit', "kind": "agelimit", "section": "Orthodontics", "portal": None, "aliases": ['Full Time Student Required (If yes, specify Age Up to)']},
    {"key": "subscriber_age_limit", "label": 'Subscriber Age Limit', "kind": "agelimit", "section": "Orthodontics", "portal": None, "aliases": ['Subscriber Age Limit?']},
    {"key": "dep_age_limit", "label": 'Dependent Age Limit', "kind": "agelimit", "section": "Orthodontics", "portal": "_ortho_age", "aliases": ['Dependent Age Limit?']},
    {"key": "d0120", "label": 'Periodic Exam D0120', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0120')},
    {"key": "d0140", "label": 'Limited Exam D0140', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0140')},
    {"key": "d0150", "label": 'Comprehensive Exam D0150', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0150'), "aliases": ['D0150 Exams']},
    {"key": "d0180", "label": 'D0180', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0180'), "aliases": ['D0180 Comprehensive periodontal evaluation']},
    {"key": "d0210", "label": 'Full-Mouth Xray D0210', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0210'), "aliases": ['D0210 Full Mouth Xray']},
    {"key": "d0220", "label": 'Diagnostic (D0220)%', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0220'), "aliases": ['Diagnostic %', 'Diagnostic (D0220)']},
    {"key": "d0274", "label": 'Xray_Bitewings', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0274'), "aliases": ['D0274 Bitewings', 'Xray_Bitewings D0274']},
    {"key": "d0330", "label": 'Panoramic Xray D0330:', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D0330'), "aliases": ['D0330 Panoramic Xray']},
    {"key": "d1110", "label": 'Prophylaxis', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D1110'), "aliases": ['D1110 Prophylaxis']},
    {"key": "d1208", "label": 'Fluoride D1208', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D1208'), "aliases": ['D1208 Fluoride']},
    {"key": "d1351", "label": 'Sealants D1351', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D1351'), "aliases": ['D1351 Sealants']},
    {"key": "d1510", "label": 'D1510 space maintainer fixed unilateral', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D1510'), "aliases": ['D1510 Space Maintainer Fixed Unilateral']},
    {"key": "d2391", "label": 'Fillings (D2391)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D2391'), "aliases": ['Fillings']},
    {"key": "d2740", "label": 'replacment Frequency: Crown( D2740)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D2740'), "aliases": ['D2740 Crowns', 'Replacment Frequency: Crown(D2740)']},
    {"key": "d2950", "label": 'Core Buildup (D2950) %', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D2950'), "aliases": ['Core Buildup (D2950)']},
    {"key": "d2961", "label": 'D2961', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D2961'), "aliases": ['D2961-Labial veneer (resin Laminate)']},
    {"key": "d3110", "label": 'D3110', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D3110'), "aliases": ['D3110-pulp cap-direct']},
    {"key": "d3120", "label": 'D3120', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D3120'), "aliases": ['D3120-pulp cap-indirect']},
    {"key": "d3220", "label": 'D3220', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D3220'), "aliases": ['D3220-therapeutic pulpotomy']},
    {"key": "d3320", "label": 'D3320', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D3320'), "aliases": ['D3320 Endodontic therapy, bicuspid tooth']},
    {"key": "d3330", "label": 'D3330', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D3330'), "aliases": ['D3330 Endodontic therapy, molar']},
    {"key": "d4260", "label": 'D4260', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4260'), "aliases": ['D4260 Guided tissue regeneration']},
    {"key": "d4266", "label": 'D4266', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4266'), "aliases": ['D4266-Guided tissue regeneration']},
    {"key": "d4267", "label": 'D4267', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4267'), "aliases": ['D4267-Guided tissue regeneration-nonresorbable barrier']},
    {"key": "d4277", "label": 'D4277', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4277'), "aliases": ['D4277-free soft tissue graft procedure']},
    {"key": "d4341", "label": 'DD4341 Scaling & Root Planning', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4341'), "aliases": ['D4341 Scaling & Root Planning', 'Scaling Root Planing']},
    {"key": "d4346", "label": 'Scaling in presence of Gingival Inflammation D4346 %', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4346'), "aliases": ['D4346 Full Mouth Scaling after Oral Eval']},
    {"key": "d4355", "label": 'Full mouth debridement D4355', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4355')},
    {"key": "d4381", "label": 'D4381 Arestine', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4381'), "aliases": ['D4381 Arestin']},
    {"key": "d4910", "label": 'Perio Maintenance D4910 %', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D4910'), "aliases": ['Perio Maintenance D4910']},
    {"key": "d5110", "label": 'Dentures(D5110)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D5110'), "aliases": ['Dentures']},
    {"key": "d5120", "label": 'Partials(D5120)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D5120'), "aliases": ['Partials']},
    {"key": "d5511", "label": 'D5511 %', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D5511'), "aliases": ['D5511-repair broken complete denture base']},
    {"key": "d5810", "label": 'D5810', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D5810'), "aliases": ['D5810-interim complete denture']},
    {"key": "d5925", "label": 'D5925', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D5925'), "aliases": ['D5925-facial augmentation implant prosthesis']},
    {"key": "d6010", "label": 'D6010', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D6010'), "aliases": ['D6010-surgical placement of implant body']},
    {"key": "d6057", "label": 'D6057 (Abutment)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D6057')},
    {"key": "d6058", "label": 'D6058 Porcelain Implant Crown', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D6058'), "aliases": ['Implant Crown/Bridge (D6058) %']},
    {"key": "d6250", "label": 'Bridges (D6250)', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D6250'), "aliases": ['Bridges']},
    {"key": "d6740", "label": 'D6740', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D6740'), "aliases": ['D6740-retainer crown-porcelain /ceramic']},
    {"key": "d7140", "label": 'D7140', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7140'), "aliases": ['D7140 Extraction, erupted tooth or exposed root']},
    {"key": "d7210", "label": 'D7210', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7210'), "aliases": ['7210 Extraction, erupted tooth requiring removal of bone']},
    {"key": "d7220", "label": 'D7220', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7220'), "aliases": ['D7220 Removal of impacted tooth soft tissue %']},
    {"key": "d7241", "label": 'D7241', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7241'), "aliases": ['D7241-removal of impacted tooth']},
    {"key": "d7310", "label": 'D7310', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7310'), "aliases": ['D7310-alveoloplasty in conjunction with extractions']},
    {"key": "d7953", "label": 'D7953', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D7953'), "aliases": ['D7953 Bone replacement graft for ridge preservation per site %']},
    {"key": "d9223", "label": 'D9223', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D9223'), "aliases": ['D9223(Deep Sedation/General Aesthesia)']},
    {"key": "d9230", "label": 'Analgesia/Nitrous D9230 %', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D9230')},
    {"key": "d9310", "label": 'Consultation D9310', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D9310'), "aliases": ['D9310 Consultation']},
    {"key": "d9945", "label": 'Occlusal Guard D9945', "kind": "pct", "section": "Coverage by CDT Code", "portal": ('code', 'D9945'), "aliases": ['D9945 Occlusal Guard']},
    {"key": "d0220_d0230", "label": "D0220 and D0230 PA's", "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "d2391_d2140", "label": 'D2391 downgraded to D2140?', "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "d2392_d2150", "label": 'D2392 downgraded to D2150?', "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "d2393_d2160", "label": 'D2393 downgraded to D2160?', "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "d2394_d2161", "label": 'D2394 downgraded to D2161?', "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "d4910_d1110", "label": 'D4910 Combined with D1110?', "kind": "pct", "section": "Coverage by CDT Code", "portal": None},
    {"key": "ortho_coverage", "label": "Coverage", "kind": "pct", "after": "Orthodontics", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "aliases": ["Orthodontic Coverage", "Ortho %", "Coverage"], "form_row": "BOT-CDQ-006"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Fill Form's Frequency / Age Limit /
# History columns, and the "Dentologie" tab's ticks (D0180, D0220, D0230
# Frequency: audit only, the form has no such cell). Coverage % is on every
# row. Ortho's ages are rows of their own (Orthodontics above).
_FREQUENCY_CODES = {'D0120', 'D0140', 'D0150', 'D0180', 'D0210', 'D0274', 'D0330', 'D1110', 'D1208', 'D1351', 'D1510', 'D2391', 'D2740', 'D2950', 'D2961', 'D4341', 'D4346', 'D4355', 'D5110', 'D5120', 'D5511', 'D6057', 'D6058', 'D6250', 'D9310', 'D9945'}

_AGE_LIMIT_CODES = {'D1208', 'D1351', 'D1510'}

_HISTORY_CODES = {'D0120', 'D0140', 'D0150', 'D0210', 'D0274', 'D0330', 'D1110', 'D1208', 'D1351', 'D2391', 'D2740', 'D2950', 'D4341', 'D4910', 'D9310'}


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
