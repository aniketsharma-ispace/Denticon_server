"""
Jefferson Dental & Orthodontics — sheet fields for the uploaded sheet (before the portal is known).

Generated 12/07/2026 by merging two things:
  * Jefferson's rows: the live "Jefferson Dental" tab of the All Clients Excel
    (144 rows), each with the label its Insurance Plan Breakdown prints
    (`label`, read by the parser) and its Fill Form row (`form_label`, Aniket's
    mapping of 12/03), plus the Fill Form's own rows.
  * How this portal is read: Smile Partners' copy of this carrier
    (sabrina/jefferson/sheet/spec.py), the most complete reading of the
    portal's export. A row Smile's sheet also has reads its value the way
    Smile's does; a Jefferson-only row reads the same carrier's reader for the
    same fact (e.g. Prep / Seat from its "paid on prep or seat" reader).
`jefferson`: how a reading becomes Jefferson's answer (transforms.py).
Rows with portal None are on the sheet for review; no reader states them.
"""

from __future__ import annotations


_SPEC: list[dict] = [
    {"key": "patient_name", "label": "Patient Name", "kind": "name", "section": "Patient / Subscriber", "portal": "patient_name"},
    {"key": "patient_dob", "label": "Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "patient_dob", "after": "Patient Name"},
    {"key": "member_id", "label": "Member ID#", "kind": "id", "section": "Patient / Subscriber", "portal": "member_id", "aliases": ["Member ID", "Member Id #", "Subscriber ID", "Member/Subscriber ID"]},
    {"key": "subscriber_name", "label": "Subscriber Name", "kind": "name", "section": "Patient / Subscriber", "portal": "subscriber_name"},
    {"key": "subscriber_dob", "label": "Date of Birth", "kind": "date", "section": "Patient / Subscriber", "portal": "subscriber_dob", "after": "Subscriber Name"},
    {"key": "ins_name", "label": "Insurance Name", "kind": "carrier", "section": "Insurance", "portal": "ins_name", "aliases": ["Insurance Carrier", "Carrier Name"]},
    {"key": "group_name", "label": "Group Name", "kind": "text", "section": "Insurance", "portal": "group_name", "aliases": ["Employer Group", "Employer Name"]},
    {"key": "group_number", "label": "Group Number", "kind": "id", "section": "Insurance", "portal": "group_number", "aliases": ["Group #", "Group No", "Group Num"]},
    {"key": "fee_schedule", "label": "Fee Schedule", "kind": "text", "section": "Insurance", "portal": None},
    {"key": "ins_address", "label": "Insurance Address", "kind": "address", "section": "Insurance", "portal": "ins_address", "aliases": ["Carrier Address", "Claims Address"]},
    {"key": "ins_phone", "label": "Insurance Phone", "kind": "id", "section": "Insurance", "portal": "ins_phone", "aliases": ["Carrier Phone"]},
    {"key": "payor_id", "label": "Payor ID", "kind": "id", "section": "Insurance", "portal": "payor_id", "aliases": ["Payer ID", "Payor Id", "Payer Id"]},
    {"key": "in_network", "label": "In Network", "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In-Network", "In Network?", "Participating"]},
    {"key": "oon_benefits", "label": "Does Plan has OON Benefits?", "kind": "yesno", "section": "Insurance", "portal": "_oon_benefits", "aliases": ["OON Benefits", "OON Benefit", "Out of Network Benefits", "Out-of-Network Benefits"]},
    {"key": "eff_date", "label": "Patient Eff Date", "kind": "date", "section": "Insurance", "portal": "_eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date"},
    {"key": "plan_year_start", "label": "Starting Month of Plan Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Plan Year Start", "Benefit Year Start", "Plan Start Month"]},
    {"key": "yearly_max", "label": "Yearly Maximum($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Yearly Max($)", "Yearly Max", "Annual Maximum"]},
    {"key": "yearly_max_paid", "label": "Amount used to date ($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "aliases": ["Paid to Date($)", "Used to Date", "Amount Used"], "after": "Yearly Maximum($)"},
    {"key": "indiv_ded", "label": "Individual Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "aliases": ["Paid to Date", "Deductible Met"], "after": "Individual Deductible($)"},
    {"key": "family_ded", "label": "Family Deductible($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible"]},
    {"key": "family_ded_paid", "label": "Paid to Date($)", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "aliases": ["Paid to Date", "Deductible Met"], "after": "Family Deductible($)"},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "ded_diag"},
    {"key": "waiting_period", "label": "Is there a Waiting Period", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "cob_nondup", "label": "Is Coordination of Benefits Nonduplication", "kind": "yesno", "section": "Plan Provisions", "portal": "_cob", "jefferson": "cob_nondup"},
    {"key": "pre_auth", "label": "Pre-Authorize over", "kind": "text", "section": "Plan Provisions", "portal": None, "aliases": ["Pre Authorize Over"]},
    {"key": "student_age_limit", "label": "Full Time Student Age Limit", "kind": "agelimit", "section": "Plan Provisions", "portal": None},
    {"key": "ortho_max", "label": "Lifetime Maximum", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Lifetime Maximum $", "Ortho Maximum$", "Ortho Max"]},
    {"key": "ortho_max_paid", "label": "Paid to Date $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Orthodontics Used Amount $", "Ortho Used Amount"], "after": "Lifetime Maximum"},
    {"key": "subscriber_age_limit", "label": "Subscriber Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": None},
    {"key": "dep_age_limit", "label": "Dependent Age Limit", "kind": "agelimit", "section": "Orthodontics", "portal": "_ortho_age"},
    {"key": "missing_tooth", "label": "Does Missing Tooth Clause Apply?", "kind": "yesno", "section": "Clauses", "portal": "missing_tooth", "aliases": ["Missing Tooth Clause", "Does Missing Tooth Clause Apply"]},
    {"key": "major_paid_prep", "label": "Are Major Services Paid on Prep", "kind": "yesno", "section": "Clauses", "portal": "_major_paid_on", "jefferson": "prep", "form_label": "Are Major Services Paid on Prep?"},
    {"key": "major_paid_seat", "label": "Or Seat", "kind": "yesno", "section": "Clauses", "portal": "_major_paid_on", "jefferson": "seat", "line_start": True, "form_label": "-or- Seat?"},
    {"key": "crowns_downgraded_molars", "label": "All Ceramic / Porcelain Crowns downgraded to Base Metal Crowns on Molars", "kind": "yesno", "section": "Clauses", "portal": "porcelain_posterior_downgrade", "form_label": "Is D2740 (All Ceramic/Porcelain Crown) Downgraded To D2791 (Base Metal Crown) or similar?"},
    {"key": "d0120_d0140_share_freq", "label": "Does D0140 share Freq with Routine Exams?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Does it share Freq with Routine Exams?"},
    {"key": "premolar_sealants", "label": "Sealants covered on Premolars?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Pre-Molars Covered?"},
    {"key": "posterior_composites_covered", "label": "Are Composite Fillings Covered on Posterior Teeth?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Are Composite Fillings Covered on Posterior Teeth?"},
    {"key": "posterior_composite_downgrade", "label": "Composite White fillings downgraded to Amalgam on Bicuspids", "kind": "yesno", "section": "Clauses", "portal": "posterior_composite_downgrade", "aliases": ["Composite / White fillings downgraded to Amalgam on Bicuspids"], "form_label": "Composite / White fillings downgraded to Amalgam on Bicuspids"},
    {"key": "composite_downgrade_molars", "label": "Composite White fillings downgraded to Amalgam on Molars", "kind": "yesno", "section": "Clauses", "portal": "posterior_composite_downgrade", "aliases": ["Composite / White fillings downgraded to Amalgam on Molars"], "form_label": "Composite / White fillings downgraded to Amalgam on Molars"},
    {"key": "ceramic_crowns_covered", "label": "Ceramic/Porcelain Crowns Covered?", "kind": "yesno", "section": "Clauses", "portal": None, "aliases": ["Ceramic / Porcelain Crowns Covered?"], "form_label": "Ceramic / Porcelain Crowns Covered?"},
    {"key": "porcelain_posterior_downgrade", "label": "Ceramic/Porcelain Crowns downgraded?", "kind": "yesno", "section": "Clauses", "portal": "porcelain_posterior_downgrade", "aliases": ["Ceramic / Porcelain Crowns downgraded?"], "form_label": "Ceramic / Porcelain Crowns downgraded?"},
    {"key": "d4266_same_day_ext", "label": "D4266 be done on the same day as extractions", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D4266 be done on the same day as extractions"},
    {"key": "d4267_same_day_ext", "label": "D4267 be done on the same day as extractions", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "D4267 be done on the same day as extractions"},
    {"key": "srp_two_quads", "label": "Restricts to only 2 quads per day?", "kind": "yesno", "section": "Clauses", "portal": "_d4341_quads", "jefferson": "quads_le2", "after": "D4341 – Scaling & Root Planing", "form_label": "Scaling Root Planing"},
    {"key": "d4342_two_quads", "label": "Restricts to only 2 quads per day?", "kind": "yesno", "section": "Clauses", "portal": "_d4341_quads", "jefferson": "quads_le2", "after": "D4342 – Scaling & Root Planing 1-3 teeth", "form_label": "D4342 – Scaling & Root Planing 1-3 teeth"},
    {"key": "arestin_same_day_srp", "label": "Covered Same Day as SRPs", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Arestin Covered Same Day as SRPs?"},
    {"key": "arestin_same_day_d4910", "label": "Covered Same Day as D4910", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is Arestin Covered Same Day as D4910?"},
    {"key": "prophy_perio_share_freq", "label": "Does D4910 Shared Freq Prophy?", "kind": "yesno", "section": "Clauses", "portal": None, "aliases": ["D4910 shares the freq with Prophy?"], "form_label": "D4910_Shared_Freq_Prophy"},
    {"key": "partials_share_freq", "label": "Do Partial Dentures share frequency with Dentures?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Do Partial Dentures share frequency with Dentures?"},
    {"key": "d6104_bonegraft_teeth", "label": "Are Bonegraft covered on teeth 1,16,17,32", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D6104 – Bone graft at time of implant placement", "form_label": "Are Bonegraft covered on teeth 1,16,17,32 (D6104)"},
    {"key": "d6104_implant_planned", "label": "Does the patient have to have an implant treatment planned?", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D6104 – Bone graft at time of implant placement", "form_label": "Does the patient have to have an implant treatment planned? (D6104)"},
    {"key": "d6104_same_day_ext", "label": "Is Bonegraft covered on same day as extraction", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D6104 – Bone graft at time of implant placement", "form_label": "Is Bonegraft covered on same day as extraction (D6104)"},
    {"key": "d7953_bonegraft_teeth", "label": "Are Bonegraft covered on teeth 1,16,17,32", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D7953 – Bone replacement graft for ridge preservation per site", "form_label": "Are Bonegraft covered on teeth 1,16,17,32 (D7953)"},
    {"key": "d7953_implant_planned", "label": "Does the patient have to have an implant treatment planned?", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D7953 – Bone replacement graft for ridge preservation per site", "form_label": "Does the patient have to have an implant treatment planned? (D7953)"},
    {"key": "d7953_same_day_ext", "label": "Is Bonegraft covered on same day as extraction", "kind": "yesno", "section": "Clauses", "portal": None, "after": "D7953 – Bone replacement graft for ridge preservation per site", "form_label": "Is Bonegraft covered on same day as extraction (D7953)"},
    {"key": "ortho_lifetime_or_yearly", "label": "Is Orthodontics a Lifetime or Yearly Benefit?", "kind": "text", "section": "Clauses", "portal": None, "form_label": "Is Orthodontics a Lifetime or Yearly Benefit?"},
    {"key": "ortho_waiting_period", "label": "Waiting Period", "kind": "text", "section": "Clauses", "portal": None, "after": "Lifetime Maximum", "form_label": "Waiting Period:"},
    {"key": "adult_ortho_coverage", "label": "Adult Ortho Coverage", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Adult Ortho Coverage"},
    {"key": "d9310_same_day", "label": "Is D9310 Covered the Same Day As Other Services", "kind": "yesno", "section": "Clauses", "portal": None, "aliases": ["Is D9310 Covered the Same Day As Other Service"], "form_label": "Is D9310 Covered the Same Day As Other Service"},
    {"key": "d9944_bruxism_only", "label": "Is this for Bruxism Only?", "kind": "yesno", "section": "Clauses", "portal": None, "form_label": "Is this for Bruxism Only?"},
    {"key": "d0140", "label": "D0140 – Limited Oral Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140"), "form_label": "Limited Exam D0140"},
    {"key": "d0120", "label": "D0120 – Periodic Oral Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0120"), "form_label": "D0120 – Periodic Oral Exam"},
    {"key": "d0150", "label": "D0150 – Comprehensive Oral Exam", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0150"), "form_label": "Comprehensive exam D0150"},
    {"key": "d0171", "label": "D0171 – Re-eval – Post-op Office Visit", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0171"), "form_label": "D0171 – Re-eval – Post-op Office Visit"},
    {"key": "d0180", "label": "D0180 – Comprehensive periodontal evaluation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0180"), "form_label": "D0180"},
    {"key": "d0210", "label": "D0210 – FMX", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0210"), "form_label": "Full-Mouth Xray D0210"},
    {"key": "d0220", "label": "D0220 & D0230 – Periapical x-rays", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0220", "D0230"), "form_label": "PAs-D0220 and D0230"},
    {"key": "d0274", "label": "D0274 – Bitewing x-rays", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0274", "D0272"), "form_label": "Xray_Bitewings"},
    {"key": "d0330", "label": "D0330 – Panoramic x-ray", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330"), "form_label": "Panoramic Xray D0330"},
    {"key": "d0351", "label": "D0351 – 3D photographic image", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0351"), "form_label": "D0351 – 3D photographic image"},
    {"key": "d1110", "label": "D1110 – Prophylaxis - Adult", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1110"), "form_label": "D1110 Prophylaxis Adult"},
    {"key": "d1120", "label": "D1120 – Prophylaxis - Child", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1120"), "form_label": "D1120 – Prophylaxis - Child"},
    {"key": "d1206", "label": "D1206 – Fluoride Varnish", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1206", "D1208"), "form_label": "Fluoride D1206"},
    {"key": "d1208", "label": "D1208 – Fluoride", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1208", "D1206"), "form_label": "D1208 - Fluoride"},
    {"key": "d1351", "label": "D1351 – Sealants", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1351"), "form_label": "Sealants D1351"},
    {"key": "d1354", "label": "D1354", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1354"), "line_start": True, "form_label": "D1354"},
    {"key": "d1510", "label": "D1510 – Space Maintainer - unilateral – per quad", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1510"), "form_label": "D1510 – Space Maintainer - unilateral – per quad"},
    {"key": "d1526", "label": "D1526 & D1527 – Space Maintainer – bilateral per arch", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D1526", "D1527", "D1516"), "form_label": "D1526 & D1527 – Space Maintainer – bilateral per arch"},
    {"key": "d2391", "label": "D2391 – D2394 – Composite / Resin Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2391", "D2392", "D2393", "D2394", "D2331"), "form_label": "D2391 – D2394 – Composite / Resin Fillings"},
    {"key": "d2160", "label": "Fillings", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2160", "D2140"), "line_start": True, "form_label": "Fillings"},
    {"key": "d2194", "label": "Amalgam D2194", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2194"), "form_label": "Amalgam D2194"},
    {"key": "d2520", "label": "Inlay D2520", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2520"), "form_label": "Inlay D2520"},
    {"key": "d2740", "label": "Replacement_FrequencyCrown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2740"), "aliases": ["Replacement Frequency Crown", "Replacement_Frequency Crown"], "form_label": "Replacement Frequency:Crown"},
    {"key": "d2920", "label": "D2920 – Recement of Crown", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2920"), "form_label": "D2920 - Recement of Crown"},
    {"key": "d2991", "label": "D2991", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2991"), "line_start": True, "form_label": "D2991"},
    {"key": "d2950", "label": "D2950 – Core build up", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D2950"), "form_label": "Core Buildup (D2950) %"},
    {"key": "d3310", "label": "D3310 – Endo therapy, anterior tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3310"), "form_label": "D3310"},
    {"key": "d3320", "label": "D3320 – Endo therapy, bicuspid tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3320"), "form_label": "D3320"},
    {"key": "d3330", "label": "D3330 – Endo therapy, molar tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3330"), "form_label": "D3330"},
    {"key": "d3332", "label": "D3332 – Incomplete endodontic therapy, inoperable,", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3332"), "form_label": "D3332"},
    {"key": "d3346", "label": "D3346 – Retreatment of previous root canal therapy on anterior", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3346"), "form_label": "D3346"},
    {"key": "d3347", "label": "D3347 – Retreatment of previous root canal therapy molar", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D3347"), "form_label": "D3347"},
    {"key": "d4249", "label": "D4249 – Clinical crown lengthening hard tissue", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4249"), "form_label": "D4249"},
    {"key": "d4240", "label": "D4240 – Gingival flap procedure including root planning four or", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4240"), "form_label": "D4240"},
    {"key": "d4260", "label": "D4260 – Osseous surgery, for or more contiguous teeth or tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4260"), "form_label": "D4260"},
    {"key": "d4261", "label": "D4261 – Osseous surgery, one of three contiguous teeth or tooth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4261"), "form_label": "D4261"},
    {"key": "d4263", "label": "D4263 – Bone Replacement graft Retained natural tooth first site", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4263"), "form_label": "D4263"},
    {"key": "d4264", "label": "D4264 – Bone replacement graft retained natural tooth – each", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4264"), "form_label": "D4264"},
    {"key": "d4266", "label": "D4266 – Guided tissue regeneration – resorbable barrier, per site", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4266"), "form_label": "D4266"},
    {"key": "d4267", "label": "D4267 – Guided tissue regeneration – non resorbable barrier per", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4267"), "form_label": "D4267 – Guided tissue regeneration – non resorbable barrier per site"},
    {"key": "d4341", "label": "D4341 – Scaling & Root Planing", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4341"), "form_label": "Scaling Root Planing"},
    {"key": "d4342", "label": "D4342 – Scaling & Root Planing 1-3 teeth", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4342"), "form_label": "D4342 – Scaling & Root Planing 1-3 teeth"},
    {"key": "d4346", "label": "D4346 – Full Mouth Scaling after Oral Eval", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4346"), "form_label": "D4346"},
    {"key": "d4381", "label": "D4381 – Arestin", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4381"), "form_label": "Arestin D4381 %"},
    {"key": "d4921", "label": "D4921 – Gingival Irrigation", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4921"), "form_label": "D4921 Gingival Irrigation"},
    {"key": "d4355", "label": "D4355 – Full Mouth Debridement", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4355"), "form_label": "Full Mouth Debridement D4355"},
    {"key": "d4910", "label": "D4910 – Perio Maintenance – must be at least 90 days after SRP", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D4910"), "aliases": ["D4910 – Perio Maintenance"], "form_label": "D4910 - Perio Maintenance - must be at least 90 days after SRP"},
    {"key": "d5110", "label": "Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5110", "D5120"), "line_start": True, "form_label": "Dentures"},
    {"key": "d5211", "label": "Partial Dentures", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5211", "D5212", "D5213", "D5214"), "line_start": True, "form_label": "D5211 Partial Dentures"},
    {"key": "d5940", "label": "D5940", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5940"), "line_start": True, "form_label": "D5940"},
    {"key": "d5760", "label": "D5760 – Denture Reline – Lab", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5760"), "form_label": "D5760"},
    {"key": "d5761", "label": "D5761 – Denture Reline - Chairside", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5761"), "form_label": "D5761"},
    {"key": "d5510", "label": "D5510 – Denture Repair – Repair complete denture base", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D5510"), "form_label": "D5510"},
    {"key": "d6250", "label": "Bridges", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6250", "D6240", "D6245"), "line_start": True, "form_label": "Bridges"},
    {"key": "d6010", "label": "Surgical placement of implant body", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010", "D6194"), "form_label": "D6010"},
    {"key": "d6100", "label": "D6100 – Implant Removal by report", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6100"), "form_label": "D6100"},
    {"key": "d6104", "label": "D6104 – Bone graft at time of implant placement", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104"), "form_label": "D6104 Bone Graft at time of impant placement"},
    {"key": "d6058", "label": "Implant Abutment", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6058", "D6056", "D6057", "D6065"), "line_start": True, "form_label": "Implant Abutment (D6058)"},
    {"key": "d6067", "label": "Implant Crown/Bridge", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6067", "D6065", "D6066"), "line_start": True, "form_label": "Implant Crown/Bridge (D6067)"},
    {"key": "d9932", "label": "D9932 – Cleaning and Inspection of removable complete", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9932"), "after": "Implant Crown/Bridge", "form_label": "D9932"},
    {"key": "d9933", "label": "D9933 – Cleaning and Inspection of removable complete", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9933"), "after": "D9932 – Cleaning and Inspection of removable complete", "form_label": "D9933"},
    {"key": "d9934", "label": "D9934 – Cleaning and Inspection of removable partial denture,", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9934"), "form_label": "D9934"},
    {"key": "d9935", "label": "D9935 – Cleaning and Inspection of removable partial denture,", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9935"), "after": "D9934 – Cleaning and Inspection of removable partial denture,", "form_label": "D9935"},
    {"key": "d7140", "label": "D7140 – Extraction, erupted tooth, or exposed root", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140"), "form_label": "D7140"},
    {"key": "d7210", "label": "D7210 – Extraction, erupted tooth requiring removal of bone and", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210", "D7240"), "form_label": "D7210"},
    {"key": "d7220", "label": "D7220 – Removal of impacted tooth soft tissue", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220"), "form_label": "D7220"},
    {"key": "d7230", "label": "D7230 – Removal of an impacted tooth – partially bony", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230"), "form_label": "D7230"},
    {"key": "d7240", "label": "D7240 – Removal of an impacted tooth – completely bony", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240"), "form_label": "D7240"},
    {"key": "d7250", "label": "D7250 – Removal of residual tooth roots (cutting procedure)", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7250"), "form_label": "D7250"},
    {"key": "d7510", "label": "D7510 – Incision and drainage of abscess – intraoral soft tissue", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7510"), "form_label": "D7510"},
    {"key": "d7953", "label": "D7953 – Bone replacement graft for ridge preservation per site", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953"), "form_label": "D7953"},
    {"key": "d7960", "label": "D7960 – Frenulectomy also known as frenectomy or frenotomy", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7960", "D7961", "D7962"), "form_label": "D7960"},
    {"key": "ortho_coverage", "label": "Coverage", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080", "D8090", "D8010"), "aliases": ["Ortho Coverage"], "after": "Lifetime Maximum", "line_start": True, "form_label": "Coverage"},
    {"key": "d8080", "label": "D8080 – Comprehensive Orthodontic Treatment of the", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8080"), "form_label": "D8080"},
    {"key": "d8090", "label": "Is D8090 Comprehensive orthodontic treatment of the adult", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8090"), "form_label": "D8090"},
    {"key": "d8040", "label": "D8040 - Limited orthodontic treatment of the adult dentition", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D8040"), "form_label": "D8040 - Limited orthodontic treatment of the adult dentition"},
    {"key": "d9110", "label": "D9110 – Emergency Palliative treatment", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9110"), "form_label": "D9110"},
    {"key": "d9230", "label": "D9230 – Analgesia / Nitrous", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9230"), "form_label": "Analgesia/Nitrous D9230"},
    {"key": "d9311", "label": "Consultation D9311", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9311"), "form_label": "Consultation D9311"},
    {"key": "d9944", "label": "D9944 – Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9944"), "form_label": "Occlusal Guard D9944"},
    {"key": "d9945", "label": "D9945 Occlusal Guard", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9945"), "form_label": "D9945"},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: the Frequency / Age Restriction / History
# flags of the "Jefferson Dental" tab (12/2026). Coverage % is on every row.
# D4341's Age Limit is not a quad count on Jefferson's sheet: the quads are
# its own question ("Restricts to only 2 quads per day?").
_FREQUENCY_CODES = {
    "D0120", "D0140", "D0150", "D0171", "D0180", "D0210", "D0274", "D0330",
    "D0351", "D1110", "D1120", "D1206", "D1208", "D1351", "D1354", "D1510",
    "D1526", "D2160", "D2194", "D2391", "D2520", "D2740", "D2920", "D2950",
    "D2991", "D3320", "D3332", "D3347", "D4240", "D4249", "D4261", "D4263",
    "D4264", "D4266", "D4267", "D4341", "D4342", "D4346", "D4355", "D4381",
    "D4910", "D5110", "D5211", "D5510", "D5940", "D6058", "D6067", "D6104",
    "D6250", "D7220", "D7250", "D7510", "D7960", "D8040", "D9230", "D9311",
    "D9932", "D9933", "D9934", "D9935", "D9944", "D9945",
}

_AGE_LIMIT_CODES = {"D1206", "D1208", "D1351", "D1354", "D2991", "D8090"}

_HISTORY_CODES = {"D0120", "D0140", "D0150", "D0171", "D0210", "D0274", "D0330", "D0351", "D1110", "D1120", "D1206", "D1208", "D1351", "D1354", "D1510", "D1526", "D2194", "D2391", "D2520", "D2740", "D2920", "D2991", "D4341", "D4342", "D4346", "D4910", "D5110", "D5211", "D5940", "D6250", "D8040", "D9311", "D9932", "D9933", "D9934", "D9935"}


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
    "term_date", "d0120", "d2391", "d2740",
}
