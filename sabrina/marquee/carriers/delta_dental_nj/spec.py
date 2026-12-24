"""
Marquee Dental (Sabrina ClientID 12) — sheet fields for delta_dental_nj.

Generated 12/15/2026 (tools: the Marquee schema) from:
  * the "Marquee Dental" tab of the All Clients Excel: which codes and which
    columns (Frequency / Age Restriction / History);
  * Marquee's Insurance Plan Breakdown (Delta Dental of GA, 11/2026). Its top
    section is laid out as Smile Partners' sheet, so those rows are Smile's
    spec rows for this carrier (sabrina/smile_partners/carriers/delta_dental_nj/spec.py), read
    as Smile reads them. `label` is the Benefit Details row as the PDF prints
    it; the Fill Form names each row by its code, `form_row` the others
    (Sabrina007 D4910 %, Coverage).
Each row reads only its own code. Every confirmative (C) question is on the
sheet for the audit only: Marquee leaves them blank on the form.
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
    {"key": "cob", "label": "Is Coordination of Benefits Nonduplication", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": []},
    {"key": "ortho_max", "label": "Lifetime Maximum $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": []},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount $ %:", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": []},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "ins_plan_name", "label": "Insurance Plan Name", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "waiting_applies_to", "label": "Applies To", "kind": "text", "section": "Coverage", "line_start": True, "portal": None},
    {"key": "payment_timing", "label": "Payment Timing", "kind": "text", "section": "Coverage", "line_start": True, "portal": None},
    {"key": "pre_auth", "label": "Pre-Authorize over$", "kind": "text", "section": "Coverage", "portal": None},
    {"key": "full_time_student_age", "label": "Full Time Student Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": None},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit:", "kind": "agelimit", "section": "Orthodontics", "portal": None},
    {"key": "dep_age_limit", "label": "Dependent Age Limit?", "kind": "agelimit", "section": "Orthodontics", "portal": "_dep_age_limit"},
    {"key": "ortho_initial_install", "label": "Amount or Percent Paid on Initial Install:", "kind": "text", "section": "Orthodontics", "portal": None},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does Missing Tooth Clause Apply?"},
    {"key": "d2391_d2392_downgrade", "label": "If D2391 is downgraded D2392 will be downgraded as well?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "If D2391 is downgraded D2392 will be downgraded as well?"},
    {"key": "premolar_composite_downgrade", "label": "Are composites downgraded on premolars?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are composites downgraded on premolars?"},
    {"key": "molar_composite_downgrade", "label": "Are composites downgraded on molars?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are composites downgraded on molars?"},
    {"key": "major_paid_on", "label": "Are major paid at prep or seat date?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "Are major paid at prep or seat date?"},
    {"key": "d2740_downgrade_d2791", "label": "Is D2740 (All Ceramic/Porcelain Crown) Downgraded To D2791 (Base Metal Crown) or similar?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D2740 (All Ceramic/Porcelain Crown) Downgraded To D2791 (Base Metal Crown) or similar?"},
    {"key": "arestin_same_day_srp", "label": "Is Arestin Covered Same Day as SRPs?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Arestin Covered Same Day as SRPs?"},
    {"key": "d0140_share_routine", "label": "Does it share Freq with Routine Exams?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does it share Freq with Routine Exams?"},
    {"key": "pre_molars_covered", "label": "Pre-Molars Covered?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Pre-Molars Covered?"},
    {"key": "srp_wait_next_quads", "label": "If 2 quads only how long we wait for next 2 quads", "kind": "text", "section": "Clauses", "portal": None, "form_label": "If 2 quads only how long we wait for next 2 quads"},
    {"key": "d9310_same_day", "label": "Is D9310 Covered the Same Day As Other Service", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D9310 Covered the Same Day As Other Service"},
    {"key": "endo_covered", "label": "Is Endodontic Treatment a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Endodontic Treatment a Covered Benefit?"},
    {"key": "perio_covered", "label": "Is Periodontic Treatment a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Periodontic Treatment a Covered Benefit?"},
    {"key": "oral_surgery_covered", "label": "Is Oral Surgery a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Oral Surgery a Covered Benefit?"},
    {"key": "ortho_covered", "label": "Is Orthodontics a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Orthodontics a Covered Benefit?"},
    {"key": "medical_eob_oral_surgery", "label": "Is a Medical EOB Required to Process Oral Surgery Claims:", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is a Medical EOB Required to Process Oral Surgery Claims:"},
    {"key": "ortho_work_in_progress", "label": "Is Work in Progress Covered:", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Work in Progress Covered:"},
    {"key": "ortho_waiting_period", "label": "Waiting Period", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Waiting Period", "line_start": True},
    {"key": "d8090_adult_covered", "label": "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?:", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?:"},
    {"key": "diagnostic", "label": "Diagnostic (D0220)%", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220"), "form_label": "Diagnostic (D0220)%"},
    {"key": "d4381", "label": "Arestin D4381 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "Arestin D4381 %"},
    {"key": "d4355", "label": "Full mouth debridement D4355", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Full mouth debridement D4355"},
    {"key": "d4346", "label": "Scaling in presence of Gingival Inflammation D4346 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "Scaling in presence of Gingival Inflammation D4346 %"},
    {"key": "d9230", "label": "Analgesia/Nitrous D9230 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "Analgesia/Nitrous D9230 %"},
    {"key": "d9222", "label": "D9222", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9222"), "form_label": "D9222", "line_start": True},
    {"key": "d9223", "label": "D9223 Deep sedation/general anesthesia", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9223"), "form_label": "D9223 Deep sedation/general anesthesia"},
    {"key": "d9610", "label": "D9610", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9610"), "form_label": "D9610", "line_start": True},
    {"key": "d9944", "label": "Occlusal Guard D9944", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "Occlusal Guard D9944"},
    {"key": "d9945", "label": "Occlusal Guard D9945", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9945"), "form_label": "Occlusal Guard D9945"},
    {"key": "d0150", "label": "Comprehensive Exam D0150", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "form_label": "Comprehensive Exam D0150"},
    {"key": "d0120", "label": "Periodic Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "Periodic Exam D0120"},
    {"key": "d0140", "label": "Limited Exam D0140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "Limited Exam D0140"},
    {"key": "d1110", "label": "Prophylaxis", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "Prophylaxis", "line_start": True},
    {"key": "d0210", "label": "Full-Mouth Xray D0210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full-Mouth Xray D0210"},
    {"key": "d0330", "label": "Panoramic Xray D0330:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "Panoramic Xray D0330:"},
    {"key": "d0274", "label": "Xray_Bitewings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "form_label": "Xray_Bitewings", "line_start": True},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351"},
    {"key": "d1208", "label": "Fluoride D1208", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208"), "form_label": "Fluoride D1208"},
    {"key": "d4341", "label": "Scaling Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling Root Planing", "line_start": True},
    {"key": "d4910", "label": "Perio Maintenance D4910 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "Perio Maintenance D4910 %", "form_row": "Sabrina007"},
    {"key": "d4910_shared", "label": "D4910_Shared_Freq_Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "D4910_Shared_Freq_Prophy"},
    {"key": "d9310", "label": "Consultation D9310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9310"), "form_label": "Consultation D9310"},
    {"key": "d2740", "label": "Replacement Frequency:Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "form_label": "Replacement Frequency:Crown"},
    {"key": "d2950", "label": "Core Buildup (D2950) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "Core Buildup (D2950) %"},
    {"key": "d6240", "label": "Bridges", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6240"), "form_label": "Bridges", "line_start": True},
    {"key": "d6058", "label": "Implant Crown/Bridge (D6058) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058"), "form_label": "Implant Crown/Bridge (D6058) %"},
    {"key": "d2160", "label": "Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "form_label": "Fillings", "line_start": True},
    {"key": "d5110", "label": "Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110"), "form_label": "Dentures", "line_start": True},
    {"key": "d5511", "label": "D5511 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5511"), "form_label": "D5511 %", "line_start": True},
    {"key": "d5120", "label": "Partials", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5120"), "form_label": "Partials", "line_start": True},
    {"key": "d2920", "label": "Recement Crown D2920", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2920"), "form_label": "Recement Crown D2920"},
    {"key": "d0230", "label": "PAs - D0220 and D0230 % ?", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "PAs - D0220 and D0230 % ?"},
    {"key": "d1510", "label": "D1510 space maintainer fixed unilateral", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1510"), "form_label": "D1510 space maintainer fixed unilateral"},
    {"key": "d5140", "label": "D5140 Immediate denture - mandibular", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5140"), "form_label": "D5140 Immediate denture - mandibular"},
    {"key": "d5225", "label": "D5225 Maxillary partial denture - flexible base", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5225"), "form_label": "D5225 Maxillary partial denture - flexible base"},
    {"key": "d5750", "label": "D5750 Reline complete maxillary denture", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5750"), "form_label": "D5750 Reline complete maxillary denture"},
    {"key": "d5810", "label": "D5810 Interim complete denture (maxillary)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5810"), "form_label": "D5810 Interim complete denture (maxillary)"},
    {"key": "d6110", "label": "D6110 implant supported removable denture", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6110"), "form_label": "D6110 implant supported removable denture"},
    {"key": "d6190", "label": "D6190 Radiographic/surgical implant index", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6190"), "form_label": "D6190 Radiographic/surgical implant index"},
    {"key": "d3320", "label": "D3320 Endodontic therapy, bicuspid tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3320"), "form_label": "D3320 Endodontic therapy, bicuspid tooth"},
    {"key": "d0180", "label": "D0180 Comprehensive periodontal evaluation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0180"), "form_label": "D0180 Comprehensive periodontal evaluation"},
    {"key": "d3330", "label": "D3330 Endodontic therapy, molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "form_label": "D3330 Endodontic therapy, molar"},
    {"key": "d4260", "label": "D4260 Guided tissue regeneration resorbable barrier, per site %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "D4260 Guided tissue regeneration resorbable barrier, per site %", "aliases": ["D4260 Guided tissue regeneration  resorbable barrier, per site %"]},
    {"key": "d3110", "label": "D3110", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3110"), "form_label": "D3110", "line_start": True},
    {"key": "d6010", "label": "D6010", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "form_label": "D6010", "line_start": True},
    {"key": "d3120", "label": "D3120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3120"), "form_label": "D3120", "line_start": True},
    {"key": "d4266", "label": "D4266", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "form_label": "D4266", "line_start": True},
    {"key": "d3220", "label": "D3220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3220"), "form_label": "D3220", "line_start": True},
    {"key": "d4277", "label": "D4277", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4277"), "form_label": "D4277", "line_start": True},
    {"key": "d0140_os", "label": "D0140 Limited Oral Evaluation-Problem Focused %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "D0140 Limited Oral Evaluation-Problem Focused %"},
    {"key": "d7140", "label": "D7140 Extraction, erupted tooth or exposed root %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140 Extraction, erupted tooth or exposed root %:"},
    {"key": "d7210", "label": "D7210 Extraction, erupted tooth requiring removal of bone and/or sectioning of tooth %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "form_label": "D7210 Extraction, erupted tooth requiring removal of bone and/or sectioning of tooth %:"},
    {"key": "d7220", "label": "D7220 Removal of impacted tooth - soft tissue %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "D7220 Removal of impacted tooth - soft tissue %:"},
    {"key": "d7230", "label": "D7230 Removal of impacted tooth partially bony:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230"), "form_label": "D7230 Removal of impacted tooth partially bony:"},
    {"key": "d7240", "label": "D7240 Removal of impacted tooth completely bony", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "form_label": "D7240 Removal of impacted tooth completely bony"},
    {"key": "d7250", "label": "D7250 Removal of residual tooth roots %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7250"), "form_label": "D7250 Removal of residual tooth roots %:"},
    {"key": "d7510", "label": "D7510 Incision and drainage of abscess intraoral soft tissue %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7510"), "form_label": "D7510 Incision and drainage of abscess intraoral soft tissue %:", "aliases": ["D7510 Incision and drainage of abscess  intraoral soft tissue %:"]},
    {"key": "d7953", "label": "D7953 Bone replacement graft for ridge preservation per site %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "D7953 Bone replacement graft for ridge preservation per site %:", "aliases": ["D7953 Bone replacement graft for ridge preservation  per site %:"]},
    {"key": "d7241", "label": "D7241", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7241"), "form_label": "D7241", "line_start": True},
    {"key": "d7285", "label": "D7285", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7285"), "form_label": "D7285", "line_start": True},
    {"key": "d7310", "label": "D7310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7310"), "form_label": "D7310", "line_start": True},
    {"key": "ortho_coverage", "label": "Coverage %:", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "Coverage %:", "form_row": "Coverage"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the "Marquee Dental" tab (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0330", "D1110", "D1208", "D1351", "D1510", "D2160", "D2740", "D2920", "D2950", "D4341", "D4346", "D4355", "D4910", "D5110", "D5120", "D5511", "D6058", "D6240", "D9310", "D9944", "D9945"}

_AGE_LIMIT_CODES = {"D1208", "D1351", "D1510"}

_HISTORY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D0330", "D1110", "D1208", "D1351", "D2160", "D2740", "D2950", "D4341", "D4910", "D9310"}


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
