"""
Affinity Dental (Sabrina ClientID 7) — sheet fields for delta_dental_nj.

Generated 12/16/2026 (tools: the Affinity schema) from:
  * Affinity's Insurance Plan Breakdown (Healthplex / UHC, 12/2026) and its
    live Fill Form (console list 12/16): which codes and which columns. The
    top section is laid out as Smile Partners' sheet, so those rows are
    Smile's spec rows for this carrier (sabrina/smile_partners/carriers/delta_dental_nj/spec.py),
    read as Smile reads them. `label` is the Benefit Details row as the PDF
    prints it.
Each row reads only its own code. Every confirmative (C) question is on the
sheet for the audit only: Affinity leaves them blank on the form.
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
    {"key": "in_network", "label": "IN OR OON", "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": []},
    {"key": "oon_benefits", "label": "Does Plan has OON Benefits?", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": []},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Calendar/Fiscal Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": []},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "period", "label": "Period", "kind": "text", "section": "Insurance", "portal": None, "omit_from_audit": True},
    {"key": "yearly_max", "label": "Yearly Maximum", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": []},
    {"key": "yearly_max_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Max($)", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible"]},
    {"key": "family_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible($)", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob", "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": []},
    {"key": "ortho_max", "label": "Ortho Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": []},
    {"key": "ortho_max_paid", "label": "Orthodontics Used Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "ortho_ded", "label": "Orthodontics Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded", "aliases": []},
    {"key": "ortho_ded_paid", "label": "Orthodontics Deductible Met Amount $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
    {"key": "ortho_maximum_covered", "label": "Ortho Maximum Covered", "kind": "text", "section": "Orthodontics", "portal": "_ortho_maximum_covered"},
    {"key": "ortho_payment_timing", "label": "Ortho Payment Timing", "kind": "text", "section": "Orthodontics", "portal": "ortho_payment_frequency"},
    {"key": "ins_plan_name", "label": "Affinity Group Name", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "oon_assignment", "label": "Will There Be Assignment Of Benefits For Out Of Network Benefits?", "kind": "yesno", "section": "Insurance", "portal": None},
    {"key": "patient_eligible", "label": "Patient Eligible", "kind": "yesno", "section": "Insurance", "portal": None, "line_start": True},
    {"key": "rollover_max", "label": "RollOver Max", "kind": "money", "section": "Insurance", "portal": None},
    {"key": "prev_excluded", "label": "Preventative Excluded from Max", "kind": "yesno", "section": "Insurance", "portal": None},
    {"key": "plan_type", "label": "Plan Type", "kind": "text", "section": "Insurance", "portal": None, "line_start": True},
    {"key": "fam_ded_prev", "label": "Family Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": None},
    {"key": "fam_ded_diag", "label": "Family Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": None},
    {"key": "missing_tooth", "label": "DOES MISSING TOOTH CLAUSE APPLY?", "kind": "yesno", "section": "Plan Provisions", "portal": None},
    {"key": "prior_approval", "label": "Prior Approval Good For", "kind": "text", "section": "Plan Provisions", "portal": None},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Plan Provisions", "portal": None},
    {"key": "ortho_covered", "label": "Is Orthodontics A Covered Benefit?", "kind": "yesno", "section": "Orthodontics", "portal": None},
    {"key": "ortho_initial_install", "label": "Amount or Percent Paid on Initial Install", "kind": "text", "section": "Orthodontics", "portal": None},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "waiting_applies_to", "label": "Applies To", "kind": "text", "section": "Coverage", "portal": None},
    {"key": "dep_age_limit", "label": "Dependent Age Limit", "kind": "agelimit", "section": "Coverage", "line_start": True, "portal": None},
    {"key": "student_age", "label": "Full Time Student Required (If yes, specify Age Up to).", "kind": "agelimit", "section": "Clauses", "portal": None, "form_label": "Full Time Student Required (If yes, specify Age Up to)."},
    {"key": "major_prep", "label": "Are Major Services Paid on Prep?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are Major Services Paid on Prep?"},
    {"key": "major_seat", "label": "-or- Seat?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "-or- Seat?"},
    {"key": "d0140_shared", "label": "SHARED WITH D0120 OR D0150?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "SHARED WITH D0120 OR D0150?"},
    {"key": "sealant_premolar", "label": "Sealants Pre Molar Only", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Sealants Pre Molar Only"},
    {"key": "sealant_wisdom", "label": "Sealants Exclude Wisdom", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Sealants Exclude Wisdom"},
    {"key": "srp_first_service", "label": "Which service will be covered first (D4910 / D1110) after SRP (D4341 / D4342)?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "Which service will be covered first (D4910 / D1110) after SRP (D4341 / D4342)?"},
    {"key": "srp_first_cleaning", "label": "When is the First Cleaning (D4910 / D1110) allowed after SRP (D4341 / D4342)?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "When is the First Cleaning (D4910 / D1110) allowed after SRP (D4341 / D4342)?"},
    {"key": "crown_downgrade", "label": "Is D2752/D2740 is downgraded for posterior teeth?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D2752/D2740 is downgraded for posterior teeth?"},
    {"key": "bridge_downgrade", "label": "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?"},
    {"key": "composite_posterior", "label": "Composite(resin)Fillings_posteriorTeeth?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Composite(resin)Fillings_posteriorTeeth?"},
    {"key": "alt_benefit_composites", "label": "Alternate benefit for composites on Posterior teeth (Pre- Molars, Molars)", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Alternate benefit for composites on Posterior teeth (Pre- Molars, Molars)", "aliases": ["Alternate benefit for composites on Posterior teeth (Pre-Molars, Molars)", "Alternate benefit for composites on Posterior teeth (Pre"]},
    {"key": "d4260_d4910", "label": "How long after D4260 is D4910 covered?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "How long after D4260 is D4910 covered?"},
    {"key": "separate_max", "label": "SEPARATE Max", "kind": "text", "section": "Clauses", "portal": None, "form_label": "SEPARATE Max"},
    {"key": "endo_covered", "label": "Is Endodontic Treatment a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Endodontic Treatment a Covered Benefit?"},
    {"key": "perio_covered", "label": "Is Periodontic Treatment a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Periodontic Treatment a Covered Benefit?"},
    {"key": "d4260_how_often", "label": "D4260 HOW OFTEN CAN BE DONE?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4260 HOW OFTEN CAN BE DONE?"},
    {"key": "d4264_sites", "label": "D4264 HOW MANY SITES PER QUAD?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "D4264 HOW MANY SITES PER QUAD?"},
    {"key": "os_covered", "label": "Is Oral Surgery a Covered Benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Oral Surgery a Covered Benefit?"},
    {"key": "os_medical_first", "label": "Oral Surgery Under Medical First?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Oral Surgery Under Medical First?"},
    {"key": "os_medical_codes", "label": "Oral Surgery Under Medical First Codes excluded?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Oral Surgery Under Medical First Codes excluded?"},
    {"key": "ortho_wip", "label": "Is work in progress covered?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is work in progress covered?"},
    {"key": "ortho_waiting", "label": "Waiting Period:", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Waiting Period:", "line_start": True},
    {"key": "ortho_subscriber_age", "label": "Subscriber Age Limit?", "kind": "agelimit", "section": "Clauses", "portal": None, "form_label": "Subscriber Age Limit?"},
    {"key": "ortho_dependent_age", "label": "Dependent Age Limit?", "kind": "agelimit", "section": "Clauses", "portal": None, "form_label": "Dependent Age Limit?"},
    {"key": "ortho_student_age", "label": "Full Time Student Required (If yes, specify Age Up to)", "kind": "agelimit", "section": "Clauses", "portal": None, "form_label": "Full Time Student Required (If yes, specify Age Up to)", "after": "Dependent Age Limit?"},
    {"key": "d8060_covered", "label": "Is D8060 Interceptive orthodontic treatment of the transitional dentition a covered benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D8060 Interceptive orthodontic treatment of the transitional dentition a covered benefit?"},
    {"key": "d8080_covered", "label": "Is D8080 Comprehensive orthodontic treatment of the adolescent dentition a covered benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D8080 Comprehensive orthodontic treatment of the adolescent dentition a covered benefit?"},
    {"key": "d8090_covered", "label": "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?"},
    {"key": "d4381", "label": "Arestin D4381", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "Arestin D4381"},
    {"key": "d9230", "label": "Analgesia/Nitrous D9230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "Analgesia/Nitrous D9230"},
    {"key": "d4355", "label": "Full Mouth Debridement D4355 %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Full Mouth Debridement D4355 %"},
    {"key": "d0140", "label": "Limited Exam D0140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "Limited Exam D0140"},
    {"key": "d2950", "label": "Core Buildup (D2950) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "Core Buildup (D2950) %"},
    {"key": "d4346", "label": "Full Mouth Scaling After Oral Eval D4346", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "Full Mouth Scaling After Oral Eval D4346"},
    {"key": "d9944", "label": "Occlusal Guard D9944", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "Occlusal Guard D9944", "form_row": "D9945"},
    {"key": "d0120", "label": "Exam D0120", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "Exam D0120"},
    {"key": "d1110", "label": "Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "Prophy", "line_start": True},
    {"key": "d0150", "label": "Comp Exam D0150", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "form_label": "Comp Exam D0150", "form_row": "CompExamD0150"},
    {"key": "d0210", "label": "Full-Mouth Xray D0210/D0330 (%):", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full-Mouth Xray D0210/D0330 (%):"},
    {"key": "d0274", "label": "Xray_Bitewings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274"), "form_label": "Xray_Bitewings"},
    {"key": "d1351", "label": "Sealants D1351", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351"},
    {"key": "d1208", "label": "Fluoride D1208", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208"), "form_label": "Fluoride D1208"},
    {"key": "d4341", "label": "Scaling Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling Root Planing", "line_start": True},
    {"key": "d4910", "label": "D4910_Shared_Freq_Prophy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "form_label": "D4910_Shared_Freq_Prophy"},
    {"key": "d9310", "label": "Consultation D9310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9310"), "form_label": "Consultation D9310"},
    {"key": "crown_freq", "label": "Replacement Frequency:Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Replacement Frequency:Crown"},
    {"key": "d6240", "label": "Bridges", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6240"), "form_label": "Bridges", "line_start": True},
    {"key": "d5110", "label": "Dentures/Partial Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": None, "form_label": "Dentures/Partial Dentures"},
    {"key": "d2160", "label": "Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160"), "form_label": "Fillings", "line_start": True},
    {"key": "d2954", "label": "PreFab Post Core (D2954) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2954"), "form_label": "PreFab Post Core (D2954) %"},
    {"key": "d6010", "label": "D6010 Surgical placement of implant body %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010"), "form_label": "D6010 Surgical placement of implant body %"},
    {"key": "d6059", "label": "D6059%", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6059"), "form_label": "D6059%"},
    {"key": "d6013", "label": "D6013 (MINI implants) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6013"), "form_label": "D6013 (MINI implants) %"},
    {"key": "d6057", "label": "D6057 (custom abutment) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6057"), "form_label": "D6057 (custom abutment) %"},
    {"key": "d6065", "label": "D6065 (implant support PORC-CER) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6065"), "form_label": "D6065 (implant support PORC-CER) %"},
    {"key": "d3310", "label": "D3310 Endodontic therapy, anterior tooth %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "form_label": "D3310 Endodontic therapy, anterior tooth %"},
    {"key": "d3330", "label": "D3330 Endodontic therapy, molar %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "form_label": "D3330 Endodontic therapy, molar %"},
    {"key": "d3331", "label": "D3331 Treatment of root canal obstruction; non-surgical", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3331"), "form_label": "D3331 Treatment of root canal obstruction; non-surgical"},
    {"key": "d3346", "label": "D3346 Retreatment of previous root canal therapy -", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3346"), "form_label": "D3346 Retreatment of previous root canal therapy -"},
    {"key": "d3347", "label": "D3347 Retreatment of previous root canal therapy -", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3347"), "form_label": "D3347 Retreatment of previous root canal therapy -"},
    {"key": "d3348", "label": "D3348 Retreatment of previous root canal therapy - molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3348"), "form_label": "D3348 Retreatment of previous root canal therapy - molar"},
    {"key": "d3220", "label": "Pulpal Therapy Anterior Primary (D3220) %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3220"), "form_label": "Pulpal Therapy Anterior Primary (D3220) %"},
    {"key": "d0460", "label": "D0460", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0460"), "form_label": "D0460", "line_start": True},
    {"key": "d4240", "label": "D4240 Gingival flap procedure, including root planing -", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4240"), "form_label": "D4240 Gingival flap procedure, including root planing -"},
    {"key": "d4249", "label": "D4249 Clinical crown lengthening - hard tissue %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4249"), "form_label": "D4249 Clinical crown lengthening - hard tissue %"},
    {"key": "d4260", "label": "D4260 Osseous surgery, four or more contiguous teeth or", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "D4260 Osseous surgery, four or more contiguous teeth or"},
    {"key": "d4263", "label": "D4263 OSSEOUS GRAFT FIRST SITE %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4263"), "form_label": "D4263 OSSEOUS GRAFT FIRST SITE %"},
    {"key": "d4264", "label": "D4264 OSSEOUS GRAFT ADDITIONAL SITE %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4264"), "form_label": "D4264 OSSEOUS GRAFT ADDITIONAL SITE %"},
    {"key": "d4266", "label": "Guided Tissue Regeneration (D4266)%", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "form_label": "Guided Tissue Regeneration (D4266)%"},
    {"key": "d4921", "label": "D4921 GINGIVAL IRRIGATION %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4921"), "form_label": "D4921 GINGIVAL IRRIGATION %"},
    {"key": "d7210", "label": "D7210 Extraction, erupted tooth requiring removal of", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210"), "form_label": "D7210 Extraction, erupted tooth requiring removal of"},
    {"key": "d7220", "label": "D7220 Removal of impacted tooth - soft tissue %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "D7220 Removal of impacted tooth - soft tissue %"},
    {"key": "d7230", "label": "D7230 Removal of impacted tooth - partially bony %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230"), "form_label": "D7230 Removal of impacted tooth - partially bony %"},
    {"key": "d7240", "label": "D7240 Removal of impacted tooth - completely bony %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "form_label": "D7240 Removal of impacted tooth - completely bony %"},
    {"key": "d7953", "label": "D7953 Bone replacement graft for ridge preservation -", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "D7953 Bone replacement graft for ridge preservation -"},
    {"key": "d7241", "label": "D7241 Removal of impacted tooth - completely bony, with", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7241"), "form_label": "D7241 Removal of impacted tooth - completely bony, with"},
    {"key": "d7951", "label": "D7951 Sinus augmentation with bone or bone substitutes", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7951"), "form_label": "D7951 Sinus augmentation with bone or bone substitutes"},
    {"key": "d9223", "label": "D9223 Deep sedation/general anesthesia - each 15", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9223"), "form_label": "D9223 Deep sedation/general anesthesia - each 15"},
    {"key": "d9243", "label": "D9243 Intravenous moderate sedation/analgesia - each", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9243"), "form_label": "D9243 Intravenous moderate sedation/analgesia - each"},
    {"key": "d7140", "label": "D7140 Extraction, erupted tooth or exposed root %", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140 Extraction, erupted tooth or exposed root %"},
    {"key": "ortho_coverage", "label": "Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "Coverage", "after": "Is work in progress covered?", "line_start": True, "form_row": "BOT-CDQ-006"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the Affinity sheet (12/2026). Coverage % is on every row.
_FREQUENCY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D1110", "D1208", "D1351", "D2160", "D4341", "D4355", "D4381", "D4910", "D6240", "D9310", "D9944"}

_AGE_LIMIT_CODES = {"D1208", "D1351", "D4341"}

_HISTORY_CODES = {"D0120", "D0140", "D0150", "D0210", "D0274", "D1110", "D1208", "D1351", "D4341", "D4910"}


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
