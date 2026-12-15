"""
Pearl Street Dental Partners (Sabrina ClientID 16) — sheet fields for delta_dental_nj.

Generated 12/15/2026 (tools: the Pearl Street schema) from:
  * the "Pearl Street Dental" tab of the All Clients Excel (122 rows): which
    codes and which columns (Frequency / Age Restriction / History);
  * Pearl Street's Insurance Plan Breakdown (Delta Dental of GA, 11/2026). Its
    top section is laid out as Smile Partners' sheet, so those rows are Smile's
    spec rows for this carrier (sabrina/smile_partners/carriers/delta_dental_nj/spec.py), read
    as Smile reads them. `label` is the Benefit Details row as the PDF prints
    it; the Fill Form names each row by its code, `form_row` the others
    ("Diagnostic", "Partials", "Coverage").
Each row reads only its own code. Every confirmative (C) question is on the
sheet for the audit only: Pearl Street leaves them blank on the form.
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
    {"key": "ortho_max", "label": "Lifetime Maximum$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Lifetime Maximum $"]},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount$", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": ["Ortho Deductible", "Orthodontics Deductible Amount"]},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "employer_name", "label": "Employer Name", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "timely_filing", "label": "Timely Filing Limit", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "plan_pays_to_patient", "label": "Plan Pays to Patient", "kind": "yesno", "section": "Insurance", "portal": None},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "plan_type", "label": "Plan Type", "kind": "text", "section": "Insurance", "line_start": True, "portal": None},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Coverage", "portal": None},
    {"key": "mode_of_payment", "label": "Mode of Payment", "kind": "text", "section": "Orthodontics", "portal": None},
    {"key": "full_time_student_age", "label": "Full Time Student Agelimit", "kind": "agelimit", "section": "Orthodontics", "portal": None},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit?", "kind": "agelimit", "section": "Orthodontics", "line_start": True, "portal": None},
    {"key": "dep_age_limit", "label": "Dependent Age Limit?", "kind": "agelimit", "section": "Orthodontics", "line_start": True, "portal": "_dep_age_limit"},
    {"key": "birthday_rule", "label": "Does the Birthday rule apply?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does the Birthday rule apply?"},
    {"key": "posterior_composites_covered", "label": "Are Composite Fillings Covered on Posterior Teeth?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are Composite Fillings Covered on Posterior Teeth?"},
    {"key": "major_paid_on", "label": "Are Major Services Paid on Prep? Or Seat?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "Are Major Services Paid on Prep? Or Seat?"},
    {"key": "d0140_same_day", "label": "Any other treatment can be done the same day with D0140", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Any other treatment can be done the same day with D0140"},
    {"key": "d0150_d0120_share_freq", "label": "DOl5O and D0120 share the same Freq?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "DOl5O and D0120 share the same Freq?", "aliases": ["D0150 and D0120 share the same Freq?"]},
    {"key": "d0150_d0120_d0140_share_freq", "label": "Does D0150 / D0120 share frequency with D0140 ?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does D0150 / D0120 share frequency with D0140 ?"},
    {"key": "d0210_deductible", "label": "Deductible applies to D0210?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Deductible applies to D0210?"},
    {"key": "d4910_shared_freq_prophy", "label": "D4910 Shared Freq Prophy", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4910 Shared Freq Prophy"},
    {"key": "pre_molars_covered", "label": "Pre-Molars Covered?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Pre-Molars Covered?"},
    {"key": "srp_ll", "label": "D4341 Perio Scaling LL", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4341 Perio Scaling LL"},
    {"key": "srp_lr", "label": "D4341 Perio Scaling LR", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4341 Perio Scaling LR"},
    {"key": "srp_ul", "label": "D4341 Perio Scaling UL", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4341 Perio Scaling UL"},
    {"key": "srp_ur", "label": "D4341 Perio Scaling UR", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4341 Perio Scaling UR"},
    {"key": "crowns_downgraded", "label": "Are crowns ( D2740 ) downgraded ?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are crowns ( D2740 ) downgraded ?"},
    {"key": "d9944_bruxism_only", "label": "Is this for Bruxism Only?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is this for Bruxism Only?"},
    {"key": "endo_covered", "label": "Is Endodontic Treatment a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Endodontic Treatment a Covered Benefit?"},
    {"key": "perio_covered_as_major", "label": "If Yes Covered as Major?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "If Yes Covered as Major?"},
    {"key": "oral_surgery_covered", "label": "Is Oral Surgery a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Oral Surgery a Covered Benefit?"},
    {"key": "medical_eob_oral_surgery", "label": "Is a Medical EOB Required to Process Oral Surgery Claims", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is a Medical EOB Required to Process Oral Surgery Claims"},
    {"key": "d8670_adult_covered", "label": "Is D8670 Comprehensive orthodontic treatment of the adult dentition a covered benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D8670 Comprehensive orthodontic treatment of the adult dentition a covered benefit?"},
    {"key": "diagnostic", "label": "Diagnostic (D0272)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0272"), "form_label": "Diagnostic (D0272)", "form_row": "Diagnostic"},
    {"key": "d4355", "label": "Full mouth debridement D4355", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Full mouth debridement D4355"},
    {"key": "d9910", "label": "D9910/D9911", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D9910/D9911", "line_start": True},
    {"key": "d6058", "label": "Implant Crown/Bridge (D6058) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058"), "form_label": "Implant Crown/Bridge (D6058) %"},
    {"key": "d1208", "label": "D1208", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208"), "form_label": "D1208", "line_start": True},
    {"key": "d0120", "label": "Periodic Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "Periodic Exam D0120"},
    {"key": "d0150", "label": "Comprehensive Exam D0150", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "form_label": "Comprehensive Exam D0150"},
    {"key": "d0140", "label": "Limited Exam D0140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "Limited Exam D0140"},
    {"key": "d0274", "label": "Xray Bitewings D0274", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "form_label": "Xray Bitewings D0274"},
    {"key": "d0220", "label": "PAs - D0220 and D0230 % ?", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "PAs - D0220 and D0230 % ?"},
    {"key": "d1510", "label": "Space Maint D1510", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1510"), "form_label": "Space Maint D1510"},
    {"key": "d0210", "label": "Full-Mouth Xray D0210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full-Mouth Xray D0210"},
    {"key": "d0330", "label": "Panoramic Xray D0330:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "Panoramic Xray D0330:"},
    {"key": "d0277", "label": "D0277", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0277"), "form_label": "D0277", "line_start": True},
    {"key": "d0431", "label": "D0431", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0431"), "form_label": "D0431", "line_start": True},
    {"key": "d1110", "label": "Prophylaxis D1110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "Prophylaxis D1110"},
    {"key": "d4910", "label": "Perio Maintenance D4910 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "Perio Maintenance D4910 %"},
    {"key": "d4346", "label": "D4346", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "D4346", "line_start": True},
    {"key": "d4381", "label": "D4381", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "D4381", "line_start": True},
    {"key": "d1206", "label": "Fluoride D1206", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206"), "form_label": "Fluoride D1206"},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351"},
    {"key": "d2991", "label": "D2991 Application of hydroxyapatite regeneration medicament", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2991"), "form_label": "D2991 Application of hydroxyapatite regeneration medicament"},
    {"key": "d1354", "label": "D1354", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1354"), "form_label": "D1354", "line_start": True},
    {"key": "d4341", "label": "Scaling Root Planing D4341/D4342", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling Root Planing D4341/D4342"},
    {"key": "d2160", "label": "Fillings D2160", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "form_label": "Fillings D2160"},
    {"key": "d2740", "label": "Crowns", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_label": "Crowns", "line_start": True},
    {"key": "d2620", "label": "Are D2620 Downgraded?", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2620"), "form_label": "Are D2620 Downgraded?"},
    {"key": "d2630", "label": "Are D2630 Downgraded?", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2630"), "form_label": "Are D2630 Downgraded?"},
    {"key": "d2642", "label": "Are D2642 Downgraded?", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2642"), "form_label": "Are D2642 Downgraded?"},
    {"key": "d2643", "label": "Are D2643 Downgraded?", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2643"), "form_label": "Are D2643 Downgraded?"},
    {"key": "d2950", "label": "Core Buildup (D2950) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "Core Buildup (D2950) %"},
    {"key": "d2751", "label": "D2751", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2751"), "form_label": "D2751", "line_start": True},
    {"key": "d2930", "label": "D2930/D2931", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D2930/D2931", "line_start": True},
    {"key": "d6250", "label": "Bridges D6250", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6250"), "form_label": "Bridges D6250"},
    {"key": "d6057", "label": "Implant Abutment (D6057) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057"), "form_label": "Implant Abutment (D6057) %"},
    {"key": "d6010", "label": "D6010", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "form_label": "D6010", "line_start": True},
    {"key": "d6104", "label": "D6104", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104"), "form_label": "D6104", "line_start": True},
    {"key": "d6106", "label": "D6106", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6106"), "form_label": "D6106", "line_start": True},
    {"key": "d5110", "label": "Dentures D5110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110"), "form_label": "Dentures D5110"},
    {"key": "d5110_d5120", "label": "D5110/D5120", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5110/D5120", "line_start": True},
    {"key": "d5130", "label": "D5130/D5140", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5130/D5140", "line_start": True},
    {"key": "d5211", "label": "D5211/D5212", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5211/D5212", "line_start": True},
    {"key": "d5750", "label": "D5750/D5751", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5750/D5751", "line_start": True},
    {"key": "d5225", "label": "D5225/D5226", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5225/D5226", "line_start": True},
    {"key": "d5730", "label": "D5730/D5731", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "D5730/D5731", "line_start": True},
    {"key": "d5120", "label": "Partials D5120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5120"), "form_label": "Partials D5120", "form_row": "Partials"},
    {"key": "d9944", "label": "Occlusal Guard D9944", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "Occlusal Guard D9944"},
    {"key": "d9945", "label": "Occlusal Guard D9945", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9945"), "form_label": "Occlusal Guard D9945"},
    {"key": "d9230", "label": "Analgesia/Nitrous D9230 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "Analgesia/Nitrous D9230 %"},
    {"key": "d9239", "label": "D9239", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9239"), "form_label": "D9239", "line_start": True},
    {"key": "d9243", "label": "D9243", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9243"), "form_label": "D9243", "line_start": True},
    {"key": "endodontics", "label": "Endodontics", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Endodontics", "line_start": True},
    {"key": "d3310", "label": "D3310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "form_label": "D3310", "line_start": True},
    {"key": "periodontics", "label": "Periodontics", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Periodontics", "line_start": True},
    {"key": "d4266", "label": "D4266", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "form_label": "D4266", "line_start": True},
    {"key": "d4260", "label": "D4260", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "D4260", "line_start": True},
    {"key": "d7140", "label": "D7140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140", "line_start": True},
    {"key": "d7210", "label": "D7210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "form_label": "D7210", "line_start": True},
    {"key": "d7220", "label": "D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "D7220", "line_start": True},
    {"key": "d7230", "label": "D7230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230"), "form_label": "D7230", "line_start": True},
    {"key": "d7240", "label": "D7240", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "form_label": "D7240", "line_start": True},
    {"key": "d7953", "label": "D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "D7953", "line_start": True},
    {"key": "d7111", "label": "D7111", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7111"), "form_label": "D7111", "line_start": True},
    {"key": "d6061", "label": "D6061", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6061"), "form_label": "D6061", "line_start": True},
    {"key": "d0350", "label": "D0350", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0350"), "form_label": "D0350", "line_start": True},
    {"key": "ortho_coverage", "label": "Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "Coverage", "form_row": "Coverage", "line_start": True, "after": "D0350"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the "Pearl Street Dental" tab (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0277", "D0330", "D0431", "D1110", "D1206", "D1208", "D1351", "D1354", "D1510", "D2160", "D2620", "D2630", "D2642", "D2643", "D2740", "D2751", "D2950", "D2991", "D4260", "D4341", "D4346", "D4355", "D4381", "D4910", "D5110", "D5120", "D6010", "D6058", "D6106", "D6250", "D9239", "D9243", "D9944", "D9945"}

_AGE_LIMIT_CODES = {"D1206", "D1208", "D1351", "D1510", "D2751", "D2991", "D9230"}

_HISTORY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0330", "D1110", "D1206", "D1351", "D4341", "D4346", "D4355", "D4910"}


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
