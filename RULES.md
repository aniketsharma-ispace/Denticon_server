# Toolkit comparator rules (Star and Smile Partners)

Rules marked **[11/16]** were added for the 11/16 Star review (claims after the sheet was verified, ortho age limits, Group Name spacing; Smile takes the Group Name rule only). Rules marked **[11/12]** were added for the 11/12 Smile review (D4341 quads default, Fluoride history). Rules marked **[11/09]** port Smile Toolkit rules (11/02–11/05) to Star. Rules marked **[11/04]** were added for the 11/04 Smile review (Premier Lite fee schedules; the not-required fields removed; D0220 periapical frequency). Rules marked **[11/03]** were added for the 11/03 Smile review (out-of-network benefits). Rules marked **[11/02]** were added for the 11/02 Smile review. Rules marked **[NEW]** were added in version 10/28. Rules marked **[10/26]** and **[10/23]** were added in earlier versions. Rules marked **[CLARIFIED]** keep their meaning but state how the code applies them.

The rules live in each client’s `portals/delta_toolkit.py` (reading the Toolkit JSON) and `carriers/delta_toolkit/` (the audit; Toolkit-only rules are in its `rules.py`), under `sabrina/star_dental/` and `sabrina/smile_partners/`.

## Star only

- **Ported from Smile [11/09]:** these Smile Toolkit rules now apply to Star too, worded as in the Smile section below:
  - **Frequency one sentence at a time, and age bands** (Smile 11/05): a code's frequency comes only from a sentence of its limitation entry that applies to it; an age-banded sentence uses the band holding the patient's age on the export date (from the selected member's birthdate and `captured_at`). With no birthdate the whole sentence is read as before. **[11/11]** Replaced, as on Smile, by the higher age band whenever two bands state different frequencies (see “Higher age band” in the Smile section).
  - **D0220 periapicals** (Smile 11/04): “periapical x-rays” / “periapical radiographs” give D0220 its frequency. The full-mouth/panorex sentence still belongs to D0210 and D0330 only.
  - **Frequency wording** (Smile 11/02): a count tied to the lifetime in any wording is a lifetime limit (“one per tooth per lifetime” → 1XLifetime, “twice per lifetime” → 2XLifetime); “once in any five consecutive calendar years” → 1X5Years. A “$1,500 per lifetime” maximum is never read as a frequency, and the loose “once … lifetime” reading is used only when the sentence states no period of its own.
  - **History** (Smile 11/02): the routine **Exam** row (D0120) is the history of D0120, D0140 and D0150, and the **Bitewings** row (D0272) is D0274's; a code with its own row keeps it. A routine row whose **Eligible** column reads Yes gives **NH**, and the FMX/Pano share never puts a date on an eligible code. Every service date is kept, newest first, and the sheet's wrapped History cell (“08/31/2026;” / “04/20/2026”) is read whole; history compares as sets of dates. This replaces Star's “history is never shared” and “latest date only”. **[11/12]** The **Fluoride** row is D1206's and D1208's, as on Smile.
  - **Which network's benefits** (Smile 11/03–11/04, replaces the In-Network-only choice above): a Premier Fee Schedule → **Premier Dentist** (a Premier Lite one — “Lite”, “LITE Pr”, “PremLT” — is PPO); In Network **Out** or a **UCR** Fee Schedule → Nonparticipating Dentist; otherwise PPO Dentist. A sheet that contradicts itself (Premier + Out, UCR + In) is a mismatch on its In Network row, and the legend names the network and what chose it. Premier uses the PPO maximums and deductibles unless the export lists its own; an export with no `out_of_network` data at all keeps PPO for a Premier sheet and the legend says to re-export. Out-of-network sheets keep the rules below.
  - **Single-network exports [11/09, Star review: Jeanne Norcross, Kenneth Krupp]:** extension 1.53+ (11/05) asks PPO / Premier / Non-participating before the crawl and exports that network's figures alone, as each lookup's own figures, with no `out_of_network` entries; it records the pick as `network_choice` and names it in `selected_network`. When that network is the sheet's, its figures (percentages, maximums and deductibles, ortho age) are read directly. The identity gate then expects the sheet's network instead of PPO Dentist; an export of another network fails it with a note naming the network to re-export. Exports without `network_choice` keep the rules below. (Both Out sheets were refused with “expected PPO Dentist”, so all 188 rows were not comparable.)
  - **UI order** (Smile 11/02): sections, fields and CDT rows follow the Star Sabrina PDF top to bottom: Patient/Subscriber (Relationship after Member ID, Eligibility last), Insurance (OON Benefits after In Network), Maximums & Deductibles, Plan Provisions, Orthodontics, Clauses (Missing Tooth, Major Services Paid on Prep or Seat, Posterior Composites, Posterior Crowns), Confirmations, Age Limits, then the Benefit Details codes in Sabrina's order (D0220, D0230, D0240, D0150, D0120, D0140, D1110, D1120, … D6240, D6245, D9110 … D9947, D3221 … D4921, D6010 … D6058, D7140 … D7953, D8080 … D8680).
- **Claims after the sheet was verified [11/16, Star review: Jeanne Norcross, Lisa Rawlinson, Matthew Frauenshuh]:** the sheet's verification date is the embedded Delta page's “Verification Date” (or “information available on …”), else its Appointment Date (a sheet verified by ticket fax has no Delta page). Only when the export holds claims dated **on or after** that date (routine-procedure `serviceDates` and every lookup's `utilization_history`), which the sheet could not show:
  - **History:** the portal's dates on or after the verification date are left out, unless the sheet lists them; with none left the portal reads NH. The row's note names the dates left out. Lisa's exam history (10/26, 10/12 against a sheet verified 10/12 19:15) and Jeanne's D0274 (10/27) now match NH. Matthew's still mismatches: 04/30/2026 predates his sheet.
  - **Paid to Date** (yearly max, individual and family deductible, ortho used and ortho deductible met): a disagreeing amount is not comparable, with a note naming the later claims. A matching amount stays a match; with no later claims the amounts are compared as before (Kenneth Krupp).
  - A claim dated on the verification day counts as later: it is not yet processed when the sheet is verified.
- **Ortho age limits [11/16, Star review: Leonard Pojednic, Matthew Frauenshuh]:** a Subscriber or Dependent Age Limit that differs from `orthoAgeLimitConfig` still matches when:
  - the config's rule for that member type is **Birth Day** and the sheet states one less: the config gives the birthday coverage ends (19), the sheet the last covered age (18, as the plan's “covered for age 18 and under”);
  - the sheet's Subscriber Age Limit is 0 and the config's subscriber max age is 19 or less: adult ortho is not covered.
  Other rules (“Banding Date Continues Treatment”, Kenneth Krupp) keep the exact comparison.
- **Group Name spaced differently [11/16, Matthew Frauenshuh]:** Group Name matches when both sides spell the same letters and digits once spaces and punctuation are ignored (“Smith Hosp itality , LLC” vs “Smith Hospitality, LLC”).
- **“Optional” is not 0% [11/16, user decision]:** an Optional code keeps the shared “Optional coverage” rule (the % of a covered sibling, then the category row). A sheet 0 against it stays a mismatch (Matthew Frauenshuh's D2740 and D9310).
- **Out-of-network sheets [NEW]:** a sheet whose In Network is **Out** records the plan's **Nonparticipating Dentist** benefits, and is compared with them instead of the PPO ones. The audit's Toolkit legend names the network used.
  - A code's % (and its Not Covered status and waiting period) comes from its `out_of_network` entry naming Nonparticipating Dentist. A network the plan offers but no lookup lists separately shares the PPO bucket, so the PPO figure applies. A code with no entry while other codes have one is not comparable.
  - An Optional code inherits from a Nonparticipating sibling, then from that network's own category rows; PPO category rows are never used for it.
  - Maximums and deductibles come from the export's `out_of_network.maximums_and_deductibles` rows for that network, or from the PPO table when it names that network (`maximums_and_deductibles.networks`) or `maximums_shared_with_ppo` is set. Exports made before extension 1.45 hold the PPO table alone: the 10 maximum/deductible amount rows are then not comparable, with a note to re-export.
  - Any other In Network answer, or none, is compared with PPO Dentist as before.
- **Frequency alias:** “No Frequency” equals “Frequency not available” on the Toolkit path. If both sides use an alias it’s a match. If only one does and the other states a real limit, it’s a mismatch.
  - **[10/26]** “Pre-D” is not a limit. Pre-D against an alias is not comparable.
  - **[NEW]** A portal “Frequency not available” against a real sheet limit is not comparable: the Toolkit states no frequency sentence for that code, which is silence, not proof the sheet is wrong (e.g. a sheet 1X36Months for fillings). A sheet alias against a real portal limit, and a portal “No Frequency” against a real sheet limit, are still mismatches.
- **Portal frequency Not Covered/NC/N/C:** the row matches if the sheet says 0, 0%, NC, N/C, not covered, no frequency or none. Any other sheet value is not comparable.
- **Subscriber Age Limit:** a sheet value of 0 or 00 with a blank portal is a forced match.
- **Age limit “NC”:** a sheet “NC” with a blank portal is not comparable.
- **Payer ID:** compared as a set, split on , ; / |. DDPOH is treated as DDPO, and any overlap is a match.
- **Payer ID source:** the claim payer ID wins over the display field (e.g. 07000 over DDMN). The fallback is the site domain: deltadentalmi.com gives DDPMI, deltadentalin.com gives DDPIN, any other deltadental*.com gives DDPOH.
  - **[10/26]** When the claim payer ID lists several IDs (e.g. “DDPOH, DDPMI, DDPIN”), it is narrowed to one, the way Smile reads the payer: the ID the plan names in the display fields (payorId, payor_id, payor_plan_id, plan), else the one the website domain gives. If neither names an ID in the list, the whole list is compared as a set, as before.
- **CDT % blank on both sides:** it’s a match if the code was requested and didn’t fail in the crawl.
- **SRP Quads per day:**
  - The value comes from a D4341 limitation sentence that names quadrants plus same date/per day.
  - **[CLARIFIED]** On the Toolkit path, the sentence is taken from D4341’s own record or from any other place in the Toolkit JSON where a sentence names D4341 or scaling and root planing (e.g. `ortho_information.notes`).
  - The cap phrase must read “limited to / maximum of / no more than / up to” one to five.
  - If the Toolkit has nothing, it falls back to the embedded Delta PDF.
  - Both paths need exactly one distinct value, otherwise the row stays blank.
- **D0150 freq per provider [10/26]:** read from D0150’s own limitation sentences. A sentence scoped per provider/dentist/office/location/practice gives its frequency; otherwise the portal value is “Frequency not available”, compared under the frequency alias rule. Non-Toolkit exports are not read.
- **Eligibility Term Date [10/26]:** blank on both sides is a match when the Toolkit member is Active (no termination on either side). Otherwise it stays not stated.
- **Share-frequency confirmations:** D0120/D0140, D0210/D0330 and D1110/D4910.
  - Yes if both have the same counted frequency, No if they differ.
  - For D1110/D4910 with no perio frequency, it reads the prophy sentence: “in addition” gives No; a sentence naming periodontal maintenance/prophylaxes (or D4910) gives Yes. **[NEW]** A sentence that never mentions periodontal maintenance (“Prophylaxes (cleanings) are payable three times per calendar year.”) gives no answer, so a sheet value is not comparable (it used to be Yes).
  - **[NEW]** For D1110/D4910, a cleaning sentence that grants periodontal prophylaxes or maintenance on top of the cleanings (“Two additional periodontal prophylaxes are payable…”, “…in addition to periodontal maintenance”) gives No first, even when both counts are equal.
- **Posterior crown downgrade [10/23]:**
  - **No** if the JSON says “Posterior porcelain or resin crown(s) are covered services”. “Covered benefits” is read the same way.
  - **Yes** if the JSON says posterior porcelain or resin crowns are not covered.
  - Yes is also given for an explicit downgrade sentence: one that combines porcelain/ceramic/veneer, posterior/molar/bicuspid and full cast/optioned/alternate/downgrad, and isn’t a “covered” sentence.
  - Order of checks: not covered → Yes, then a downgrade sentence → Yes, then covered → No. Otherwise it stays blank.
  - Sentences are read from Exclusions and Limitations and from every code lookup’s limitations.
- **Age limits:** these come from orthoAgeLimitConfig filtered by the selected network.
  - Subscriber uses subscriberMaxAge.
  - Dependent uses minorMaxAge, then dependentMaxAge.
  - childMaxAgeLimit (26) is deliberately not used.
- **Family deductible:** if exported as 0 while the individual deductible is set, it’s derived as 3 × individual.
- **Frequency phrases added over Smile:**
  - D9110 matches only “emergency examinations/exams”.
  - D4341 matches either word order.
  - D6056/57/58 match “implants and/or the restorations”. **[11/25]** Smile now does the same (user: D6057/D6058 are 1X5Years). **Superseded for Smile 12/03** (see the last section): Smile's D6057 / D6058 are "Frequency not available"; Star keeps 11/25.
  - D9944 also matches “night guard/nightguard”.
  - **[10/26]** D1516 matches “space maintainers”, D2642 “cast restorations/onlays”, D2750 “cast restorations/crowns”, D6240 “bridgework”, and D9946 “occlusal guard/night guard/nightguard”. The 10/23 crawl attaches these sentences to the codes themselves.
- **“no age limitation” sentence:** it becomes 99.
- **D4910 frequency:** it is never inherited from D1110 (Smile does this).
- **Sheet constants:**
  - Age Limit rows exist only for D1206, D1208 and D1351.
  - History rows exist for 12 codes: D0120, D0140, D0150, D0210, D0274, D0330, D1110, D1206, D1208, D1351, D4341 and D4910.
  - 17 codes get no Frequency row: D3221, D3310, D3330, D3346, D3348, D4260, D4921, D7140, D7210, D7230, D7240, D7310, D7953, D8080, D8090, D8220 and D8680.
  - Critical keys include D0120, D2391 and D2740, plus term_date.
- **Parser:**
  - D2610 “Pre-D” printed in both the Frequency and % cells counts as the %.
  - Reversed labels like “Periodic Exam D0120” are matched by CDT token inside the Benefit Details table only.
  - Ortho Max and Used are paired from the two-header layout.
- **12 codes with no phrase:** D0367, D2610, D5511, D5650, D5810, D5821, D5912, D6104, D6190, D9612, D9630 and D9947 always come out as “Frequency not available” unless the source names the code directly. **[NEW]** A real sheet frequency on those rows (and on D4910, which never inherits) is not comparable; it used to show as a mismatch.

## Smile only

- **“Frequency Not Available” / “Not Available”:** ~~equal only if both sides say it. There is no “No Frequency” alias.~~ **[12/07, user]** “No Frequency” and “Frequency not available” (or “Not Available”) are the same answer: any pairing of the two is a match (12/07 reviewer export, D1351, D1510, D6010: sheet No Frequency, Toolkit Frequency not available). One of them against a real limit is still a mismatch, either way round (D0330: sheet No Frequency, Toolkit 1X3Years). `carriers/delta_toolkit/audit.py` `_no_frequency_alike`.
- **SRP Quads per day [10/26]** (workbook “Smile Partner Dental” line 21): the sheet’s value is the number Sabrina prints in D4341’s Age Limit cell, shown as the row “D4341 Scaling Root Planing · Quads”. The portal value is only a same-day/per-day quadrant cap stated in the Toolkit JSON (e.g. “limited to two quadrants … on the same date of service”). A per-quadrant frequency (“once per quadrant in 24 months”) is not a cap. **[11/12, reviewer rule]** With no stated cap the portal value is **2** when the Toolkit shows D4341 covered, and blank when it is not covered; a sheet count against a not-covered D4341 is a mismatch (0/NC agrees), and an export without a D4341 lookup reads Not on portal (Max Entrekin: sheet 2 had read Not on portal). This replaced the 10/28 rule (no cap → Not on portal). Star keeps its own rule (stated cap, then the embedded Delta PDF; user decision 11/12). The identity gate still makes it not comparable.
- **Age limit of a code the Toolkit marks Not Covered [NEW]:** the portal age reads “Not Covered”, as the code’s frequency already does. A sheet age of 0, 00, NC, N/C or Not Covered matches; a positive age is a mismatch; anything else is not comparable. A blank sheet age stays not stated.
- **When Is First Perio Maintenance Allowed After SRP? [10/26]** (workbook line 74): the portal value is only an N-day post-operative period stated in one of D4910’s own limitation sentences that names periodontal treatment, read as “N Days”. Otherwise the portal side stays blank and the row is not comparable; the sheet’s “Not available in web” is never matched against a blank portal.
- **D4910 frequency:** it inherits D1110’s frequency when D4910 has none. This is skipped if D4910 is Not Covered or the prophy sentence says “in addition to periodontal”.
- **Fallback CDT codes:** the first code the portal states wins. Toolkit is exact-code only. The sheet-to-portal fallbacks are:
  - D0220 → D0230
  - D0274 → D0272
  - D1206 ↔ D1208
  - D2160 → D2140
  - D2391 → D2331
  - D5212 → D5213
  - D6010 → D6194
  - D6750 → D6245
  - D7210 → D7240
  - D9243 → D9223 → D9222
  - D6057 → D6056
  - D6058 → D6065
  - Ortho: D8080 → D8090 → D8010
- **Plan-level % rows:** Preventative = D0120, Basic = D2160, Major = D2740. Smile also has a “Preventative in Yearly Max” row, which Star lacks.
  - **[CLARIFIED]** On the Toolkit path these read the exact code’s %. A Not Covered code gives 0%.
- **Sheet constants:**
  - Age Limit rows exist for D1206, D1208, D1351, D1510 and D8080.
  - History rows exist for the same 12 codes as Star plus D1510.
  - No Frequency rows for D3310, D7140, D7210, D9230, D9243, D8080 and D8090.
- **The D8080 age row** reads the plan-level ortho age instead of the procedure.
- **Fixed “DD INS” code set:** 59 codes. Any not already on the sheet are added as portal-only, Toolkit-only rows.
- **Payor ID:** the display field’s payorId wins, with plain ID comparison and no DDPO/DDPOH alias.
  - **[CLARIFIED]** The display field is read as `payorId` or `payor_id`.
- **Deductible and max:** there is no 3× family deductible rule.
- **Critical keys:** this list adds pct_prev, pct_basic and pct_major.
- **Not-required fields [11/04, replaces 11/02]:** Fee Schedule, Insurance Phone and Eligibility Term Date are not compared and no longer appear on the UI (the reviewer marked them not required; 11/02 had kept them, with the JSON side copied from Sabrina). The sheet's Fee Schedule is still read, because it decides which network's benefits are compared (below).
- **UI order [11/02]:** sections, fields and CDT rows follow the Sabrina PDF top to bottom: Patient/Subscriber (Relationship after Member ID, Eligibility last), Insurance, Maximums & Deductibles, Plan Provisions, Orthodontics, Clauses (Missing Tooth, Preventative in Max, Major Services Paid on Prep or Seat, Posterior Composites, Posterior Crowns, Perio After SRP), then the Benefit Details codes in Sabrina's order. D4381 Arestin is printed on the sheet but is not compared: the comparator audits the workbook's “Smile Partner Dental” code list.
- **Which network's benefits [11/03, extends the 11/02 Premier rule]:** the sheet decides, in this order:
  1. A Fee Schedule naming Premier (“MI - DD Prem Reg6”, “MI Delta Premier Region 6”) → the plan's **Premier Dentist** benefits. A bare “Pr” (“MI - DD LITE Pr Reg6”) is not Premier: those sheets carry the PPO figures. A Premier fee schedule on a sheet whose In Network says **Out** still compares Premier, and the In Network row is a mismatch naming the conflict.
     **[11/04]** A **Premier Lite** schedule is not Premier: it carries the **PPO Dentist** benefits (Anna Tucker, “MI Delta Premier Lite Region 4”, was compared under Premier). From the office's fee schedule table:
     - Premier benefits: “#4 MI - DD Prem Reg6”, “MI Delta Premier Region 6”, “MI Delta Premier Perio”, “#199 MI - DD Prem Perio”.
     - PPO benefits: “#3 MI - DD LITE Pr Reg6”, “MI Delta Premier Lite Region 6”, “MI Delta Premier Lite Perio”, “#99 MI Delta Premier Lite Region 4”, “#203 MI - DD PremLT Perio”.

     Lite is checked first, since these schedules also name Premier: the word “Lite”, or “Prem”/“Premier” followed by “Lite” or “LT”. A Premier Lite sheet whose In Network says Out is compared out of network, like any PPO sheet (rule 2).
  2. In Network **Out**, or a **UCR** fee schedule (“IL General UCR”, “James Island UCR”) → the plan's **Nonparticipating Dentist** (out-of-network) benefits. A UCR fee schedule on a sheet whose In Network says **In** is flagged the same way.
  3. Anything else → PPO Dentist, as before.

  The audit's Toolkit legend names the network used and what chose it.
  - A code's % (and its Not Covered status and waiting period) comes from its `out_of_network` entry naming that network. A network the plan offers that no lookup lists separately is paid from the PPO bucket, so the PPO figure applies. A code with no entry while other codes have one is not comparable. An Optional code falls back to that network's category rows.
  - Maximums and deductibles: Premier uses the PPO table unless the export lists Premier rows of its own. Out of network uses the export's `out_of_network.maximums_and_deductibles` rows for Nonparticipating Dentist, or the PPO table when it names that network (`maximums_and_deductibles.networks`) or `maximums_shared_with_ppo` is set. Otherwise (exports before extension 1.45) the 10 maximum/deductible amount rows are not comparable, with a note to re-export, as in Star.
  - An export with no `out_of_network` data at all (made before 10/23) cannot state Premier or out-of-network figures: it keeps the PPO comparison and the legend says to re-export.
- **History [11/02]:** each code's history is the dates billed under it, read as below. (The 11/10 shared-pairs rule is Delta Dental of Missouri's; see that section.)
  - The Toolkit's routine **Exam** row (looked up as D0120) is the history of D0120, D0140 and D0150; its **Bitewings** row (looked up as D0272) is D0274's. A code with its own row keeps it. This reverses the earlier code-specific bitewing reading.
  - **[11/12]** Its **Fluoride** row (looked up as D1208) is the history of D1206 and D1208, so a D1206 lookup with no history of its own takes the row's dates, and an Eligible Yes makes both NH (Max Entrekin: D1206 read blank while the sheet and website showed 09/23/2026, 03/12/2026). Star too.
  - A routine row whose **Eligible** column reads Yes gives **NH**, whatever dates it or the code's own lookup list, and the panorex never takes a date from an eligible FMX row.
  - Every service date is kept, newest first and joined with “, ”, on the portal side. The sheet's wrapped History cell (“08/31/2026;” / “04/20/2026”) is read whole, so both sides show every date; history compares as sets of dates.
- **Posterior crowns [11/02]:** “Posterior porcelain or resin crowns are covered benefits/services” anywhere in the export (Exclusions and Limitations, or any code lookup's limitations) answers “Are Posterior Crowns Downgraded?” with **No**. Without it, an explicit downgrade sentence on D2740 still gives Yes; otherwise the answer stays blank. A sheet answer of “Not Available In Web” against a stated Yes/No is a mismatch: the website does state it.
- **Frequency wording [11/02]:** a count tied to the lifetime in any wording is a lifetime limit (“Limited to one per tooth per lifetime” → 1XLifetime, not only “once”); “once in any five consecutive calendar years” → 1X5Years.
- **D0220 periapicals [11/04]:** D0220's frequency is read from the sentence on periapical x-rays (“periapical x-rays” or “periapical radiographs”) under All Other Radiographs: “Periapical x-rays are limited to two x-rays per calendar year.” → 2X1Year (Timothy Zorn; it used to read Frequency not available). The full-mouth/panorex sentence beside it still belongs to D0210 and D0330 only.
- **One sentence at a time, and age bands [11/05]:** a limitation entry is split into sentences and a code's frequency is read only from a sentence that applies to it, so “Prophylaxis (cleanings) are payable twice per calendar year. … Full mouth debridement is payable once per lifetime.” gives D1110 (and D4910, which inherits it) 2X1Year, not the debridement's 1XLifetime. A sentence that states a limit per age band (“twice per calendar year for patients age 18 and under and once per calendar year for patients age 19 and over”) uses the band holding the patient's age on the export date, from the selected member's birthdate: D0274 for a 62-year-old is 1X1Year (Ronald Abramas). With no birthdate the whole sentence is read as before.
  - **Higher age band [11/11, team rule; Smile and Star, replaces the patient's band]:** when a code's sentences state two different frequencies for different age bands, in one sentence or in two (“Bitewing x-rays are payable once per calendar year age 14 and under.” / “… once in any period of 24 consecutive months age 15 and over.”), the frequency of the band with the higher ages is taken, whatever the patient's age: Genelle Caldwell's D0274 is 1X24Months (it read the first sentence's 1X1Year). Bands stating the same frequency, and sentences without a band, read as before. Star applies the same rule (`sabrina/star_dental/portals/delta_toolkit.py`).
- **Frequency wording [11/10]:**
  - “once **per two calendar years** for age 15 and older” is a two-year span, like “in any two years” → 1X2Years (Stephen Kennedy's D0274 read Frequency not available). The same holds for “per N months”.
  - “Limited to **1** per tooth, per lifetime” → 1XLifetime. A bare digit counts only right after “limited to”, so a “$1,500 per lifetime” maximum is still not a frequency. When the lifetime limit is a separate sentence of the same entry (“Sealants are payable … age 14 and under. Limited to 1 per tooth, per lifetime.”), the whole entry is read once no single sentence gives a frequency (Stephen Kennedy's D1351).
  - D4341's sentence is found in either word order: “Root planing and scaling …” or “**Scaling and root planing** procedures are payable once in any 24-month period per area” → 1X24Months (Bri'Onna Williams).
- **OON Benefits [11/10, as Star 11/09]:** a plan whose network list (`networks.offered_by_plan` / `available_in_output`) names a non-participating network (“Nonparticipating Dentist”, “MN Non-NPF Non Par Dentist”, and from 11/18 “Non-PPO Dentist”) has OON benefits, even with no non-participating note on the coverage page (Bri'Onna Williams read blank).
- **Extension 1.53+ single-network exports [11/10, as Star 11/09]:** an export with `network_choice` holds one network's figures alone, as the lookups' own figures. When it is the sheet's network (rule above: Premier fee schedule → Premier Dentist, In Network Out / UCR → Nonparticipating Dentist), they are read directly and the comparison runs (Ty Keenum: “AL Delta Premier GP” sheet, Premier export, was blocked by “expected PPO Dentist”). An export of another network is blocked, and the message names the network to re-export. Older exports keep the PPO Dentist gate.
- **Names spaced differently [11/10]:** in the identity gate and the Patient Name row, two names whose differing parts spell the same letters are the same person: “Lynette LaPointe” vs “LYNETTE LA POINTE”, “De La Cruz” vs “DELACRUZ”. Different letters still fail (“LaPointe” vs “POINTE”).
- **Patient Name misspelled on the sheet [11/30, Ahkira Houie]:** the identity gate's short-form rule (the Delta benefit page inside the same PDF prints exactly the portal's name) also accepts a sheet name with one word one letter off a portal word (a letter added, dropped, changed, or two neighbours swapped; both words 4+ letters), every other sheet word exact and at least one exact. The sheet's “Ahkia HOUIE” for the plan's “AHKIRA N HOUIE” blocked all 126 rows; the audit now runs, and the Patient Name row stays a **mismatch** with a note to correct the sheet. Two misspelled words, two letters off, a word under 4 letters (“Ann” vs “ANNA”), or no Delta page naming the portal's patient still fail the gate. Smile only.
- **Group Name starting with “Group” [11/10]:** the sheet label “Group #” (an alias of Group Number) is recognised only where the “#” is printed, so a Group Name value such as “Group Management Services, Inc.” is no longer mistaken for that label and read as blank (Ty Keenum; also Angela Wenz). “Group # 10130-0100” and “Group#” still give the Group Number. The same holds for “SSN#”.
- **Group Name spaced differently [11/16, as Star; user decision: the Star review's other 11/16 rules stay Star-only]:** Group Name matches when both sides spell the same letters and digits once spaces and punctuation are ignored (“Smith Hosp itality , LLC” vs “Smith Hospitality, LLC”).

## Shared Toolkit rules

- **Non-participating is every network but PPO and Premier [11/24, extension 1.63; user decision]:** the crawl's network pick matches **PPO Dentist** and **Premier Dentist** by those exact names, and **Non-participating** is any other network the plan names, whatever the state or plan calls it. Today's plan (Minnesota, 11/24) named it “MN Non-NPF Non Par Dentist” (`alternateName` “Nonparticipating Dentist”), and the crawl stopped with “This plan has no Nonparticipating Dentist network (it offers PPO Dentist, Premier Dentist, MN Non-NPF Non Par Dentist)”. This replaces the alias list of the 11/18 rule below. The Member Benefits tab is opened under the plan's own name or alternateName for it. The export still names the pick “Nonparticipating Dentist” in `selected_network`, so the comparators are unchanged.
- **Non-PPO Dentist is the Non-participating network [11/18, extension 1.58]:** Medicare Advantage PPO plans (Robert McDonald, 11/18) name their out-of-network bucket “Non-PPO Dentist” in the Toolkit API (`alternateName` “Nonparticipating Dentist”); the faxback PDF calls it “Nonparticipating Dentist”. A Non-participating crawl accepts either name (and “Non-participating Dentist”), and the export still names the pick “Nonparticipating Dentist” in `selected_network`. Before 1.58 the crawl stopped with “This plan has no Nonparticipating Dentist network (it offers PPO Dentist, Premier Dentist, Non-PPO Dentist)”. PPO never matches “Non-PPO Dentist”. A plan whose network list names “Non-PPO Dentist” also has **OON Benefits** (Smile and Star), as for the non-participating names in the OON Benefits rules.
- **Member ID:** read from memberAlternateId (the Toolkit's “Member Alternate ID”). A lone “N”, “N/A” or blank counts as absent. **[11/02]** Smile now reads it too; before, the Smile portal side was always blank.
- **Max vs deductible:** both rows share category “General”, so the max and ortho max require type == maximum. **[11/03]** Smile now does this too: Lisa Rawlinson's export lists the General deductible first, and it used to be read as a $50 annual maximum.
- **In Network [10/23]:**
  - It is **In** if the Fee Schedule in the Toolkit JSON contains “Delta Dental” or “Premier”.
  - It is **Out** if the Fee Schedule contains “UCR”. UCR is checked first, so “Delta Dental UCR” is Out.
  - The Fee Schedule is any JSON key named feeSchedule / fee_schedule / “Fee Schedule”, or a note line “Fee Schedule: …”.
  - With no Fee Schedule, or one with none of those words, In Network keeps the previous logic, which is the networks the coverage rows pay under.
- **Identity gate:**
  - Patient name, DOB, eligibility, group/client and the network must be exactly “PPO Dentist”. Any failure makes every row not comparable.
  - **[CLARIFIED]** Every one of these must be present on both sides and agree. A missing eligibility or group is a failure.
  - **[11/09, Star]** Except the sheet's eligibility: it is read from the Delta benefit pages Sabrina embeds in the PDF, and a sheet with none embedded (Matthew Frauenshuh, verified by ticket fax) cannot state it. That is no longer a failure; the Toolkit must still state eligibility, and the two must agree when both do. The network check for Star follows the single-network rule in the Star section.
  - **[11/09]** A report the gate blocks no longer shows the green “✓ No confirmed mismatches” verdict: the UI says the comparison was blocked and why.
  - The name check passes if the Delta page inside the PDF prints the portal’s name and the sheet’s name is a subset of it.
  - **[NEW]** Names are compared with apostrophes removed: the Toolkit prints O’Callaghan as OCALLAGHAN. (An apostrophe used to split the name and drop the “O” as an initial, failing the gate for every row.)
- **Failed CDT lookup:** it is not comparable, never a mismatch.
  - **[CLARIFIED]** Codes the Toolkit lists in `codes_not_in_portal` are treated like failed lookups.
- **Portal blank with the sheet filled:** it is not comparable.
- **Frequency source:**
  - A sentence is used only if it names the code or contains a whitelisted phrase for that code. There is no category inheritance.
  - The “(which include…)” aside is stripped.
  - **[NEW]** The exam codes (D0120, D0140, D0150, D0180) take “oral exams” as well as “oral examinations”, e.g. “Oral exams rendered by general dentists and pedodontists are payable twice per calendar year.”
  - A Not Covered code gets “Not Covered”.
- **Frequency conversion:**
  - “once … lifetime” becomes 1XLifetime.
  - “no limitation/no frequency” becomes No Frequency.
  - Calendar/benefit/plan/contract year or period becomes X1Year.
  - Per date of service or per day becomes X1Day.
- **Age limit:** the highest age in the sentence wins. Only D1206, D1208, D1351 and D1510 have age phrases.
- **D1110/D1120:** they share a frequency only when both are covered.
- **“Optional” coverage:** it inherits the % of a numeric sibling in the same top-level category, then the category row.
- **History:**
  - It is read per exact code, with one exception:
  - **Radiograph history** (Star since 10/23, **[NEW]** for Smile): FMX and Pano share history when a sentence mentions both full mouth and panorex/panoramic. A blank D0330 takes D0210’s date (and the reverse); a code with its own date keeps it. Bitewings (D0272/D0274) are not shared. **Superseded 12/02 by the Sharing Histories sheet (last section).**
  - Service dates come from the code’s own lookup (serviceDates / utilization_history) or its routine-procedure row.
  - A routine-procedure row with no dates becomes NH.
  - No row means not stated. A lookup’s `history_status: NO_HISTORY_ON_FILE` on its own is not turned into NH.
- **Waiting period:** active if the duration is greater than 0 and not satisfied, or the met-date is in the future.
- **Eligibility mapping:** active/eligible/yes/y gives Yes, and inactive/terminated/ineligible/no/n gives No.
- **Relationship mapping:** Subscriber becomes Self.
- **Major payment timing:** “seat date” gives Seat Date, and “prep” gives Prep Date.
- **No deductible:** “There is no deductible for this contract” sets every deductible to 0.
  - **[NEW]** So does a Maximums and Deductibles table that has rows but none of type Deductible: the table lists every accumulator the plan has. Exports made since 10/23 no longer carry the banner. An empty table says nothing.
- **Plan year start:** it is January when the accumulation type is calendar year.
- **Alternate benefit composite:** No only if “posterior composite resin restorations are covered services”, otherwise Yes. **Superseded 12/10 for Smile (user, App 379544):** Yes only when a sentence downgrades posterior composites (composite / resin, posterior / molar / bicuspid and amalgam / alternate benefit); nothing said is not stated (blank). Star unchanged.
- **Missing tooth clause:** Yes only if the “payment will be made to replace a tooth missing prior to the effective date” sentence is present.
- **OON benefits:** stated only if the notes say “non-participating” and “may be responsible for more than the percentage indicated”.
  - **[11/09, Star]** Also stated when the plan's network list (`networks.offered_by_plan`) names a non-participating network (“MN Non-NPF Non Par Dentist”, Lisa Rawlinson, whose notes carry no such sentence; from 11/18 also “Non-PPO Dentist”, Robert McDonald).
- **Deductible applies:** it is No when the deductible is 0 or the description exempts the category (“does not apply to…” or “except…”).
- **Ortho:**
  - Not covered if the % is “Not covered” or 0.
  - Payment timing is blanked when ortho isn’t covered.
  - Max type is “Lifetime” if isLifetime.
  - The age cap comes from the sentence “orthodontic age limit … covered for age N”. Otherwise it takes the highest positive cap for the “ppo dentist” network, then ortho_age_limit_under.

## Toolkit extension: the plan's own networks in the pop-up [12/07, extension 1.83]

- **The pop-up lists the networks the plan offers**, labelled as the page's tabs label them, instead of the fixed PPO / Premier / Non-participating. Each button keeps the network's name and alternateName, so a tab reading "Non-PPO Dentist" still matches the "Nonparticipating Dentist" buckets. With no network list captured, the three fixed choices are shown as before.
- **Only a non-participating name is Out** (Nonparticipating, Non-Par, Non-PPO, e.g. "MN Non-NPF Non Par Dentist"). PPO, Premier and every other network are In (user, 12/07). Before, every name that was not exactly PPO or Premier counted as Non-participating, so a plan offering "Michigan TriState Advantage" and "Nonparticipating Dentist" could not be crawled: PPO / Premier were refused ("This plan has no PPO Dentist network"), and Non-participating took both networks.
- **Another in-network network (option A, user 12/07):** a network that is neither PPO, Premier nor non-participating is crawled by its own names only (its tab, buckets and faxback column). The export records `selected_network` "PPO Dentist" and `network_choice` "other", so the server reads it as In and audits it as an in-network sheet with no server change; `plan_network` holds its real name ("Michigan TriState Advantage"). Every export now carries `plan_network`.
- Tests: `tests/js/toolkit_network_1207.test.js` (run by `tests/test_toolkit_extension_js.py`).

# Delta Dental of Missouri comparator rules (Smile Partners) [10/30]

The rules live in `sabrina/smile_partners/portals/delta_mo.py` (reading the export of providers.deltadentalmo.com, made by the extension’s `content_DD_MO.js`) and `sabrina/smile_partners/carriers/delta_mo/` (the audit, begun as a copy of `delta_dental/`; this portal’s own rules are in its `rules.py`). Star Dental has its own folder since 11/30 (next section), with the portal-reading rules only.

- **Recognized by** `carrier: "DELTA_MO"` (or a source naming Delta Dental of Missouri) and a `coverage_levels` list. The plan’s own insurer is the carrier name (a “Delta Dental South Carolina” plan is served by this portal too); the carrier row compares the Delta Dental brand.
- **Network:** each coverage row states PPO, Premier and out-of-network percentages. An Out sheet reads the out-of-network ones, an in-network sheet whose fee schedule names Premier (not Premier Lite) reads Premier, anything else PPO. **[11/10, team rule]** The export holds the PPO accumulators only; an Out sheet reads them too (the portal's Out of Network column states the same figures, and the team reads them: Evan Hopf). This replaced the 11/02 rule that left an Out sheet's maximums and deductibles not on portal.
- **Not covered:** a requested code with `listed: false` is missing from the plan’s coverage table, which lists every procedure the plan pays for. It reads Not Covered, frequency NC, and its age is 0 where the sheet states one. A code absent from `coverage_levels` altogether (exports made before the code was requested) is not stated. **[11/10]** Exception: orthodontic codes left out for a member of a plan whose member record reads Ortho coverage: Yes (an adult past the ortho age, Anna Hayes) keep the plan's ortho age; **[11/11, user decision]** their percentage is 0%, as for any code the table leaves out (Gaye Stewart-Tooson, Tammy Swank: 0 matches; Anna Hayes: 50% is a mismatch).
- **Frequency:** “N per Calendar/Benefit/Plan Year” is NX1Year, “N every K Months …” NXKMonths, “N every K Years” NXKYears, “N per Lifetime” NXLifetime, “N per Day” NX1Day. A listed code with no frequency is No Frequency. Any other wording is passed through and reads not comparable.
- **Age limit:** “0 to 18” is 0-18 (ceiling 18), “14+” is 14-99 (a floor, never “no limit”), none is 99. Orthodontic codes take the plan’s ortho age: “No age limit.” is 99, “Dependents through age 18.” is 18.
- **Date of birth:** the portal masks the year (“08/17/XXXX”). The year is the one that gives the stated age on the day the portal was read. The portal states no subscriber date of birth for a dependent; it is not on portal (the shared extraction would otherwise copy the patient’s), which the team confirms (11/10: keep it blank). **[11/11, team rule, Mahesh]** For a patient who is not the subscriber, that row is not checked (status not stated, with a note), so it no longer sits among the Fields To Review. **[11/10]** A dependent whose export lists no Self family member (Tia Hoehne) has the subscriber name not on portal rather than the patient's own.
- **History [11/10, team rule, Mahesh]:** a code's history is the dates billed under it plus those of its pair: D0120 and D0150 share, D0210 and D0330 share, D1206 and D1208 share. One way only: D1110 takes D4910's dates and D4341 takes D4342's (the sheets keep D4910 NH when the portal has prophies only). A limitation that says two codes share a limit (“also applies to D0330”, “shared with D1208”, “combined with D0150”) links them too. This replaced the 11/02 rule that nothing is shared. A sheet listing more dates than the portal still agrees where the dates overlap, and a sheet NH is held to the frequency window, as on the Delta Dental path (team confirmed 11/10: Evan's D0274 NH with only last year's date is right). (Placed in the DD Toolkit section by mistake on 11/10; moved here 11/12.) **Superseded 12/02 by the Sharing Histories sheet (last section).**
- **Maximums and deductibles:** read from the named accumulators (`amount`, `used`/`met`, `remaining`); exports made before `amount` take used + remaining, and the older row-list layout is read too. A table stating the annual maximum but no deductible means $0 deductibles. A family deductible the export does not state stays not stated (no 3× rule). An orthodontic deductible marked SHARED is not a separate one, so it is 0. **[11/02]** A plan whose member record reads Ortho coverage: No has an orthodontic maximum, used amount, deductible and deductible met of 0, in any network. **[11/10, team rule]** No orthodontic maximum or deductible in the table is 0 with 0 used. Paid to date is the accumulator's own used amount, which is the only figure under an Unlimited maximum (David Olea: $99).
- **Deductible applies:** D0120 (preventive) and D0220 (diagnostic) state it per code: Yes is Yes, No or NA is No. A plan with no deductible is No for both.
- ~~**Preventative Included in Yearly Max [11/10, team rule, Mahesh]:** the member record's MAXAdvantage option as it reads: Yes is Yes, No is No. This replaced the 11/02 rule (paid-claims evidence first, otherwise the option inverted).~~ **Superseded 12/08 (user):** the inverse of MAXAdvantage: No → Yes, Yes → No (audit and Fill Form; Smile and Jefferson). MAXAdvantage keeps preventive services from counting against the annual maximum.
- **Missing tooth clause:** the member record’s Existing Tooth Clause Yes/No. **Waiting period:** the member record’s Yes/No.
- **Major paid on prep or seat:** Seat Date where D2740 is covered, as for Delta Dental. **Perio maintenance after SRP:** a post-operative period in D4910’s limitation, otherwise “Not available in website” (the sheet's “Not available on/in web” agrees).
- **Downgrades [11/10, team rule, Mahesh]:** posterior composites are downgraded where D2391's limitation reads “Covered as amalgam on molars”, not where it states nothing; where only the amalgam (D2160) is paid they are downgraded. Posterior crowns are downgraded where D2740 states any limitation, and not where it states none. A code the plan does not cover leaves its question unanswered (Christine White's preventive-only plan). (Delta Dental’s own path, `portals/delta_dental.py`, still has the old “unless both are covered” rule.)
- **Payer ID and claims address [11/10, team rule, Mahesh]:** the portal states neither; the team records 43090 for every plan this portal serves, and PO Box 8690, Saint Louis, MO 63126 for Delta Dental of Missouri plans (another Delta company's address, such as Tammy Swank's South Carolina plan, stays not on portal). **D4341 quadrants [11/10]:** “Four Or More Teeth Per Quadrant” in D4341's description is 4. Insurance phone is not on portal.
- **As of the verification date [11/10, team rule]:** the sheet is held to the day its footer “Verification Date” names. A portal service dated after it (usually the appointment itself: Mark Herndon, verified 10/27, visit 11/02) is dropped from every History row, and a sheet NH is held to the frequency window measured back from that day. Paid-to-date and deductible-met rows that differ while the portal has services after that day are not comparable, with the dates named (Mark: 599.50 vs 1590.30). A sheet without a verification date is read as of the day the portal was read. **[11/11]** The sheet's Appointment Date also bounds it: the as-of day is the verification date, or the day before the appointment when the sheet was verified on or after the visit day. A service on the appointment day is the visit itself (Rylann Chandler: verified and seen 11/05; NeShawn Austin: seen 11/06, re-verified 11/09; Gaye Stewart-Tooson's 11/03 prophy).
- **Posterior crowns “not available” [11/10, team rule, Mahesh]:** the portal always answers from D2740's limitations (none stated = No), so a sheet reading “Not available in web” is a mismatch (Branden Heggs, Mark Herndon).
- **Member ID that is the SSN [11/10, team rule]:** a sheet whose Member ID# equals its own SSN# matches whatever ID the portal states, with a note naming the portal ID (Vennie Allen, Ryan Moore, Tia Hoehne). **[11/11]** Any other 9-digit (SSN-shaped) Member ID that differs from the portal ID cannot be checked, because the portal shows no SSNs; it is not comparable, with the portal ID named (Anna Hayes: Ralf's SSN). This replaced "stays a mismatch".
- **A sheet that skips a visit [11/12, Koushik: Oladele Famakinwa D1208]:** a History cell listing dates that overlap the portal's no longer agrees just because one date is shared. It is a mismatch where the portal (as of the sheet's day, pairs included) has a visit after the latest date the sheet lists (Oladele D1206/D1208: 10/10/2025 against 05/01/2026; Ryan Moore D0274: 08/30/2022 against 09/18/2023; David Olea D0150: 08/10/2023 without the paired D0120 visits since), or, where the sheet lists several dates, a visit inside the frequency window it leaves out (Tammy Swank D1110: 10/19/2026 and 10/07/2025 against this year's 10/19/2026 and 04/15/2026). One date is the last visit only, which is right (Tia Hoehne's D1208, 11/10). Older visits the sheet does not list are fine (Anna Hayes: the latest D0120 dates plus D0150's 09/12/2023).
- **Sheet cells read in full [11/12]:** a History cell that wraps onto the next line without a comma ("10/19/2026" / "10/07/2025") keeps every date (Anna Hayes, Corban Glackmeyer, Mary Miller, Tia Hoehne, Tammy Swank). The Age Limit column's words are read: **NC** is 0, so a plan without orthodontics whose sheet reads Ortho Coverage 0 / NC matches (Branden Heggs, Deependra Rawat, Emily McKinney, Josh Lally, NeShawn Austin, Tracy Williams: these read not stated before), and **NAL** is no age limit, 99 (Mark Herndon).
- **Wrapped answers on the sheet [11/11]:** a label's closing “?” printed on a line of its own goes back onto the label, so the answer below it is read (Emily McKinney, Tracy Williams: perio maintenance after SRP had read blank). “Not available in” followed by “web” / “the” / “website” is one answer (Mark Herndon's crowns). A clipped “Not available in the” or “Not available in” is the same answer as “Not available in website” (Corban Glackmeyer).
- **Subscriber of a dependent [11/10, extension 1.55]:** the extension looks up the family member the portal lists as Self (replaying the member summary for the other members of that subscriber the page used in the session) so `family_members` carries the subscriber's name (Tia Hoehne → RALF HOEHNE). If the subscriber was never opened in the session it cannot be found, and the export warns; Subscriber Name then stays not on portal.
- **Ported from DD Toolkit [11/11]:**
  - **Identity gate:** patient name, date of birth and group number must be stated on both sides and agree, and the portal must state eligibility; where the sheet's title states it too ("Insurance Plan Breakdown - Patient Eligible - Primary"), the two must agree. Names agree as the Patient Name row has them agree. A failure makes every row not comparable, and the UI says the comparison was blocked and why. There is no network check: the export states every network's figures side by side. Avery Warren (153503) is blocked: her plan termed 09/30/2026 (portal Eligible: No), and the sheet, verified 11/04, says Patient Eligible.
  - **Which network's benefits** (replaces the order in the Network rule above): a fee schedule naming Premier (not Premier Lite) → Premier, even where In Network says Out; In Network Out, or a **UCR** fee schedule → out of network; otherwise PPO. A sheet that contradicts itself (Premier + Out, UCR + In) is a mismatch on its In Network row, naming the network compared. The audit's diagnostics carry the network and what chose it (`benefit_network`, `benefit_network_reason`).
  - **Relationship and Eligibility rows:** Relationship (after Member ID) compares the sheet's Relation to Subscriber with the member record's relationship: the same word agrees, and the sheet's "Dependent" agrees with any relationship but Self (Anna Hayes: Spouse; Tia Hoehne: Child). Eligibility (last in Patient / Subscriber) compares the sheet's title with the member record's Eligible Yes/No.
  - **"Not available in web" on any Yes/No question** against a portal Yes/No is a mismatch (it was crowns only, 11/10).
  - **Names:** apostrophes are dropped (O'Callaghan = OCALLAGHAN) and names spaced differently are the same (LaPointe = LA POINTE), in the Patient and Subscriber Name rows and the gate.
  - **"Group #" and "SSN#"** are labels only where the "#" is printed, so a Group Name such as "Group Management Services, Inc." is read.

# Delta Dental of Missouri for Star Dental [11/30]

Star Dental refused every DD MO export ("The Sabrina audit has no rules for this portal export"); the panel showed "Choose In or Out of network" first. Star now has `sabrina/star_dental/portals/delta_mo.py` (begun from Smile Partners' reader) and `sabrina/star_dental/carriers/delta_mo/` (begun from Star's own `delta_dental/`: Star's rows, sheet parser and conventions, reading this portal's export). **User decision (11/30): only the rules about reading the portal apply to Star; Smile's team decisions stay with Smile.**

- **From Smile's DD MO (reading the portal):** recognized by `carrier: "DELTA_MO"`; both export shapes (the three network columns before extension 1.67, the picked network's `benefit_pct` from 1.67); a code the coverage table leaves out is Not Covered / NC, its age 0 where the sheet states one (ortho codes of a plan with Ortho coverage: Yes keep the plan's ortho age, at 0%); frequency and age wording ("2 per Calendar Year" 2X1Year, "0 to 18" 0-18, "14+" 14-99, none 99); the masked birth year from the member's age; a dependent's subscriber has no date of birth on the portal; maximums and deductibles from the named accumulators (a table with the annual maximum but no deductible is $0 deductibles; a family deductible not stated stays not stated; Ortho coverage: No is $0 orthodontic amounts); the amount used under the annual maximum as the portal states it; deductible applies from D0120 / D0220; waiting period and missing tooth clause from the member record; Seat Date where D2740 is covered; perio maintenance after SRP from D4910's limitation; OON Benefits from `networks_paying` on a PPO / Premier 1.67 export; two codes whose limitation says they share ("shared with D1208") share history (until 12/02; see the Sharing Histories sheet section).
- **Star's own Delta conventions, read off this portal:** which network column a three-column export is read under follows Star's Delta Dental rule (sheet In Network Out → out of network; a fee schedule naming Premier, not Premier Lite → Premier; else PPO; no UCR rule); a 1.67 export's In Network is the network exported, so a sheet recording another one is a mismatch on that row (no identity gate); NH held to the frequency window; share-frequency and D0150-per-provider questions from the codes' limitations; Subscriber / Dependent Age Limit? from the plan's ortho age ("No age limit." 99, "Dependents through age 18." → child 18, adult 0 where D8090 is not covered); an orthodontic deductible marked SHARED is the ordinary individual deductible; an active member with no termination date on either side matches.
- **Left out (Smile's team decisions, 11/10–11/12):** payer ID 43090 and the Missouri claims address (not on portal); a missing orthodontic maximum read as $0 (not stated; the ortho deductible keeps Star's usual 0.00 default); the downgrade answers from D2391 / D2740 limitations (unanswered); "Four Or More Teeth Per Quadrant" as 4 quads; MAXAdvantage as Preventative Included in Yearly Max; the sheet's verification / appointment date; an SSN as Member ID; a dependent's subscriber DOB not checked; "Not available" answers as mismatches; a sheet that skips a visit; Smile's identity gate, Relationship / Eligibility rows, name spacing and sheet-wrapping fixes.
- **Fill Form:** IN OR OON from the pop-up pick (PPO / Premier In, Non-participating Out; an older export needs the pick); Relation to Insured (Self / Spouse / Child), Plan Type (program type "… (PPO)"), Calendar/Fiscal and Day (benefit cycle "Calendar Year 01/01"), Family Preventative / Diagnostic? (the individual answers, where there is a family deductible), Ortho Maximum Covered Lifetime (where the orthodontic lifetime maximum is stated), Preventive / Basic / Major % from D0120 / D2160 / D2740.
- **Extension 1.72:** `content_DD_MO.js` keeps Star's 24 codes too (D0367, D2610, D2642, D2750, D3221, D3346, D3348, D4921, D5511, D5650, D5810, D5821, D5912, D6104, D6190, D6240, D7230, D7310, D8220, D8680, D9612, D9630, D9946, D9947), appended after the others so coverage_levels positions are unchanged; no extra portal request. They are left out of `networks_paying`, so Smile's OON Benefits answer cannot change.

# Delta Dental of Rhode Island for Star Dental [11/30]

Star Dental refused every DD RI export (BPO data check 11/30, Michael Durand: the fill ran on Smile Partners' rules, so every Star-only row, question and field stayed blank). Star now has `sabrina/star_dental/portals/delta_dental_ri.py` (begun from Smile's reader) and `sabrina/star_dental/carriers/delta_dental_ri/` (begun from Star's own `delta_dental/`). Smile's DD RI (11/20, intern branch) has no RULES section; its folder is a different design (a resolver over Smile's own row keys), so Star's copy follows the DD MO pattern instead. **Only what the portal states is read (user decision, 11/30).**

- **Read from the export:** recognized by `ddri_data: true`; frequencies as the extension words them ("2X1Year", "1X60Months", "No Frequency", NC); NOT COVERED is Not Covered / NC (percentage 0 on the form, as for Star's other carriers); the age a limitation states ("children under age 19" → 19); each code's own history; deductible applies to preventive / diagnostic, waiting period (per code for the waiting-period rows), missing tooth clause, dependent age ("until the end of the month that they turn 26" → 26), plan year start; Seat Date where the export records the portal's "paid when … seated"; both downgrade questions from the portal's alternate-benefit flags (D2391–D2394, D2740), as the export records them; Preventive / Basic / Major % from D0120 / D2160 / D2740.
- **Star's own Delta conventions:** share-frequency questions from the benefit line each code's limit is printed on (`frequency_source`: D0120 / D0140 / D0150 on "Oral exam" share; D1110 "Cleaning" and D4910 "Periodontal maintenance following active therapy" do not — the same frequency on two lines is not a shared one); Dependent Age Limit? is the orthodontic benefit's age ("dependent children under the age of 19" → 19), Subscriber Age Limit? left unstated for a benefit for children only; NH held to the frequency window; D0150 per provider only where the limit says per provider.
- **Network:** the export holds one network's benefits (`benefit_network_scope`): "In Network" sets IN OR OON to In on the Fill Form and an Out pick is refused; not stated, the user picks.
- **Left out (not stated by the portal):** the export's preventive_in_yearly_max (always "Yes") and d4341_quadrants (always "4"), which the scraper writes itself; its orthodontic deductible "0" where the portal lists none; Smile's family deductible of 3× the individual and family met = individual met (a family deductible not listed stays not stated); Smile's COB "Standard" default; "LOOKUP UNAVAILABLE" as Not Covered (the scraper writes NC there; Star leaves the code not stated); a deductible "used" shown N/A is unknown, not $0 met. Payer name, payer ID and claims address stay "Pick yourself" hints on the panel, as for every carrier.
- **Fill Form extras:** Plan Type PPO from the product ("Delta Dental PPO Plus Premier"; the export's plan_type "National Coverage" is the plan's reach), Calendar/Fiscal and Day from the benefit year ("01/01/2026 - 12/31/2026"), Ortho Maximum Covered Lifetime from "Subject to a lifetime maximum", Relation where stated, Family Preventative / Diagnostic? only with a listed family deductible.
- **Extension 1.73:** `content_DD_RI.js` also looks up D6240 and D7953 (Star rows it never asked), appended; DCA's FORMAT D reads neither.

# United Concordia comparator rules (Smile Partners; Star and the other Sabrina clients to follow) [11/05]

The rules live in `sabrina/smile_partners/portals/ucci.py` (reading the export of unitedconcordia.com, made by the extension's `content_ucci.js`) and `sabrina/smile_partners/carriers/ucci/` (the audit, begun as a copy of `guardian/`; UCCI's own rules are in its `rules.py` and `portal.py`).

- **Recognized by** `source: "UCCI"` and a `procedures` object (one Procedure Allowance lookup per CDT code). Exports made before the per-code lookups (with `benefit_categories` only) are refused with a note to rescrape.
- **Network:** the page shows the figures of the dentist the session is logged in as, flagged by the In-Network / Out-of-Network Dentist badge (`patient_info.network_status`). The In Network row compares that badge. When it differs from the sheet's In Network, every percentage, maximum, deductible and ortho amount is not comparable, with a note to rescrape from the sheet's office; frequencies, ages and history are still compared.
- **Covered without a percentage [11/05, team rule]:** Covered Yes with nothing in "Coverage % or Copay $" (D9243 on Kelly's plan) is 0%. A copay amount there is not read as 0%.
- **Not covered:** a row printed as one "Not Covered" cell across the columns is the same as Covered No: 0% and NC.
- **No frequency stated [11/05, team rule]:** a covered code whose limitations hold no frequency ("--", or only a qualifier such as "Permanent Teeth") is the sheet's "Frequency not available" (D0140, D2740, D2950, D9310).
- **No age clause [11/05, team rule]:** a covered code with no age in its limitations has no age limit, the sheet's 99 (D1206, D1208).
- **Percentage:** the code's first coverage line that is not a "~ … related" one (ortho and accident percentages print beneath it). Covered No is 0% and frequency NC. Covered No with "No Coverage Due to Age Limitation" is a patient past the code's age (D1351, D1510 for adults): the plan's own percentage is not on the page, so the % is not on portal, and the frequency and age are still read.
- **Frequency:** "N Per K Months/Years" is NXKMonths/NXKYears, "N Per Calendar Year" NX1Year, "N Per Lifetime" NXLifetime, "No Frequency Limitation" No Frequency. "1 Per Tooth ~ Per 5 Years" is 1X5Years. Lines that are not frequencies ("In Network", "Age 5 And Older", "Permanent Teeth", "No Alternate Benefit", "--") are skipped, and a per-day cap ("4 Per Day") only counts when the code states nothing else. With several frequencies (team rule, Saisanath 11/03):
  1. Split by age ("1 Per 12 Months ~ Under 19 Years Of Age" / "1 Per 18 Months ~ Age 19 And Older"): the **subscriber's** band [11/05, team rule, replaces the patient's band], from the subscriber's DOB in the Select Member list. That is the adult line; without a subscriber DOB, the "And Older" line.
  2. Otherwise the code's own one: the limitation whose Related Procedures group lists the code alone (D0180: "1 Per 3 Years", not D0120's "2 Per 12 Months" group it also sits in).
  3. Otherwise the first.
  The choice is listed in the audit's diagnostics (`frequency_basis`).
- **Age limit [11/09, team rule]:** "Under N" is the last age still covered, N - 1: "Under 19 Years Of Age" is 18, "Under 16" 15, "Under 14" 13. "Age 18 And Older" is 18-99. A limitation naming several ages takes the highest [11/05]: D1351 "Under 11 Years Of Age ~ Permanent 1st Molars ~ Under 16 Years Of Age ~ Permanent 2nd Molars" is 15.
- **History [11/05, team rule]:** the dates in the lookup's Procedure Service History of the codes in the code's **own frequency group** only, newest first: the Related Procedures group of the limitation its frequency came from, plus the code itself. D0150 takes D0120's exams (both 2 Per 12 Months) and D0210 the panoramic, but a sealant does not take the fillings on the same teeth that the portal also lists (Riley, D1351 vs D2391). No date is NH. The extension sends Back to Benefits View after every lookup; without it a lookup could come back with an empty history depending on the code looked up before (D1110 after D0431).
- **Maximums and deductibles:** from the Deductibles and Maximums table. "None" is a $0 deductible or an unlimited (99999) maximum. "Individual Maximum … ~ Ortho related" is the ortho maximum; other "~ … related" rows (Accident, Implant) are skipped; a row tagged with the other network is skipped. "Per Calendar Year" gives a January plan year. Paid to date [11/05]: the sidebar's "Applied" amount, per card and per line: PROGRAM DOLLAR DED → INDIVIDUAL for the individual deductible and FAMILY for the family one, PROGRAM DOLLAR MAX → INDIVIDUAL for the yearly maximum. "No deductible/maximum applied to the current benefit period" is 0. **Ortho used** is the Orthodontics line of the LIFETIME SVC DOLLAR MAX card ("$1,250.00 Applied"); it is never the yearly one, and a service maximum for anything else (implants) is never read. With the sidebar read and no Orthodontics line, nothing has been applied: 0.
- **Deductible applies:** D1110's own "Applies to Deductible" for preventive, D0120's for diagnostic; No for both when the plan has no deductible. **Preventative in yearly max:** D0120's "Applies to Maximum".
- **Composite downgrade [11/05, team rule]:** D2391's limitations. A stated alternate benefit is Yes; "No Alternate Benefit", or nothing said about one, is No. A code whose lookup failed leaves it unstated.
- **Posterior crowns downgraded [11/05, team rule]:** always left blank on the portal side; not compared.
- **Clauses:** Missing Tooth from Coordination and Other Benefits ("will not apply" → No), COB from its "Cob Primary Determination" line (Standard Calculation Method → Standard).
- **Ortho payment timing [11/05]:** D8080's Reimbursement Method row. Quarterly (or monthly) payments win over the lump sum UCCI allows for small amounts ("25% Initial Pay ~ Quarterly Payments ~ Lump Sum $1,000 Or Less" → Quarterly); a plain "Lump Sum" is the sheet's One Time.
- **Waiting period [11/05]:** Coordination and Other Benefits lists every provision the plan applies; with no waiting-period line it is No.
- **Maximums [11/05, team confirmed]:** only the plain Individual Maximum is the yearly one ("None" = 99999); Accident related is ignored; Ortho related is the ortho maximum.
- **Ortho:** ortho is a plan benefit whenever the Deductibles and Maximums list an "~ Ortho related" maximum, even where D8080 reads Covered No for a patient past the ortho age; the sheet still records the plan's ortho maximum and age. Only a D8080 not covered on a plan with no ortho maximum gives 0 for the ortho max, used, deductible and age. An ortho maximum with a deductible table listing no ortho deductible gives a $0 ortho deductible and met.
- **Payor ID [11/05, team rule]:** not compared, and not shown on the UI.
- **Fixed answers [11/05, team rule]:** Major services are paid on the **Seat Date**, and D4341's quadrants (the number Sabrina prints in its Age Limit column) are **4**, for every UCCI plan. Preventative in yearly max is D0120's Applies to Maximum.
- **OON benefits [11/05, team rule]:** Yes for every UCCI plan.
- **Not compared [11/05, team rule]:** Payor ID, which does not show on the UI. Are Posterior Crowns Downgraded is shown with the portal side always blank.
- **Not on this portal:** perio maintenance after SRP. A patient past a code's age limit (D1351, D1510) gets no % from the portal, and that row stays not on portal.
# Sabrina Fill Form: scrape in one browser, fill in another [11/23]

- **Firefox → server:** Firefox gives Manifest V3 extensions a default CSP with `upgrade-insecure-requests`, which turned the background's `http://10.30.10.67:8000` calls into `https://` and failed ("Cannot reach the Insurance Auditor server"). The manifest (1.62) sets `content_security_policy.extension_pages` to `script-src 'self'; object-src 'self';` so the calls stay on HTTP. Chrome/Edge never upgraded them.
- **Firefox scrape, Edge Fill Form:** `/api/prefill` with `only_own=true` still fills from this browser's own last scrape first. When this browser has no scrape of the form's patient, it fills from the newest **pending** scrape with the same MEMBER# **and** PATIENT DOB (both required, both must agree) made in the last `SCRAPE_OTHER_BROWSER_MINUTES` (default 60). Otherwise 404 (no scrape) or 409 (this browser's last scrape is another patient).
- The Sabrina panel keeps New/Existing enabled without a matching scrape in this browser and lets the server decide; the patient check after the fill is unchanged.

# Sabrina Fill Form: Delta Toolkit prefill review [11/25]

Toolkit PPO new-plan review: every value filled was right, but 14 cells the export states were left blank. Fixed:

- **Fill Form cells the sheet doesn't print** are read in `carriers/delta_toolkit/prefill.py` (`FORM_ONLY_SPEC`): the same readers as the audit, filled only and never audited. They cover PREVENTIVE(D0120)% / BASIC(D2160)% / MAJOR(D2740)% (exact code %), D4381 % and Frequency, D4260 Frequency, D1510 Age Limit and Ortho Coverage Age Limit (`orthoAgeLimitConfig`, as the audit reads it).
- **Toolkit `form_only`:**
  - **Plan Type:** PPO when Client Benefit Information's product says PPO. Any other product is left to the user.
  - **Calendar/Fiscal:** Calendar for `accumulationPeriodType` "Calendar Year"; any other year is Fiscal.
  - **Ortho Maximum Covered:** Lifetime or Yearly, from the Orthodontic maximum row's `isLifetime`.
  - **Ortho Payment Timing** (grid question `OrthoPaymentTiming`): from `orthoPaymentSchedule.paymentFrequencyType`, mapped to Monthly / Quarterly / Semi Yearly / Yearly / One Time, and only when ortho is covered.
- **Prep or Seat:** the Toolkit spec's `major_payment_timing` ("Seat Date") now fills "Are Major Services Paid on Prep or Seat date?".
- **Not Covered % → 0** on every carrier, for both the grid's Percentage option and the Insurance Details % inputs.
- **Left blank on purpose (user, 11/25):** the payer names and ID, ADDRESS / STREET1 / CITY / STATE / ZIP, INS PHONE#, INS PLAN NAME and INS FEE SCHEDULE. Everything else in Insurance Details is filled.

# Sabrina Fill Form: Star Dental Toolkit form-only cells [11/30]

Star's Toolkit had no `form_only`, so these Star Fill Form cells stayed blank although the export states them (`sabrina/star_dental/carriers/delta_toolkit/prefill.py`):

- **Plan Type, Calendar/Fiscal, Ortho Maximum Covered:** read as Smile's Toolkit copy reads them. There is no Ortho Payment Timing, since Star's form has no such row.
- **Day:** the plan year's start day, from the general maximum's benefit period ("from" 01/01/2026 → 1).
- **Family Preventative? / Family Diagnostic?:** the Toolkit prints one deductible row (individual and family amounts) with one list of exempt services, so the family answers are the individual ones. Only when the plan has a family deductible above 0.
- **Relation to Insured:** the member picked in All Family Members (`member_details.selectedMember.relationship`), in Star's options: Subscriber → Self, Spouse → Spouse, Dependent / Child → Child.

# Sabrina Fill Form: MetLife D4910 history and D5899 (Smile Partners) [11/30]

BPO feedback; Fill Form only (`carriers/metlife/prefill.py`, `prefill_export`). The audit keeps the team's rules.

- ~~**D4910 History = D1110's date** whenever the plan combines the frequency limitation for cleanings and periodontal maintenance, whatever combined limit it states, "The combined limit is 0" included. Both codes get every date either carries: D1110 11/19/26 and D4910 "—" fill D4910 11/19/2026. Before, a limit of 0 filled D4910 NH, which on an existing plan overwrote the date already on the form. The audit still shares them only when the limit is above 0 (team rule, 11/20).~~ **Superseded 12/07 (BPO):** a combined limit of 0 means the codes do not share; see the 12/07 MetLife section.
- ~~**"We cannot currently provide coverage information on the details shared."** leaves the code blank, so the panel lists it to check. It has only ever been seen on D5899. A stated "*NOT COVERED" is still 0 / NC. The audit still reads the message as Not Covered (team rule, 11/10).~~ **Superseded 12/07 (BPO):** it is NC / 0 on the Fill Form too; see the 12/07 MetLife section.

# Sabrina Fill Form: MetLife and Guardian QA (Smile Partners) [12/01]

From the BPO's 11/30 rows in `AI Automation QA.xlsx`, reproduced on the scrapes in `data/scrapes.db`.

**MetLife**
- **D5899 blank, D4910 history = D1110's:** fixed by the 11/30 change above, which the server was not yet running when the BPO tested.
- **Out-of-network maximums and deductibles blank (extension 1.76):** the scraper read the Maximums tab before its cards had loaded, after it switched them to Out-of-Network. Every card came back "N/A", while the provisions below them were read. Three patients were each scraped twice: N/A the first time, in full the second. The crawl now waits up to 10 s for a card to show an amount before reading them. "Preventative Included in Yearly Max?" and Ortho Maximum Covered were blank for the same reason.
- **Amount met with no deductible read:** when a deductible card came back N/A, its amount met was filled as 0 (the shared breakdown turns an unread amount met into 0.00). Now it is left unstated, for both the Fill Form and the audit (`carriers/metlife/portal.py`, `_breakdown_for_sheet`, the same guard Guardian already had). A plan with no deductible still reads 0 met.

**Guardian** (new `carriers/guardian/prefill.py`; the audit reads as before)
- **Relation to Insured:** from Guardian's relation code: M → Self; W / H → Spouse; C / D → Dependent. The printout's words are read too (Husband, Son). "S" is left blank, since it could mean spouse or son.
- **Calendar/Fiscal:** a benefit period starting in January → Calendar, any other month → Fiscal.
- **Frequency not available:** a covered code Guardian gives no frequency for is filled "Frequency not available", for all codes. This covers codes that were blank (D0140, D4346) and codes that were "No Frequency" because their CDT code search answer named no limit (D2980, D4260) or a sentence of their own covered them without one (D0220). "No Frequency" stays only where Guardian says "with no frequency limitation". Codes Guardian did not answer stay blank. The audit still reads those silences as before.
- **An answer with no benefits in it is refused:** Guardian sometimes answers with every service listed but no percentage on any Plan Options row. Every code then reads Not Determined; the form got 33 fields and no benefits, and the amounts disagreed with the full answer given a minute earlier. Fill from portal now refuses such a scrape and asks for the patient to be reloaded on Guardian and crawled again.
- **Still blank, by the 11/02 rule:** D7140 / D7210 / D9944 come only from Guardian's CDT code search, and on those crawls the search failed (HTTP 403, or "We're updating our system"). D5899 / D5995 have no Plan Options row. D6057 / D6058's Implants row has no percentage. Crawl offers the missing searches again.

**SPECIALITIES would not open (Cigna, U02792631, 12/01; extension 1.76)**
- The scrape was complete: the server sent 92 grid cells and 6 grid questions. But the panel reported "Could not open: SPECIALITIES", so all 98 were "not on this form", and the form was taken for Smile's from Settings because its rows could not be seen. The panel waited 1.2 s after each click and then clicked the next part of the header. On a header that toggles, that closed a section that was still drawing its ~100 rows.
- Now a click that visibly does something counts as the section's control: new fields appear, or its box changes (an arrow, aria-expanded, a spinner). The panel then waits up to 9 s for the grid and clicks nothing else. If the section was already open with fields named otherwise, a click that closes it is followed by one that reopens it. The title may also be spelled SPECIALTIES. Any visible grid cell shows the section is open.
- When it still fails, the Details list gives the reason: title not found, the click opened nothing, it opened with fields named otherwise (with the first names), or it drew nothing within 9 s.
- **Title not on the page yet (DD INS 333704, David Vogt, 12/02; extension 1.78):** the fill ran before the form had drawn SPECIALITIES ("could not open (its title was not found on the page)"), so all 91 grid cells stayed blank while the fields above were filled. Now, after the first pass, the panel waits up to 10 s for the title, opens the section and fills the cells the first pass missed in place of their "not on this form" lines. On Star, the SPECIALITIES tabs are then tried as before.
- **Waiting period row emptied after the fill (DD INS 333704, David Vogt, 12/02; extension 1.79):** on a fill from a freshly loaded form, where the panel sets IN OR OON from the scrape, Sabrina emptied PERIOD / Months / APPLIES TO a moment after they were filled (Basic 6 Months; a second fill kept them). The row is now part of the final pass that sets Relation to Insured and Eligibility again until they stay; after the panel set IN OR OON it keeps checking for about 4 s. A row Sabrina still empties shows in Details as "not kept by Sabrina".
- **Star's form filled by Smile's rules (DD INS 494815, Tracie Domino, 12/02; extension 1.80):** the form states no ClientID and SPECIALITIES was not drawn yet when Fill chose the client, so its rows could not be seen and the Settings client (Smile Partners) was used: 33 cells "not on this form", 141 fields blank. The panel now reads the client from Sabrina's header ("Star Dental | <user> | Supervisor" → 19, "Smile Partners | …" → 26) before looking at the rows; the Client line says "from Sabrina's header". It also waits for SPECIALITIES once more (up to 10 s) right after opening the sections, before the client is chosen.
- Left blank on purpose, as before: Dental Exchange Payer Name, PMS Payer Name / payer ID (offered as hints), STREET1 / CITY / STATE / ZIP, INS PHONE#, INS FEE SCHEDULE, Eligibility Notes.

The Smile prefill engine gained two optional hooks for this: `unusable(raw)`, which refuses the fill with a message, and `"replace": True` on a `form_only` grid item, so the carrier's reading replaces the spec's cell. Star's engine already had `replace`.

# Sabrina Fill Form: Delta Dental of Rhode Island QA (Smile Partners) [12/01]

Sandhya's PR #83, for the BPO's 11/30 DDRI rows (appointments 324072 / 324073), with two review fixes. The DD RI audit is unchanged: it reads the portal through `portal_value`, which the PR does not touch.
- **Plan Type:** PPO when the network or product name says PPO / Premier ("Delta Dental PPO Plus Premier"); Indemnity / HMO / Medicare by name. Otherwise blank.
- **Calendar/Fiscal:** from the plan year's end date (12/31 → Calendar, any other → Fiscal), else its start month.
- **Frequency not available:** a covered code whose frequency the portal does not state (D4355, D0220, D2160, D2391, D6058, D9110, D9310, D6010 / D6057 / D9944 when blank) is filled "Frequency not available". It replaces the "No Frequency" the audit reads, so each code gets one frequency cell. (Review fix: the PR sent both, through a new shared-engine hook. It now uses DD RI's own `form_only` with `replace`, and the shared engine is unchanged.) Codes the crawl did not look up stay blank.
- **Ortho Maximum Covered:** Yearly / Lifetime only from an orthodontic maximum stated as an amount above $0, as for MetLife. (Review fix: the PR filled Lifetime for "Elective Orthodontic Lifetime Maximum: Not Covered", and whenever an ortho code was covered with no maximum stated.)
- **When is first perio maintenance allowed after SRP:** "Not available in Website" when the portal states no period, as on the Toolkit.
- **Crawl speed (extension 1.76):** the procedure lookups now keep 10 running at a time, with no pause between batches. Each code is read as before, so DCA's FORMAT D export is unchanged. The crawl still looks up 219 codes.
- **Not done yet from those rows:** D0210 / D0330 sharing frequency and history (scrape 449: D0210 02/19/2025, D0330 11/19/2026); IND DIAGNOSTIC? blank; Ortho Maximum / Used Amount when ortho is Not Covered (needs a team rule: $0 or blank); Firefox not sending to the server.

# Sabrina Fill Form: field names checked against the live forms [11/30]

The BPO compared each client's Fill Form on UAT with its tab of the All Clients Excel (`Material/Sabrinaa Int/Sabrina field name mismatches - Smile Star Jefferson (30-Nov-2026).txt`). It agrees with what the Fill Form had already shown (Tyler Wright's Cigna Details list): Star's question rows carry the Excel wording, its code rows end with the code ("Restorative Onlay / Inlay D2610"), and it has a "Coverage" row and "Is D8090 … a covered benefit?". Smile's spec already uses its form's names (D1510, D4381, Ortho Coverage).

- **Star rows whose label doesn't end with "D" + code:** D0274 "Xray_Bitewings", D6104 "Implant Crown 6104", D6190 "Implant 6190". The panel's row-label fallback now has these labels too, and `Xray_Bitewings` is also tried as a row name.
- **Another client's form (extension 1.75):** with no ClientID on the page, the panel tells Star's form from Smile's by its rows. Several other clients' forms share three or more of Star's rows (Beacon: D0367, D9222, D9612; also KidsCare and Eastern Dental), so they would have been read as Star's and filled by Star's rules. A form with two or more rows that only other clients' forms have (D7921, D2194, D9936, …) is now refused: nothing is filled, and the panel says fill from portal is set up for Star Dental and Smile Partners only. A form already recognised as Smile's is never refused.

# Sabrina Fill Form: Star Dental form-only cells on every carrier [11/30]

The BPO reports (Toolkit, Cigna, DD RI) shared three causes: the scraper never asked for Star's codes, Star's carrier copy had no `form_only`, and Star's form names some rows its own way. A sweep of every stored scrape (`data/scrapes.db`, which Star Fill Form items each carrier ever fills) found the same gaps on the carriers not yet reported:

- **Scrapers:** MetLife asked 67 codes and skipped 28 of Star's 72 (extension 1.74: searched in chunks of their own after the others, so the existing chunks are unchanged). Aetna, Cigna, DD MO and DD RI were fixed earlier the same day; Delta Dental (DD INS) and the Toolkit already read every client's codes from the bundled requirements spec.
- **Aetna, Delta Dental, MetLife:** Plan Type, Calendar/Fiscal, Day, Family Preventative / Diagnostic?, Ortho Maximum Covered and Relation (MetLife, Delta Dental) were blank on every Star fill:
  - **Plan Type:** Aetna Medicare / PPO / Indemnity from the payer's plan type; Delta "Delta Dental PPO" → PPO; MetLife PDP → PPO (as Smile's copies read them).
  - **Calendar/Fiscal and Day:** Aetna's maximum / deductible messages ("Calendar Year" → Calendar, Day 1); Delta's accumulation period ("Calendar … (1/1/2026 - 12/31/2026)", else the limitations' calendar / contract year); MetLife's Benefit Period ("FISCAL YEAR Start Date: 07/01/2026" → Fiscal, Day 1).
  - **Family Preventative / Diagnostic?:** the individual answers, only where the portal lists a family deductible (one deductible, its exemptions stated per code or class). Not Delta's deductible treatment-type list: that is the deductible's general scope and named Diagnostic on 63 plans that waive it for diagnostic codes.
  - **Ortho Maximum Covered:** Aetna's Orthodontics maximum message; Delta's Lifetime maximum naming Orthodontics (the one whose amount fills Ortho Maximum$), else Yearly under a calendar / contract maximum; MetLife Lifetime where ortho is covered with a maximum. On Aetna it was sent as a grid question Star's form does not have; it is the form field, as on every other carrier.
  - **Relation to Insured** in Star's options Self / Spouse / Child: MetLife's patient relationship; Delta's Member type Subscriber / Spouse / Child (its "Dependent" also covers a spouse, so it is left to the user); Aetna sent Smile's "Dependent", which has no match on Star's form, and now sends Child.
- **MetLife share question:** "Prophy and Perio maintenance share freq?" from the "Cleanings and Periodontal Maintenance" provision ("This plan combines the frequency limitation …" → Yes). MetLife states nothing for D0120/D0140 (D0140's footnote shares with comprehensive exams, D0150) or FMX/Pano, which stay blank. Fill Form only; Star's MetLife audit still has no reading for these rows.

# Sabrina Fill Form: Delta Dental INS prefill (DDINS QA sheet) [11/26]

- **Plan Type:** the member's plan (`primary_patient.plan`, else a family member's) naming PPO → PPO. Any other product is left to the user.
- **Calendar/Fiscal Year:** Delta INS states no plan year. Benefit limitations saying "calendar year" → Calendar; "contract / benefit / plan / policy / fiscal year" → Fiscal; both or neither → blank.
  - **[12/07, user, Smile]** The Overview's accumulation period decides first, as on Star (11/30): a maximum or deductible named "Calendar … (1/1/2026 - 12/31/2026)" → Calendar; "Contract / Benefit / Plan / Policy / Fiscal …" with a period → Fiscal. The limitations are read only when no period is stated. A plan whose limitations say both "calendar year" and "contract period" was left blank. Tests: `tests/test_ddins_calendar_1207.py`.
- **Waiting period:** the Waiting Periods tab is recorded even when it has already ended (user decision). Each row's begin–end dates give the period in months (12/01/2025–08/31/2026 = 9 Months); Basic (D2160, else D2391) and Major (D2740) get a row when that code is listed. **[12/08, user, Smile]** Endo (D3310 / D3320 / D3330) and Ortho (D8080 / D8090 / D8070) too. **[12/09, user, Smile]** Perio (D4341 / D4342 / D4260) and O.S (D7210 / D7240 / D7140) too, the form's other Applies To options (mail "Waiting Period Consideration While Creating New Plans in Sabrina", appt 358530: every waiting period on the plan is recorded at plan setup, ended or not; 358530 already filled Major, Endo and Ortho 12 Months). Rows fill on "Fill as New plan" only. Any row sets "Is there a waiting period" to Yes.
- **Coordination of Benefits (all carriers' prefill):** the portal wording is mapped to the dropdown: non-dup → Non-Duplicate, carve-out → Carve-Out Clause, maintenance of benefits / MOB → Maintenance of Benefits, allowable → Upto the Allowable, traditional → Traditional, standard or "always considered the primary plan" → Standard. Anything else stays blank.
- **Not Covered Add codes (Delta INS only):** ~~D8090, D5995, D6057, D6058, D9310 not covered keep Frequency NC with a **blank** Percentage, not 0.~~ **Superseded 12/03:** Percentage 0, as every other code (see the last section). Main-grid codes (D4381, D5899, D9230, D9243) keep 0.
- **Star (ported 12/02):** Star's DD INS fill now reads the Waiting Periods tab the same way (`star_dental/carriers/delta_dental/prefill.py`, `waiting_periods`). It used to answer "Is there a waiting period" No with no rows on plans with a Basic or Major waiting period (David Vogt: Basic 6 Months; Morgan Averitte: Major 12 Months). Plan Type, Calendar/Fiscal Year and Coordination of Benefits were already on Star. **Not ported (user decision 12/02):** the blank Percentage for not-covered Add codes. Star keeps 0%, which its "Is D8090 … a covered benefit?" row reads as No.
- **Star, "Is D8090 … a covered benefit?" (12/02, Tracie Domino):** the Yes/No beside D8090's Percentage now follows that %, as on Star's Toolkit and DD MO (12/01): above 0% Yes, 0% / Not Covered No. Star's DD INS fill used to leave it blank. **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**

# Delta Dental of Missouri: provider network picked before the crawl [11/27]

- **Extension 1.67:** `content_DD_MO.js` asks PPO / Premier / Non-participating in a pop-up on the portal page before every crawl (the same pop-up as DD Toolkit and DD INS) and exports that network's figures only. The export records `network_choice` (`ppo` | `premier` | `oon`) and `selected_network` (Toolkit's names: PPO Dentist, Premier Dentist, Nonparticipating Dentist). Each listed code carries `benefit_pct` and `deductible_applies` instead of `ppo_pct` / `premier_pct` / `oon_pct`, and `maximum_and_deductible` holds the picked network's accumulators (Premier and out-of-network maximums can be lower than PPO's). `networks_paying` lists the networks the plan pays any sheet code above 0% under, with no figures.
- **Prefill (Smile Partners):** `carriers/delta_mo/prefill.py` sets IN OR OON from the scrape (PPO / Premier → In, Non-participating → Out); a form set to the other network is refused, as for Toolkit and DD INS. The `prefill_export` hook recasts a single-network export into the columns the audit's readers take, so a Premier export fills the Premier percentages. OON Benefits for a PPO or Premier export comes from `networks_paying`. Older three-column exports fill as before.
- **Audit reads both shapes (user decision, 11/27, before shipping extension 1.69):** `portals/delta_mo.py` reads `benefit_pct` / `deductible_applies` on a 1.67+ export and the three columns on an older one (older exports audit exactly as before). The identity gate refuses a 1.67+ export of another network than the sheet records (Premier fee schedule → Premier, In Network Out / UCR → Non-participating, otherwise PPO) and says which network to re-export, as for DD Toolkit. OON Benefits for a PPO or Premier export comes from `networks_paying`, as in the prefill.
- **Extension 1.85 (12/09): every Toolkit code.** `content_DD_MO.js` keeps every code the DD Toolkit and DD INS scrapers export (the requirements spec's mandatory + supplemental codes, 239 today; `toolkit_requirements.generated.js` is loaded before it in the MAIN world), not only its own 94. Its 94 stay first, in the same order, and the rest follow sorted; the portal returns the whole coverage table in one answer, so no extra request is made. A code the table leaves out is `listed: false`, as before. `networks_paying` still reads only the 70 codes it always read (the pre-Star list), so OON Benefits cannot change. Smile and Star prefill and audit are unchanged on the stored scrapes; Jefferson's sheet codes the old list missed are now read. If the spec fails to load, the 94 are exported as before.
- **Open (11/27): maximums on a Premier or out-of-network sheet.** The 11/10 rule (Evan Hopf) reads the PPO maximums and deductibles for an out-of-network sheet, on the basis that every network states the same figures. A 1.67+ export holds the picked network's, which can differ (one plan: PPO $2,000, Premier and out-of-network $1,500), and an out-of-network export no longer states the PPO figures. The audit compares the picked network's; a sheet recording PPO's on such a plan is flagged.

# Delta Dental of Missouri: a family's only dependent [11/30]

- **The crawl takes the dependent named under the radios:** a family with one dependent gets no dependent dropdown on Member Benefits; the portal prints the name under the Subscriber / Dependent radios instead. The crawl used to fall back to the member the page loaded last. The portal loads the subscriber after the dependent, so a dependent's crawl saved the subscriber's benefits and the Fill Form refused it as another patient (Smile, a Child crawled as the Self subscriber). With Dependent picked and no dropdown, the first visible name after the radios is taken. The portal must still return that name for the member crawled, otherwise nothing is saved.
- **Subscriber shown, spouse saved [12/07, extension 1.83]:** the portal also loads the other family members' benefits in the background, so the member it loaded last can be the spouse while Subscriber is selected and the subscriber's name is on screen. The crawl took that member and saved the spouse (Smile: Fill Form refused it as another patient, same member ID, other DOB). With Subscriber selected, the crawl now takes the name printed under the radios and has the portal confirm it (`selectedSubscriberLabel`, `resolveSelectedMember`), as for a dependent; a name the portal does not return for the member crawled saves nothing.
- **Prefill (Smile Partners), from the member details (11/30):** these Fill Form cells were blank although the export states them:
  - **Relation to Insured:** `member_details.relationship`. Self → Self, Spouse or domestic partner → Spouse, Child / Dependent → Dependent. **12/03:** Child / Son / Daughter → Child, Dependent → Dependent, Life Partner → Spouse (see the last section).
  - **Plan Type:** PPO when `program_type` says PPO ("Delta Dental (PPO)"). Any other program is left to the user.
  - **Calendar/Fiscal:** `benefit_cycle` "Calendar Year …" → Calendar; any other year → Fiscal.
  - **Ortho Maximum Covered:** Lifetime for an orthodontic lifetime maximum, Yearly for a yearly one, blank without one.
  - **Ortho Payment Timing:** `ortho_pay_cycle`, mapped to Monthly / Quarterly / Semi Yearly / Yearly / One Time, and only when `has_ortho` is Yes.

# Sabrina Fill Form: frequency not stated → "Frequency not available" (Toolkit 12/01, DD MO 12/02)

Fill Form only; the audit's comparison rules above are unchanged. Smile and Star alike.

- **DD Toolkit [12/01, AI Automation QA 1]:** a covered code whose frequency the Toolkit doesn't state fills the form's "Frequency not available" option instead of "No Frequency" (`carriers/delta_toolkit/prefill.py`, `form_frequency`). A code the Toolkit says has no limit still fills "No Frequency". Smile also fills "When Is First Perio Maintenance Allowed After SRP ?" with "Not available in website" by default.
- ~~**DD MO [12/02, reverted 12/03, restored 12/08 (user)]:** a code the coverage table lists (covered) with a blank Frequency cell fills "Frequency not available" instead of "No Frequency", as the Toolkit~~ **Superseded 12/09 (user): "No Frequency", see AI Extension Findings 12/08.** (`carriers/delta_mo/prefill.py`, `form_frequency`; Smile, Star and Jefferson). ~~12/03: "No Frequency" again.~~ A code the table doesn't list stays NC; a stated frequency fills as before.
- **DD INS [12/02]:** a code the portal lists as covered (above 0%) whose limitation states no frequency ("Benefit is limited by other services performed on same date") fills "Frequency not available"; the cell used to stay blank (`carriers/delta_dental/prefill.py`, `_frequency_not_available`). Star: D0230 on every export seen. Smile: D4341 when its limitation states quadrants only ("four quadrants per calendar year"). A limitation saying the code has no frequency limit still fills "No Frequency"; a code at 0% / Not Covered is left alone.

# Sabrina Fill Form: DD MO D1110 / D4910 History shared (12/02)

QA: "D1110 & D4910 Shares Freq But missed to capture History". User decisions, 12/02. Fill Form only, Smile and Star (`carriers/delta_mo/prefill.py`, `_shared_cleaning_history`).

- **When the coverage table lists D1110 and D4910 with the same stated frequency** (both "2 per Calendar Year"), each code's History is every date either carries, newest first: D1110 04/14/2026 and no D4910 visit fill D4910 04/14/2026. With no visit under either, both stay NH. A different or blank frequency on either code leaves each code to its own dates, as before.
- **Star:** the same plan also fills "Prophy and Perio maintenance share freq?" Yes. Smile's form has no such question.
- **The audit is unchanged:** D4910 keeps its own dates there (team rule, 11/10), since the sheets keep D4910 NH. This follows the MetLife Fill Form change of 11/30.
- **Superseded 12/02 by the Sharing Histories sheet (last section):** History is shared whatever the frequency, in the audit too. Star's share-frequency question keeps the same-frequency rule.

# Delta Dental NJ audit: first real export, and Cigna Fill Form QA (Smile Partners) [12/02]

From the files the BPO left in `Material/Sabrinaa Int` on 12/02: a DD NJ sheet (verified 11/12 for an 11/17 visit) with the portal print and an export scraped 12/01, and two Cigna fill reports (Smile and Star).

**Delta Dental NJ audit** (`carriers/delta_dental_nj/`; was 3 mismatches, now 1)
- **As of the verification date (DD MO's 11/10 + 11/11 team rule, now for DD NJ too):** the sheet is held to its Verification Date, or to the day before its Appointment Date when that comes first. Portal service dates after that day are left out of History unless the sheet lists them. With none left, the portal reads NH. The row's note names the dates left out. The 11/17 visit's FMX / pano no longer mismatch the sheet's NH, and D0120 / D0150 / D1110 / D4910 now read 05/13/2026 alone. Paid-to-date amounts that differ while the portal has later services are not comparable, with the dates named. A sheet with neither date compares every portal date, as before.
- **Dependent Age Limit:** read from the header's "Dependent eligibility: Through age 26" → 26. Before, it read NAL: the shared reading looks for a provision the NJ portal never prints.
- **D7210 stays on the Amalgam row (no change):** the real export's D7210 lookup pays 80%, and so does the sheet. The "Oral Surgery/Surgical Extractions" row pays 50% and is not D7210's class. The other 17 class-mapped codes all agree with their own lookup on this export. A test now guards D7210 at 80%.
- **D1110 / D4910 history:** comment corrected only. D4910 visits count as D1110 history (one way, as for DD MO). The portal's D4910 row also lists D1110 visits as Related, and the sheet records those dates.
- **Still a mismatch, correctly:** Starting Month of Plan Year. The sheet says January; the portal (12/01 and the 11/13 print alike) says the service year runs May 1, 2026 to Apr 30, 2027.
- **Still not done:** the NJ scrape is only downloaded, never sent to the server, so DD NJ has no Fill Form yet.

**Cigna Fill Form**
- **Ortho Coverage · Age Limit 0 when ortho isn't covered (Smile, every carrier):** the 11/25 "age 0 whenever a code is not covered" rule looked for a Frequency of NC. The Ortho Coverage row has no Frequency cell, so its age stayed blank. A row with no Frequency cell now counts as not covered by its Percentage "0" (`prefill.py`, `_not_covered_ages`). Over the 488 stored scrapes, this adds D8080 Age Limit "0" on 246 Smile fills (Aetna, Delta Dental, Cigna, MetLife, DD MO) and changes nothing else. Star's engine is its own copy and is unchanged.
- **Ortho Maximum Covered / Ortho Payment Timing stay blank when the plan has no orthodontic maximum** (the Smile patient's plan has no orthodontic class at all), as for every carrier.
- **Checkboxes (panel):** the Details list now re-reads a box the fill clicked, by its name on the page, and looks again 1.5 s after the fill. Sabrina ticks late and may redraw the box, which left "Appointment Note: not ticked" listed (in extension builds made from master after 12/02, manifest 1.80 on).
- **Left blank on purpose, unchanged (user, 11/25):** Dental Exchange Payer Name; PMS Payer Name and payer ID (offered as hints); STREET1 / CITY / STATE / ZIP; INS PHONE#; INS FEE SCHEDULE; Eligibility Notes. Star's report asks for the payer, address and phone to be filled, which is waiting on a decision.
- **Not stated by this Cigna scrape (Star):** SSN#, FAMILY MAX / USED (individual plan, no family maximum), PRE-AUTHORIZE OVER, D0150 freq per provider?, D9944 Bruxism only? (D9944 is not covered on this plan).

# Sabrina Fill Form: Delta Dental NJ (Smile Partners) [12/02]

DD NJ had the audit only: the extension downloaded the JSON and never sent it to the server. Checked against the first real export (scraped 12/01) and the team's sheet for that patient. The audit is unchanged.

- **Extension (builds made from master after 12/02, manifest 1.80 on):** `content_D_NJ.js` sends the scrape to the server with `SCRAPE_DONE` (carrier `delta_nj`), as every other payer does. It downloads the JSON itself only when the extension's background can't take it at all. The popup's Download JSON button saves NJ's last scrape.
- **IN OR OON from the scrape:** the pop-up's pick before the crawl (`selected_network`): PPO and Premier → In, Out of Network → Out. An export without a pick, from the old shared AR script, takes IN OR OON from the form.
- **Dates:** the portal prints "Oct 13, 1986". The date of birth and effective date are restated as MM/DD/YYYY for the Fill Form only (`prefill_export`), so Patient Eff Date fills and the scrape is matched to the form by DOB, family members included.
- **Frequencies in the portal's own span** (`form_frequency`): "1x Per 60 Months" → 1X60Months, as the sheet has it (it was 1X5Year); "3x Per Day" → 3X1Day (it was 3X1Month). A covered code the portal gives no frequency for fills "Frequency not available", not "No Frequency". Years, benefit periods, lifetime and NC read as for every carrier.
- **Unavailable vs. no frequency:** blank / `N/A` frequency → "Frequency not available". "Whenever necessary" / "As often as necessary" → "No Frequency"; explicit no-frequency / no-limit wording keeps the existing "No Frequency" mapping. A stated interval keeps its normalized frequency; not-covered codes remain NC.
- **Cells the NJ spec doesn't read** (`FORM_ONLY_SPEC`): Preventive / Basic / Major % from D0120 / D2160 / D2740; D4381 percentage and frequency; D4260 frequency; D1510 Age Limit (0 when it is not covered); Ortho Coverage Age Limit from the ortho age reader ("Age limit: None" → 99).
- **`form_only`:**
  - **Relation to Insured:** ~~Self when the patient is the subscriber.~~ **Superseded 12/07 (PR #97):** from the portal's own Relationship line; the crawl never captured a subscriber name, so this made every patient Self. A dependent can be a spouse or a child, which the portal doesn't say, so it is left to the user (the panel still sets Self when the form's names and DOB match).
  - **Plan Type:** PPO when the plan type says PPO ("PPO Plus Premier"); HMO for DeltaCare / DHMO; any other plan type is left blank.
  - **Calendar/Fiscal:** the service year. Jan 1 – Dec 31 is Calendar; any other year is Fiscal ("May 1, 2026 through Apr 30, 2027").
  - **Ortho Maximum Covered and "Are Major Services Paid on Prep or Seat date?":** the audit's own readings, which NJ's spec keeps under keys the shared form map doesn't know.
- **D2391 / D2740 downgrade questions [12/23]:** coverage alone does not establish a downgrade answer. Leave both questions blank unless the portal explicitly states an alternate benefit; an explicit alternate benefit answers Yes. This applies to the audit and Fill Form.
- **D9310 frequency [12/23]:** "Whenever Necessary" in the procedure's variation text means "No Frequency", not "Frequency not available".
- **Not filled:** waiting-period rows. NJ's Eligible Benefits table labels its rows "Unknown", and no real export with a wait has been seen, so there is no Basic / Major mapping yet. "Is there a waiting period" is still answered, and the panel lists the details when it is Yes. Ortho Payment Timing (not on the portal).
- **Star Dental** has no DD NJ folder; a Star form refuses an NJ scrape, as before.

# Sabrina Fill Form: MetLife plan with no annual maximum → Yearly Max 99999 (Smile Partners) [12/02]

User decision, 12/02. Fill Form only (`carriers/metlife/prefill.py`, `form_only`); the audit is unchanged.

- **When:** the export has no Annual maximum amount (the scraper writes N/A when the page shows no Annual card), while another card on the Maximums & Deductibles tab states an amount (a deductible, or the orthodontic Lifetime card). The tab had loaded, so the plan has no annual maximum. Scrapes 546 and 676 (one member, 12/01 and 12/02: deductible $50, ortho $3,000) now fill Yearly Max 99999.
- **Not when every card is N/A:** that's the tab read before it loaded (fixed in extension 1.76, 11/30), and three such patients had a maximum when crawled again. Yearly Max stays blank, as before, and the panel lists it. The scraper's "0.0" stand-in for a missing Lifetime card doesn't count as a card read.
- ~~**Paid to Date** is left as the portal states it (nothing is read for a plan with no maximum).~~ Superseded 12/07: Yearly Max Used is 0 (see "Deductible Met? Yes on a $0 deductible … [12/07]" below). Every other stored MetLife scrape fills exactly as before.
- **Star Dental** has its own MetLife copy and is unchanged.

# Sharing Histories sheet: DD Toolkit, DD MO and DD INS (12/02, Smile and Star)

Source: "Sharing frequencies & Histories- Smile Partners.xlsx" (Saisanath, 12/02). User decisions 12/02: DD MO follows the sheet exactly; D1110 and D4910 always share on DD MO; the Toolkit keeps its Bitewings and Fluoride rows; the rules apply to Star too. They live in the audit's portal reading, so the audit and the Fill Form agree. Tests: `tests/test_history_share_1202_review.py`.

- **DD Toolkit** (`portals/delta_toolkit.py`):
  - An Exam history is D0120's, D0140's and D0150's (unchanged).
  - A routine row whose Eligible column reads Yes gives NH (unchanged).
  - D0210 and D0330 share both ways **whatever the limitation says**. Both codes get every date either carries, newest first. Before this, they shared only when one sentence named both, and only onto a blank code.
  - **New:** dates on the Adult Cleaning (D1110) or Child Cleaning (D1120) row are D1110's history. D1110 stays NH when its own row reads Eligible Yes, and a Child Cleaning row reading Eligible Yes adds nothing.
  - Kept (not on the sheet): Bitewings row → D0274; Fluoride row → D1206 and D1208.
- **DD MO** (`portals/delta_mo.py` `_MO_SHARED_HISTORY`):
  - D0120 ↔ D0150, D0210 ↔ D0330 and D1110 ↔ D4910 share both ways.
  - **[12/04, Smile; every client since 12/16]** D1120 joins D1110 / D4910 (three ways), D1206 ↔ D1208 share, and D0272 → D0274. See the 12/04 and 12/16 sections.
  - **[12/28, Smile]** D4342 → D4341, one way, is back. See "Smile DD MO: D4341's History takes D4342's dates".
  - Every other code keeps its own dates. Dropped: D1206 ↔ D1208, D4342 → D4341, the one-way D4910 → D1110, and pairs read from limitation wording ("also applies to", "shared with", "combined with"). Star had only the limitation-wording pairs; it now has the sheet's three.
  - The Fill Form's own D1110 / D4910 history step is gone, because the audit now shares them.
- **DD INS** (`portals/delta_dental.py` `_DD_SHEET_HISTORY_FROM`):
  - Codes the website lists under "Limitation may also apply to" share dates (unchanged). This covers D0120 → D0140 / D0150 and D1110 → D4910.
  - **New**, whatever that column says: D0270 and D0272 dates → D0274; D1120 → D1110 (one way); D1206 ↔ D1208. A code's own Benefits Search dates count as its history for these shares.

# Guardian Fill Form: Ortho Maximum Covered, and CDT searches past Guardian's limit (Smile Partners) [12/02]

BPO QA 12/02 (Leslie Johnson's fill, `Material/Sabrinaa Int`): Ortho Maximum Covered blank; D5899, D7140, D7210, D5995, D6057 and D6058 blank.

- **Ortho Maximum Covered** (`carriers/guardian/prefill.py`, Fill Form only): **Lifetime** when Guardian's Plan Allowance "Orthodontic" row on the network filled states a lifetime limit above $0 (Leslie: $2,000). Blank when orthodontics is Not Covered, or the row has no lifetime amount (the audit reads no orthodontic maximum then either). Every stored Guardian scrape now fills Lifetime.
- **Why the codes were blank:** Guardian answers only **3 CDT code searches per page load**. The 4th gets HTTP 403, or the banner "We're updating our system right now. Please refresh the page or come back later." This happened on every crawl from 11/30 to 12/02 (scrapes 429, 460, 462 and 690), with the extension's clicks and with real ones. A refresh gave 3 more (scrape 430). So only D1510, D2980 and D4260 were ever searched. D9944 still filled from the main page's "Other Basic" row, which names it.
- **Fix (extension, `content_guardian.js`):** when Guardian stops answering and searches remain, the crawl saves what it has, reloads the page itself and searches the next 3. It does this up to 3 reloads: 10 searches over 4 page loads. The panel says so ("leave this tab open"). The benefits answer from the first load is kept: right after a refresh, Guardian once answered with no percentages and $0 used (scrape 430). A load that answers no search ends the crawl and sends what it has, so a real outage costs only one reload. One answer goes to the server, at the end.
- **Simulated in V8 only** (Leslie's export plus scrape 430's real answers for D7140 / D7210 / D9944; the extras' answers made up): all 10 are searched, and the Fill Form then fills D7140 / D7210 80% and D9944 80%. D5899 / D5995 stay blank if Guardian's search finds no row for them (still undecided: Not Covered or unknown). Needs a build and one real patient.
- **Restored in the shared Smile engine** (`sabrina/smile_partners/prefill.py`): the `unusable` refusal and form_only `"replace": True`. Both were dropped by c0047ea (PR #88, Aetna / Cigna), and their tests failed on master. Without them, Guardian and Smile DD RI cells got a second "No Frequency" cell next to "Frequency not available". On a new plan the panel keeps the first value, so "No Frequency" would have come back. Also, Guardian's answers with no benefits in them were filled again. The months change from that PR (`_frequency`) is kept.

# DD RI: D0210 and D0330 share history (Smile Partners) [12/03]

Sandhya's PR #89, for the BPO's 11/30 DDRI rows ("D0210 / D0330 sharing frequency and history", scrape 449: D0210 02/19/2025, D0330 11/19/2026), with one review fix.
- **History** (`carriers/delta_dental_ri/portal.py` `_shared_radiograph_history`): D0210 and D0330 both get every date either code carries, newest first (scrape 449: "11/19/2026, 02/19/2025" on both). This is the same as the 12/02 Sharing Histories sheet on DD Toolkit and DD MO. It is read in the portal reading the audit uses, so the **audit changes too** and agrees with the Fill Form. When neither code has a date, nothing changes: D0330 takes D0210's NH, D0210 keeps its own value.
- **Review fix:** the PR shared the dates in the Fill Form only, and gave both codes D0210's dates whenever D0210 had any. D0330's own dates were dropped (scrape 449 would have filled D0330 with 02/19/2025, losing 11/19/2026). And the audit would have flagged our own fill of D0210 (e.g. scrape 741: D0210 NH on the portal, D0330's 04/24/2024 on the form).
- **Frequency:** already the same on both codes on every stored DD RI scrape (1X60Months or 1X36Months), so nothing was changed.
- Checked on every stored scrape: only Smile DD RI's D0210 / D0330 history cells change (13 scrapes). Star's own DD RI copy is unchanged.
- **Star Dental too** (user decision 12/03, `sabrina/star_dental/portals/delta_dental_ri.py` `_share_radiograph_history`): the same sharing in Star's own translation of the export, so Star's audit and Fill Form both read it. Neither code dated: both stay "—". Star's frequency window still applies to the shared dates where the sheet says NH (scrape 748: D0330's 07/01/2020 is outside 1X60Months, so 02/19/2025 is kept). Star's "FMX and Pano share freq?" question is unchanged (still from the benefit line). Every stored scrape: only Star's D0210 / D0330 history cells change.

# DD NJ: codes the portal lists as sharing a frequency limit share history (Smile Partners) [12/03]

Neha's PR #90, with one review fix. `portals/delta_dental_nj.py` (audit and Fill Form both read it).
- **Rule:** an Eligible Benefits row's "Similar procedures performed impact frequency limitations - D0120,D0130,D0140,…" list is one history group. Every code in it gets every date of every code in it, newest first. This is added on top of the existing pairs (D0120 ↔ D0150, D0210 ↔ D0330, D1206 ↔ D1208, D4910 → D1110, D4342 → D4341) and the "also applies to / shared with" wording in a code's own lookup. It's the portal's own statement, the way DD INS follows "Limitation may also apply to". NJ was not on the 12/02 Sharing Histories sheet.
- **What the portal lists on the stored NJ scrapes:** exams (D0120, D0130, D0140, D0145, D0150, D0160, D0170, D0180, D9310, D9450; on one plan the Limited Evaluation row lists D0140 with D0160 / D0170 / D9310 / D9450 only, so D0140 stays apart from D0120 there); D0210 / D0330; cleanings (D1110, D1120, D1201, D1205, D4346, D4910); surgical perio (D4210–D4260).
- **Effect on the 5 stored NJ scrapes:** D0140 takes the exam dates (720: NH → 05/05/2026, 04/21/2025). D4910 takes the cleaning dates (750: 2 dates → 30). On 929, an 11-year-old, D1110 and D4910 go from NH to 10/27/2026, 04/21/2026, from the portal's "Related" visits on D1120. Nothing else changes, in Smile or Star.
- **Review fix:** the PR linked every code named anywhere in the cell. Now only the list after "impact frequency limitations" is linked, so a cell that also says, say, "not payable within 30 days of D4341" doesn't merge D4341's dates. The results on all stored scrapes are the same as the PR's.

# AI Extension Findings 12/03 (Sanath, Smile Partners production): DD Toolkit, DD MO, DD INS

Source: "AI Extension Findings.xlsx" (Sanath, 12/03), rows 12–40. Fill Form unless marked. Tests: `tests/test_smile_dd_1203_review.py` (synthetic).

- **DD Toolkit, D6057 / D6058 (rows 12–19; user 12/03, Smile only):** they no longer take "Implants and/or the restorations are payable once per tooth per five-year period"; that sentence is D6010's. With no sentence of their own they are "Frequency not available" (`smile_partners/portals/delta_toolkit.py` `_FREQUENCY_PHRASES`, so the **audit changes too**). Star keeps 11/25 (1X5Years). D6056 is unchanged.
- **DD Toolkit, exams (row 18, App 353020; Smile and Star):** "Comprehensive and periodic oral evaluations are limited to two per calendar year" is D0120 / D0140 / D0150 / D0180's frequency (2X1Year). "oral evaluations" joins "oral examinations" / "oral exams"; it was read as no frequency. Audit too.
- **DD Toolkit, D1206 / D1208 age (rows 13, 15):** a covered D1206 / D1208 whose rules state no age limit fills Age Limit **99** (the audit's "no age limit"). A stated age is kept; a code at 0% / Not Covered gets the usual 0.
- ~~**DD MO, "No Frequency" again (rows 29, 35, 36; Smile and Star):**~~ **Superseded 12/08 (user): "Frequency not available", as the Toolkit.** a listed code with a blank Frequency cell fills "No Frequency", as before 12/02. The 12/02 "Frequency not available" was meant for the Toolkit only (Jayarama, Teams 12/03; the insurance representative confirmed No Frequency). The `form_frequency` hook is gone from both DD MO folders.
- **DD MO, Relation to Insured (rows 30, 32, 34):** Child / Son / Daughter → **Child**, Dependent → Dependent, Life Partner → Spouse (was blank). Star already sent Child; it now also maps Life Partner. The panel (extension 1.82) falls back to "Dependent" on a form with no "Child" option.
- **DD INS (rows 38–40; Smile):**
  - **Relation to Insured:** primary_patient's "Member type": Subscriber → Self, Spouse → Spouse, Dependent / Child → Dependent.
  - **Ortho not covered:** Ortho Maximum $ and Used Amount fill 0 when the audit read none.
  - **Ortho Maximum Covered:** Lifetime when a maximum listing Orthodontics is a "Lifetime …" one above $0 (Yearly for any other), only when ortho is covered. **12/08:** a lifetime one wins over the plan's calendar maximum listing every treatment type (it was read first, giving Yearly).
  - **Ortho Payment Timing:** from the "Orthodontic Payment" provision's wording (monthly / quarterly / semi-annual / annual / lump sum). Wording that names no schedule is left to the user. ~~"the remaining orthodontic benefit will be paid within 12 months" is left to the user.~~ **Superseded 12/08 (user):** Yearly. Only when ortho is covered.
  - **D4341 Quads:** 4 when D4341 is covered and no quads are read (Delta INS never states them; as Aetna). Not covered: blank.
  - **Not covered Add codes** (D8090, D5995, D6057, D6058, D9310): Percentage **0**, replacing 11/26's blank (user 12/03). The `adjust_grid` hook is gone.
- **Not changed:**
  - **DD MO Preventative Included in Yearly Max (rows 29, 35, 36):** all three are the opposite of the MAXAdvantage flag, but the 11/10 rule (MAXAdvantage as it reads) is what fixed David Olea, Maryjoe Amaihe, Tammy Swank and Avery Warren. Inverting would break those. Needs the three patients' exports.
  - **DD MO shared histories D1206 → D1208, D1120 → D1110 / D4910, D0272 → D0274 (rows 30, 34):** the Sharing Histories sheet's DD MO section lists only D0120 ↔ D0150, D0210 ↔ D0330 and D1110 ↔ D4910 (user 12/03: follow the sheet). Those pairs are in its DD INS / Aetna / UCCI sections. **Done 12/04 for Smile (next section).**
  - **DD Toolkit deductibles, D4910 4X1Year vs 2X1Year (rows 18, 19):** need the Toolkit exports of Apps 353020 / 352990. **Done 12/04 (DD Toolkit 12/04 section).**

# DD MO 12/04 (Smile Partners): AI Extension Findings 12/03, rows 29–36

Source: Sanath's "AI Extension Findings.xlsx" (12/03), DD MO rows. User decisions 12/04. Tests: `tests/test_ddmo_1204_review.py`, `tests/test_history_share_1202_review.py`.

- **Shared histories (rows 30, 34: appts 361888, 351496), Smile only** (`smile_partners/portals/delta_mo.py` `_MO_SHARED_HISTORY`, `_MO_HISTORY_FROM`). Audit and Fill Form both use them:
  - D1110, D4910 and D1120 are one group. A Child Cleaning (D1120) date is D1110's and D4910's history, and D1110 and D4910 take each other's dates as before.
  - D1206 ↔ D1208 share both ways again (dropped 12/02, back for Smile).
  - D0272 dates reach D0274 (one way).
  - The 12/02 pairs D0120 ↔ D0150 and D0210 ↔ D0330 are unchanged. ~~Star DD MO keeps the 12/02 sheet's three pairs only.~~ **Superseded 12/16 (user):** every client has these groups.
- **Preventative Included in Yearly Max (rows 29, 35, 36: appts 359527, 352876, 352252): not changed.** It stays the member's Max advantage flag as it reads (11/10 rule, Mahesh): Max advantage No is No, Yes is Yes (user 12/04, keep as-is). The three rows remain open as reviewer findings against that rule.
- Relation (rows 30, 32, 34) and "No Frequency" (rows 29, 35, 36) were fixed in 1.82.

# DD Toolkit 12/04 (Smile Partners): AI Extension Findings 12/03, rows 18 and 19

Source: Sanath's "AI Extension Findings.xlsx" (12/03); exports of Apps 353020 and 350005 (user, 12/04). Tests: `tests/test_toolkit_1204_review.py` (synthetic), local `tests/test_ai_findings_1204_local.py`.

- **General deductible named "General including Orthodontic" (App 353020)** (`smile_partners/portals/delta_toolkit.py` `_general_deductible_row`): a Deductible row whose category starts with "General" is the plan's deductible. An exact "General" wins. Before, only "General" was read, so this plan's $50 / $100 deductible was left blank, and with no deductible text Deductible Applies to Preventive / Diagnostic filled Yes. Its "does not apply to oral exams, preventive services … X-rays" now gives No for both. An Orthodontic-only deductible row is not the general one.
- **D4910 and "additional periodontal prophylaxes" (Apps 353020, 352990)**: “Prophylaxes (cleanings) are payable twice per calendar year. Four additional periodontal prophylaxes are payable per calendar year.” no longer gives D4910 the additional count (4X1Year). D4910 has no frequency of its own from that sentence and inherits D1110's 2X1Year (reviewer: “Need to capture frequency for D4910 is 2X1 Year only”). A sentence that states periodontal maintenance's own limit is still read.
- **Missing Tooth Clause when no tooth replacement is covered (reviewer 12/04, Rakesh Arora)** (`_missing_tooth_answer`): the clause comes from the "payment will be made to replace a tooth that has been missing prior to the effective date" sentence: present → No, absent → Yes. The website prints that sentence only for a plan that covers replacing teeth. Where the export lists any of the replacement codes (dentures D5110–D5140, partials D5211–D5214 / D5225 / D5226 / D5282 / D5283, implant D6010, pontics D6240 / D6245) and every one is Not Covered or 0%, the clause is **not stated**: the audit row is not comparable and the Fill Form leaves it blank (it used to say Yes against the sheet's No). With no replacement code in the export, or one covered, the rule is unchanged.
- **Smile only (user 12/04).** Star's DD Toolkit keeps the exact "General" deductible match and reads the additional-periodontal count for D4910.

## Jefferson [12/03, rebuilt 12/07]

Jefferson Dental & Orthodontics (Sabrina ClientID 11), onboarded for Fill Form prefill (Veena, 12/03). Code under `sabrina/jefferson/`.

**12/07: built on Smile Partners' carrier layer** (user decision: Smile is the client built for all 10 payers). `sabrina/jefferson/` is now a copy of `sabrina/smile_partners/` (portal readers, breakdown, each carrier's parser / rules / compare / prefill hooks, the Fill Form engine) with Jefferson's own schema and form on top. Every client's business logic can differ, so: **rules about reading a portal, and rules this file marks as shared ("Smile and Star", "Star and the other Sabrina clients to follow"), apply to Jefferson; Smile's own team / user decisions do not.** Where Smile and Star disagree, Jefferson takes only what the portal states.

- **Schema:** the live **"Jefferson Dental"** tab of the All Clients Excel (144 rows; the older "Jefferson" tab does not fit the live form). Each row carries the label its Insurance Plan Breakdown prints (Austin sheet 11/25/2026, read by the parser) and its Fill Form row (`form_label`, Aniket's mapping of 12/03: 21 rows named differently on the form, e.g. "Limited Exam D0140", "Xray_Bitewings", "Fluoride D1206", "Replacement Frequency:Crown", "D4910_Shared_Freq_Prophy", "Coverage"). Each carrier's `spec.py` is generated from it: a row Smile's sheet also has reads its value as Smile's copy of that carrier does (its readers and fallback codes; the Toolkit and DD NJ look codes up exactly); a Jefferson-only row reads the same carrier's reader for the same fact.
- **Columns:** Frequency / Age Limit / History per the tab's flags. Age Limit: D1206, D1208, D1351, D1354, D2991, D8090. D4341's Age Limit is not a quad count: the quads are the question "Restricts to only 2 quads per day?" (a stated same-day cap of 1–2 Yes, 3+ No).
- **Jefferson's Yes/No questions from a carrier's reading** (`transforms.py`, audit and Fill Form alike): "Is Coordination of Benefits Nonduplication" (Yes for a non-duplication COB, No for any other); "Are Major Services Paid on Prep" / "-or- Seat?" (from the carrier's Prep / Seat date); the quads question; both composite downgrade rows (Bicuspids, Molars) from the posterior composite downgrade; "Ceramic / Porcelain Crowns downgraded?" and the D2740 → D2791 question from the posterior crown downgrade. Every other confirmative question is review-only.
- **Fill Form:** everything a carrier sends in Smile's names goes onto Jefferson's rows (`prefill.py`, `_to_jefferson`), or is left out and listed in the response's `not_on_jefferson_form`: Calendar/Fiscal Year, Plan Day, ~~Plan Type, Family Preventative / Diagnostic?~~ (sent since 12/11, see below), ortho deductible and met (Aniket: not on Jefferson's form), Preventative in Yearly Max, perio maintenance after SRP, Ortho Payment Timing, and cells Jefferson's grid has no column for. Plan % (PREVENTIVE(D0120)% / Basic / Major) from D0120 / D2160 / D2740, else the plan's class % (the Diagnostic % is not on the live form, 12/11). "Is Orthodontics / Endodontic Treatment / Periodontic Treatment / Oral Surgery a Covered Benefit?" and D8080 / D8090's covered column: Yes when any of their codes is above 0%, No when every stated one is 0 / Not Covered. "Is Orthodontics a Lifetime or Yearly Benefit?" is Sabrina's Ortho Maximum Covered field.
- **Smile's own decisions left out** (each marked "Jefferson (12/07)" in the code): Toolkit "2 quads when D4341 is covered" (11/12 reviewer); Toolkit D4910 inheriting D1110's frequency (Star never does); DD INS "4 quads when covered" (12/03); DD MO payer ID 43090 and the Missouri claims address, "Four Or More Teeth Per Quadrant" as 4 quads, no orthodontic maximum read as $0, and the downgrade answers inferred from limitations (only a stated "covered as amalgam" is read) (11/10 team rules; Star left them out too); DD MO's 12/04 history additions (D1120 group, D1206 ↔ D1208, D0272 → D0274; the 12/02 sheet's three pairs stay); MetLife Yearly Max 99999 with no annual maximum (12/02) and its Fill-Form-only D1110 / D4910 history share (11/30); Aetna's blank Not Covered D1206 / D1208 / D1351 / D1510 (12/02–12/04).
- **Smile's reading fixes kept** (they read the portal better; marked Smile-only in this file for rollout, open for a Jefferson decision): Toolkit "General including Orthodontic" deductible, D6057 / D6058 not taking D6010's implant sentence, D4910 ignoring the "additional periodontal" count, Missing Tooth not stated when no tooth replacement is covered (12/03–12/04); UCCI's team rules (this file: "Star and the other Sabrina clients to follow"), including Seat Date and 4 quads for every UCCI plan.
- **Parser:** a row whose label is a common word ("Fillings", "Dentures", "Bridges", "Coverage", "Or Seat") must open its line and is never a section title (the line before "Frequency"); repeated questions (D6104 / D7953 bone-graft questions, the two quads questions) are read after their code's row; a label found with a blank cell no longer lets its aliases claim another field's line. DD INS / DD MO / DD RI read the network from the sheet's Fee Schedule row.
- **Not filled (no reader states them):** Expiration Date (no carrier reads a term date), Subscriber Age Limit?, the ortho Waiting Period, share-frequency questions (Star-only readings), the bone-graft / same-day / Arestin questions. *(12/08: DD NJ and DD RI now read Subscriber Age Limit? and the Arestin questions, DD NJ the share questions; see below.)*
- **Scrapers:** Jefferson codes some scrapers never ask for are blank whatever the server does. The Toolkit, DD INS and (from extension 1.85, 12/09) DD MO take every client's codes from the bundled requirements spec (all 82 Jefferson codes). Not asked: Aetna, Cigna, DD NJ (11 codes: D0171, D0351, D1526, D5760, D5761, D6067, D6069, D6250, D9933–D9935), DD RI (those 11 + D7250), MetLife, Guardian (38), UCCI (41 never returned on the stored scrapes).
- **Extension 1.84:** the panel knows ClientID 11 and Sabrina's "Jefferson Dental & Orthodontics" header, offers Jefferson in Settings, and tries SPECIALITIES tabs on Jefferson's form as on Star's. Jefferson's form shares rows with other clients' forms, so it is never recognised by its rows alone.

### Jefferson: DD NJ and DD RI fields left blank [12/08]

Source: the UAT Fill Form tests of 12/08 (`Material/Sabrinaa Int/`: DD NJ, member 8062846665; DD RI, Bonnie Featherston. The RI fill ran on another patient, 0003305188, so its blank list was read only for rows that are on the form). Tests: `tests/test_jefferson_ddnj_ddri_1208.py` (synthetic).

- **Section restored:** this Jefferson section was lost in a merge on 12/07 (a158d69); it is back as dc02fc1 wrote it, plus this part.
- **DD NJ Yearly Max / Used** (`portals/delta_dental_nj.py` `_nj_split_maximums`): when the header's annual maximum line is empty ("- Delta Dental PPO:") and its "Plan Maximum … $696.50 used - $2,000.00 max" was put after the ortho maximum, the yearly maximum is read from there. The ortho maximum keeps only its own figures, before the first "Plan / Unique Maximum" label. The root cause is the scraper's header split (content_D_NJ.js), which is not changed.
- **DD NJ ortho age:** only a highest age is a limit. "Age limit: Age 2 and Over" and a code's "From age 2" are no limit (99), not 2. "through / under (the) age (of) 19" is 19, and a range is its highest age.
- **Subscriber / Dependent Age Limit?** (every Jefferson carrier): no age ceiling (99 / 999) is **NAL**, as Jefferson's breakdown prints it. Before this, 99 was sent.
  - **DD NJ:** the Dependent row is the ortho age, like every other Jefferson carrier. The generated spec had matched it by label to Smile's "Dependent Age Limit" (dependent eligibility, "Through age 26").
  - **DD NJ and DD RI:** Subscriber Age Limit? is NAL when the ortho age has no ceiling and D8090 (adult ortho) is paid. Otherwise it is not stated.
  - DD RI's ortho age is the export's, else 99 (scraper stand-in, team rule 11/05).
- **Arestin questions (DD NJ, DD RI):** "Is Arestin Covered Same Day as SRPs?" and "… as D4910?" are No when D4381 is not covered. A covered D4381 says nothing about the same day.
- **DD NJ share questions:** "D4910_Shared_Freq_Prophy" (D1110 / D4910) and "Does it share Freq with Routine Exams?" (D0120 / D0140) come from the portal's "Similar Procedures" lists. This is Star's reading of the same portal (both codes in one list → Yes, in separate lists → No, else not stated, and both codes must be paid). DD RI's export lists no shared codes, so its share questions stay blank.
- These answers are read in each carrier's `portal.py` and wired in its `spec.py`, so Jefferson's audit compares them too.
- **Rows the "Jefferson Dental" tab lacks** but the live form shows (the testers saw them on the PERIODONTICS / ORAL SURGERY / ORTHODONTICS tabs):
  - D6057, D6190, D7310, D8220 and D8680 Coverage %;
  - Frequency on D6010, D6056, D6057 and D6190.
  - They are Fill Form only (`prefill.py` FORM_ONLY_SPEC) and filled for every Jefferson carrier that states the code. D6190 is back, as a form row only (the 12/07 test still keeps it off the sheet spec).
  - DD RI fills "Frequency not available" on these for a covered code with no stated frequency, as on its other codes.
- **Labels the panel tries:**
  - Every code row is tried by its form label, then by the code anywhere in the label: last ("*D0220"), first ("D0220*": "D0220 and D0230 (PAs)", "D7140 – …"), or as the bare number ("*0220").
  - D6104 / D6190 are also tried by the input names Star's form uses ("6190", "Implant6190").
  - Questions are also tried by the form's own wording: "D4910 shared freq with Prophy?", "*Orthodontics a Covered Benefit*" (and Endo / Perio / Oral Surgery), "*Missing Tooth Clause*", the Arestin rows.
- **Not changed, for the user:**
  - Cells that were sent but stayed blank on the live form are a panel or form matter: Ortho tab Coverage / D8080 / D8090 %, the ORAL SURGERY tab never filling, and DD RI's "not on this form" D4910 / D9230 / D9110 rows. They need a re-test with this build, or the form's input names.
  - The Insurance Details fields the RI tester listed (Plan Type, Plan Day, Family Preventative / Diagnostic?, downgrade fields, FINANCIAL CLASS, INS PLAN NAME, PRE-AUTH) are not sent, per the 12/03 mapping ("not on Jefferson's form"); their input names are unknown. **12/11:** Plan Type and Family Preventative / Diagnostic? are sent (Cigna fill report, below).
  - **DD NJ percentages on a Premier or Out of Network plan (every client):** the scraper swaps in the selected network's % only for the codes in its class map (`applySelectedNetwork`, content_D_NJ.js: 18 rows on this export). The other rows (147 here) keep the PPO %. This plan pays PPO 90% / Premier 70% in 11 classes, so D7230 / D7240 / D7310 / D7953, D3320–D3348, D4261–D4267 … read 90% where the NJ tester saw 70%; the tester is right. Not fixed here: the fix belongs in the scraper or in every client's NJ translation.
  - Smile's and Star's DD NJ readers have the same maximum-split gap. Smile's also reads "From age 2" as 2.

### Jefferson: Cigna fill report, fields left blank [12/11]

Source: `Material/Sabrinaa Int/Jefferson_Cigna_U7775513401_0204PM_fill_report.txt`, the panel's Details list for a Cigna patient crawled with Jefferson saved (scrape of 12/10 14:04, 91 codes searched). The report gave 163 of 245 main-form fields filled, 28 values "not on this form" and 82 still blank. Jefferson only: `sabrina/jefferson/prefill.py`, `sabrina/jefferson/carriers/cigna/prefill.py` and the panel (`content_sabrina.js`, extension 1.89). Tests: `tests/test_jefferson_cigna_1211.py` (synthetic data), `tests/js/jefferson_field_labels_1211.test.js`.

- **Insurance Details on the live form:** PLAN TYPE, FAMILY PREVENTATIVE? and FAMILY DIAGNOSTIC? are on Jefferson's form, so they are sent now. This replaces the 12/03 mapping, which listed them as not on the form.
  - Plan Type comes from every carrier that reads it.
  - Family Preventative / Diagnostic? come from Cigna only, using Star's Cigna reading: class 1 (Diagnostic and Preventive) under the family deductible → Yes, otherwise No. No family deductible → not stated.
  - The plan **Diagnostic %** field is not on the form: the report listed it as "not on this form" and no Diagnostic field was blank. It is not sent; D0220's % goes on the PAs row.
- **Field labels:** the panel only found plain fields by input name. "Does Plan has OON Benefits?" and "Does Missing Tooth Clause Apply?" were not found, while "DOES THE PLAN HAS OON COVERAGE?" and "DOES MISSING TOOTH CLAUSE APPLY?" stayed blank.
  - The server now sends `field_labels`, the label printed beside the field, for OON coverage, Plan Type, Family Preventative / Diagnostic? and every question.
  - Panel 1.89 tries those labels when no input has the field's name. A question is tried as a plain field after its grid row.
  - Only Jefferson's server sends `field_labels`, so the other clients' fills are unchanged.
- **Grid columns the live form has:**
  - PAs - D0220 and D0230: Frequency and History.
  - D4921: Frequency.
  - Scaling Root Planing: Quads. The quad count each carrier reads goes here (Cigna's standard 4, the Toolkit's stated cap). Neither SRP row has a Yes/No cell, so "Restricts to only 2 quads per day?" stays an audit answer only.
- **Yes/No cells answered from coverage:** Yes when the code pays above 0%, No at 0% or Not Covered, the same reading as D8080 / D8090.
  - The cell beside D1354 ("D1354 Coverage"), D2991, D4921 and D9932–D9935.
  - "Are Composite Fillings Covered on Posterior Teeth?" from D2391–D2394.
  - "Ceramic / Porcelain Crowns Covered?" from D2740.
- **Cigna D1510 Not Covered** ("Not a covered service" / "No benefits for this service"): the Fill Form now gives 0 / NC / NH, as for every other Not Covered code. Before, the row was left blank. A failed lookup stays blank. The audit keeps its own rule (`_CIGNA_BLANK_WHEN_NOT_COVERED`: nothing to compare), and Smile and Star are unchanged.
- **Cells removed from Jefferson's grid:** D2520, D5940, D6250 and D9311 History; D9230 Frequency; D8040 Frequency and History.
  - These were "not on this form" while the rest of each row filled and nothing on the row was left blank.
  - They are no longer sent and are listed in `not_on_jefferson_form` instead.
- **Stored scrapes** (4,140 Jefferson fills, both networks, master against this change): only the changes above. Smile and Star are unchanged on all 12,420 fills.
- **Not changed, for the user:**
  - **Payer details:** INS E-CLAIM PAYER ID (62308), the payer names and the claims address stay "Pick yourself" hints. Filling them is a team decision.
  - **Panel or form issues that need a saved copy of the Fill Form page to diagnose:** the D7140–D7960 / D9110 % and "Is Oral Surgery a Covered Benefit?" (no ORAL SURGERY tab was opened; cause found and fixed 12/14, extension 1.90); "Is Orthodontics a Covered Benefit?"; the PAs row's Percentage staying blank although D0220's % was placed.
  - **Codes not asked by the Cigna crawl:** Cigna searches only codes in its own list (`CIGNA_ALL_PROCEDURE_CODES`), so D0171, D0351, D5760, D5761 and D9933–D9935 can't fill. D2194 and D5510 came back "Benefit lookup failed".
  - **Questions Cigna doesn't state:** the shared-frequency questions, Pre-Molars, Arestin, D9310 / D4267 same day, bone grafts, Bruxism, partial dentures. Also left blank: INS PLAN NAME, FAMILY MAX, PRE-AUTH, $/%, FINANCIAL CLASS.

### Jefferson: DD MO fill report, fields left blank [12/14]

Source: `Material/Sabrinaa Int/jefferson_ddmo_prefill_unfilled_fields.txt` and the export beside it (appointment 429053, Self, age 26; ortho "Dependents through age 18."). Jefferson only: `sabrina/jefferson/carriers/delta_mo/prefill.py` (`_fill_report_1214`), `sabrina/jefferson/prefill.py`, and the panel (`content_sabrina.js`, extension 1.90). Fill Form only; the audit is unchanged. Tests: `tests/test_jefferson_ddmo_1214.py` (synthetic), `tests/js/jefferson_speciality_tabs_1214.test.js`.

- **DD MO, read from the export:**
  - **INS PLAN NAME:** `member_details.plan_name`, as the website prints it (an internal code such as "MC2UDF4NP90NS_23342000_1"). The input name `insuranceDetails.planName` is a guess; the panel finds the field by its label "INS PLAN NAME".
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers, wherever a family deductible is listed. DD MO states per code whether the deductible applies, for the plan's one deductible (Star's reading on every Delta portal).
  - **ORTHO USED AMOUNT:** the orthodontic lifetime maximum's used amount (0), even when the maximum itself is blank. Sabrina takes 0 against a blank maximum.
  - **Is Orthodontics a Covered Benefit?:** `has_ortho` (user 12/14: Yes). This is the plan's answer, even for an adult whose D8080 / D8090 are not listed; those rows still read No / 0 for this member. It was No from D8080 / D8090 before (5 stored fills change).
  - **Adult Ortho Coverage** and the **Subscriber Age Limit?** row's Yes/No: No when ortho is for dependents only, Yes when there is "No age limit", No when the plan has no ortho.
  - **Pre-Molars Covered?:** D1351's limitation. "First and second permanent … molars only" → No; premolars, bicuspids, primary teeth or any tooth named → Yes.
  - **Composite / White fillings downgraded to Amalgam on Bicuspids / Molars:** No when D2391–D2394 are covered and no limitation mentions amalgam (user 12/14: "covered 90% → No"). "Covered as amalgam" stays the audit's Yes. This is Smile's 11/10 reading, which Jefferson left out on 12/07. It now applies to Jefferson's Fill Form only; the audit is unchanged.
  - **If Yes Covered as Major?** (PERIODONTICS tab): Yes when covered periodontal surgery (D4240–D4267) is in the Major group, No when it is all Basic.
- **Every Jefferson carrier (the form's cells):**
  - **D6100 Frequency:** each carrier's own wording. For DD MO, a blank frequency fills "No Frequency".
  - **Yes/No beside D4910, D8040 and D0140:** from each code's %, as for D1354 on 12/11. The user reads D4910's cell as "covered?", although its row label says "must be at least 90 days after SRP". D0140 has a second row on the ORAL SURGERY tab ("D0140 Yes, 100%").
- **Panel (1.90):**
  - **ORAL SURGERY tab never opened.** The panel's "tabs opened" line (12/11: ENDODONTICS, PERIODONTICS, ORTHODONTICS, Diagnostic, Dentures) shows what happened. The "Diagnostic" and "Dentures" headings on the General Breakdown grid matched the names added on 12/03 in case Jefferson's form tabs them. With them counted, the bar holding the tabs failed its size check, so only the exactly-titled tabs were clicked, and ORAL SURGERY is titled otherwise on Jefferson's form. Star's five titles now find the bar on their own, and every tab in it is opened, whatever it is called. Master's code on a model of that page returns exactly the report's list; the new code returns the five tabs. Star's tabs are found as before (tested).
  - **A code's row on a second tab** (D0140 on ORAL SURGERY): on Jefferson's form, every tab is opened, and a blank, visible copy of a filled code cell is filled with the same value. Copies are found by input name only (`<GUID>_<code>_<column>`), never by label, because questions repeat on tabs with different answers.
  - **A number box takes no "%":** "90%" is sent as 90. A value the page refuses is reported as "not accepted" instead of "filled". This may be why the PAs - D0220 and D0230 % stayed blank while its Frequency and History filled; that is not confirmed.
- **Stored scrapes** (14,232 fills, master against this change): only Jefferson changes, and only in the cells above. Smile and Star are unchanged.
- **Not changed:** the report's "no data" list (pre-auth, family max, NPI, Arestin, D9310, bone grafts, …). "IS ORTHODONTICS A COVERED BENEFIT?" under BENEFIT INFO is now sent as Yes. If it still stays blank on 1.90, the field is probably a radio button pair, which the panel does not fill; the Details list will show it as "not on this form".

### Jefferson: DD INS and Toolkit fill reports, fields left blank [12/14]

Source: `Material/Sabrinaa Int/jefferson_ddins_prefill_unfilled_fields.txt` (appointment 427495, a Dependent) and `jefferson_toolkit_prefill_unfilled_fields.txt` (appointment 429001, a Spouse), with the exports beside them. Jefferson only: `sabrina/jefferson/carriers/delta_dental/prefill.py` and `delta_toolkit/prefill.py` (`_fill_report_1214`, DD INS `prefill_export`), `sabrina/jefferson/prefill.py`, and the panel (extension 1.91). Fill Form only; the audit is unchanged. Tests: `tests/test_jefferson_ddins_toolkit_1214.py` (synthetic), `tests/js/jefferson_symbol_label_1214.test.js`.

- **Already fixed by the DD MO round (same day):** the ORAL SURGERY tab (1.90), D4910 / D8040 covered?, D6100 Frequency. DD INS already sends D7960 0 (it is on the portal's "not in portal" list).
- **Both carriers:**
  - **INS PLAN NAME:** DD INS `primary_patient.plan` ("Delta Dental PPO"); Toolkit Client Benefit Information's product ("Delta Dental PPO (Point-of-Service)"). **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers, where a family deductible is listed (as DD MO).
  - **$/% (ortho):** "$" where the plan states an ortho maximum in dollars. The input's name is not known: the panel finds the field by its label "$/%", and only when one field on the page has that label (1.91). **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
  - **Adult Ortho Coverage:** DD INS from D8090's % (covered → Yes, Not Covered → No). Toolkit from D8090 and the subscriber's ortho age (`orthoAgeLimitConfig.subscriberMaxAge`, less one: 99 → 98): D8090 covered and the subscriber covered to 19 or more → Yes; D8090 Not Covered, or the subscriber's ortho ends before 19 → No. The Toolkit also fills the Subscriber Age Limit? row (Yes/No, and the age when Yes) and the D8090 / D8040 Age Limit (the subscriber's age, when Yes). D8040's Age Limit is a new cell; only the Toolkit fills it.
- **DD INS:**
  - **"N/A" codes never paid on their own → Not Covered** (0, NC, NH, Covered No): "included in the fee for the completed service" (D0171), "included in overall patient management" (D9311), "not separately payable" (D9932–D9935), and "it is not a benefit of the member's plan" with another code's benefit applied, where the reader knows no substitute (D2520). Not D2391–D2394 (paid at their amalgam's %), not a row that states a limit ("limited to …"), and not a conditional "included in the fee" (D1354 on the same tooth and date as a restoration, D7410, D0601).
  - **Does D0140 share Freq with Routine Exams?:** D0140's limit counts "any oral evaluation" → Yes; its own "problem focused evaluations" → No.
  - **D4910 shared freq with Prophy?:** the prophylaxis limit's code list ("for codes D1110, D1120, D4346, and D4355") names D4910 → Yes, does not → No; with no list on D1110, D4910's own code list naming D1110.
  - **Pre-Molars Covered?:** a covered D1351 whose limitation names premolars / bicuspids, or no tooth at all ("once per tooth … for teeth without caries") → Yes; molars only → No. **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
  - **D4266 / D4267 same day as extractions?:** "not a benefit in conjunction with extractions" → No.
  - **Medical EOB required?** (ORAL SURGERY): the "Removal of Impacted Teeth" provision. Claims go to the dental plan first → No, to the medical plan → Yes. The input name `MedicalEOBrequired?` is a guess; it is also found by its label.
- **Toolkit:**
  - **RELATION TO INSURED:** the selected member's relationship (Subscriber → Self, Spouse, Dependent).
  - **D7960:** a retired CDT code, never in the Toolkit's list. It is read off D7961 / D7962 as on Jefferson's other carriers, and 0 when neither is stated (the report: both Not Covered → 0). On 30 stored Toolkit fills D7961 / D7962 are covered, so D7960 fills their % there.
  - **Does D0140 share Freq with Routine Exams?:** D0140 under D0120's own limitation ("Oral examinations … payable twice per calendar year") → Yes; one granting problem-focused exams of their own ("Two additional problem-focused exams …") → No. **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
  - **Pre-Molars Covered?:** the sealant limitation names bicuspids / premolars → Yes; molars only → No; no limitation → blank.
  - **Do Partial Dentures share frequency with Dentures?:** one limit for both on the complete and partial denture codes ("Full and partial dentures are limited to once in a five year period") → Yes.
  - **If Yes Covered as Major?:** covered periodontal surgery at the Major % (D2740) and not the Basic % (D2160) → Yes; at the Basic % and not the Major % → No; Basic and Major the same → blank (DD INS, 80 / 80, is left blank too).
  - **Waiting Period:** (ORTHODONTICS): every covered ortho code's waiting period "N/A" → No; any other → blank.
- **Stored scrapes** (master's morning run against this change): only Jefferson DD INS and Toolkit fills change, and only in the cells above.
- **Not changed:** PAs - D0220 and D0230 % (the % is sent: 100%; 1.90's number-box fix may cover it, not confirmed), the reports' "no data" lists.

### Jefferson: DD RI, UCCI and DD NJ fill reports, fields left blank [12/15]

Source: `Material/Sabrinaa Int/jefferson_ddri_portal_prefill_unfilled_fields_Bonnie_Featherston_2026-12-15.txt`, `Jefferson_UCCI_02233118_fill_report.txt` and `delta_nj_morgan_dorsey_2026-12-15_blank_fields 2.txt`, with the exports beside them. Jefferson only: `sabrina/jefferson/prefill.py` (`_question_row_cells`, `_ortho_covered_field`), `carriers/delta_dental_ri/prefill.py` and `carriers/ucci/prefill.py` (`_fill_report_1215`). Fill Form only; the audit is unchanged. No extension change. Tests: `tests/test_jefferson_1215.py` (synthetic).

- **Every Jefferson carrier:**
  - **IS ORTHODONTICS A COVERED BENEFIT? (BENEFIT INFO)** is Sabrina's Ortho Maximum Covered input (`benefitsInfo.orthoMaximumCovered`) on Jefferson's form. The carriers' Lifetime / Yearly went there first, and the portal's Yes was then refused as "kept as entered" (UCCI report). The field now gets the Yes / No of "Is Orthodontics a Covered Benefit?". Lifetime / Yearly is no longer sent and is listed under `not_on_jefferson_form`. With no Yes / No answer, the field is left blank.
  - **The question rows' own cells:** "Is Arestin Covered Same Day as SRPs?" History = D4381's history; "D4910_Shared_Freq_Prophy" History = D4910's and D1110's dates, newest first; "Do Partial Dentures share frequency with Dentures?" Percentage = D5211's %. NH when the portal answered the code with no date; nothing for a code it did not answer. Sent as grid cells named after the question (`<GUID>_<question>_<column>`) and found by the row's label.
  - **PAs - D0220 and D0230 % ? Percentage:** blank on three reports (Cigna 12/11, DD RI and UCCI 12/15) while the row's Frequency and History filled and D0220's % was never "not on this form", so D0220's own % cell went somewhere else on the page. D0220's % is now also sent as a second cell (`PAs-D0220andD0230%?`) that the panel can only find by the row's label (visible rows only). D0220's own cell is still sent.
- **DD RI** (Bonnie Featherston):
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers, where the export lists a Family Deductible (as DD MO 12/14). The export's own row decides: the shared breakdown fills a missing family deductible as 3 × the individual one. An individual answer of "Varies" sends nothing.
  - **NOT COVERED code with frequency N/A** (D0351, D2194): Frequency NC, with the 0 / NH already sent.
  - **LOOKUP UNAVAILABLE code whose frequency reads NC** (D9311): Percentage 0, as D4381 / D5899 / D9230.
- **UCCI** (member 02233118). UCCI lists, under each limitation, the related procedures it applies to; the group of the limitation a code's frequency comes from is the set of codes sharing that frequency (the group that decides History, team rule 11/05):
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers (D1110's / D0120's Applies to Deductible), where a Family Deductible row is listed.
  - **Pre-Molars Covered?:** D1351's tooth clause. "Permanent Molars" → No; premolars / bicuspids named → Yes. Read for a patient past the sealant age too, since the clause is the plan's.
  - **Does it share Freq with Routine Exams?:** D0120 in D0140's group → Yes; not in it ("D0140, D0160") → No.
  - **D4910_Shared_Freq_Prophy:** "In Addition To Routine Prophylaxis" → No; otherwise D1110 / D1120 in D4910's group → Yes, not in it → No.
  - **Do Partial Dentures share frequency with Dentures?:** D5110 / D5120 in the partials' group (D5211–D5214) → Yes, not in it → No.
  - **Not answered:** the crown downgrade rows. UCCI prints "Alternate Benefit Provision ~ Will Apply" on the base metal crown D2791 as well as on D2740, so it doesn't say the porcelain crown is downgraded (blank for UCCI since 11/05).
- **DD NJ** (Morgan Dorsey): nothing to change on the server. The server's fill for the export has every code and question the report lists. The panel didn't fill SPECIALITIES because no element on the page read "SPECIALITIES" (or "SPECIALTIES"), neither when Fill was clicked nor after its two 10 s waits. So no tab bar was found ("no tabs found on this form"). The DD RI and UCCI fills on the same form the same day opened it, so this was the page's state at the time (still loading, or not a New Plan form), not the NJ data.
- **Stored scrapes:** 33,656 fills (every client, both networks, master against this change). Only Jefferson changes: 3,148 fills, all 10 carriers, and only in the cells above. The question-row History cells are added on about 3,100 fills, the PAs row on 3,000+ and Partial Dentures % on about 3,000. Ortho covered: Lifetime → Yes on 2,173 fills, blank → No on 775, Yearly → Yes on 65, Lifetime → blank on 37 (no Yes / No answer). DD RI: NC on 38 cells (D2194, D0351, D4355, D6010, …) and 0 on D9311 (18) and D8220 (12), lookup unavailable. UCCI: 75 fills get Pre-Molars / the sharing questions. Smile, Star, Riccobene, Marquee, Pearl Street and Eastern are unchanged. MetLife scrapes 2475 / 2476 copy D5211's "670%" (a $670.00 copay read as a percentage, the open fixed-$ issue) into Partial Dentures %, as D5211's own cell already does.
- **Left for the user:**
  - **IND / FAMILY PREVENTATIVE? on a DD RI plan whose preventive services differ** (Cleaning, Fluoride, Sealants No; Space maintainers Yes: "Varies"). The report suggests NC or the majority answer (No). Smile's DD RI rule for diagnostic "varies" (PR #93) is Yes when any service says Yes.
  - **UCCI codes "No Coverage Due to Age Limitation"** for this adult (D1206, D1208, D1351, D1354, D1510, D1526, D2991): Percentage blank, as UCCI's reader has left it since 11/25. The page prints 0% for this patient, not the plan's percentage for the code. The Frequency and Age Limit come from the code's limitation, so the operator sees the age limit.
  - **D0351, D2194, D5510 on UCCI:** "No procedure panel in response". The scrape got nothing for them.
  - **DD NJ D5211 Frequency:** sent as "Frequency not available" (the code row's N/A). The report reads 1X8Years from the "Dentures and Partials" class row. The NJ reader maps only D5110 / D5212 to that class, and the same map also picks a code's network %, so it was not changed here.

### Jefferson: MetLife, four questions the portal answers [12/16]

Source: the user's accuracy check of Jefferson's MetLife fill (12/16) over the 255 stored MetLife scrapes (198 members; no Jefferson MetLife scrape exists yet): 143 of the 258 slots filled on average, the code grid 96.8% filled wherever the code was searched, and four questions never answered although the export states them. Jefferson only: `sabrina/jefferson/carriers/metlife/prefill.py` (`_jefferson_questions`, Fill Form only; the audit's rows read nothing for them). Tests: `tests/test_jefferson_metlife_1216.py` (synthetic).

- **Superseded by the user's Jefferson / MetLife blank-field instruction (12/17):** keep the Yes/No questions "Does it share Freq with Routine Exams?", "Pre-Molars Covered?", "Are Composite Fillings Covered on Posterior Teeth?", both composite-to-amalgam downgrade questions, "Ceramic/Porcelain Crowns Covered?", "Ceramic/Porcelain Crowns downgraded?", and the D2740-to-D2791 crown downgrade question blank. Leave the entire D4910, D8080 and D8090 rows blank. For D9932–D9935, leave only each row's Yes/No Covered cell blank; keep its other stated cells. MetLife only; the other carriers retain their existing behavior.
- **Additional blank cells** (user observation, 12/21): leave the Diagnostic percentage and D4921 Gingival Irrigation Covered cell blank on Jefferson + MetLife only.
- **Relation to Insured** (user observation, 12/21): Jefferson + MetLife fills only an explicit `Self` or `Spouse` relationship. Any other value—including `Subscriber`—stays blank and is protected from the panel's automatic Self inference. Other clients' MetLife behavior is unchanged.
- **Pre-Molars Covered?:** D1351's tooth clause. "PERMANENT MOLARS ONLY" and "1 sealant per permanent 1st & 2nd non-restored molars" → No; "PERMANENT MOLARS AND BICUSPIDS ONLY" → Yes. No tooth clause ("1 TIME IN 60 MONTHS") or Not Covered → blank.
- **Does it share Freq with Routine Exams?:** D0140's footnote, "Problem focused/limited oral exams share frequency with comprehensive oral exams" → Yes, "… do not share …" → No (also read when the portal prints it on another row).
- **D4910_Shared_Freq_Prophy:** Cleanings and Periodontal Maintenance, "The combined limit is N" → Yes above 0, No at 0 or when the plan doesn't combine them (the rule Jefferson's D1110 / D4910 History already follows).
- **Adult Ortho Coverage and the Subscriber Age Limit? row's Yes/No** (Jefferson's DD MO reading, 12/14): Maximum age for orthodontics, "Employee: Not Covered" → No, "Employee: No age limit" → Yes (Adult Ortho also Yes when only the spouse has no limit); orthodontics not covered → No. An age stated for the employee ("Employee: 19, End Of Treatment", 2 scrapes) → blank.
- **Stored scrapes:** only Jefferson's MetLife fills change. Pre-Molars No 213 / Yes 7 / blank 35; D0140 share Yes 240 / No 10; D4910 share Yes 215 / No 39 (the 39 plans stating "combined limit is 0"); Adult Ortho and Subscriber No 129 / Yes 123 / blank 3. Average slots filled 143 → 148.
- **The rest of the check (user: "fix the remaining MetLife issues for Jefferson", 12/16).** `carriers/metlife/prefill.py` (Fill Form only) unless marked; the two marked *audit too* are in `carriers/metlife/portal.py`, which Jefferson's MetLife audit reads as well.
  - **Copay plans** ("CoPay varies by procedure"): a code MetLife pays in dollars ("$82.00") has no %, so its % cell is left blank ("$650.00" went in as "650%"; Basic / Major as 127 / 650). Codes stated as a % on the same plan (D0120 100%, ortho 50%) fill as before. The covered Yes/No rows that read the % ("Is Endodontic Treatment a Covered Benefit?", D4910 / D0140 Coverage) get Yes when MetLife pays more than $0 for one of their codes. 1 stored member. The user didn't pick between blank and paid ÷ fee; blank is the safer one, the operator types the %.
  - **"PER 1 PERIOD"** ("2 PER 1 PERIOD FOR CHILDREN SEPARATED BY 6 MONTHS, 1 PER 1 PERIOD FOR ADULTS (LIBERAL INTERPRETATION)", D0274 on 40 members) is per benefit period, one year: 2X1Year / 1X1Year. The sentence itself went into the cell. Taken as a year (two visits "separated by 6 months" a period); not confirmed by the team.
  - **Frequencies per age band** ("… FOR CHILDREN, … FOR ADULTS", "… FOR PARTICIPANT TO AGE 19, …"): the patient's band, by Plan Overview's date of birth as of today (as the audit takes it). Children got the adults' clause (D1206 1X12Months for 2X12Months, D0274 1X1Year for 2X1Year; 5 stored scrapes each). No date of birth: the most restrictive band, as before.
  - **A 0% code with Frequency "NA"**: NC (was "No Frequency"; 1 member, 10 codes).
  - **A tooth clause with no count** ("PERMANENT MOLARS ONLY, EXCLUDING WISDOM TEETH" as D1351's whole frequency, 2 scrapes): Frequency left blank (the sentence went in); Pre-Molars still reads it.
  - **Waiting period** (*audit too*, `_breakdown_for_sheet`): read class by class. "Basic and Preventive Care: Waiting period Major: No waiting period" → Yes, applies to Basic & Preventive, months "—" (none stated): the shared reader answered No on seeing "no waiting period" anywhere (12 stored scrapes). Smile's copy still reads No.
  - **Smile's portal readings since 12/07, brought over:** limits worded per quadrant / tooth / sealant ("1 per quadrant in any 60 month period" → 1X60Months, was the sentence; 4 scrapes); no deductible card → $0 deductibles and met amounts whatever Covered Services' "Deductible Applies" says (*audit too*; 31 scrapes / 25 members were blank; Deductible Met? stays the user's, Jefferson's own rule); D0140 / D0150 History shared when D0140's footnote says they share frequency; D8080 / D8090 Not Covered (0) when the plan says ortho isn't covered and no ortho rows came back; Ortho Used capped at the maximum (Sabrina refuses more; 3 members). Not brought: Yearly Max 99999 / Used 0 with no annual maximum (Madhu's 12/07 Jefferson decision stands), D5899 NC (not on Jefferson's form), Smile's $0 deductible → Met Yes and 0% → NC team rules.
  - **Stored scrapes:** only Jefferson's MetLife fills change (85 of 255). Average slots filled 148 of 258; of 24,100 filled code cells checked against MetLife's row, none left wrong but the ones above by design (shared history, age 0 on not-covered codes).
- **Procedure frequency cells (12/23):** Jefferson MetLife now sends the frequency stated for D0180, D3320, D3332, D3347, D4240, D4249, D4261, D4263, D4264, D4267, D5510, D7220, D7250, D7510, D7960, and the form-only D6069 row. The same 34-code scope keeps its percentage cells, while the D8080/D8090 blank-row instruction remains. D8040 Frequency is not on the form; D5760/D5761's "NOT AVAILABLE" is not a stated limit and stays blank. D2194 still requires a scrape that requests it.

# DD RI Fill Form (Smile Partners): the BPO's 11/30–12/03 DDRI rows [12/07]

Sandhya's PR #93 (`fix/ortho-max-amount`), for appointments 324072 / 324073 (11/30, 12/03) and 146279 (12/02), with three review fixes. Smile's DD RI only: `carriers/delta_dental_ri/portal.py` (audit and Fill Form) and `prefill.py` (Fill Form). Checked on all 28 stored DD RI scrapes.
- **Relation to Insured:** Subscriber → Self, Spouse → Spouse, Child / Dependent → Dependent. Not filled when the export says N/A.
- **IND DIAGNOSTIC?:** where the diagnostic deductible reads "varies", Yes when any diagnostic service has Deductible Applies Yes (the x-ray services on 10 scrapes).
- **Ortho Maximum / Used Amount:** $0 when the portal states no amount: the "Elective Orthodontic Lifetime Maximum: Not Covered" plans (ortho only for dependents under 19, patient an adult) and plans whose ortho codes are Not Covered. (Review fix: not when the crawl read no maximums table at all while ortho is covered, scrapes 376 / 664: unknown, not $0.) Ortho Deductible / Met stay $0 as before.
- **Ortho Maximum Covered:** besides a stated amount above $0 (12/01), from the ORTHODONTICS benefit text: "Subject to a lifetime maximum" → Lifetime, an annual / yearly maximum → Yearly.
- **Ortho Coverage Age Limit (D8080):** "dependent children under the age of 19" → 19. (Review fix: the PR blanked the scraper's 99 everywhere. Where the ORTHODONTICS benefits name no age, "For all covered members", that is no age limit, 99, team rule 11/05, on the form and in the audit, 12 scrapes. Blank only where no orthodontic benefits were read.)
- **"As required" is No Frequency, not "Frequency not available"** (D0220, every scrape).
- **D6058 / D4355 Not Covered → frequency NC**, in the audit too (the BPO's 12/02 D6058 row).
- **Audit, ortho deductible (review fix):** the PR turned the scraper's "0" (written when there is no orthodontic row) into "not stated" on every scrape, while the Fill Form kept filling 0. A deductibles table that was read and lists no orthodontic deductible is $0 again; no deductibles table read is not stated.

# DD NJ: Relationship as the portal states it, faster crawl (Smile Partners) [12/07]

Neha's PR #97, with review fixes. Needs an extension build to reach the team (manifest still 1.83).
- **Relation to Insured / Relation to Subscriber:** the crawl now reads the portal's Relationship line (`patient_info.relationship`). Subscriber / Self / Employee / Member / Insured → Self, spouse wording → Spouse, child / dependent wording → Dependent (spouse and child are tried first). The 12/02 rule compared the patient's name with the subscriber's, but the crawl never captured a subscriber name, so every patient was Self, dependents too. An export without a Relationship line (every scrape so far) leaves both blank. A patient stated as the subscriber gives the subscriber's name and date of birth.
- **Crawl:** each procedure search waits until a result pane for every code searched has loaded (or shows Not Covered / Not Found / Invalid / Not Supported), instead of a fixed 2 s + 0.5 s per code; 0.1 s between batches instead of 1 s; chips are added and cleared as soon as the page shows them. A batch that doesn't load in that time is retried code by code; a code that still fails is recorded as "Portal lookup failed". Only the panes of the codes searched are read (review fix): with the fixed waits, scrape 1214 (12/04) read one batch's results twice, so 10 codes were never captured and 10 were duplicated.
- **Panel:** Details no longer lists DD NJ values for cells the form has no row for ("not on this form").
- **New: some chip problems stop the crawl.** A code whose chip doesn't appear within 1.5 s, or chips that don't clear within 3 s, stop the whole crawl with a message ("NJ: could not add procedure chip for D…"). Before, the crawl carried on regardless. Chip and pane timing come from the PR and were not tested on the live portal by the reviewer.

# MetLife 12/07 (Smile Partners): no in-network deductible reads $0 on In-Network cards; D5899 "cannot currently provide coverage information" is NC; D1110 / D4910 don't share at a combined limit of 0

BPO "AI Extension Findings.xlsx" (12/07), appointment 347873: "As per website there is no used amount for Deductibles, AI left blank instead of updating it to Zero".
- **Why it was blank:** many MetLife plans have no deductible in network but one out of network. Every in-network Covered Services row reads "Deductible Applies : No", and the out-of-network rows read "Yes". The extension reads the Maximums tab for the provider's network (`financials_network`), and on In-Network these plans show no Individual or Family card, so both came back N/A. The 11/25 rule ($0 for a plan with no deductible) looked at both columns, so the out-of-network "Yes" stopped it.
- **Rule** (`carriers/metlife/portal.py` `_no_deductible_plan`): only the column for the network the cards were read for counts. On In-Network cards with no deductible in network, the deductibles and amounts met are $0, in the Fill Form and in the audit. Out-of-Network cards use the out-of-network column. When the export doesn't record the network, both columns count as before.
- **Stored scrapes:** 9 scrapes of 7 patients go from blank to $0 (773, 923, 942–944, 1157, 1404, 1416, 1518). Nothing else changes for any carrier or client. Scrape 920 stays blank: it has an in-network deductible, and its Family card was read but its Individual card wasn't (extension side, not reproduced).
- **D5899 "We cannot currently provide coverage information on the details shared." is NC / 0** (appointments 348146 / 347539, "not covered, left blank"; user 12/07: "make it NC for this scenario"). It replaces the BPO's 11/30 "leave it blank"; the audit already read it as Not Covered (team rule, 11/10). 121 stored scrapes go from blank to 0 / NC. The message has also been seen on D9630 (3) and D8680 (1), which are not on Smile's form.
- **D1110 / D4910 under Cleanings and Periodontal Maintenance (user 12/07):** "The combined limit is 0" means the codes do not share frequencies, so each keeps its own History; a combined limit above 0 means they share (each code's History is every date either carries). It replaces 11/30's "any combined limit, 0 included", and is the audit's 11/20 team rule. Frequencies stay as MetLife states each code. 21 stored scrapes with a limit of 0 change: D4910 shows its own History (mostly NH) instead of D1110's date.
- **How:** `carriers/metlife/prefill.py` no longer has a `prefill_export` hook, so the Fill Form reads the export exactly as the audit does (`_portal_for_sheet`). Smile Partners only: Star's and Jefferson's MetLife copies are unchanged.
- **Not reproduced, from the same workbook:** OON Benefits blank (344521): every stored MetLife scrape fills Yes, so this wasn't reproduced.

# Fill Form: Deductible Met? Yes on a $0 deductible (every Smile carrier); MetLife with no annual maximum: $0 deductibles and Yearly Max Used 0 (Smile Partners) [12/07]

BPO, UAT appointment 324361: "INDIVIDUAL DEDUCTIBLE MET? / FAMILY MET AMOUNT / YEARLY MAX USED … pending, met amount is blank". The scrape (1789) is a federal MetLife plan read on In-Network cards. Individual, Family and Annual all show N/A; only the Ortho Lifetime card shows $3,000. Every in-network Covered Services row reads "Deductible Applies : No" (out of network: Yes, $50).
- **$0 deductibles, $0 met (MetLife)** (`carriers/metlife/portal.py` `_no_deductible_plan`): the 11/25 / 12/07 rule needs proof that the Maximums tab had loaded. That used to be the Annual card stating an amount, which a plan with no annual maximum never has. Now the Ortho Lifetime card counts too (the 0.0 stand-in for a missing card still doesn't, and a tab with every card N/A stays blank). This applies in both the Fill Form and the audit. 11 stored scrapes (one plan shape, all In-Network cards) go from blank to $0 deductibles and $0 met.
- **Yearly Max Used 0 (MetLife, Fill Form only)** (`carriers/metlife/prefill.py` `form_only`): with Yearly Max 99999 (no annual maximum, 12/02), Yearly Max Used is 0, because nothing is used against a maximum the plan doesn't have. Aetna and UCCI already fill 0 under an unlimited maximum. 21 stored scrapes go from blank to 0.
- **Deductible Met? Yes on a $0 deductible (user 12/07, every Smile carrier)** (`sabrina/smile_partners/prefill.py` `_met_flags`): a $0 Individual / Family deductible is met, whatever the amount met reads. This replaces "left to the user". A deductible above $0 is Yes once the amount met reaches it and No before; a deductible or amount met not read leaves it blank, as before. Stored scrapes, blank → Yes only: Aetna 54, Toolkit 49, Cigna 28, MetLife 28, UCCI 25, DD 13, DD RI 7, DD MO 4. On 25 Toolkit / DD MO plans the portal lists a family deductible of $0 next to an individual one ($25–$100), so Family Met? now reads Yes while Individual Met? can read No.
- **Star Dental and Jefferson** have their own `_met_flags` and MetLife copies and are unchanged. **[12/16, user]** A $0 deductible is met on every client's DD INS, Toolkit and DD MO fills; their other carriers are still unchanged.

# AI Extension Findings 12/08 (Smile Partners production): DD Toolkit, DD INS, DD MO

Tests: `tests/test_prefill_1208_review.py` (no patient data).
- **DD Toolkit, "once every three calendar years" (FMX / Pano, every client):** the frequency reader knew "in any three years" and "per two calendar years" but not "every", so "Full mouth x-rays … or a panorex are payable once every three calendar years" gave D0210 / D0330 "Frequency not available". "Once every N months / years" now reads like "in any N months / years" (1X3Years; the panel matches the form's spelling), and "every calendar year" like "per calendar year". Smile, Star, Jefferson and Park Dental (user 12/08; Park's reader also accepts "calendar" before months / years now).
- **DD Toolkit, Relation to Insured (Smile):** was never filled. Now the member picked in All Family Members (`member_details.selectedMember.relationship`), as DD MO reads it: Subscriber / Self → Self, Spouse / Domestic or Life Partner → Spouse, Child / Son / Daughter → Child, Dependent / Student → Dependent. Star keeps its own mapping (Dependent → Child).
- **DD INS, Waiting period rows:** Endo and Ortho rows as well as Basic and Major (user 12/08); see the 11/26 section.
- **DD INS, Ortho Payment Timing:** "the remaining orthodontic benefit will be paid within 12 months" → Yearly (user 12/08; it was left blank on 12/03).
- **DD INS, Ortho Maximum Covered:** a lifetime orthodontic maximum wins over the calendar maximum that lists every treatment type.
- **Not reproduced: DD INS Plan Type blank.** The export states "Delta Dental PPO", and both the live server and master fill PPO.
- **[12/09, user] DD MO, blank Frequency → "No Frequency" (Smile, Star, Jefferson):** the Fill Form writes "No Frequency" for a listed code whose Frequency cell is blank (Jayarama, 362986: the insurance representative confirmed that a frequency the website doesn't state is "No Frequency"). `carriers/delta_mo/prefill.py` `form_frequency`. It replaces the 12/08 rule below. The Toolkit keeps "Frequency not available". The audit is unchanged: the two wordings are the same answer (frequency alias rule).
- ~~**DD MO, blank Frequency → "Frequency not available" (user 12/08; Smile, Star, Jefferson):**~~ *Superseded 12/09.* as the Toolkit. It reverses 12/03's "No Frequency". DD MO states a frequency as a count or leaves it blank, so every "No Frequency" it read was a blank cell (197 such cells in the exports seen, none worded "no limit").
- **DD MO Preventative Included in Yearly Max (user 12/08):** the inverse of the member's MAXAdvantage option: No → Yes, Yes → No. It replaces the 11/10 rule (the option as it reads), in the audit and the Fill Form (`carriers/delta_mo/rules.py`, `_mo_prev_in_max`; Smile and Jefferson, Star doesn't fill it). Patients the 11/10 rule had matched now read the other way.

# Delta Dental of New Jersey for Star Dental [12/08]

Star's Fill Form refused every DD NJ scrape: "The Sabrina audit has no rules for this portal export" (user, 12/08). DD NJ existed for Smile Partners only (PR #81, 12/01). Star now has `sabrina/star_dental/portals/delta_dental_nj.py` (begun from Smile's reader) and `sabrina/star_dental/carriers/delta_dental_nj/` (begun from Star's DD RI folder). As on Star's DD RI, **only what the portal states is read (user decision, 11/30).** No extension change is needed: the NJ crawl already asks for all 73 of Star's codes. Smile's DD NJ is unchanged.

- **Read from the export, as on Smile:** recognized as Smile's reader recognizes it. Percentages are the picked network's (`selected_network`; the class mappings for D2160 / D2391 / D2740 …). "Not covered under plan" and "Not A Covered Benefit" are Not Covered / NC (0 on the form). Also read: deductibles and maximums with amounts used from the header, deductible applies to preventive / diagnostic (D0120 / D0220 cards), missing tooth clause from the procedure notes, waiting periods from the Eligible Benefits rows, the posterior composite downgrade from D2391's "Alternate benefit applies" (a composite simply not covered says nothing), dates restated as MM/DD/YYYY, and Relation only from the portal's Relationship line (PR #97).
- **New in Star's reader:**
  - **Frequency wording:** the lookup's own "1x Per 2 Years -", "2x Per Calendar Year - 1 out of 2 remaining …" and "3x Per Day" are 1X2Years / 2X1Year / 3X1Day. Smile's pattern doesn't read the "1x" form.
  - **Term date:** "Eligible Through: Dec 31, 9999" is no end date. Eligibility Term Date is blank, and blank on the sheet then matches.
  - **Ages:** only an age the portal prints. "From age 14" is 14-99, "Thru age 18" is 0-18, "No age limits" is 99. Not covered: the sheet's 0, or blank.
- **Star's own Delta conventions, read off this portal:**
  - **Share-frequency questions** (D0120/D0140, D0210/D0330, D1110/D4910) come from the portal's code lists. These are a lookup's "Similar Procedures: - D0120-D0180, D9310, D9450" (ranges expanded) and an Eligible Benefits row's "Similar procedures performed impact frequency limitations - D0210,D0330". Both codes in one list is Yes. Each named only in lists without the other is No. Otherwise, or if either code is not paid, it is not stated. History is shared only across those portal-stated lists and "also applies to" wording (PR #90).
  - **NH and the frequency window:** NH is held to the frequency window, as on Star's DD RI.
  - **Ortho age limits:** Dependent Age Limit? is the Orthodontics row's ceiling ("Thru age 18" → 18) and Subscriber Age Limit? is left unstated. "Age limit: None" is 99 for both.
  - **SRP Quads per day?** comes only from the Root Plane/Scale row's "4 full quads allowed per day".
  - **D0150 per provider** is read only where D0150's limit says per provider.
  - **Perio after SRP:** "Not available in website" where D4910 states no interval.
- **Left out (Smile's NJ rules, not stated by the portal):**
  - Smile's defaults: payer ID 22189 and claims address; "Seat Date" for prep-or-seat (the NJ portal states neither); "Not available on website" defaults; preventive in yearly max Yes; D4341 4 quads read off its description ("Four Or More Teeth Per Quadrant" is not a count).
  - Derived amounts: a family deductible of 3× the individual one; an orthodontic deductible (the portal lists none); 99 for an age the portal doesn't print; an amount used the header doesn't state (unknown, not $0 met).
  - Team history: the history pairs and one-way histories.
  - Ortho Maximum Covered "Lifetime": the portal prints the orthodontic maximum without saying it is a lifetime one.
  - Sandhya's DD RI-only Star rules (12/08: 0 for absent amounts, NC / 0 for unavailable lookups, "Frequency not available" for covered codes without one).
- **Fill Form:**
  - **IN OR OON** is set from the pop-up pick: PPO / Premier → In, Out of Network → Out. A conflicting pick is refused, and with no pick the user chooses.
  - **Plan type and plan year:** Plan Type PPO / HMO from `plan_type`; Calendar/Fiscal and Day from the service year; D0120 / D2160 / D2740 % for Preventive / Basic / Major.
  - **Family Preventative / Diagnostic?** only when a family deductible is listed.
  - **Waiting-period rows** (Basic: D2160 / D2391 / D2140 / D2331; Major: D2740) come from the Eligible Benefits row naming the code.
- **Stored scrapes:** all 13 NJ scrapes (720 … 2082) now fill on Star's form. A fingerprint of every stored scrape, master against this change, differs only for Star + DD NJ. The one other change is the "Supported portals" list in the refusal message, which now names DD NJ. Star's carrier is labelled "Delta Dental New Jersey", as Smile's is.

# Fill Form: a 0% code's Frequency is NC (every Smile carrier) [12/09]

BPO, appointment 360592 (MetLife): "whenever the percentage is 0% frequency should be NC". MetLife lists D5899, D6010, D6057, D6058 and D5995 at Coverage Level 0% with Frequency Limit "NA" and Age Limit 0-0. The Fill Form filled them 0 / "No Frequency".
- **Rule (user 12/09, Smile, every carrier)** (`sabrina/smile_partners/prefill.py` `_zero_percent_not_covered`): a code whose Percentage is 0 gets Frequency NC, whatever frequency the portal printed. Such a code is then Not Covered for the 11/25 rules as well: Age Limit 0 on its age cell (D1206 / D1208 / D1351 / D1510) and History NH. Rows without a Frequency cell (Ortho Coverage) are unchanged, and the 12/08 ortho-not-covered blanks still apply afterwards. Aetna's 12/02 rule still blanks D1206 / D1208 / D1351 / D1510 when they are not covered. The carriers' "Frequency not available" rules only ever applied to covered codes.
- **Stored scrapes** (all 1,727 Smile scrapes, both networks, master against this change): only Frequency cells of 0% codes change, plus the age cells of those codes. MetLife: 54 cells "No Frequency" → NC (D5899, D5995, D6010, D6057, D6058, D9944). Cigna 2184 Out of Network (Basic and Major 0% out of network): 16 cells (No Frequency, 1X60Months, 1XLifetime, 1X1Year → NC). DD RI 911, where the portal lists every code as NOT COVERED: frequencies such as 2X1Year → NC, and D1206 / D1208 / D1351 / D1510 ages → 0. No field or question changes.
- **Star Dental and Jefferson** have their own engines and are unchanged. **[12/16, user]** Every client now has this rule on DD INS, Toolkit and DD MO.

### Star Dental DD NJ: UAT 12/09 (Paul Rigby, Premier)

The tester listed cells left blank although the export states them. All are now filled, in Star's own NJ files only (`sabrina/star_dental/portals/delta_dental_nj.py`, `carriers/delta_dental_nj/`). Smile's and Jefferson's NJ are unchanged.
- **A failed lookup reads its class row** (`_NJ_CLASS_ROWS_BY_CODE`). 13 lookups failed on this export. Such a code takes its Eligible Benefits class row: the selected network's % from that class's All Networks row, and the row's frequency. A class row saying "Not A Covered Benefit" makes the code Not Covered / NC, with Age 0. The classes: D1110 / D1120 Prophylaxis (Premier 90%, 4X1Year), D1206 / D1208 Fluoride, D1351 Sealants, D2391 Posterior Resin (else Amalgam), D2740 / D2950 Dental Crowns, D6245 Fixed Partial Dentures, plus the classes the reader already mapped. A failed lookup with no class row (D0230, D1510) stays blank, because a rerun is needed.
- **A lookup printing frequency "N/A"** takes its class row's frequency where it has one (D5212 Dentures and Partials, D6245 Fixed Partial Dentures: 1X7Years). Otherwise a covered code gets "Frequency not available" (D0220, D0240, D5511, D5650, D6057, D6058, D6104, D6190, D9110, D9222, D9239). This is Fill Form only: the audit reads such a code as not stated. A Not Covered code stays NC.
- **Are major paid at prep or seat date?** A lookup's "This Service paid upon Completion Date" (D2740's first) or the plan note "benefit determination based on the completion date of service" → Seat. A preparation date → Prep. Neither stated → blank. This replaces 12/08's "the NJ portal states neither": every stored NJ export states it.
- **Orthodontics deductible:** the Orthodontics row's "Deductible: No" at a % above 0 → Ortho Ded Amount 0, Ortho Ded Met 0. "Yes", or no row → blank. This applies to the audit too.
- **Prophy and Perio maintenance share freq?** is Yes once D1110 has a % from its class row: D4910's and the Prophylaxis row's lists name both codes.
- **Left as it was: Ortho Maximum Covered** (Lifetime / Yearly dropdown). The 1000 is already in Ortho Maximum $. The portal doesn't say whether the orthodontic maximum is lifetime (12/08).
- **Knock-on effects:** a frequency now known holds History to its window (Star's NH rule). D1110's 06/18/2025 date drops at 4X1Year, and D0274 keeps only the dates inside 1X1Year on two plans. Over the 18 stored NJ exports, the Fill Form also gains the class frequencies those plans state (D2740 / D5212 / D6245 1X5Years on most) and Seat on every one.
- **Open: Premier %.** Codes outside the scraper's class map still show the PPO % on a Premier plan (D0120 100% where Premier pays 90%), as for every client (12/08).

# MetLife Fill Form (Smile Partners): limits per quadrant / tooth / sealant [12/09]

BPO 12/09: "1 per quadrant in any 60 month period" (D4341, D4260) and "1 sealant per permanent 1st & 2nd non-restored molars in 60 months" (D1351) were left blank. `form_frequency` (`carriers/metlife/prefill.py`) read "1 TIME IN 60 MONTHS" but not a limit with what it counts between the count and the span. The raw text went to the form, which has no such option. These wordings now read as the span MetLife states: 1X60Months, and D2950's "1 per tooth in 10 calendar years" 1X10Years. Lifetime wordings ("1 per tooth per lifetime", "1 per lifetime per area") already read 1XLifetime through the shared reading. Over the stored scrapes this changes 7 MetLife exports, all this one plan shape, and only from raw text to the form's value. The audit's MetLife reading is unchanged. Star's and Jefferson's MetLife copies are unchanged.

# DD Toolkit Fill Form (Smile Partners): family deductible, ortho used, ortho payment timing [12/09]

Review 12/09 (New Plan): family deductibles, Ortho Used Amount and Ortho Payment Timing were not filled. Tests: `tests/test_toolkit_1209_review.py` (no patient data). Smile first (`carriers/delta_toolkit/prefill.py`, `form_only`); **ported to Star and Jefferson (user 12/09)**: the ortho used cap and the Equal Payments timing (Jefferson's form has no Ortho Payment Timing row, so only the cap applies there), and the engines' field `replace`. The family $0 rule stays Smile's only (Star derives 3× individual).
- ~~**Family deductible $0 under an individual deductible (user):** the Toolkit's deductible row with a family amount of $0 (individual $50) states no family deductible. Family Deductible, Family Met Amount and Family Deductible Met? are left blank; they used to fill 0, 0 and Yes. A plan with no deductible at all (individual $0) still fills 0. The audit is unchanged (Smile has no 3× family rule).~~ **Superseded 12/10 (user): three times the individual deductible, audit and Fill Form; see Observations - 10 December.**
- **Ortho Used Amount above the ortho maximum (user):** filled as the maximum (Toolkit: max 1500, used 2000, remaining 0 → 1500). Sabrina refuses a used amount above Ortho Maximum ("Ortho Maximum should be greater than Ortho Used Amount"), so the stated 2000 never stayed on the form. The audit still reads the used amount as stated.
- **Ortho Payment Timing, "Equal Payments" (user):** the interval between payments, the first one after "First Eligible Month": 6 Months → Semi Yearly (also 1 Month Monthly, 3 Months Quarterly, 12 Months Yearly). A schedule stating Monthly / Quarterly fills as before.
- **Engine:** a `form_only` plain field with `"replace": True` takes the place of the field of the same name the spec read; with no value the field is left blank (`prefill.py`, `_apply_field_extras`), as grid cells already did.

# Fill as Existing plan: plan amounts behind used / met amounts [12/09, extension 1.86]

DD Toolkit 377960944 (Smile, Currently Eligible): used amounts were missing after "Fill as Existing plan" (Yearly Max Used 128.80 blank). Sabrina's own form rules keep a used / met amount only when the plan amount beside it is at least as large (Yearly Max >= Yearly Max Used, Individual / Family Deductible >= Individual / Family Met Amount, Ortho Maximum >= Ortho Used, Ortho Deductible >= Ortho Deductible Met); a blank plan amount counts as 0 and the used amount is cleared. Existing plan fills visit fields only, so a plan whose form had no Yearly Max or deductibles lost them. The extension now also fills those plan amounts on Existing plan, only where the form has them blank and only when the matching used / met amount is sent (`content_sabrina.js`, `existingPlanAmounts`; every client and carrier). An amount already on the plan stays. Tests: `tests/js/sabrina_existing_plan_amounts_1209.test.js`.

# MetLife Fill Form (Smile Partners): shared frequencies share History; ortho from the plan when no ortho rows came back; ortho used capped at the maximum [12/10]

BPO "Observations - 10 December.xlsx", the three MetLife findings. Fill Form only, in `carriers/metlife/prefill.py` (`prefill_export`, `form_only`). The audit is unchanged. Star's and Jefferson's MetLife copies are unchanged.
- **Codes the website says share a frequency share History (appointment 379509: "D1110 & D4910 shares frequency, however AI missed to capture history for D4910").** When one code has a date and the other is blank, each code's History is every date the two carry between them (newest first). Frequencies stay as MetLife states each code.
  - ~~**D1110 / D4910:** whenever Plan Provisions › Cleanings and Periodontal Maintenance says "This plan combines the frequency limitation …", **whatever combined limit it states. "The combined limit is 0" shares too** (it didn't since 12/07). Every stored scrape that filled one of the two and left the other blank was a limit-0 plan. "does not combine" leaves each code its own History. The audit keeps the 11/20 team rule: it shares only above 0.~~ **Superseded 12/11 (user):** a combined limit of 0 does not share; see the 12/11 MetLife section.
  - **D0140 / D0150:** when D0140's footnote says "Problem focused/limited oral exams share frequency with comprehensive oral exams". One plan shape ("1 in 6 months") dates D0150 only, and D0140 was NH. "… do not share …" leaves each code its own History. D0120 and D0210 / D0330 are not shared, because MetLife doesn't say they are.
  - A code MetLife states as not covered takes no date, since it has no frequency to share. One scrape (2730): D4910 "*NOT COVERED" stays NH beside D1110's date.
  - **Stored scrapes:** D4910 changes on 26 scrapes (NH → D1110's date, or both dates). D0140 changes on 7 (NH → D0150's date). D1110 gains D4910's older date on 3. Of the stored pairs, three are still one-sided: 2730 (not covered), plus 1871 and 2814, where the crawl returned no D0150 row at all.
- **Ortho not covered, no ortho rows returned (appointment 368492: "no Ortho coverage, AI missed to update Zero for percentage").** Scrapes 2679–2711 (12/09) and 924 were crawled while MetLife's provider box still read "Select Provider". All 95 codes came back unanswered, so Ortho Coverage had no D8080 row. When the plan states orthodontics is not covered (`_ortho_is_covered`: the provision first, then the Covered Services row), missing D8080 / D8090 rows read as MetLife's own "*NOT COVERED" rows. The form gets Ortho Coverage 0, Age 0 and D8090 0, as on any not-covered plan. The rest of the grid stays blank on those scrapes. Extension 1.88 (`content_metlife.js`) no longer crawls when the provider box reads "Select Provider": a red note on the page asks for a provider and nothing is sent. A crawl that returns no procedures at all is still sent, with a red warning instead of "[+] Scraped 0".
- **Ortho Used Amount above the ortho maximum → the maximum (appointment 367626: "used amount for ortho lifetime Maximum, AI missed to capture").** Sabrina refuses a used amount above Ortho Maximum, so the stated one never stayed on the form. This is the user's 12/09 Toolkit rule, applied to MetLife's Lifetime card. 4 stored scrapes change: 1366 ($4359.92 of $3500), 2062 and 2609 ($2000 of $1500), 2807 ($3823.40 of $3500). The finding can't be pinned to one of them.
- Tests: `tests/test_sabrina_prefill.py` (synthetic exports).

# MetLife Fill Form (Smile Partners): D1110 / D4910 share History only above a combined limit of 0 [12/11]

User 12/11, appointments 368242 (Currently Eligible) and 368892 (NEW PLAN): "As per website D1110 & D4910 does not share frequency, however AI Extension updated history for D4910 from D1110 … If value is 0 then it doesn't share frequency but if it more than 0 then it is." Fill Form only, Smile only (`carriers/metlife/prefill.py`, `_cleanings_perio_combined`).
- **Plan Provisions › Cleanings and Periodontal Maintenance:** "This plan combines … The combined limit is N" shares D1110 / D4910 History only when N is above 0. A limit of 0, no limit stated, or "does not combine" leaves each code its own History. This reverses the 12/10 rule (appointment 379509) and is the 12/07 rule again. It is also the audit's 11/20 team rule, so the audit and the Fill Form now agree. D0140 / D0150 sharing (D0140's footnote) is unchanged.
- **Stored scrapes:** 22 change, all with a combined limit of 0. D4910 goes back to its own History (mostly NH; 4 keep their own older date), and D1110 loses D4910's date on 4. No other client, carrier or cell changes. Jefferson's MetLife copy already shared only above 0. Star's MetLife copy fills no History and is unchanged; its "Prophy and Perio maintenance share freq?" question still answers Yes at a limit of 0.
- **Open:** at a limit above 0 the audit's share (`portal.py`, `_portal_for_sheet`) still dates a D4910 MetLife states as not covered. The Fill Form's own share skips it. No stored scrape has that shape: both not-covered D4910s (2180, 2730) are limit-0 plans.
- Tests: `tests/test_sabrina_prefill.py` (synthetic exports).

# MetLife (Smile Partners): no deductible card → $0 deductibles and 0 used, whatever Covered Services says [12/15]

BPO QA 12/15, appointment 376407 (New Plan): "The AI Extension missed updating 0 in the Used Amount field for Deductibles when the plan has no deductible."
- **Cause:** a plan read as having no deductible (`portal.py` `_no_deductible_plan`) needed three things: no Individual or Family card, another card with an amount (Annual, or Ortho Lifetime), and every Covered Services row for that network saying "Deductible Applies : No". MetLife prints "Deductible Applies : Yes" on restorative and major rows of plans whose Maximums tab shows no deductible, so the Fill Form left both deductibles and both used amounts blank. Scrape 4269 (12/14, $1,500 annual maximum read) is the likely match; 3833 / 3839 / 3856 (12/12, $958.60 used of $5,000) have the same shape.
- **Rule:** the Maximums cards decide. No Individual or Family card while another card states an amount → $0 deductibles, 0 used, Deductible Met? Yes. The Covered Services flags no longer block it. Every card N/A is still a tab that didn't load: left blank.
- **Why it's safe:** among the 34 stored members with a scrape showing no deductible card beside a read one, none has a deductible card on another scrape for the same network. The 3 with a card elsewhere had it only on Out-of-Network cards. So a missing card is not a page that hadn't loaded. Covered Services flags were already known to be wrong once (Richard Tinnell, `_deductible_waived_for`).
- **Replaces:** the 11/26 "a deductible applies somewhere but no card read → blank" and 12/07's per-network reading of the flags (scrapes 942 / 1404 still read $0, as before).
- **Where:** `carriers/metlife/portal.py` `_financials_for_sheet`, so the audit and the Fill Form agree.
- **Stored scrapes:** 4 change (3833, 3839, 3856, 4269), In and Out: Individual / Family Deductible, Met Amounts and Deductible Met? go from blank to 0 / 0 / Yes. Fingerprint of 19,256 fills (Smile, Riccobene, Jefferson, Star): nothing else changes. Riccobene, Jefferson and Star have their own MetLife copies and are unchanged. Audit suite output identical to master.
- Tests: `tests/test_sabrina_prefill.py` (synthetic exports).

# DD Toolkit (Smile Partners): Observations - 10 December

Source: Akber's "Observations - 10 December.xlsx" (AI Web Findings), Toolkit exports of the reported appointments. Smile only (**every client since 12/16**, last section): `smile_partners/portals/delta_toolkit.py` (the audit reads the same frequencies) and `carriers/delta_toolkit/prefill.py`. Tests: `tests/test_toolkit_1210_review.py` (synthetic).
- **"Limited to 2 in 1 calendar year" (App 366401):** a digit right after "limited to" / "payable", followed by its span ("in", "per", "every", "within"), is the count: D1110 2X1Year. A dollar amount or an age is never read as one. D1110 / D4910 were "Frequency not available".
- **"Periodontal cleanings are limited to 4 per calendar year" (App 366401):** "periodontal cleanings" now names D4910, so this is D4910's own limit: 4X1Year (12/04 rule: a sentence stating periodontal maintenance's own limit is read). "Not including / excluding / except periodontal cleanings" keeps a cleanings sentence off D4910, and a sentence only about periodontal cleanings is no longer D1110's or D1120's.
- **"Unlimited periodontal cleanings" is D4910's "No Frequency" (App 378475; user 12/10, D4910 only):** "In addition, unlimited periodontal cleanings are payable per calendar year" gives D4910 No Frequency (it took D1110's 2X1Year). Other codes' "payable with no age or time limitations" (D6010 implants, D1510 space maintainers) stay "Frequency not available".
- **Family deductible $0 under an individual deductible (user 12/10, App 360590):** three times the individual deductible (individual $30 → family $90), read in the portal reading as Star's Toolkit does, so the audit and the Fill Form agree. ~~The family amount used is kept as exported ($0)~~ **[Superseded 12/24 on Smile: the individual's amount met, see "Smile Toolkit: Family Met Amount".]**, so Family Deductible Met? reads No. A plan with no deductible keeps $0, and a family amount the Toolkit leaves out is not made up. Replaces 12/09's blank.
- **Posterior composite downgrade (user 12/10, App 379544):** Yes only where a sentence downgrades posterior composites (366225: "Composite resin … on a posterior tooth … the amount … for an amalgam restoration"); "posterior composite resin restorations are covered services" is No; nothing said is blank (379544 read Yes). Audit too: a sheet answer against nothing stated is not comparable.
- **Calendar/Fiscal for "Benefit Period" (App 366225):** an accumulation period named without a year is read off the general maximum's dates: 01/01–12/31 → Calendar, any other start → Fiscal (04/01/2026–03/31/2027 was left blank).
- **Already right on master, no change:** ortho not covered → Ortho Coverage and D8090 0 (360310, 365788, 180168, 378475); Ortho Payment Timing Semi Yearly (366317, 366401); D0150 2X1Year (366401).

# DD Toolkit: "Fixed and removable prosthetic procedures" [12/15]

- **D6750 / D6245 (user 12/15, appt 376168, New Plan; Smile, Star and Jefferson)** (`portals/delta_toolkit.py` `_FREQUENCY_PHRASES`): "Fixed and removable prosthetic procedures are benefits once per eight-year period" is the bridges' limit, 1X8Years (D6750 read No Frequency). The bridge codes take "fixed and removable prosthetic" / "fixed prosthetic" beside "bridgework"; the dentures (D5110 / D5212 / D5213) keep their own phrases. Star's frequency reader also reads "per N-year period" (Smile and Jefferson already did); only that wording, because Star reads a limitation entry whole and a broader "per two calendar years" would move 366401's anterior composites to 1X2Years. Smile's form fills D6750, Star's D6245; Jefferson's Toolkit form has neither row. None of the 19 stored Toolkit exports changes. Tests: `tests/test_toolkit_1215_review.py`.

# DD Toolkit: periods spelled out in words [12/16]

- **"Every twelve consecutive months" (user 12/16, appt 376445, New Plan; every Toolkit client)** (`portals/delta_toolkit.py` `_WORD_SPANS`; audit and Fill Form): "Bitewing x-rays are payable twice per twelve consecutive months age 17 and under and once every twelve consecutive months age 18 and over" gives D0272 / D0274 1X12Months, by the higher age band rule (11/11). It read Frequency not available, because number words stopped at ten. Twelve, eighteen, twenty-four, thirty-six, forty-eight and sixty are now read as a period, never as a count.
- **Star and Park Dental also read "per N months" right after the count** ("twice per twelve consecutive months"), which the other clients already did (11/10). Only right after the count, so a later sentence's span is never taken. D1206 / D1208 "once per six consecutive months" (366317) becomes 1X6Months there.
- **Park Dental takes the higher age band too**, as every other client does (11/11): without it the sentence above would read 2X12Months, the children's limit. 366401's D0274 becomes 1X1Year (it was 2X1Year).

# DD Toolkit: crowns "replaced within 60 months", and Prep or Seat when major is not covered [12/17]

- **D2740 / D2950 (user 12/17, appt 379416, New Plan; every Toolkit client)** (`portals/delta_toolkit.py` `_replacement_frequency`; audit and Fill Form): "Cast restorations (including crowns and onlays) and associated procedures (such as cores and substructures) replaced within 60 months are subject to review" is 1X60Months. It read Frequency not available, because the sentence states no count. Tried only when none of the code's limitations states a frequency, so "once per tooth in any seven-year period" still wins.
- **"Are Major Services Paid on Prep or Seat date?" with major not covered (user 12/17, appt 384256, New Plan; Smile Toolkit)** (`smile_partners/prefill.py`): fills what the website states (Seat Date) even when D2740 is 0% / NC. This replaces the 12/08 blank for the Toolkit only; Smile's other carriers keep it.

Tests: `tests/test_toolkit_1217_review.py` (synthetic).

# DD MO and DD INS (Smile Partners): Observations - 10 December

Exports of the reported appointments, run through the Fill Form on master.
- **DD MO, a dependent with the subscriber's name (App 360512; extension 1.88):** the crawl confirmed the member shown on screen by first and last name only (`content_DD_MO.js` `resolveSelectedMember`), so the subscriber's record (Self) passed for a same-name dependent and was saved. The confirmed record must now also have the role the radios show: Dependent → anything but Self, Subscriber → Self (`roleMatches`); the check after the crawl does the same. When no record fits, nothing is saved and the user is asked to select the member again. Tests: `tests/js/ddmo_same_name_member_1210.test.js`. Confirmed on the website (12/10): the patient is the dependent (Relationship: Child) with the subscriber's name, and the saved crawl was the subscriber's (Self); 360512 needs a recrawl with 1.88.
- **Already right on master, no change:** DD MO blank frequencies fill "No Frequency" (367123, 367483; 12/09); DD MO 367123 Preventative Included in Yearly Max No (MAXAdvantage Yes, 12/08 inverse rule); DD INS ortho not covered → Ortho Coverage and D8090 0 (377546, 366461, both out-of-network scrapes).
- **Reviewed with the user, no change (12/10):**
  - DD MO 367483: Preventative Included in Yearly Max Yes (MAXAdvantage No, 12/08 rule) is right; already fixed.
  - DD INS 367707: Deductible applies to Diagnostic Yes from D0220 (80%, deductible applies) is right; the D0220 rule stands (reviewer's mistake).
  - ~~DD INS 369153: COB is read only from Plan Provisions' "COB Rule" row, and this plan has none ("Group Internal Dual Coverage" is a different row), so COB stays blank (reviewer's mistake).~~ **Superseded 12/11 (user):** no COB row → Standard (next section).

# DD MO (Smile Partners): no family deductible on the website [12/15]

- **Three times the individual deductible (user 12/15, appt 369533, New Plan)** (`smile_partners/portals/delta_mo.py`; audit and Fill Form): a plan whose accumulator table lists no family deductible, or a family deductible of $0, under an individual one is the individual × 3 (individual $35 → family $105; it filled $0). This is the Toolkit's 12/10 rule. The family amount met is kept as read ($0 when none is listed), so Family Deductible Met? reads No. A plan with no deductible keeps $0. An export that never read the family accumulator still leaves it not stated. This replaces "a family deductible not stated stays not stated" in the 10/30 section for Smile; Star's and Jefferson's DD MO are unchanged. Tests: `tests/test_ddmo_1215_review.py` (synthetic). None of the 18 stored DD MO exports lacks a family deductible, so none of them changes.

# DD INS (Smile Partners): COB default, payment-in-full ortho, no annual maximum [12/11]

User 12/11. Smile only (user decision; **every client since 12/16**, last section), except the One Time wording, which is also on Jefferson's copy of the same table. Tests: `tests/test_ddins_1211_review.py` (synthetic exports).
- **COB "Standard" when the website states none** (`carriers/delta_dental/portal.py` `_portal_cob`; audit and Fill Form, like Cigna's and DD RI's defaults): Plan Provisions was read (it has rows) and has no "COB Rule" row → Standard. A stated COB row is read as before. A Plan Provisions tab with no rows leaves COB blank. Appt 369153 ("Group Internal Dual Coverage" only) now fills Standard. It's the only one of the 13 stored DD INS exports that changes.
- **Ortho Payment Timing "One Time"** (`carriers/delta_dental/prefill.py` `_ORTHO_TIMING`, Smile and Jefferson): "orthodontic payments will be made on a payment-in-full basis until the plan maximum has been reached" → One Time. It used to be left blank.
- **No annual maximum (appt 369082)** (`carriers/delta_dental/prefill.py` `form_only`; Fill Form only, as MetLife 12/02 / 12/07): the Overview's Maximums table was read, the tab had loaded (a maximum, deductible or benefits row), and it lists no maximum other than a lifetime one → Yearly Max **99999**, Yearly Max Used **0**, Preventative Included in Yearly Max **No** (user 12/11: preventive work can't draw down a maximum the plan doesn't have). An Overview that came back empty leaves them blank.
- **Plan start month with no annual maximum (appt 369082: September instead of January)** (`portals/delta_dental.py`; audit and Fill Form): the plan year comes from the annual maximum's accumulation period, as before. With none there, it comes from the first deductible or other maximum stating one ("Calendar Individual Deductible Accumulation period … (1/1/2026 - 12/31/2026)" → January). With no period anywhere, benefit limitations that count only "within a calendar year" make it a calendar-year plan → January (the Fill Form's Calendar/Fiscal Year already read them that way). Contract / plan-year limitations keep the old fallback, the member's effective month. A plan-year record is preferred to a "Carryover … Deductible", whose period starts in the carryover quarter. A period longer than a year (10/1/2025 - 12/31/2026) ends with the plan year, so the year began 12 months before the day after its end (January). The same period sets the calendar-year frequency window: without it, a no-annual-maximum plan counted the last 12 months and History took last year's visits.
- **Checked on real exports (12/11):** none of the 42 DD INS exports on this machine (Downloads, Recycle Bin, OneDrive Teams files) lacks an annual maximum, and run as they are, only 369153's COB changes. With the annual maximum taken out of each, all 42 fill Yearly Max 99999, Used 0, Preventative in Max No and January, and every History cell matches the export with its maximum. Master gave the effective month on 22 of them (April, August, May …) and differed on 42 History cells.
- ~~**Star** is unchanged (user 12/11).~~ **Superseded 12/16 (user):** Star takes all of it, the plan start month included. Its DD INS Fill Form has no Ortho Payment Timing row.

# Riccobene (ClientID 17): Cigna, DD MO, Toolkit, DD RI and DD NJ fill reports, fields left blank [12/15]

Source: `Material/Sabrinaa Int/` (12/15): `Riccobene_Cigna_U6017867601_fill_report.txt`, `riccobene_ddmo_prefill_unfilled_fields.txt` (appt 689419), `riccobene_toolkit_prefill_unfilled_fields.txt` (appt 688507), `riccobene_ddri_portal_prefill_unfilled_fields_Brayden_Gray_2026-12-15.txt`, `delta_nj_casey_daino_2026-12-15_blank_fields.txt`, with their exports. Riccobene only: `sabrina/riccobene/prefill.py` and `carriers/{cigna,delta_mo,delta_toolkit,delta_dental_ri,delta_dental_nj}/`. Fill Form only, except the DD NJ readers and the DD RI ortho age, which the audit shares. Tests: `tests/test_riccobene_1215.py` (synthetic); `tests/test_riccobene_1214.py` updated where the reports reverse Madhu's 12/14 choices.

- **Reverses Madhu's 12/14 build ("only what the export states"):**
  - **History NH** on a covered code the portal answered with no date in the window. This is how Riccobene's own sheet writes it ("Limited Exam D0140 2X1Year NH"), and the DD MO and Toolkit reports ask for it. A Not Covered code gets none (the sheet's "Consultation D9310 NC 0" has no History).
  - **A Not Covered code's Age Limit is "Not Covered"** (the DD NJ report: D1206 / D1208 / D1351). It is not 0, Smile's BPO answer, which the form left blank.
  - **ORTHO MAXIMUM COVERED is sent as read** (Lifetime / Yearly). The DD MO, Toolkit and DD RI reports all expect Lifetime. It used to be dropped as a Yes / No field.
- **All carriers (engine):**
  - **Subscriber / Dependent Age Limit?:** no ceiling (99 / 999 / NAL) is the form's "No Age Limit" option. The form refused "NAL" (Cigna and DD RI reports).
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers, unless a carrier gives its own (Cigna).
  - **Deductible Lifetime or Yearly?:** a deductible above $0 on a plan with a plan year → Yearly.
  - **If Yes Covered as Major?:** D4260 at the Basic % and not the Major % → No; at the Major % and not the Basic % → Yes; Basic = Major → blank.
  - **D8090 adult ortho covered?:** from D8090's %. Covered → Yes, unless the Subscriber (else Dependent) Age Limit is under 19 or "Not Covered" → No.
  - **SRP Frequency:** the live form has the cell (DD RI report). D4341's frequency is now sent.
  - **New fields, found by label:** INS PLAN NAME (`INS PLAN NAME*`), ortho `$/%`, POLICY NUMBER (`POLICY NUMBER*`). The input names are not known.
- **Toolkit:**
  - **Fix:** "50%" / "100%" now count as covered (`_covered`; the module's `_num` refuses "%"). Because of this, $/%, Subscriber Age Limit?, Pre-Molars and the D0140/D0160 and D4910/D1110 answers had all been skipped.
  - **Fields:** RELATION TO INSURED from the selected member; Day from the general maximum's period start; INS PLAN NAME from the product; $/% from `initialPayType` (Percentage → %), only when ortho is covered.
  - **Pre-Molars Covered?:** D1351's limitation, as on Jefferson.
  - **Share questions:** D0140/D0160 Yes when both carry the same limitation. D0210/D0330 Yes when one limitation names full-mouth x-rays and the panorex. D4910/D1110 No when periodontal prophylaxes have a sentence of their own.
  - **Subscriber Age Limit?:** the network's `subscriberMaxAge` less one (26 → 25). 99 (no ceiling; Jefferson writes 98) → No Age Limit, 0 (no subscriber ortho) → Not Covered.
- **DD MO:**
  - **Fields:** Day from `benefit_cycle` ("Calendar Year 01/01" → 1); INS PLAN NAME from `plan_name`; $/% "$" for a dollar ortho lifetime maximum.
  - **"No Frequency"** on a covered code listed with a blank Frequency cell. Not on ortho codes.
  - **D0140 History:** D0120's exam dates when D0140 has none of its own.
  - **Pre-Molars:** from D1351's text.
  - **Subscriber Age Limit? "Not Covered"** when the ortho age covers dependents only ("Dependents through age 18.").
- **DD RI:**
  - **RELATION TO INSURED:** as Smile's PR #93.
  - **Day:** from `calendar_year`, as Star.
  - **Pre-Molars:** from D1351's `frequency_details` ("bicuspids and molars" → Yes).
  - **Share questions** (Star's reading): two paid codes whose limit is read from the same benefit line (`frequency_source`) → Yes; different lines → No; a code with no line or not paid → blank. Results: D0210/D0330 Yes, D4910/D1110 No (Cleaning vs Periodontal maintenance), D0140/D0160 blank.
  - **Dependent ortho age:** the scraper's 99 is kept (→ "No Age Limit") only where the export lists ORTHODONTICS benefits ("For all covered members"). Without them it is unknown, as Smile reads it.
- **DD NJ:**
  - **RELATION TO INSURED:** only from the stated `patient_info.relationship` (Smile's PR #97). The old name match gave this Spouse "Self".
  - **POLICY NUMBER:** `subscriber_number`.
  - **No deductible:** when the portal explicitly states no deductible or a $0 deductible, individual and family used amounts are $0; genuinely missing deductible data stays blank.
  - **Ortho deductible / met $0:** the Eligible Benefits Orthodontics row says "Deductible: No" and pays above 0% (Star's reading).
  - **Prep or Seat:** "This Service paid upon Completion Date" / "benefit determination based on the completion date" → Seat (Star's reading).
  - **D0140/D0160 and D0210/D0330:** the existing "Similar procedures" reader, now wired to both pairs.
  - **Pre-Molars:** sealants Not Covered → No.
  - **D2391:** an alternate benefit on D2391 → Yes; D2160 and D2391 each paid as themselves → No. The audit's breakdown already answered this, but the Fill Form's reader (`_extract` on the normalized payload) never received it.
  - Audit side: the share, ortho-deductible and Seat readers are spec readers, so the audit sees them too.
- **Cigna:**
  - **Day:** "Every Calendar Year" → 1.
  - **Share questions** (Star's reading of `procedure_group`): D0210/D0330 Yes. D0140/D0160 and D4910/D1110 are No: both codes looked up, neither in the other's group.
- **Stored scrapes** (HEAD 8d1928e vs this branch, 19,264 fills): only Riccobene fills change (3,178), in the cells above. Jefferson, Smile and Star are unchanged. NJ fills with no stated relationship lose the old name-match Self (19).
- **Left blank on purpose:**
  - **DD RI Preventive applies to max:** the scraper always writes "Yes"; Smile's always-Yes is Smile's rule.
  - **D5911:** the All Clients Excel says "Leave It As Blank, update by the Client".
  - **No numeric limit stated:** Subscriber age (DD RI), D2930/D2931 age (N/A), separate sealant ages.
  - **Not stated in the export:** D9944 bruxism, Medical EOB, D0140/D0160 on DD RI (D0160 states no line).
  - **Cigna Endodontics / Oral Surgery 0 filled:** needs an extension of 1.92 or later (Madhu's affee14 tab tour); there is no server change.

# Riccobene (ClientID 17): DD INS, Aetna and UCCI fill reports, fields still blank [12/16, extension 1.95 for UCCI]

Source: `Material/Sabrinaa Int/RICCOBENE PREFILL UNFILLED FIELDS.zip` (12/16): `riccobene_ddins_prefill_unfilled_fields.txt` (appt 682562), `Riccobene_Aetna_W286682777_fill_report.txt` and `Riccobene_UCCI_02042572_fill_report.txt`, with their exports. The zip also holds the 12/15 Cigna, DD MO, Toolkit and DD RI reports, made before the 12/15 fix was live (now filled, except as below), and Jefferson's DD NJ report (Jefferson 12/15 section). Riccobene only: `sabrina/riccobene/prefill.py`, `carriers/{delta_dental,aetna,ucci}/prefill.py` and `carriers/aetna/rules.py` (missing tooth, which the audit reads too). Extension: `content_ucci.js` (every client). Tests: `tests/test_riccobene_1216.py` (synthetic); `tests/test_riccobene_1214.py` ortho check updated.

- **All carriers (engine):**
  - **ORTHO MAXIMUM COVERED is Yes / No** (reverses 12/15). The DD INS report: "the form only offers Yes / No here". The "Lifetime" the 12/15 reports asked for could never be entered. It now takes the "Is Orthodontics a Covered Benefit?" answer; a carrier's Lifetime / Yearly is listed under `not_on_riccobene_form`.
  - **D2930/D2931 Frequency / % / Age Limit:** the All Clients Excel's Riccobene row 60 asks for all three. Madhu's own-code sweep (ea0830e, 12/15) set the spec row's portal to None, so it was never read. It is read again for the Fill Form only (D2930, else D2931); the audit keeps his row.
- **DD INS** (portal readings from Jefferson's 12/14 DD INS reader; Jefferson's team decisions not carried):
  - **Day:** the accumulation period's start ("(1/1/2026 - 12/31/2026)" → 1).
  - **INS PLAN NAME:** `primary_patient.plan` ("Delta Dental PPO").
  - **Ortho deductible / met 0:** ortho covered, no deductible lists Orthodontics, and every ortho code says "Does not apply". Since 12/28 an ortho deductible the website doesn't give is 0 on every DD INS plan, as Smile's.
  - **Pre-Molars:** sealants Not Covered → No; a covered D1351 naming premolars / bicuspids, or no tooth ("once per tooth … for teeth without caries") → Yes; molars only → No.
  - **D4910/D1110:** the prophylaxis code list ("for codes D1110, D1120, D4346, D4355, and D4910") names D4910 → Yes, does not → No.
  - **D0140/D0160:** D0140 limited to its own "problem focused evaluations" → No; both counting "any oral evaluation" → Yes.
  - **D0210/D0330:** one limitation naming both ("either one (D0210) … or (D0330) panoramic") → Yes; each limited on its own → No.
  - **Medical EOB (Oral Surgery):** "Removal of Impacted Teeth": claims go first to the dental plan → No, to the medical plan → Yes.
  - The "Yearly" the report saw: Riccobene's copy of the ortho maximum reader took the plan's calendar maximum, which lists Orthodontics, before the "Lifetime Individual Maximum" (Smile fixed its own copy on 12/08). Yes / No makes it moot here.
- **Aetna:**
  - **Day:** 1 when the maximums / deductibles say Calendar Year. `dates.plan_begin` is not the plan year's start (05/17/2024 on a Calendar Year plan), so a Contract Year plan gets no Day.
  - **Missing tooth:** "MISSING TOOTH CLAUSE DOES NOT APPLY" → No. Madhu's copy answered only "APPLIES" (Yes) and left the rest blank; 132 stored Aetna scrapes say "DOES NOT APPLY".
  - **Share questions:** Yes when either code's "Shares frequency with" names the other; No when both state a frequency and neither names the other (D4910's list empty, D1110's "D1120,D4346").
  - **Pre-Molars:** D1351's tooth numbers. "01 TO 03 14 TO 16, 17 TO 19 30 TO 32" (molars only) → No; a range taking in a premolar → Yes. Aetna's "Not Covered" on D1351 is the patient's (an adult past the sealant age), so it answers nothing.
- **UCCI:**
  - **Day:** an accumulator's period start, else "Per Calendar Year" → 1.
  - **Pre-Molars, D0140/D0160, D0210/D0330, D4910/D1110:** from each code's Related Procedures group, as Jefferson's 12/15 reader.
  - **Extension (every client):** a JSF redirect (the portal session expired) during the code lookups now stops the scrape. Nothing is stored or sent, and the red status box says "the UCCI session expired after N of M codes, so nothing was sent to Sabrina. Reload the UCCI page (log in again if asked) and run the scrape again" (shown 30 s). Until now the partial export was sent and filled about a fifth of the form (member 02042572: 10 of 66 codes, the redirect on D0160, the first lookup). The Fill Form then refuses the browser's previous scrape for this patient (409, another member).
- **Stored scrapes:** only Riccobene changes: 3,261 of 5,032 Riccobene fills (35,224 across the seven clients), every carrier. ORTHO MAXIMUM COVERED Lifetime → Yes 2,241, blank → No 787, Yearly → Yes 69, blank → Yes 72, Lifetime → No 30, Lifetime → blank 42 (no ortho answer); D0210/D0330 Yes 1,290 / No 17; D4910/D1110 No 954 / Yes 252; D0140/D0160 Yes 888 / No 210; Day 1 on 1,280; plan name on 363; Pre-Molars Yes 341 / No 133; Medical EOB No 323 / Yes 32; missing tooth No 264; ortho deductible 0 / 0 on 166; D2930/D2931 % on 958. DD INS scrape 2512's D2930 "1X3Months" is the portal's ("one crown procedure per tooth within a 3 month period").
- **Left for the user:**
  - **Subscriber / Dependent Age Limit? with no age ceiling:** these cells take numbers only (the panel's "not accepted" for Cigna's NAL; the DD INS report). "No Age Limit" and "Not Covered" cannot be typed there. A number for "no age limit" (99?) or blank is the team's call.
  - **D5911:** the Excel's "Leave It As Blank, update by the Client" stands (the DD INS and DD RI reports ask for NC / 0).
  - **D8090 adult ortho when ortho stops at 18 (DD MO):** this report says Yes (age limit 18), Jefferson's 12/14 DD MO reviewer said No; 12/15 kept No.
  - **D7921:** not on Riccobene's form (no Excel row; no cell found on any tab).

# DD INS (Smile Partners): manually denied claims, ortho for one network only [12/15, extension 1.93]

- **"Manual deny" claims are not service dates (appt 372993, extension):** the crawl skipped claims whose status reads "System denied" but not "Manual deny", so a manually denied 07/15/2024 visit filled D0150 / D0210 / D0431 / D1110 / D1206 history; D1208 took it from D1206 (shared history). The portal's card shows None. Any claim status saying deny / denied / denial is skipped now (`content_DD_INS.js` `DENIED_CLAIM`). Tests: `tests/js/ddins_benefits_1215.test.js`. The stored export keeps the old dates: recrawl with 1.93.
- **A plan procedure with no entry for the picked network is "could not be recognized" (appt 376906, extension):** ortho is covered for PPO dentists only. Under Non-Delta Dental Dentist the search answers D8080 / D8090 "This procedure code could not be recognized", but the export gave them the plan's description with N/A, so they were never read as Not Covered. The crawl now answers them as the page does. The same holds for the other 26 codes that plan has for PPO only (D0340, D0350, D0470, D7280–D7291, all the ortho codes).
- **An orthodontic maximum listed for other networks only is not the audited network's (appt 376906, server)** (`smile_partners/portals/delta_dental.py` `_dd_maximum`): "Lifetime Individual Maximum $2,000, Orthodontics" for Delta Dental PPO Dentist only filled Ortho Maximum 2000 on an out-of-network form. It is now not stated there, so with ortho Not Covered the Fill Form gives Ortho Maximum 0, Used 0, Ortho Coverage / D8090 0 and age 0. A maximum naming no network, or the audited one, is read as before. Tests: `tests/test_ddins_1215_review.py`. **Star and Jefferson too (user 12/15):** the same check in their `portals/delta_dental.py`. Star's Ortho Maximum Covered reads only a maximum the network searched has (it answered Lifetime from the PPO-only maximum), and where no orthodontic maximum is left and D8080 / D8090 are Not Covered, Star's Ortho Maximum and Used are 0, as Smile's and Jefferson's fills (`carriers/delta_dental/portal.py` `_ortho_codes_not_covered`). Of the 21 stored DD INS exports, only 376906 changes for every client, plus Star's Ortho Maximum / Used blank → 0 on three ortho-not-covered plans (377546, 366461, 358542), which Smile and Jefferson already filled 0.

# Smile's DD INS, Toolkit and DD MO rules on the other clients [12/16]

User 12/16, after a comparison of Smile with the eight other Fill Form clients on 52 local exports (17 DD INS, 19 Toolkit, 16 DD MO). "Newer six" is Riccobene, Eastern, Marquee, Pearl Street, Willis and Affinity. Park Dental (audit only) is unchanged, and so is Smile. Tests: `tests/test_smile_dd_port_1216.py` (synthetic).
- **Portal readings** (audit and Fill Form, unless marked):
  - DD INS, an orthodontic maximum listed for other networks only is not used: newer six.
  - DD INS, plan start month and history window when there is no annual maximum: every client. This replaces Star's 12/11 "unchanged".
  - DD INS, Calendar/Fiscal from the Overview period first, and a lifetime ortho maximum wins over the calendar one (Fill Form): newer six. Willis's Ortho Coverage row has no code, so its ortho maximum cells read D8080.
  - Toolkit, "limited to 2 in 1 calendar year", "periodontal cleanings" and "unlimited periodontal cleanings": every client. Star keeps its own D4910 count for "additional periodontal prophylaxes". Star's "Prophy and Perio maintenance share freq?" then answers No for "reduced by the number of cleanings", as it already did for "periodontal prophylaxes … reduced by the number of routine cleanings".
  - Toolkit, composite downgrade only where a sentence states it: every client. "Fixed and removable prosthetic" for D6750 / D6245: newer six.
  - Toolkit, Relation to Insured (Fill Form): Eastern, Marquee, Pearl Street, Willis and Affinity. Calendar/Fiscal from the dates of a "Benefit Period" (Fill Form): Star and the newer six.
  - DD INS, "the remaining orthodontic benefit will be paid within 12 months" → Yearly (Smile's 12/08 rule; Fill Form): newer six. Of their forms only Pearl Street's has the field open to it.
  - Pearl Street's ORTHO-PAYMENT TIMING names: Semi Yearly → Semi, One Time → OneTime (they were dropped).
- **Smile's team rules, every client:** family deductible three times the individual (DD INS, Toolkit, DD MO), COB Standard when Plan Provisions has no COB row (DD INS), Yearly Max 99999 / Used 0 with no annual maximum (DD INS, Fill Form), the 12/04 DD MO history groups, a $0 deductible is met, and a 0% code's Frequency is NC.
  - **Star, an Overview that never loaded (user 12/16):** its deductibles are not stated, as on every other client. Star read them as $0. An empty Deductibles table on a loaded Overview is still $0. Audit and Fill Form.
- **Eastern, Marquee, Pearl Street, Willis and Affinity fill as Smile:** History NH where the portal gives no date, Age Limit 0 for a Not Covered code, the form's ortho age row 0 when ortho is not covered (Affinity's ortho ages stay blank, a C answer), and DD MO's blank Frequency is No Frequency. This replaces Madhu's 12/14 "only what the portal states" for these cells.
  - **Riccobene keeps its own 12/15 rules:** NH on covered codes only, Age Limit "Not Covered", and No Frequency on covered codes other than ortho.
- **Delta only:** NH, Age 0, "$0 is met" and "0% is NC" are engine rules, switched on by `SMILE_DELTA_CARRIERS` (`prefill.py`) for `delta_dental`, `delta_toolkit` and `delta_mo`. Aetna, Cigna, MetLife, UCCI, Guardian, DD NJ and DD RI are unchanged.
- ~~**On hold (user):** DD INS waiting-period rows for Endo, Ortho, Perio and O.S~~ (ported to every client 12/28).
- **Smile's own, not ported:** default SRP Quads, default Seat Date, DD MO's payer ID and address, D4910 inheriting D1110's frequency on every plan (Pearl Street's narrower rule was ported 12/28). ~~$0 for an ortho maximum the portal doesn't list~~ (ported 12/28).

# Marquee (ClientID 12) and Pearl Street (ClientID 16): fill reports, fields left blank [12/16]

Source: `Material/Sabrinaa Int/MARQUEE PREFILL UNFILLED FIELDS.zip` and `PEARL PREFILL UNFILLED FIELDS.zip` (12/16): the Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit and UCCI reports for each client, with their exports. Marquee / Pearl Street only: `sabrina/{marquee,pearl_street}/prefill.py` and their `carriers/{delta_toolkit,ucci,delta_dental_nj,delta_dental_ri}/prefill.py`; Marquee's `carriers/{delta_dental,delta_mo}/prefill.py`; Pearl Street's `portals/delta_toolkit.py` and `portals/ucci.py`, which the audit reads too. Tests: `tests/test_marquee_pearl_1216.py` (synthetic). The 12/15 "two-code rows stay blank" checks in `test_marquee_1215.py` / `test_pearl_street_1215.py` now check the 12/16 rows below.

Madhu's 12/15 decisions stand: every confirmative (C) question and Covered column stays blank, and the fill uses only what the export states. The exception is the three Delta carriers (DD INS, Toolkit, DD MO), which fill as Smile since the section above. A blank-list item with no column ("D0431", "Recement Crown D2920", "Perio Maintenance D4910 %") is the row's Covered column, so it stays blank.

- **Both clients (engine):**
  - **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers. A carrier's own family answer (Cigna's) is kept.
  - **ORTHODONTICS DED AMOUNT / ORTHO DED MET AMOUNT 0:** applies when the plan has no deductible at all (individual 0, family 0 or not stated) and the ortho Coverage is filled, whether covered or 0 (Toolkit / UCCI). Lifetime Maximum / Used 0 for ortho not covered stays with the carriers that say the plan has no ortho (DD INS 12/03, DD RI below). An ortho Coverage of 0 can be the patient's age (DD MO "Dependents through age 18" for a spouse), where the plan maximum is not 0.
  - **PAs - D0220 and D0230 % ?:** read off D0220, else D0230. Marquee's row takes the % only; Pearl Street's row takes % and Frequency.
- **Marquee:**
  - **INS PLAN NAME** comes from each carrier's own field:
    - Toolkit: the product ("Delta Dental PPO (Point-of-Service)");
    - DD INS: `primary_patient.plan`;
    - DD MO: `plan_name`;
    - UCCI: the group, which is the only plan name UCCI prints ("FEDVIP HIGH OPTION").
  - **ORTHO-PAYMENT TIMING:** it is on the form after all; the option list was empty, so Quarterly was dropped. The options and the carriers' "Semi Yearly" / "One Time" names are Pearl Street's, so DD INS's "paid within 12 months" → Yearly (section above) reaches this form too.
  - **The ortho "$/%" and "Ortho Amount or Percent Paid on Initial Install":**
    - Toolkit: initialPayType Percentage gives %, and initialPaymentPercent gives 30.
    - UCCI: D8080's "25% Initial Pay" gives % and 25.
    - The panel finds both fields by their labels.
  - **INSURED FIRST NAME / LAST NAME / Insured Dob (DD INS):** taken from the family list's Subscriber.
- **Pearl Street:**
  - **Rows naming two codes:** D2930/D2931, D9910/D9911 and the six denture pairs are filled per column only when every code that states the column says the same. They stay blank when the codes differ (DD MO: D2930 1XLifetime, D2931 1X60Months).
  - **Endodontics:** D3310's % and Frequency.
  - **Periodontics:** the % that D4260, D4266 and D4341 share. It stays blank when they differ (DD RI: SRP 100%, surgery 80%).
  - A carrier's own cell for one of the codes is that code's reading (DD RI's "Frequency not available").
  - **D4910's Frequency / History** go on D4910_Shared_Freq_Prophy (Sabrina007). Until now they were dropped.
  - **D4341 Perio Scaling LL / LR / UL / UR History:** NH when D4341's History is NH.
  - **EMPLOYER NAME:** the group name (Pearl Street's Excel: "Need to confirm Group name").
- **DD Toolkit:**
  - **Relation to Insured and History NH (both clients):** these come from Smile's port (section above). The 12/16 reports' NO_HISTORY_ON_FILE codes are all among the cells its NH rule fills (179 stored Toolkit scrapes, no difference).
  - **Subscriber Age Limit (both clients):** orthoAgeLimitConfig's subscriberMaxAge less one ("19" → 18). 99 and above gives NAL. 0 gives nothing (the subscriber has no ortho).
  - **Denture sentence (Pearl Street's reader):** "Full and partial dentures are limited to once in a five year period" now governs D5120, D5130, D5140, D5211, D5225 and D5226 as it did D5110 and D5212 (1X5Years). The "Partials" row (D5120) changes from Frequency not available to 1X5Years.
  - **D4910's Frequency (Pearl Street):** D1110's, only when D4910 states none and its service dates are exactly D1110's (the portal counts both under one limit). Otherwise Jefferson's 12/07 rule holds: D4910 keeps its own.
- **UCCI:**
  - **Age-excluded codes (both clients):** a code printed Covered No, "No Coverage Due to Age Limitation", 0% now gets Percentage 0, as the reports ask:
    - Marquee D4346;
    - Pearl Street D1351, D1354, D1510, D2991 and D2930/D2931;
    - D8080 gives the ortho Coverage 0;
    - "Frequency not available" where no limitation states one (D1510).
    - Smile's BPO rule (11/25) leaves these blank. That rule is Smile's own.
  - **Subscriber Age Limit (both clients):** read from D8080's "Canceled Enrollment … Ortho Related" row that takes in subscribers. "All Members To Any Age" gives NAL; "Student, Spouse, Selected Reserve & Irr Service Members ~ Age 23 And Older" gives 23. A plan with only a "Dependent ~" row gives nothing.
  - **D2991 Age Limit (Pearl Street's reader):** "Ages 1 Thru 6 ~ … Ages 7 Thru 12" gives 12, the last age covered.
- **DD INS (Marquee):** Subscriber Age Limit NAL when the Orthodontic Age Limit provision reads "Child and adult ;no age limit" and ortho is covered.
- **DD NJ (both clients):** ortho Ded / Ded Met 0 when the Eligible Benefits Orthodontics row pays above 0% and reads Deductible "No".
- **DD RI (both clients):**
  - Jefferson's 12/15 readings carry over. A NOT COVERED code gets Frequency NC (D6058, which the scraper had written as "Frequency not available"). A LOOKUP UNAVAILABLE code whose frequency reads NC gets Percentage 0 (D9223, D9610, D3220).
  - **Lifetime Maximum / Ortho Used 0:** applies when there is no orthodontic maximum row and every D80xx code is NOT COVERED.
- **Stored scrapes** (2,588 in `data/scrapes.db`, before vs after, per client): no new errors (the same 4 Guardian answers without benefits fail as before). Every change adds a value; none changes a value already sent, except DD RI's 1 "No Frequency" → NC (D2160, NOT COVERED) and Toolkit's 166 Pearl Street "Partials" → 1X5Years-type readings.
  - Both clients: the family flags on most scrapes; PAs % on about 2,500; ortho Ded/Met 0 (Aetna 128, DD INS 56, Toolkit 53, UCCI 36, DD NJ 20, MetLife 7); DD RI ortho Max/Used 0 on 3; Toolkit Subscriber Age on 113 (Relation on 176 and NH on 7 codes before Smile's port took them over); UCCI age-excluded 0s (D1510 65, D1351 66 on Pearl Street, Coverage 28), Subscriber Age on 51.
  - Marquee: INS PLAN NAME (DD INS 376, Toolkit 168, UCCI 80, DD MO 40); ORTHO-PAYMENT TIMING on 451; insured name / DOB on 378 DD INS; ortho $/% and initial payment on 112 Toolkit and 59 UCCI.
  - Pearl Street: EMPLOYER NAME on 2,564 (the group name as each portal states it); the paired rows, Endodontics and Periodontics on most scrapes; Sabrina007 on most; SRP quadrants NH where D4341 is NH (about 1,900).
  - Odd-looking values traced to the portal, kept: DD INS D2930/D2931 1X3Months ("one crown procedure per tooth within a 3 month period"), DD MO PAs 13X1Year ("13 per Calendar Year"), DD INS PAs "Pre-D" (D0220 "Benefit is based on professional determination"). Aetna's unreadable D4910 frequency ("2 Units, for 1 Calendar Year PER FULL MOUTH.", 4 scrapes) and MetLife's "NOT AVAILABLE" relines (2) are the readers' output Marquee already sent.
  - **DD INS D2930/D2931 Age Limit "16" (332 scrapes):** D2930 reads "Child up to and not including age 16" and D2931 "16 years and older". DD INS's reader records both as 16 (the sheet's convention), so the codes agree although one is a ceiling and the other a floor. Left as is for the user to decide.
- **Left for the user:**
  - **Pearl Street Aetna, 37.8% filled:** the server sends a full grid for this export. On the page, the four specialty tabs got nothing, and NH, 99 and a date were "not accepted" (Cigna on the same form took them). The panel fills as soon as IN OR OON is picked, and Sabrina resets the form after that change. This needs an extension change (wait, then fill); re-run the fill.
  - DD INS dates outside the frequency window are not written (D0330 03/04/2019); NH on empty DD RI history (DD MO's now fills, Smile's port); D2991 "Not Covered" age (DD NJ). Madhu's "only what the export states" rule stands for these carriers.
  - **Marquee DD MO Dependent Age Limit 0:** Smile's port writes 0 on the ortho age row when ortho Coverage is 0. On DD MO, Coverage 0 can be the patient's age, not the plan's: a spouse on a plan covering "Dependents through age 18" (12/16 report: 18 before, 0 now).
  - Full Time Student and Timely Filing: the inputs are not known.
  - Pearl Street's "$/%" offers only Mandatory / Suggested.
  - COB "Carveout": the form has no such option.
  - DD MO's "12 month wait Replacement Prosthetics" is a replacement-only wait, so the waiting-period rows are left blank.
  - The DD INS ortho deductible $25 is the PPO row; the scrape is out-of-network, and its deductible lists no Orthodontics.
  - DD RI D5130/D5140: the codes' frequency is N/A, so DD RI's rule gives "Frequency not available". The report reads 1X60Months from the dentures benefit text.
  - Relation "Self" (Marquee DD MO) and "Dependent" (Pearl Street UCCI) were already on the form. The server sends Spouse, but the panel keeps a filled field.

# Star Dental (ClientID 19), MetLife: BPO findings, apps 431369 / 554696 [12/16]

BPO, MetLife New Plan, on Star's form. App 431369 is stored scrape 4972 (12/16, `scraped_for_client` 19); 554696 has the same symptoms on several 12/16 scrapes. All changes are Fill Form only, in `star_dental/carriers/metlife/prefill.py`. Star's MetLife audit is unchanged, and so are Smile and every other client. Tests: `tests/test_star_metlife_1216.py` (synthetic).
- **RELATION TO INSURED:** MetLife's "Dependent" is left blank ("captured as child - per website its dependent - Leave it blank"). MetLife only ever says Subscriber, Spouse or Dependent, and Star's form has no Dependent option. Subscriber → Self and Spouse → Spouse as before.
- **Frequencies in the website's months:** "1 TIME IN 24 MONTHS" was 1X2Year (D2331, D2140, D2391, D4341, D5511, D9310, D0210, D0330, D1351). Smile's MetLife `form_frequency` (11/26, 12/09) is used for months only: 1X24Months, 1X60Months, 1X12Months, and "1 per quadrant in any 36 month period" → 1X36Months. A limit stated in years keeps Star's reading (1X7Year). The panel falls back to the years option when a form has no months one.
- **Dependent Age Limit?:** Star's sheet spec makes this the child's orthodontic age, but MetLife's copy read "Maximum age for non-orthodontic services for a child: 26" ("Incorrect captured 26"). It now reads Plan Provisions › Maximum age for orthodontics ("Child: 19, End Of Month …" → 19; "No age limit" → 99). "Child: Not Covered", or a plan with no ortho, leaves it blank.
- **IND / FAMILY PREVENTATIVE? and DIAGNOSTIC?:** No when the Deductibles footnote reads "No deductible applies for Diagnostic & Preventive services". This fills them when Covered Services never loaded ("Fields are blank"). As in Smile's reading, the footnote wins over Covered Services rows. Family answers still need a family deductible.
- **DOES PLAN HAS OON BENEFITS?:** Yes when the export doesn't say ("Default Yes"). Every stored MetLife export that states it says Yes; it goes unread only when Covered Services never loaded (8 of 244).
- **FAMILY MAX:$:** 0 ("Default 0"). MetLife shows no family maximum; the value goes in `insuranceDetails.familyMaxAmount`, as on Star's DD RI.
- **PRE-AUTHORIZE OVER:** ~~left blank per the Star MetLife observation; do not apply the DD INS / Toolkit default of 300.~~ **Superseded 12/23:** Star MetLife now fills 300 by default, replacing a captured 0. Star's other carriers and all audits are unchanged.
- **Crown Downgrade based on material?:** left blank per the Star MetLife observation, even when the portal provides an answer. The Fill Form actively selects the blank option so Sabrina's default "No" does not remain selected.
- **Stored scrapes** (244 MetLife, all run through Star's engine, before vs after): no errors.
  - 2,651 frequency cells go from years to months (1X5Year → 1X60Months 725, 1X2Year → 1X24Months 439, 1X1Year → 1X12Months 390). 1X6Month → 1X6Months 382 is the same option to the panel.
  - FAMILY MAX 0 on all 244.
  - Dependent Age on 122: 26 → 19 on 60. 55 go blank: 43 plans don't cover ortho and 12 say "Child: Not Covered".
  - Relation Child → blank on 41.
  - Prev/Diag: 8 blank → No; 5 Yes → No, where the footnote wins over the rows.
  - OON blank → Yes on 8.
- **Not changed (ask):** Star's MetLife audit still compares the sheet's ortho Dependent Age Limit with the plan's non-orthodontic 26.

# Jefferson (ClientID 11): BPO defaults, left blank [12/17]

BPO list, "Client : Jefferson Dental only": "RELATION TO INSURED * Default Blank / Diagnostic Default Blank / D2391 – D2394 – Composite / Resin Fillings Default Blank / Fillings 2160 / Scaling Root Planing Quards – Default Blank / Full time student required (if yes, specify age up to) General". Every Jefferson carrier, Fill Form only (`sabrina/jefferson/prefill.py` `_bpo_blanks`); the audit is unchanged.
- **RELATION TO INSURED:** blank by default and listed in `keep_blank`, preventing the panel from inferring "Self" when the patient's relationship is not an allowed value. **Jefferson MetLife exception (12/21):** explicit Self and Spouse are sent; see "Jefferson: MetLife, four questions the portal answers".
- **D2391 – D2394 – Composite / Resin Fillings:** no cell of the row is sent (%, Frequency, History). "Are Composite Fillings Covered on Posterior Teeth?" is still answered from D2391's %, before the row is dropped. **Fillings** stays D2160's row, as before (D2140 when D2160 isn't listed). **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
- **Scaling Root Planing Quads:** only a same-day quad limit the page states, which only the Toolkit reads ("two quadrants per day"). The 4 every other carrier filled is a standard, not the portal's: Cigna / Aetna / UCCI team rules, MetLife "4 when covered", Guardian and DD NJ "per quadrant", and the DD RI scraper's fixed `d4341_quadrants: "4"`. **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
- **Not changed (user 12/17):** "Diagnostic" is the plan Diagnostic % box, which the live form doesn't have and Jefferson never filled. "Full time student required … General" says where the field sits; it stays blank. **[Superseded 12/17 for DD INS and the Toolkit: see "Jefferson and Star: DD INS and Toolkit, Web Extension Tracker".]**
- **Stored scrapes:** about 2,600 Jefferson fills (all 10 carriers, master against this change). Relation dropped on 2,332 (Cigna 1,115, Aetna 256, DD INS 384, MetLife 246, Toolkit 179, UCCI 71, DD MO 35, DD NJ 31, Guardian 15); the D2391 row on about 2,578; Quads 4 on 1,976 (Cigna 1,106, Aetna 484, MetLife 240, UCCI 71, DD NJ 31, DD RI 28, Guardian 16). The Toolkit's stated "2" stays on 12. The composite-covered question and every other cell are unchanged.

# MetLife, every client: Smile's 0% rule [12/17]

User: "in metlife for percentage keep the same rule as we have in smile partners for all the other clients". Smile's rule (BPO appointment 360592, 12/09): whenever a code's percentage is 0%, Frequency is NC whatever MetLife printed (its 0% rows say "NA"), and as any Not Covered code its Age Limit is 0 and a History with no date is NH (`_zero_percent_not_covered`, then `_no_history` / `_not_covered_ages`).
- **Star, Jefferson, Riccobene:** `ZERO_PERCENT_CARRIERS = ("metlife",)` turns on `_zero_percent_not_covered` for MetLife, as for the three Delta carriers. Their engines already ran NH and Age 0 on every carrier. Riccobene keeps its own words for a Not Covered code: Age "Not Covered" and no NH (NH on covered codes only, 12/15).
- **Eastern, Pearl Street, Marquee, Willis, Affinity:** `_zero_percent_as_smile` applies all three, on MetLife's 0% codes only. MetLife's other codes still get only what the portal states (Madhu's 12/14 build; no NH where MetLife gave no date).
- Every code both Smile and another client fill already had the same %: 0 differences in about 60,000 shared cells over 247 MetLife scrapes. Nothing changes how a % itself is read.
- **Not carried over (ask):** Smile's "D2740 0% / NC → Are Major Services Paid on Prep or Seat? blank" (every Smile carrier, 12/08) is in no other client.
- **Stored scrapes:** 247 MetLife scrapes, all nine clients, master against this change; no new errors, only MetLife fills change. Smile unchanged. Star and Riccobene: No Frequency → NC on 2 cells each (the 0% "NA" rows). Jefferson: none (its MetLife already reads 0% + NA as Not Covered, 12/16). Eastern: NH 42, Age 0 12, NC 2 (24 fills). Pearl Street: Age 0 on 251 cells, 218 of them D9230 (nitrous, 0% on most MetLife plans; Pearl Street's form has its age cell), NH 59 (217 fills). Marquee: NH 50, Age 0 19 (16 fills). Willis: Age 0 57 (D6057 38), NH 11, NC 2 (43 fills). Affinity: NH 20, Age 0 12 (11 fills). Every new Age 0 / NH sits on a 0% code.
- Tests: `tests/test_metlife_zero_pct_1217.py` (synthetic, all nine clients); the five "only what the portal states" tests now also check that MetLife's NH sits on 0% codes only.

# MetLife, every client: all of Smile's MetLife rules [12/17]

User, the afternoon of 12/17: "make every metlife of every client as smile partners. Made all rules to other clients for metlife as we have for smile partner". This extends the morning's 0% rule (section above) to every Smile MetLife rule, wherever the client's form has the item. Fill Form only; the MetLife audit is unchanged except where noted below. Smile itself is unchanged.
- **Engines** (`sabrina/<client>/prefill.py`, all eight other clients): `ZERO_PERCENT_CARRIERS` is replaced by `SMILE_RULE_CARRIERS = SMILE_DELTA_CARRIERS + ("metlife",)`. MetLife runs Smile's Not Covered rules on every code (NH where MetLife gives no date, Age 0, 0% → NC), and a $0 deductible is met (Yes). Before, the later five clients ran them on 0% codes only; `_zero_percent_as_smile` is removed. Cigna, Aetna, UCCI and Guardian are unchanged.
- **D2740 0% / NC drops "Are Major Services Paid on Prep or Seat?"** (Smile's 12/08 rule) on Star, Jefferson, Riccobene and Eastern. The other four leave that question blank anyway (see below).
- **MetLife folders:** `carriers/metlife/prefill.py` of Riccobene, Eastern, Pearl Street, Marquee, Willis and Affinity is now Smile's file, replacing Madhu's 12/07 copy of Jefferson's. `carriers/metlife/portal.py` is Smile's, plus each client's own value-transform tail. This brings:
  - no deductible card → $0 deductible;
  - no annual maximum → Yearly Max 99999 and Used 0;
  - "1 per quadrant in any 60 month period" → 1X60Months;
  - Ortho Used Amount above the maximum → the maximum;
  - D1110 / D4910 share History above a combined limit of 0;
  - "We cannot currently provide coverage information" → NC.
- **Their `breakdown.py`:** on MetLife only, Ortho Deductible / Met is 0.00, and a missing family deductible card is 3 × the individual one (`_family_deductible_v2(derive_missing=is_metlife)`). These feed their MetLife audit too, as on Smile. Other carriers keep Madhu's blank.
- **Star:** `carriers/metlife/` portal, prefill and vocabulary are now Smile's, with Star's own items kept: FORM_ONLY_SPEC, Plan Day, IND/FAMILY Prev/Diag from the footnote, OON default Yes, FAMILY MAX 0, and Dependent Age Limit? from the ortho child age. Changes:
  - Frequencies in years are now plural (1X7Years; the panel matches Year and Years alike).
  - SRP Quads is 4 when covered.
  - D1110 / D4910 share History above limit 0.
  - "Prophy and Perio maintenance share freq?" is No at limit 0 or "does not combine", and Yes otherwise.
  - Star still sends no Ortho Payment Timing: its form has no such row.
- **Jefferson:** MetLife's no-coverage-info rows now read NC instead of being dropped, and a plan with no annual maximum fills 99999 / Used 0.
- **Kept per client (their own decisions):**
  - Jefferson: Relation blank (BPO 12/17); Basic = D2160; D0274 "PER 1 PERIOD" → 1X1Year; child age bands; class waiting periods; copay %.
  - Jefferson, Riccobene, Eastern, Pearl Street, Marquee: Ortho Maximum Covered is Yes / No on their forms, so Smile's "Lifetime" is not sent. Only Jefferson answers it, from its ortho codes.
  - Riccobene: Age "Not Covered", NH on covered codes only (12/15).
  - Pearl Street, Marquee, Willis, Affinity: confirmative (C) questions stay blank (Madhu 12/15): missing tooth, Prep / Seat, downgrades, preventive in maximum, ortho payment timing.
  - Affinity: CALENDAR/FISCAL carries the month.
  - Form words stay ("Seat" against Smile's "Seat Date").
- **Stored scrapes** (247 MetLife, master against this change, all nine clients): no error changes, and Smile is unchanged.
  - Fills changed: 247 on every client except Jefferson (41).
  - NH: Pearl Street 2,460, Marquee 2,087, Eastern 1,321, Affinity 1,038, Willis 579.
  - Age 0: 51 each on Eastern, Pearl Street, Marquee and Willis.
  - On each of the six later clients:
    - Ortho Deductible / Met 0 on 247 (240 on Pearl Street and Marquee).
    - Family deductible on 39 (0 ×21, 150 ×14, 225 ×3, 300 ×1).
    - Individual $0 deductible on 21, Met Yes on 28.
    - 99999 / Used 0 on 17; per-quadrant / per-tooth frequencies on 4–10 cells; ortho used cap on 2 (Star too).
  - Prep / Seat blank on 10 for Star, Jefferson, Riccobene and Eastern.
  - Star: years plural on 1,488 cells; Quads 4 on 241; D4910 / D1110 history shared on 196; Prophy/Perio Yes → No on 31.
  - Jefferson: Met Yes 28 + 28; 99999 / Used 0 on 17.

# Star Dental (ClientID 19): Relation to Insured is Self or Spouse only, every carrier [12/17]

User: "star dental - RELATION TO INSURED * if its self in web capture self, its its spouse capture spouse - if does not match leave blank". In `sabrina/star_dental/prefill.py`, `_relation_self_or_spouse` drops `demographic.relationToInsured` unless the carrier's reading is Self or Spouse, on every carrier. Child, Dependent, Student and Other are left blank. Star's MetLife already left Dependent blank (12/16); this extends that to the other carriers.
- **Stored scrapes** (2,357 non-MetLife, master against this change): the only change is Relation Child → blank on 258 fills (Cigna 209, Toolkit 20, Aetna 14, DD NJ 8, DD MO 4, DD RI 3). Every other client and field is unchanged.
- The panel fills Self only when the form's patient is the insured (`relationFromForm`). It never fills Child, so no extension change is needed.
- Tests: `tests/test_metlife_all_smile_1217.py` (synthetic, 91 checks: every rule on all nine clients, Star's relation, and only MetLife joining Smile's rules). The client tests, `test_star_metlife_1216`, `test_ddmo_prefill_1130`, `test_star_ddnj` and `test_sabrina_prefill` are updated to match.

# Jefferson and Star: DD INS and Toolkit, Web Extension Tracker [12/17]

Source: the "DD INS" and "Toolkit" tabs of the Jefferson and Star Web Extension Trackers (Apps 442126, 444401, 527432, 529010) and the user's answers: fill Jefferson's D2391 row, SRP Quads 2, leave Star's DD INS downgrades for now, keep "Is D8090 … a covered benefit?" blank. These two carriers only; every other carrier keeps its rules. Fill Form only, except where marked "reader". Tests: `tests/test_jefferson_star_dd_1217.py` (synthetic), `tests/js/jefferson_percent_option_1217.test.js`.

- **Both clients, both carriers** (`tracker_1217` in each client's `prefill.py`):
  - **Standard values:** FAMILY MAX 0, FAMILY MAX USED 0, PRE-AUTHORIZE OVER 300. Neither portal states them (no family maximum on any of 55 local exports).
  - **Is D8090 … a covered benefit?:** Yes/No left blank; its Percentage and Age Limit still fill. Jefferson's Toolkit leaves D8040's Yes/No blank too.
- **Jefferson, both carriers:**
  - **INS PLAN NAME** left blank. **PRE-AUTH REQUIRED?** Suggested.
  - **D2391 – D2394** filled (%, Frequency, History).
  - **Scaling Root Planing:** Quads 2 when D4341 is covered (a same-day limit the Toolkit page states wins). Age Limit as the portal states it, 99 for none, 0 when Not Covered.
- **Jefferson DD INS:** $/% is "%" always. Pre-Molars Covered? left blank. D6010 Age Limit read as D1354's ("None" → 99).
  - **Updated 12/21:** Jefferson DD INS also keeps Scaling Root Planing (quads and age) and D6010 Age Limit blank. INS PLAN NAME remains blank; the family max, family max used, pre-auth required, and pre-authorize over defaults remain active.
  - **Updated 12/29:** Jefferson DD INS fills D2391-D2394 Composite/Resin cells from stated portal data; e.g., 80% and once per surface, per tooth within 24 months → 1X24Months. An N/A / not-displayed code with no usable benefit remains blank.
- **Star DD INS:** leave the waiting-period answer and its Period, Months/Years, and Applies To fields blank.
- **Jefferson Toolkit:**
  - **Frequencies (reader):** D1526 / D1527 take D1510's space-maintainer sentence, D4342 D4341's, D6250 the bridgework sentence, D5211 "Full and partial dentures …".
  - **Dependent Age Limit? (reader):** "covered for age 18 and under" with a plan cap of 19 is 19. "Age 98 and under" (cap 99) stays 98.
  - **Subscriber Age Limit?:** the cap itself (19; 99 → 98), also where the covered answer is No. Adult Ortho Coverage is decided as before.
  - **Full time student required (age up to):** Age Limitations' `studentMaxAgeLimit`. The input is named `BOT-CDQ-024` on Marquee's live form; also found by its label.
  - **Does it share Freq with Routine Exams?:** left blank until operations confirm.
- **Star DD INS and Toolkit:** SRP Quads per day? is 4 when D4341 is covered and no count is stated.
- **Star MetLife:** SRP Quads per day? stays blank per the user's observation; suppress MetLife's default 4 only for this client/carrier.
- **Star DD INS:**
  - D0430 PA-additional Frequency left blank (12/21, App 527432).
  - D0230 PA-additional Frequency keeps the portal-stated value when available (12/22 observation).
  - D0150 freq per provider? defaults to 1XProvider (12/22 observation).
  - Family Deductible is always 3 × the Individual Deductible, even if the portal lists a different family amount (12/22: $50 → $150, $10 → $30).
  - D2391-D2394 composite/resin Percentage and Frequency fill from the portal; other composite/resin cells remain left blank.
  - Crown Downgrade based on material? left blank.
  - D8080/D8090 comprehensive orthodontic covered answers left blank.
  - Orthodontics Deductible Amount and Orthodontics Deductible Met Amount fill only when DD INS explicitly lists an orthodontic deductible; do not derive them from the general individual deductible.
  - Subscriber / Dependent Age Limit? 99 when D8090 / D8080 is covered with age limits "None" and no other age is stated.
- **Star Toolkit:**
  - D0220, D0230 and D0240 with no stated frequency → "No Frequency". D0150 freq per provider? → "Frequency not available".
  - Missing Tooth Clause → No when the plan covers no tooth replacement: the website then prints no such sentence, which read Yes (Smile's 12/04 finding).
  - D2610 "Optional" → Frequency Pre-D, unless a frequency is stated. D2740 and D6245 can be Optional too; not reported, not changed.
  - Crown Downgrade based on material? left blank.
- **Panel (extension 1.98):** "%" as a dropdown answer matched the empty "--Select--" when the option's value isn't "%" itself.
- **Local exports** (95 through both clients, master against this change): no errors, only the cells above change, and no other carrier changes.

# Sabrina Fill Form: Star Cigna BPO observations (UAT 506642, Prod 567542) [12/18]

Fill Form only, Star Dental (`sabrina/star_dental/carriers/cigna/prefill.py`); the audit is unchanged.

- **Frequencies stay in Cigna's months** (user: "don't convert months to years"): "Once Per 12 Consecutive Months" → 1X12Months (was 1X1Year), 24 → 1X24Months, 60 → 1X60Months, 36 → 1X36Months (D2391, D2140, D4341, D2740, D1351). "Once Per Life time" (with a space) → 1XLifetime; it matched no option before (D4355). "Twice Per Policy Year" → 2X1Year. Calendar years and NC read as before (`form_frequency`).
- **PRE-AUTHORIZE OVER:** from Predetermination of Benefits ("when charges exceed $200" → 200), or the procedure lookup's "Pretreatment review … in excess of $200". The text is on the page only while that section is open (checked 12/18), so the extension (manifest 1.99 on) opens it, reads the amount, closes it again, and saves it as `notes.predetermination_amount`; older scrapes leave it blank.
- **FAMILY MAX / FAMILY MAX USED:** Cigna's family maximum where listed, else 0 / 0.
- **D9944 Bruxism only?:** Yes when D9944 is covered, No when not, blank when not looked up.
- **Prophy and Perio maintenance share freq?** (user 12/18): left blank for Cigna. It read No on every plan, because Cigna names no frequency group for D1110 / D4910.
- **Ortho age rows** (user), from "Ortho Age Limitation": None / NAL / 99 → Dependent Age Limit? 99, Subscriber Age Limit? 99, "Is D8090 … covered?" Yes. A number → Dependent = that age, Subscriber 0, D8090 question No. No ortho age row → all three blank.
- **SRP Quads per day?:** left blank for Cigna (it was 4 from D4341).
- **Relation to Insured (user 12/18):** Child / Son / Daughter / Dependent / Student fills **Child only when the patient is under 18** (DOB against the scrape's as-of date); 18 or over stays blank, as Star's 12/17 Self / Spouse-only rule. Self and Spouse unchanged. Cigna only.
- **Panel (Star):** every SPECIALITIES tab is now opened and its blank cells are listed under Details ("Still blank (ORTHODONTICS tab): …"); before, only the open tab's blanks were listed, so Subscriber Age Limit? and the D8090 question went unflagged.
- **Not changed:** D1110 / D1120 Not Covered on UAT 506642 (the BPO marked it a website glitch: the fill follows what Cigna returned). Plan Type PPO comes from Cigna's own plan type, "DENTAL PPO", in the coverage data.

# Sabrina Fill Form: Jefferson Cigna, Star's BPO 12/18 fixes [12/18]

Fill Form only, Jefferson (`sabrina/jefferson/carriers/cigna/prefill.py`); the audit is unchanged. Star's Cigna fixes of 12/18 (UAT 506642, Prod 567542), on the rows Jefferson's form has (user 12/18).

- **Frequencies:** already kept in Cigna's months on Jefferson (1X12Months, 1X60Months, 1XLifetime); no change.
- **Pre-Authorize Over:** from `notes.predetermination_amount` (extension 1.99 on); older scrapes leave it blank.
- **Family Max / Family Max Used:** Cigna's family maximum where listed, else 0 / 0.
- **D4910 shared freq with Prophy?:** left blank for Cigna.
- **Ortho age** (Ortho Age Limitation, Star's rule): None / NAL / 99 → Dependent Age Limit 99, Subscriber Age Limit 99, Subscriber Age Limit? Yes/No Yes (was Dependent "NAL"). A number → Dependent = that age, Subscriber 0, Yes/No No. No ortho age row → all three blank.
- **Not changed:** Relation to Insured and SRP Quads stay blank (Jefferson's BPO 12/17 rule).

# Sabrina Fill Form: Jefferson Cigna BPO list [12/18]

Fill Form only, Jefferson (`bpo_blanks` in `sabrina/jefferson/carriers/cigna/prefill.py`, called last in `build_prefill`).

- **IND DIAGNOSTIC?** (user 12/18): filled as before, No when Diagnostic isn't listed under Cigna's Deductible card.
- **Left blank:** Does it share Freq with Routine Exams?; D0351; Pre-Molars Covered?; D2391–D2394; both Arestin questions; D9310 same day; D4910's and D8040's Yes/No; D4266 / D4267 same day as extractions; the D2740 → D2791 downgrade, Ceramic / Porcelain Crowns Covered? and downgraded?; Partial Dentures share frequency; Is this for Bruxism Only?; the six bone graft questions (D6104, D7953); Endo / Perio / If Yes Covered as Major? / Oral Surgery covered; Medical EOB; ortho Waiting Period (and Months); Full time student; Adult Ortho Coverage; D8080 and D8090 covered.
- **Are Major Services Paid on Prep? / Seat:** blank when D2740 is Not Covered.
- **Posterior composites (covered D2391):** "Alternate benefit may apply" → Covered on Posterior Teeth? No, downgraded to Amalgam on Bicuspids Yes, on Molars Yes; without it → Yes, No, No (user 12/18). D2391 Not Covered or not looked up → all three blank. Replaces the 12/11 reading of Covered on Posterior Teeth? / Ceramic Crowns Covered? from the %.

# Cigna extension: codes needing a tooth / arch [12/18, extension 1.100]

`Extension/content_cigna.js`, every client.

- **Codes never searched:** Jefferson's D0171, D0270, D0351, D1526, D1527, D5213, D5214, D5760, D5761, D6066, D6067, D6250, D9933, D9934, D9935 were not in the Cigna code list, so they came back empty. Added (list 223 → 238).
- **Arch / tooth per code** (checked on the Cigna site 12/18): D9932 / D9934 / D5760 / D5213 / D1526 UA; D9933 / D9935 / D5761 / D5214 / D1527 LA; D6066 / D6067 / D6069 / D6250 tooth 1.
- **Rejected value:** when Cigna answers "INVALID OR MISSING ARCH / TOOTH / QUADRANT" for a value that was sent, the next one is tried: arch UA → LA; tooth 1 → 8 → 3 → 19 → A → K; quadrant LR → LL → UR → UL. Each value is tried once; when all are refused the code stays a failed lookup. Before, a rejected UA was never retried.

# Sabrina Fill Form: Jefferson, Missing Tooth and Ortho Maximum Covered [12/18]

`sabrina/jefferson/prefill.py`, every carrier on Jefferson.

- **DOES MISSING TOOTH CLAUSE APPLY?** is the dropdown `insuranceDetails.missingTooth` (console on the live form, 12/18). The question's Yes / No is now also sent to it by that name; it stayed blank when looked up by its label (Cigna "Applies").
- **ORTHO MAXIMUM COVERED** (Lifetime / Yearly dropdown): the carrier's Lifetime / Yearly is sent again, under `benefitsInfo.orthoMaximumCoveredLifetimeOrYearly` (no input has that name) with the label "Ortho Maximum Covered", so the panel finds it by its label. `benefitsInfo.orthoMaximumCovered` keeps the Yes / No of "Is Orthodontics a Covered Benefit?" (12/15 rule).
- **D0140 on the ORAL SURGERY tab** (12/18): that copy of the row is named `<GUID>_CDQ601_<column>`; CDQ601 is now one of D0140's names, so its Percentage fills there too (only its Covered did, by label).
- **D6069** (12/18, Jefferson Cigna): a row on Jefferson's Fill Form but in neither Jefferson's code list nor the Cigna list, so never searched. Added to Jefferson's form codes (`tools/client_pdf_codes.json`, then Jefferson's line of `client_codes.js` only; the generator also added D9450 from Jefferson's own fill) and to the Cigna list (239 codes), tooth 1.
- **Age Limit, Jefferson Cigna** (user 12/18): D1354, Scaling Root Planing (D4341), D4921 Gingival Irrigation, D2991 and D6010 — covered with an age stated ("Exclude after age 18") → that age; covered with none → 99; Not Covered or a failed lookup → blank. D4921's Age Limit cell added to Jefferson's cells.
# Sabrina Fill Form: Star Cigna OON Family Preventative / Diagnostic [12/18]

- A family deductible (or maximum) that **also** lists Orthodontics is the plan's own record and is used for FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? (and FAMILY MAX). Only an ortho-only record (classes just 4) is skipped. Thomas Chen, Out-of-Network: the only family deductible covered "2,3,4,9" (Basic, Major, Orthodontics, Implants) and was skipped as ortho, so both questions went blank; they now read No / No (class 1 not listed).
- **From the Deductible box (user 12/18):** FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC? are Yes when the box's class list (the deductible's classCode / classDesc) includes Diagnostic and Preventive, else No. Family deductible first; no family record → the individual deductible (same box); no deductible at all → blank. No default.
- **D1351 / D1206 / D1208 % (user 12/18):** when Cigna's lookup says not covered (past the age limits), frequency and age come from Frequency & Limitations and the **% is D0120's** (Cigna's lookup of D0120, so the scrape's own network: OON on an OON scrape). It used the in-network Preventive coinsurance row, which an OON scrape doesn't have, so on OON it was blank (Thomas Chen: now 100%).
- **D1351 / D1206 / D1208 %, Jefferson Cigna** (user 12/18, as Star's 12/18 rule): when Cigna's lookup says not covered, the % is **D0120's** (Cigna's lookup of D0120, the scrape's own network). It used the in-network Preventive coinsurance row, which an Out-of-Network scrape doesn't have, so on OON the % was left blank (--Select--).

# DD Toolkit: Web Extension Tracker rows of 12/17 still open [12/21]

Fill Form only; the audit is unchanged. Tests: `tests/test_tracker_1217_followup.py` (synthetic).

- **Star, D2610 "Optional" (App 529010)** (`star_dental/carriers/delta_toolkit/prefill.py` `_tracker_rows`): the Percentage is Pre-D too, not 0 ("% should also be Pre-D"). The Frequency rule (12/17) is unchanged. **[Superseded 12/23: both cells are always Pre-D.]** A dropdown with no Pre-D option is left as it is ("no matching option").
- **Smile, Does Missing Tooth Clause Apply? (App 384256)** (`smile_partners/carriers/delta_toolkit/prefill.py` `_missing_tooth_no_replacement`): No where every tooth replacement code listed (dentures, partials, D6010, pontics) is Not Covered or 0%, as Star's Toolkit since 12/17. The reading still leaves the clause not stated there (12/04), so the audit row stays not comparable; only the blank Fill Form answer changes.

# Star Dental (ClientID 19): SRP Quads per day? left blank [12/21]

User: "star dental - SRP Quads per day? Need to be left blank". Fill Form only; the audit is unchanged. The standard 4 that no portal states is no longer sent on any Star carrier. Only a count the website itself states is still filled, as on Jefferson (BPO 12/17).
- **MetLife** (`star_dental/carriers/metlife/prefill.py`): the portal's "4 when D4341 is covered" is a standard (Smile's, brought over 12/17), so `form_only` now blanks the question, as Star's Cigna does (Madhu, BPO 12/18). Star's MetLife audit still compares the sheet with 4.
- **DD INS and Toolkit** (`star_dental/prefill.py` `tracker_1217`): the tracker's default 4 for a covered D4341 is removed. Family Max 0, Family Max Used 0 and Pre-Authorize Over 300 stay.
- **Still filled, stated by the website:** DD NJ's "4 full quads allowed per day" (D4341's Eligible Benefits row, all 38 stored NJ exports) and the Toolkit's "two quadrants per day" (13 fills). **[Toolkit superseded 12/23: always blank.]**
- Aetna, Cigna, DD MO and DD RI already sent nothing.
- **Stored scrapes** (Star engine, master against this change): SRP Quads goes blank on 724 fills: MetLife 291, DD INS 287, Toolkit 146. Smile's MetLife Quads 4 is unchanged (it is a grid column there, not this question).
- Tests: `tests/test_metlife_all_smile_1217.py` and `tests/test_jefferson_star_dd_1217.py` updated. `test_metlife_all_smile_1217` also no longer expects Jefferson's MetLife D4910 History: Neha's 8b5e6aa (12/18) leaves that row blank on purpose.

# MetLife, every client: BASIC(D2160)% is D2160's own percentage [12/21]

BPO appointments 386604 / 377032 (MetLife, New Plan): "AI captured basic percentage incorrectly. BASIC(D2160)% it captured 50 but in website its 80". Audit and Fill Form, MetLife only. Test: `tests/test_metlife_basic_d2160_1221.py` (synthetic).
- **Cause** (`breakdown.py`, MetLife branch, every client's copy): the Basic class came from the first of D2140 / D2331 / D4341 / D3310 with a %. Most crawls don't search D2140 or D2331 (276 of 302 stored MetLife scrapes), so it fell to D4341 (scaling and root planing) or D3310 (root canal). MetLife plans often pay those at 50% while fillings are at 80%.
- **Now:** D2160 is read first, then the same codes, then the Covered Services Restorative class. A D2160 that says N/A or isn't returned keeps the old reading.
- **Clients:** Smile, Star, Riccobene, Eastern, Pearl Street, Marquee, Willis, Affinity, Chord and Park Dental. Jefferson's copy is unchanged: its MetLife form already reads D2160 (its own 12/17 rule), and there this reading feeds only the audit's "Basic class %" row.
- **The audit follows:** the sheet's "D2160 Basic" row is now compared with D2160's percentage.
- **Stored scrapes** (every client, all 2,393 scrapes, master against this change): BASIC(D2160)% changes on 41 MetLife fills per client (50 → 80 on 23 of them). On Riccobene, "If Yes Covered as Major?" changes on 39 fills, because it compares D4260 with Basic (D2160) / Major (D2740): blank → Yes on 36, No → blank on 3. Nothing else moves.

# Marquee Dental (ClientID 12): unstated ortho amounts are 0, as on Smile [12/22]

Fill reports "coverage less than 80" (Aetna 56.8%, DD MO 75.2%, 12/21). Two user decisions, 12/22. Audit and Fill Form, Marquee only. Test: `tests/test_marquee_cov80_1222.py` (synthetic).
- **"0 like Smile":** LIFETIME MAXIMUM $, ORTHO USED AMOUNT, ORTHODONTICS DED AMOUNT $ and ORTHO DED MET AMOUNT are 0 when the website doesn't give them, on every carrier, as Smile fills them. This reverses Madhu's 12/15 "only what the export states" for these four amounts only. The yearly maximum, the regular deductibles, NAL, waiting period and the 3 × family deductible stay blank when unstated.
  - Where: `portals/aetna.py`, `portals/delta_mo.py` (Smile's 11/10 team rule back on), `portals/delta_dental.py`, `breakdown.py` ortho deductible, `carriers/aetna/rules.py` (ortho fields only), Cigna's zero-when-absent list (ortho only) and its ortho deductible reader, UCCI's "deductible table with no ortho line", the six carriers' "lifetime card is another class" branch, and Smile's DD RI rule for unread amounts (`carriers/delta_dental_ri/prefill.py` `_unstated_ortho_amounts`).
  - Cigna: Smile's 12/09 reading of class "4,7" records (ortho with Class 7) is ported, so a real ortho maximum is read and never replaced by 0.
- **"Keep blank":** every yes/no (C) question and every row's Covered column stays blank (Madhu 12/15), including ORTHO MAXIMUM COVERED, ORTHO-IS WORK IN PROGRESS COVERED?, Is Endodontic / Periodontic / Oral Surgery a Covered Benefit?, If Yes Covered as Major?, Pre-Molars Covered? and adult ortho. Aetna's Missing Tooth (Madhu 12/21) is unchanged.
- **Not changed, by design or with no data:** Aetna History on Not Covered codes (Marquee's Aetna fills only what the page states; NH there is Smile's rule for Delta and MetLife only), patient address / phone / SSN, FAMILY MAX USED, "If 2 quads only…", Eligibility Notes, Full Time Student (input name unknown). The Aetna report's "kept value differs" rows (D9222 / D9223 / D5511 / D5750 80%, D4341 2X1Year) were values already on the form; the website says 50% and 1 per 2 years, as the server sends.
- **Stored scrapes** (Marquee, all 2,530, master against this change): only the four ortho fields change, blank → 0: Cigna 1,015 fills, Aetna 361, DD INS 288, Toolkit 133, UCCI 30, DD MO 28, DD NJ 16, DD RI 1. On 20 Cigna fills the maximum is the real $2,000 / $1,400 instead. Marquee's four ortho amounts now equal Smile's on every stored scrape. `tests/test_marquee_1215.py`'s "no 0 ortho deductible" check now expects 0.

# Eastern Dental (ClientID 23): the 12/16-17 fill reports [12/22]

Zip "EASTERN DENTAL PREFILL UNFILLED FIELDS" (Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit, UCCI, MetLife; reports of 12/16-17, received 12/22). Fill Form, Eastern only (the audit is unchanged but for the ortho amounts and DD RI's family deductible). Test: `tests/test_eastern_zip_1222.py` (synthetic).
- **User decisions 12/22:**
  - SRP Quads per day? is 4 when the website states no count, as Smile, on every carrier (`_srp_quads_default`). A stated count stays (DD NJ's "4 full quads"); the Toolkit uses Smile's own Toolkit reading: the stated per-day cap, else 2 when D4341 is covered. No Quads when D4341 is 0% / NC.
  - DD RI: with only an Individual deductible listed, the family deductible is 3 × individual and its met amount is the individual's, as Smile's DD RI.
  - MetLife ortho stays as Smile reads it: when every ortho code says NOT COVERED, Ortho Coverage / D8090 are 0 and the Dependent age is 0, even if the provisions list ortho ages. Subscriber Age stays blank there.
- **Ortho amounts 0, as Smile (and as Marquee, user 12/22):** Lifetime Maximum $, Ortho Used, Orthodontics Ded Amount $ and Ortho Ded Met are 0 when the website doesn't give them. The same files as Marquee's 12/22 change, plus Marquee's 12/16 DD RI readers (`_not_covered_cells`, `_no_ortho_amounts`, `_unstated_ortho_amounts`).
- **Day:** 1 on a Calendar-year plan (`_plan_day`); a Fiscal plan's day is left to the user. Input `insuranceDetails.planDay`, label "Day".
- **Subscriber Age Limit? (BOT-CDQ-004):**
  - DD MO: "No age limit." → NAL; "Dependents through age N." → 0. Only on a plan with ortho.
  - DD RI: no ortho age stated (the scraper's 99, "For all covered members") and D8090 paid → NAL (Jefferson's 12/08 reading).
  - Toolkit: `orthoAgeLimitConfig` subscriberMaxAge less one ("covered for age 18 and under" → 18; 99 → NAL; 0 or 1 → 0), when the plan covers ortho.
  - UCCI: ortho codes for dependents only ("Dependent ~ Age 19 And Older ~ Ortho Related") → 0.
- **Questions:** "Are composites downgraded on premolars?" is No when posterior composites aren't downgraded (any carrier). A Yes there leaves it to the user. Pre-Molars Covered? from the sealant text on the Toolkit and UCCI: bicuspids / premolars / all permanent teeth → Yes, molars only → No.
- **Other cells:**
  - Toolkit: INS PLAN NAME from Client Benefit Information's product.
  - UCCI: Expiration Date is the end date of `coverage_effective`; "- Present" gives none.
  - DD RI: Frequency NC on a NOT COVERED code (D1352).
  - DD NJ: for codes whose benefit-class mapping is NA, compare the code lookup's PPO percentage (`plan_pays_default_network`) with the PPO column in All Networks; use the first matching row's selected-network percentage. With PPO selected, the code's own PPO percentage is used directly. Premier / OON with no match stays blank. Fixed class mappings continue to use their named class. A Not Covered code's Age Limit is 0, as on the other Delta carriers.
  - DD NJ ortho: lower-bound-only orthodontic ages such as "3 and over" map to 99; an explicit "Not A Covered Benefit" orthodontics row fills Ortho Maximum and Ortho Used Amount with 0.
  - MetLife: BASIC / MAJOR 0 when the class % wasn't read and D2160 / D2740 is at 0% / Not Covered (Jefferson reads it the same way; Smile leaves it blank).
- **Not changed:**
  - Cigna (Nicholas Wood) is a DHMO plan: the website gives no coinsurance % for any code (all "N/A") and no deductible or maximum, so there is nothing to fill and a re-scrape won't change it. D4381's "1 Consecutive Years" (no count; "0 of 8" used) occurs once in 1,077 stored Cigna scrapes, so it is left to the BPO.
  - Aetna DMO (Jenna Dattolo) lists no maximum, so Yearly Max stays blank. Smile writes 99999 / 0 there; Eastern's Aetna fills only what the page states. Eastern's Aetna also still leaves Prep / Seat, the composite questions, and Age / History on Not Covered codes blank.
  - UCCI D8090 % stays blank when the patient is past the ortho age (Smile BPO 11/25: blank, not 0). The report asked for 0%.
  - The Aetna report's member ID differs from Sabrina's by one digit (W202025220 vs W202025250, DOB matches). That is for the BPO to confirm.
  - Payer name / ID / claim address are type-to-search fields, offered as hints. No data: pre-authorization, DD INS ortho ages ("Click here for age limits"), the DD NJ plan dates, deductibles and maximums.
- **Stored scrapes** (Eastern, all 2,568, master against this change; no new errors, no value replaced, only blanks filled):
  - Day 1: Cigna 1,041, Aetna 374, DD INS 363, MetLife 314, Toolkit 189, UCCI 53, DD MO 33, DD RI 19, DD NJ 16, Guardian 3.
  - SRP Quads: 4 on Cigna 1,073, Aetna 404, DD INS 360, UCCI 75, DD MO 34, MetLife 1; Toolkit 2 on 182.
  - Ortho deductible / met 0: Cigna 1,026, Aetna 408, DD INS 343, Toolkit 190, UCCI 66, DD NJ 47, DD MO 27. Ortho maximum / used: Cigna 207 (187 get 0, 20 the real $2,000 / $1,400 from class "4,7"), Aetna ~150, DD MO 9, DD RI 3.
  - Premolars No: Cigna 323, DD INS 238, MetLife 177, Toolkit 171, UCCI 69. Pre-Molars Covered?: Toolkit 189 (170 No, 19 Yes), UCCI 74.
  - Subscriber Age: Toolkit 135, DD MO 28, DD RI 20, UCCI 10.
  - Toolkit plan name 175; DD RI family deductible 16 (11 get 150); DD NJ Age 0 on 89 cells and 17 percentages; MetLife Major 0 on 5; UCCI Expiration Date on 6.

# Pearl Street (ClientID 16): yes/no rows from what the website states; DD RI family deductible 3 x individual [12/22]

User 12/22: Pearl Street DD RI stayed at 78% filled after the 12/16 fixes, because nothing had changed for it since 12/17. The user first chose the DD RI family deductible, then "fill what the website states for every Pearl carrier" for the yes/no (C) rows, reversing Madhu's 12/15 blank rule **for Pearl Street only** (Marquee keeps its yes/no rows blank, user 12/22). A row the website doesn't state stays blank. Fill Form only; the audit reads none of these rows. Code: `sabrina/pearl_street/prefill.py` (`_website_answers`, `_covered_answers`), each carrier's own reading in `sabrina/pearl_street/carriers/<carrier>/prefill.py`. Tests: `tests/test_pearl_yesno_1222.py`, `tests/test_pearl_ddri_family_1222.py` (synthetic); Madhu's `tests/test_pearl_street_1215.py` checks updated.

- **FAMILY DEDUCTIBLE:$ (DD RI):** 3 x the individual deductible when the portal lists only an individual one (or a family one of $0), as Smile's DD RI; FAMILY DEDUCTIBLE MET? follows from the amounts. A stated family deductible is kept. `carriers/delta_dental_ri/portal.py`, which the audit reads too.
- **Does Missing Tooth Clause Apply? (CDQ1101):** each carrier's clause reading (DD NJ its own).
- **Are Major Services Paid on Prep? / -or- Seat?:** the paid-on date the website gives (Seat / delivery → Prep No, Seat Yes; Prep → Yes / No). DD RI, MetLife, Toolkit.
- **Are crowns (D2740) downgraded? and Are D2620 / D2630 / D2642 / D2643 Downgraded?:** the carrier's crown reading first; else the code's own downgrade wording → Yes; the code listed with a % or Not Covered and no downgrade wording → No (the 12/16 UCCI / Toolkit fill reports: "50%, no alternate benefit listed on the code -> No"). Carriers with no downgrade field (Guardian, MetLife codes, DD MO) and codes the website doesn't list → blank.
- **Are Composite Fillings Covered on Posterior Teeth?:** D2391-D2394 covered → Yes, Not Covered / 0 → No.
- **Deductible applies to D0210?:** D0210's own deductible wording, else the plan's Deductible Applies to Diagnostic.
- **Is Endodontic / Periodontic Treatment / Oral Surgery a Covered Benefit?** and the Covered cells of D0431, D1354, D4381 and PAs: from the codes' coverage.
- **If Yes Covered as Major?:** D4260 at the Major % (Basic differs) → Yes; any other % → No; Basic = Major → blank.
- **IS ORTHO A COVERED BENEFIT?** (sent as `benefitsInfo.orthoMaximumCovered` with its label) and **Is D8670 … adult dentition a covered benefit?:** from the ortho codes' coverage, the ortho maximum and the ortho age (Subscriber Age Limit 0 → adult No).
- **D0150 and D0120 share the same Freq? / Does D0150/D0120 share frequency with D0140? / D4910_Shared_Freq_Prophy:** the codes' limitations naming each other or one group limit (Aetna's shared-frequency list, DD NJ "Similar Procedures", DD INS / Toolkit wording); DD RI from its benefit lines (separate lines → No), UCCI from its limitation text, MetLife from its provisions / footnote.
- **Pre-Molars Covered?:** D1351's wording only (premolars / bicuspids → Yes; molars only or "Not covered" → No). D1351 merely at 0% answers nothing (it can be an age limit).
- **Does the Birthday rule apply?:** only where the website states the benefit order (Toolkit, UCCI).
- **Left blank (no carrier states them):** OON benefits, same-day treatment with D0140, Medical EOB for oral surgery, bruxism only (D9944), Mode of Payment, Ortho Payment Timing.
- **Form input names:** only CDQ1101 is known on Pearl's form; every other row goes out with its label patterns for the panel's label search. The first real fill report shows whether any row fails to land.
- **Stored scrapes** (2,583, Pearl Street, master against this change): no new errors; every Pearl fill gains yes/no rows (about 12-19 cells per fill; Aetna 12, Cigna 12, DD INS 18, DD RI 19, Toolkit 18, UCCI 16, MetLife 16). Outside the yes/no rows only DD RI changes: family deductible blank → 150 on 12, blank → 0 on 6 (individual $0); FAMILY DEDUCTIBLE MET? blank → No on 12.

# DD INS (Smile Partners): the ¹ ² markers on D0120 and D1110 [12/14]

BPO guideline (12/12), user 12/14. Delta prints ¹ ("Amount does not apply to deductible") and ² ("Amount does not apply to maximum") after "Contract benefit level percentage covered by Delta Dental" on each procedure card. The extension already exports them as `applies_to_deductible` / `applies_to_maximum` (No where the marker is shown). Audit and Fill Form, Smile only. Tests: `tests/test_ddins_markers_1214_review.py` (no patient data).
- **Deductible Applies to Diagnostics:** D0120's ¹ → No, no ¹ → Yes (was D0220's).
- **Deductible Applies to Preventative:** D1110's ¹ → No, no ¹ → Yes (was D0120's). An export with no D1110 card falls back to D0120's.
- **Preventative Included in Yearly Max:** D1110's ² → No, no ² → Yes (D0120's when there is no D1110 card). It wins over the Annual maximum's category list, which is still read for exports without the markers.
- **Unchanged:** a $0 deductible (or none) is still No for both deductible questions, and a plan with no annual maximum is still No for Yearly Max (12/11, appt 369082). The plan start month / year rules are unchanged (user 12/14).
- **Star and Jefferson (user 12/21):** the same three readings, audit and Fill Form (`portals/delta_dental.py`, `carriers/delta_dental/portal.py`). Neither Fill Form has a Preventative Included in Yearly Max row, so there the markers change only the two deductible answers (and Jefferson's Family Preventative / Diagnostic?, which follow them). Test: `tests/test_ddins_markers_1221_star_jeff.py`.

# Sabrina Fill Form: Star Toolkit fillings, Smile DD INS Plan Type [12/22]

Fill Form only; the audit is unchanged. Tests: `tests/test_star_toolkit_smile_ins_1222.py` (synthetic).

- **Star Toolkit, D2140 / D2331 / D2391** (user 12/22; `star_dental/carriers/delta_toolkit/prefill.py` `_tracker_rows`): covered with no stated frequency → "No Frequency", as D0220 / D0230 / D0240 since 12/17. A stated frequency and NC fill as before, and every other code keeps "Frequency not available".
- **Smile DD INS, Plan Type** (user 12/22; `smile_partners/carriers/delta_dental/prefill.py` `_plan_type`): a plan the website names "DPO" (Delta Dental's PPO in Texas) → PPO; it was left blank. Premier, DeltaCare and other products are still left to the user.
  - **Every other client too** (user 12/22; each client's `carriers/delta_dental/prefill.py`): Star, Jefferson, Affinity, Dentologie, Eastern, Park Dental, Pearl Street, Riccobene and Willis. Chord's and Marquee's readers have the same change, but their forms have no Plan Type, so nothing is sent there.

# Sabrina Fill Form: Aetna D1351, D1206 and D1208 blank when Not Covered (every client) [12/22]

- **Rule (Mad, 12/22):** on Aetna, D1351, D1206 and D1208 fill as before when the code is covered, and are left blank when Aetna says Not Covered, for every client going forward.
- **What is blank:** every cell of a Not Covered row (Percentage, Frequency, Age Limit, History), In or Out, New or Existing plan. Not Covered = Frequency NC, Percentage 0 or Age Limit "Not Covered".
- **Before:** Smile already blanked them when Not Covered but kept History NH on an existing plan; the other clients sent 0 / NC / age 0 or "Not Covered" / NH.
- **Code:** `BLANK_WHEN_NOT_COVERED_ALL` in each client's `carriers/aetna/prefill.py`, applied in `adjust_grid`. Star had no `adjust_grid`; its engine (`sabrina/star_dental/prefill.py`) now calls the hook like the others. The audit (sheet compare) is unchanged.

# DD INS (Smile Partners): History is every service date on the website [12/23]

Ops, 12/23: "As per website there is history, but AI missed to capture and updated as NH. Ops confirmed to capture history even it was not hitting Frequency limitations." Smile only (user 12/23); the other clients are unchanged. Test: `tests/test_smile_ddins_history_1223.py` (synthetic).

- **Fill Form** (`smile_partners/carriers/delta_dental/prefill.py` `_full_history`): History fills every date the website has, newest first, shared dates included, whether or not it still counts against the code's frequency (D0140 2X1Year last done 09/22/2025 was NH). NH only where the website has no date.
- **Audit unchanged:** a sheet's NH or blank is still held to the frequency window (`rules._dd_history_in_window`), and a sheet listing dates is still compared with every portal date.
- **Website change, audit and Fill Form** (`smile_partners/portals/delta_dental.py` `_dd_limitations_apply_to`): since 12/23 Treatment History has no "Limitation may also apply to" column. The codes are in a "Limitations apply to:D0210, D0330" row under each code's dates. Both layouts are read, so D0210's date reaches D0330 again. Every other client reads it since 12/24 (next section).
- **Stored exports:** 32 DD INS files, before against after: only History cells change, no date already sent is lost, and 18 files had at least one NH where the website has dates.

# DD INS (every client): history shared through the website's new row; benefit-year frequencies; Jefferson Ortho Maximum Covered [12/24]

Found on 12/24 scrapes run through Star and Jefferson; the other clients the same day (user 12/24), Beacon included. Smile already read the row by its own every-date rule, and takes only the frequency change. Tests: `tests/test_star_jefferson_ddins_1224.py`, `tests/test_ddins_new_row_all_clients_1224.py` (synthetic).

- **"Limitations apply to:" row, audit and Fill Form** (`<client>/portals/delta_dental.py`, Smile's `_dd_limitations_apply_to`): a date recorded under one code reaches the codes the row names, as the old column did. Without it D0150, D0210 / D0330, D4910 and, on Jefferson, D1120, D4346 and the extractions filled NH. Dates outside the code's frequency window are still NH: every date is Smile's rule only (user 12/23).
- **Not Covered codes take nothing from the row** (`_dd_pays_nothing`): it also names codes the plan does not pay (D9932 / D9933 with the cleanings, D0171 with the exams), which have no frequency window and would fill every cleaning the patient had. They keep only their own dates, else NH (Jefferson 12/14). The sheet's own pairs (`_DD_SHEET_HISTORY_FROM`, D1206 / D1208) still share.
- **Newest first:** dates shared by several codes are put in date order, both layouts.
- **Frequency, audit and Fill Form** (`_DD_PERIOD_RE`): "within a group contract period" (D0140, D1206 / D1208, D4910: was "Frequency not available") and "within a contract year" (D2920 "twice per tooth": was 2X6Months, taken from the next sentence) are the benefit year, NX1Year, as "contract period" is. "Four quadrants per calendar year" (D4341) is 4X1Year on every client; only Star read it. Of 189 limitation sentences in the stored scrapes, these are the only ones read differently.
- **Jefferson, Ortho Maximum Covered** (`carriers/delta_dental/prefill.py` `_ortho_maximum_type`): Smile's 12/08 rule. A lifetime orthodontic maximum wins over a calendar maximum that lists every treatment type (was Yearly).

# Willis Dentistry (ClientID 24): yes/no rows from what the website states; unstated ortho amounts 0; DD RI family deductible 3 x individual [12/23]

User 12/23, from the 12/23 Willis fill-report zip (Aetna, Cigna, DD NJ, DD RI, Toolkit, UCCI). The user chose: yes/no (C) rows "from what the website states", as on Pearl Street since 12/22, reversing Madhu's 12/15 blank rule **for Willis**; unstated ortho amounts 0 as on Smile (Marquee 12/22, Eastern 12/22); DD RI family deductible 3 x individual, and a $0 deductible reads Met? Yes. A row the website doesn't state stays blank. Fill Form only; the audit reads none of the yes/no rows. Code: `sabrina/willis/prefill.py` (`WEBSITE_QUESTIONS`, `_website_answers`), each carrier's own reading in `sabrina/willis/carriers/<carrier>/prefill.py` (`_website_questions_1223`). Tests: `tests/test_willis_zip_1223.py` (synthetic); Madhu's `tests/test_willis_1215.py` blank-rule checks updated.

- **Ortho amounts:** ORTHO MAXIMUM / ORTHO USED / ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT the website doesn't give → 0, every carrier (Marquee's cbb1272 ported, including its Cigna "4,7" class record read as the ortho maximum). A stated amount is kept.
- **FAMILY DEDUCTIBLE:$ (DD RI):** 3 x the individual deductible when the website lists only an individual one, as Smile's DD RI (`carriers/delta_dental_ri/portal.py`, which the audit reads too). **Willis only:** a $0 individual or family deductible reads Met? Yes on DD RI (`ZERO_IS_MET_CARRIERS`); Pearl / Eastern leave it to the amounts.
- **Ortho Coverage %:** the D8080 % cell. **Ortho - Age limit:** the website's ortho age (DD RI 19, DD NJ no limit → NAL). **D1110 Min Age:** a minimum age the website states ("Age 14 and over" → 14); a stated minimum age only on any other age row → NAL.
- **Does Missing tooth Clause apply?:** each carrier's clause reading (DD NJ its own).
- **Preventative Included in Yearly max?:** each carrier's stated reading (DD NJ only when stated; DD INS's no-annual-maximum rule → No, as on every client since 12/16).
- **Crowns Pay On:** the paid-on date the website gives (Seat / Completion / delivery → "Seat Date", Prep → "Prep Date"). DD RI, DD NJ ("paid upon Completion Date"), MetLife, Toolkit.
- **Is D2740 Downgraded / D2391 Downgrade:** the carrier's crown / composite reading first; else the code's downgrade or alternate-benefit wording → Yes; the code listed with no such wording → No (D2391: "None"). Cigna keeps its existing rule (the alternate-benefit phrase on a covered code → Yes).
- **D0120 / D0140 : Does share freq with other exams, D0210 and D0330 shares Freq?, D1110 or D4346 share freq with D4910 ?:** the codes' limitations naming each other or one group limit (Aetna's shared-frequency list, DD NJ "Similar Procedures", DD INS / Toolkit / UCCI wording, "includes panoramic" for the x-rays); DD RI from its benefit lines (same line → Yes, separate → No); MetLife from its provisions / footnote; Toolkit D4910 also Yes when its history equals D1110's.
- **D1351 : Teeth covered:** "All Teeth" / "Permanent Molars" / "Pre-Molars" from D1351's wording; bicuspids and molars together → blank.
- **Ortho Payment timing:** the website's stated timing, only when D8080 is covered.
- **Toolkit D5130 / D6740 frequency:** the plan's "full and partial dentures" / "bridgework" frequency line (was "Frequency not available").
- **DD NJ plan year:** no stated benefit period and every frequency "Per Calendar Year" → Calendar, January.
- **Kept (fill reports disagree):** Smile 12/03 implants "Frequency not available" (Toolkit D6057 / D6058); Not Covered age limits stay blank (age 0 only on Smile-rule carriers); Madhu 12/22 Aetna D1351 / D1206 / D1208 blank when Not Covered; UCCI past-age D8090 blank; form values the panel keeps.
- **Left blank (no carrier states them):** OON benefits, COB, same-day treatment with D0140, perio-maintenance billing, bruxism only (D9944), ORTHO MAX COVERED (Willis offers only Lifetime / Yearly), SRP Quads per day (no Willis decision on Smile's 4).
- **Form input names:** only Missing Tooth is known on Willis's form; every other row goes out with its label for the panel's label search. Unconfirmed option values: D2391 "Yes", Ortho Payment timing other than "Quarterly" (Monthly, Yearly, Semi Yearly, One Time). The first real fill report shows whether any row fails to land.
- **Stored scrapes** (2,689, Willis engine, master against this change): no new errors. Fills changed: Cigna 1,220, Aetna 397, MetLife 357, DD INS 333, Toolkit 208, UCCI 62, DD NJ 55, DD MO 36, DD RI 19, Guardian 2. Outside the yes/no rows: ortho amounts blank → 0 (e.g. Cigna ortho deductible 1,160, Aetna 396; Cigna ortho maximum → 2000 / 1400 on 21 from the "4,7" record), Ortho Coverage % cells, Toolkit D5130 on 167 and D6740 on 17, DD NJ D1110 Min Age 14 on 41 and Calendar / January on 14, DD RI family deductible on 13 (150 x 8, 0 x 5) with Met? (No 8, Yes 5).

# Chord SDP (ClientID 20): range rows when the codes agree, yes/no rows from the website, the 12/23 fill reports [12/23]

User 12/23, from the Chord zip (fill reports for Aetna, Cigna, DD INS, DD NJ, Toolkit, MetLife and UCCI). It reverses two of Madhu's 12/21 blank rules for Chord only. First, the yes/no questions now fill from what each carrier's website states, as on Pearl Street since 12/22; unstated ones stay blank. Second, the form's grouped rows fill when their codes agree. Fill Form only; the audit is unchanged. Code: `sabrina/chord/prefill.py` (`_RANGE_ROWS`, `_range_cells`, `_website_answers`), plus each carrier's own reading in `sabrina/chord/carriers/<carrier>/prefill.py`. Tests: `tests/test_chord_zip_1223.py` (synthetic). Madhu's `tests/test_chord_1221.py` still asserts the old blank rules and needs his missing fixture, so it was not changed.

- **Grouped rows** (each names several codes):
  - Rows: Diagnostic (input D0220; the Excel's "majority of D0210, D0330, D0272, D0220"), PA's (D0220, D0240) (input D0240; percentage and frequency), Anterior composites D2330-2335, Posterior composites D2391-D2394, Cast Post Core D2952-2954, Pulpotomy D3220-D3240, Pulp RCT D3310-D3330, Frenectomy D7961-D7962, Sedation D9244-D9247 (input D9248), and Sealants D1351 1st / 2nd molar age (CDQ0771 / CDQ0772 = D1351's age).
  - A cell fills when every listed code the website gives reads the same value. Codes the website doesn't give are ignored. If the codes differ, the cell stays blank. Not Covered on all of them → 0.
  - Each code is read with the same reader as the single-code rows: percentage, frequency (Smile carriers: 0% → NC), and age (Smile carriers: 0% → 0). On Aetna, a Not Covered D1351 leaves the sealant ages blank (the 12/22 rule).
  - The cells go out with label patterns, so the panel's label search finds them.
- **Are Post Comps Downgraded to Amalgam? (CDQ2003):**
  - The carrier's posterior composite downgrade reading, where it has one: Yes, or No when D2391-D2394 is listed.
  - Otherwise D2391's own alternate-benefit wording: Cigna's alternate benefit, UCCI's limitations, Toolkit's limitation text, DD NJ's flag. Wording → Yes; D2391 listed with a % and no wording → No.
  - DHMO / no % on D2391 → blank.
- **Does Missing tooth Clause apply?:** each carrier's clause reading. DD NJ uses its own. Aetna keeps its own spec row.
- **PRE-AUTH REQUIRED? (Toolkit):** "Suggested" when the claim reminders say "Pre-treatment Estimates are not required, but recommended" (every stored Toolkit scrape has it). Other carriers: blank. Cigna's "Recommended-200" is the scraper's default text, not the website's.
- **Toolkit D1516 / D1575:** the "Space maintainers are payable ..." sentence now applies to D1516 and D1575 (frequency) and to D1516 (age), as it already did for D1510. Before, both read "Frequency not available". Example: "once per area per 36 consecutive months for age 14 and under" → 1X36Months, age 15.
- **Left blank:**
  - On which Teeth (Premolars or Molars)? (CDQ2002): D1516's question per the Excel and Chord's PDF ("Both"), and no website names D1516's teeth. The MetLife report reads it as sealants (Molars); that is unconfirmed.
  - INS PLAN NAME: Smile and Pearl don't fill it, and on Chord's form it holds Sabrina's own plan code.
  - Cigna deductible met and yearly max used: the DHMO export states no amounts.
- **Report items kept as before:**
  - MetLife Diagnostic 100% and Sedation 80%: the codes disagree, so blank.
  - DD INS sealant age 15: the shared reader gives 16 ("up to and not including 16"), as on D1206 / D1208.
  - DD INS PA's frequency: Pre-D vs 2X1Day, so blank.
  - DD NJ PA's frequency: "Frequency not available", as on Chord's other NJ rows.
  - Toolkit D0330 / D1206 history: from the shared-history rule.
- **Stored scrapes** (2,689, Chord only, master against this change):
  - No new errors, and no changes outside the range rows, CDQ2003, Missing Tooth, PRE-AUTH and Toolkit D1516 / D1575.
  - Fills changed: Cigna 1,217, Aetna 386, MetLife 357, DD INS 333, Toolkit 208, UCCI 62, DD NJ 55, DD MO 36, DD RI 19, Guardian 2.
  - Toolkit D1516 frequency "Frequency not available" → 1XLifetime on 39, 1X60Months on 6; D1575 → 1XLifetime on 18.

# Affinity Dental (ClientID 7): the 12/23 fill reports — yes/no rows from the website, ortho amounts 0, DD RI family 3 x individual [12/23]

User 12/23, on the 9-carrier Affinity zip (Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit, MetLife, UCCI): (1) the yes/no (C) rows and Covered cells fill from what each carrier's website states, as Pearl Street since 12/22, reversing Madhu's 12/16 blank rule for Affinity; a row the website doesn't state stays blank; (2) unstated ortho amounts are 0 like Smile (as Marquee cbb1272, Eastern 66090bc); (3) DD RI family deductible = 3 x individual when DD RI lists no family row, Met? from the amounts ("a $0 deductible reads Met? Yes"); (4) every portal-reading item the reports list where the export states it. Team rules kept where a report contradicts them (listed below). Fill Form only, except the DD RI family deductible and the DD INS fixed-dollar reading, which the audit reads too. Code: `sabrina/affinity/prefill.py` (`_website_answers`, `_family_mirrors`, `subscriber_age_cell`, `plan_age_cells`), each carrier's `_fill_report_1223` in `sabrina/affinity/carriers/<carrier>/prefill.py`. Tests: `tests/test_affinity_zip_1223.py` (synthetic); Madhu's `tests/test_affinity_1216.py` blank checks updated to this rule.

- **Ortho amounts:** LIFETIME MAXIMUM $, ORTHO USED, ORTHODONTICS DED AMOUNT $ and ORTHO DED MET AMOUNT the website doesn't give fill 0 on every carrier (Marquee's cbb1272, ported as is; DD RI via Marquee's DD RI prefill: also NC frequency on NOT COVERED codes, 0% on LOOKUP UNAVAILABLE codes, e.g. D3220).
- **FAMILY DEDUCTIBLE (DD RI):** 3 x the individual deductible when DD RI lists only an individual one, as Smile's / Pearl Street's / Eastern's DD RI; amount met mirrors the individual's. **Met? on DD RI** now reads a $0 deductible as met (Yes), as the Smile-rule carriers do (Pearl Street and Eastern leave DD RI's Met? blank at $0: differs). `carriers/delta_dental_ri/portal.py`, which the audit reads too.
- **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?:** the individual answers (the portals state one deductible rule for the plan), unless the carrier gives its own family answer.
- **Yes/No rows (engine, every carrier):** Missing Tooth (insuranceDetails.missingTooth; DD NJ its own reader); Prep / Seat from the paid-on date (Toolkit its own reader); IS ORTHODONTICS A COVERED BENEFIT? Yes / No only (a carrier's Smile "Lifetime / Yearly" is never sent on this input): an ortho code above 0% or an ortho maximum above $0 → Yes, every stated ortho code Not Covered / 0 → No; Is D8060 / D8080 / D8090 … covered? from each code's %; Is D2752/D2740 … downgraded? (Yes/No cell): the posterior-crown reading, else D2740's / D2752's downgrade wording (`_downgrade_answer`: wording → Yes; the code listed with a % and no wording → No; no downgrade field → blank); Is D6752/6740 and D6242/D6245 … downgraded?: the bridge codes' downgrade wording; both rows' History: the codes' service dates, latest first; NH where the website shows no history (and on the Smile-rule carriers wherever a code is answered with no date); Composite(resin)Fillings_posteriorTeeth?: D2391-D2394 covered → Yes, Not Covered / 0 → No, a "posterior … not covered" limitation → No; Alternate benefit for composites on Posterior teeth: the posterior-composite reading, else D2391's downgrade wording ("paid as amalgam" counts); SHARED WITH D0120 OR D0150? and D4910_Shared_Freq_Prophy (the D4910 row's Yes/No cell): the codes' limitations naming each other / one group limit, or the carrier's own reading; Sealants Pre Molar Only / Sealants Exclude Wisdom: D1351's wording ("first and second permanent molars" → No / Yes); D4260 HOW OFTEN CAN BE DONE?: D4260's stated frequency; Is Endodontic / Periodontic Treatment / Oral Surgery a Covered Benefit?: from the codes' coverage.
- **Carrier readings:**
  - **Aetna:** SHARED WITH D0120 OR D0150? / D4910 shared from the "Shares frequency with" lists (either direction; each code with its own counter → No).
  - **Cigna:** downgrade rows from Cigna's alternate-benefit field.
  - **DD INS:** INS PLAN NAME (primary_patient.plan); Full Time Student / Dependent Age Limit from the "Student / Child Covered to Age" provisions ("until the day they turn 25" → 25); Subscriber Age Limit? NAL when the ortho age provision covers adults with no age limit. **Fixed-dollar plans** (Basis of Payment "fixed dollar amounts per dental procedure"): a code's "$0.00" allowance is no percentage (it was read as 0%, so every code went NC); % and the class % stay blank, frequencies come from the codes' limitations (crowns / dentures 1X5Years), codes the plan doesn't pay keep 0 / NC, and the Endo / Perio / Oral Surgery "Covered Benefit?" questions are not answered No from those codes alone.
  - **DD MO:** INS PLAN NAME (plan_name as printed, an internal code; Marquee / Jefferson read it the same way); ORTHO-IS WORK IN PROGRESS COVERED? Yes from "Ongoing orthodontic treatment considered …"; Waiting Period: (ortho) No from waiting_period No; Full Time Student / Dependent Age Limit (full_time_student_covered / dependent_age_cutoff); Subscriber Age Limit? from ortho_age ("No age limit." → NAL).
  - **DD NJ:** Missing Tooth (its own reader); Full Time Student / Dependent Age Limit ("Through age 26"); Subscriber Age Limit? = DD NJ's one ortho age (none → NAL); Xray_Bitewings frequency from the Bitewing X-Rays class ("1 per 1 Service Year" → 1X1Year) when D0274 reads "0x … Alternate benefit applies" (was 0X1Year).
  - **DD RI:** SHARED WITH D0120 OR D0150? and D4910 shared from the benefit line each code's limit is on (one line → Yes, two → No; Riccobene / Pearl Street); Sealants from the Sealants line; Oral Surgery Under Medical First? Yes where oral surgery is paid "when not covered by a patient's medical plan"; Dependent Age Limit from dependent_age_limit ("… they turn 26" → 26); Subscriber Age Limit? NAL from the scraper's 99 with D8090 paid (PR #93 review: 99 = no ortho age; Jefferson's / Eastern's reading).
  - **Toolkit:** INS PLAN NAME (product); ROLLOVER MAX (the "Maximum (Carryover)" row's individual amount); PRE-AUTH REQUIRED? ("not required, but recommended" → Suggested; "not required" → No; "are required" → Yes); $/% "%" and ORTHO-AMOUNT-OR-PERCENT PAID ON INITIAL INSTALL (initialPaymentPercent); Subscriber Age Limit? = subscriberMaxAge less one; Full Time Student / Dependent Age Limit (studentMaxAgeLimit / childMaxAgeLimit); D4910 shared No where D4910's limitation gives "additional periodontal prophylaxes"; posterior composites No from "Composite resin … on a posterior tooth is not covered"; Waiting Period: (ortho) No when every covered ortho code's waiting period is N/A; Dentures/Partial Dentures frequency from "Full and partial dentures are limited to once in a ten year period" when no denture code is in the Toolkit's list; Bridges (D6240) read like D6750 / D6245 ("Bridgework is limited to …", was "Frequency not available"; `portals/delta_toolkit.py`).
  - **MetLife:** D4910 shared from the Cleanings and Periodontal Maintenance provision (user 12/11 rule); SHARED WITH D0120 OR D0150? from a procedure footnote; Full Time Student / Dependent Age Limit from "Maximum age for non-orthodontic services for a student / child"; $/% "%" and initial install % ("Percentage considered at initial ortho placement: 20%").
  - **UCCI:** downgrade rows and D1351 from UCCI's limitations; SHARED WITH D0120 OR D0150? from D0140's related procedures; D4910 ("In Addition To Routine Prophylaxis" → No, "In Combination With Routine Cleanings" → Yes, else its group); INS PLAN NAME = the group (UCCI prints no plan name); Subscriber Age Limit?, $/% and initial install % (Marquee's readers). Age-excluded codes keep Affinity's blank (Smile's BPO 11/25), not Marquee's 0.
  - **Guardian:** posterior-crown answer not read for the form (Guardian's is a standard answer, not the page's).
- **New form rows:** Replacement Frequency:Crown (CDQ0775, D2740's frequency), Dentures/Partial Dentures (D5110, the first denture code given), Posterior Composites (D2391-D2394) row, Full Time Student Required (BOT-CDQ-024) and Dependent Age Limit (BOT-CDQ-005) on GENERAL BREAKDOWN, Dependent Age Limit? on the Orthodontics tab (CDQD774, the ortho age), the two downgrade rows (Yes/No + History) and the D4910 row's Yes/No cell. Fields: INS PLAN NAME, ROLLOVER MAX, PRE-AUTH REQUIRED?, ORTHO-IS WORK IN PROGRESS COVERED?, ORTHO-PAYMENT TIMING, $/%, ORTHO-AMOUNT-OR-PERCENT PAID ON INTIAL INSTALL, IS ORTHODONTICS A COVERED BENEFIT?, DOES MISSING TOOTH CLAUSE APPLY?. Input names not known on Affinity's form go out with their label patterns for the panel's label search; the first real fill report shows whether any fails to land.
- **Kept against a report (team rules):** kept form values; NH; DD NJ Not Covered codes' age stays blank (DD NJ is not a Smile-rule carrier; report: "Not Covered"); DD RI ortho Dependent Age Limit? NAL from the scraper's 99 (PR #93 review), report: "do not use 99"; UCCI past-age D8090 blank; DD INS ortho Dependent Age Limit? 19 for "Child up to and not including age 19" (the number the sheet records on every DD INS age cell), report: 18; MetLife Subscriber Age Limit? blank when the subscriber's ortho is Not Covered (Eastern 12/22: Keep 0 / as Smile), report: "Not Covered"; DD MO D8060 (not in the coverage table) = Not Covered → "Is D8060 … covered?" No (the DD MO rule: the table lists every code the plan pays); downgrade rows stay blank on DD MO / MetLife / Guardian (no downgrade field), DD MO report: "likely No".
- **Left blank (not decided / not stated):** PREVENTATIVE EXCLUDES $ (Toolkit report reads No, DD RI report 0: what the field holds is not settled); SEPARATE Max · Age Limit (meaning not settled); $/% on DD INS fixed-dollar plans (report: "$" for the plan's payment basis; the field is the ortho initial-install unit); INS PLAN NAME on DD NJ ("PPO Plus Premier" is the network), DD RI (network only) and MetLife (only the employer group); the ortho tab's Full Time Student row (its input name is unknown and its label repeats GENERAL BREAKDOWN's); SRP Quads on Affinity (no decision; Smile's 4 not used); OON assignment, same-day D0140, Medical EOB, Oral Surgery codes excluded, mode of payment.
- **DD NJ PLAN START MONTH:** the server already sends January (CALENDAR/FISCAL YEAR holds the month on Affinity's form, from before this change); the report's blank is on the panel side (or a stale server).
- **Stored scrapes** (2,689, Affinity engine, master vs this change): no new errors; blanks filled on every carrier (yes/no rows on 2,675 fills, Covered / downgrade cells 2,491, ortho amounts 0 on 2,213, plan ages 655, INS PLAN NAME 621, Subscriber Age Limit? 244, DD RI family deductible 13: 150 on 8, 0 on 5 with Met? Yes). Values that change: Toolkit D6240 "Frequency not available" → the stated bridgework frequency on 173 fills (1X5Years 142, 1X7Years 21, 1X10Years 5); DD INS fixed-dollar plans on 8 fills (frequencies NC → the stated ones, e.g. D1110 2X1Year, D0210 1X5Years; D1351 / D1208 age 0 → 19 / 14; code and class % 0 → blank); DD NJ D0274 0X1Year → 1X1Year on 3 fills. No other client changes.

# Sabrina Fill Form: Star and Jefferson Cigna, BPO tracker of 12/23

Fill Form only; the audit is unchanged. Checked against the 12/23 exports: 2 from Star, 2 from Jefferson, plus a third Star export that has the D9947 case. Test: `tests/test_star_jefferson_cigna_1223.py` (synthetic).

- **D9947 not available on the website** (Star, appt 572925: "No Frequency" and "60%" were filled). Cigna's code search flags some codes msgCode "M" (`api_details.search_msg_code`). So far: D9947 Sleep Apnea Appliance and D7962. For these codes the website shows no dental benefit, but the benefits API still answers with the class's coinsurance (Major 40% → 60%; "Not Applicable" → No Frequency).
  - **Since 12/24: NC / 0%** (same appt 572925: "currently updating blank, need to update NC & 0%"). A flagged code fills as Star fills any Not Covered code: Frequency NC, Percentage 0. Age Limit, History and Yes/No stay blank. This applies whether the API says covered or Not Covered.
  - History of this rule: NC / 0 first (12/23), then every cell blank the same day after a report ("incorrectly updated 'NC' & '0%'"), then NC / 0 again on 12/24 at the user's word, which is the rule now.
  - Codes without the flag fill as before.
  - Code: `star_dental/carriers/cigna/prefill.py` `form_only`, `_medical_flagged`. Jefferson's form has no D9947 row.
- **Fluoride (D1206 / D1208) and sealant (D1351) age** (user 12/23): the age Cigna's Frequency & Limitations states ("Exclude after age 13" → 13), else 99. This holds whether the code's lookup is covered or Not Covered, on both clients. The 12/18 and 12/22 rules already gave this, and the test now pins it.
  - The 12/23 exports state "Exclude after age 18" for Topical Fluoride. The extension takes that from Cigna's API (`ageSummary`) and does not add a default, so 18 is filled.
- **Already filled as the tracker asks** (no change; checked on the 12/23 exports):
  - Yearly Max: 99999 when none or unlimited.
  - Deductibles and met amounts.
  - Prep/Seat: blank when D2740 is Not Covered.
  - Ortho Maximum / Used, and Ortho Maximum Covered (Lifetime).
  - D1110 / D4910 History.
  - Covered codes with no age: 99. On Star these are D1206 / D1208 / D1351. On Jefferson they are also D1354, D2991, D4341, D6010 and D8090.
  - Ortho age "None": Dependent 99 and Subscriber 99, never NAL.
- **Subscriber Age Limit? with a numbered ortho age** (Star, appt 441252: "Do not update Subscriber age limit 0 when Ortho is covered. Either update the dependent age or leave it completely blank"):
  - Star now leaves Subscriber blank. Dependent still gets the age (19), and Is D8090 … covered? stays No.
  - This replaces Star's 12/18 Subscriber 0 and matches Jefferson, which already left it blank.
  - Code: `star_dental/carriers/cigna/prefill.py` `form_only`.

- **Jefferson specialities from their codes** (appt 433150, UAT and Prod, 12/23: "fill each and every field in the specialities ... from the specific codes"). The ENDODONTICS, PERIODONTICS, ORAL SURGERY and ORTHODONTICS tabs:
  - **Filled again** (they were blanked by Jefferson's Cigna BPO list of 12/18): Is Endodontic Treatment / Periodontic Treatment / Oral Surgery a Covered Benefit? (Yes when any of the tab's codes is covered above 0%, No when every stated one is Not Covered); the D8040, D8080 and D8090 Yes/No (from their own %); D4381's History on the Arestin row (dates, else NH).
  - **New readings** (`jefferson/carriers/cigna/prefill.py` `_specialties_1223`, as Jefferson's Toolkit reads them):
    - If Yes Covered as Major?: the perio surgery codes' one % (D4240-D4267) at the Major % (D2740) → Yes, at the Basic % (D2160) → No; Basic = Major, codes at different %, or none stated → blank.
    - Adult Ortho Coverage: D8090 Not Covered → No; covered with no ortho age ceiling (or no ortho age row) → Yes; covered for dependents only (an age, e.g. 19) → No; D8090 not looked up → blank.
  - **Now scraped:** D6190, D7310, D8220 and D8680 are rows of Jefferson's live form (`FORM_ONLY_SPEC`) that the extension never looked up, so they stayed blank. They are added to Jefferson's list in `Extension/client_codes.js`, and `tools/build_client_codes.py` now also reads each client's `FORM_ONLY_SPEC`. Only Jefferson's list was changed by hand: regenerating the whole file would also change eight other clients whose lists had drifted before this change (Eastern and Riccobene would lose codes), which is left for their owners. The extension must be reloaded (or a new version published) for the crawl to search the four codes.
  - **Still blank, by design:** Medical EOB required? (Cigna doesn't state it); the ortho Waiting Period and Full time student rows (12/18 BPO list); the cells Jefferson's live form doesn't have (D8040 Frequency / History, the D4341 / D4342 Yes/No, 12/11 fill report).
- **Is this for Bruxism Only? blank on Jefferson Cigna** (user 12/23, UAT and Prod). Replaces the 12/22 "always Yes". Nothing is sent, whatever D9944 says; the question is also on the BPO blank list (`jefferson/carriers/cigna/prefill.py`). Star keeps its own rule (always Yes).
  - **Emptied even when the form already holds a value** (user 12/23: "should always be blank"). The panel never overwrites a value it didn't write, so a "Yes" left from an earlier fill or a default stayed. The Jefferson prefill now has a `clear` list (`[{question, value: "", clear: true, form_labels, …}]`), filled by a carrier's `clear_on_form(values)` hook; Cigna lists Bruxism Only. The panel (`clearOne` in `Extension/content_sabrina.js`) sets a dropdown back to its "--Select--" line and a text box to "", on "new" and "existing" fills and on every SPECIALITIES tab. The field is then neither listed under Details nor as "Still blank"; the summary line says "emptied Is this for Bruxism Only?". A question in `clear` is never also sent with a value.
- **D8090 Age always blank, every client and carrier** (user 12/23, UAT and Prod: "for all appts, leave it blank"). The Age cell of "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit?" is never sent: Jefferson sent 99 there ("covered, no age stated: 99"), and a 99 already on a form stayed. `sabrina/always_blank.py` drops it from every prefill (`main.py` `_build_prefill`, both endpoints) and lists it under `clear`, so the panel also empties a value already on the form. D8090's % and Yes/No are unchanged. Other codes keep their 99 rule.
  - **Blank even when its Yes/No is filled** (user 12/23). The panel empties the cell after the row's other cells are set, again on each SPECIALITIES tab, and twice more once the form has settled (`clearAgain`, every copy of the row on the page), in case Sabrina refills it.
- **Jefferson SPECIALITIES rows filled in full, every carrier and patient** (user 12/23, appt 433150, UAT and Prod). The Excel lists only a % for the speciality codes, so their other cells stayed blank. `SPECIALTY_CODES` in `jefferson/prefill.py`:
  - **ENDODONTICS** D3310 D3320 D3330 D3332 D3346 D3347, **PERIODONTICS** D4240 D4249 D4260 D4261 D4263 D4264 D4266 D4267, **ORAL SURGERY** D7140 D7210 D7220 D7230 D7240 D7250 D7310 D7510 D7953 D7960: %, Frequency (as the carrier reads it: "No Frequency", "1X60Months", NC), History (date, else NH) and Yes/No (Yes above 0%, No at 0 / Not Covered).
  - **ORTHODONTICS** D8040 D8080 D8090 D8220 D8680: % and Yes/No (their rows have no Frequency / History; D8090 Age is always blank).
  - A cell a form doesn't have is skipped by the panel without a "not on this form" line. A code whose lookup failed on the portal (appt 433150, 12/23: D7960 "Benefit lookup failed") has no frequency to fill. D7310 / D8220 / D8680 / D6190 need a scrape made after the extension reload (client_codes).
- **Sabrina panel: "not on this form" no longer shown** (user 12/23, every client and carrier). A value the server sends for a cell the open form doesn't have is neither listed under Details nor counted in the summary line ("N not on this form"); before, only DD NJ hid them (PR #97). The log still records them. Code: `Extension/content_sabrina.js` `showDetails` and the fill summary. Needs the extension reloaded / a new version.

# Sabrina Fill Form: Star Dental, BPO tracker of 12/24

- **Jefferson Cigna: fluoride and sealant keep the stated age** (user 12/24, later the same day: "this is only for Star Cigna, not for Jefferson … for Jefferson Cigna it should remain same, like sealant 13 and fluoride 18"). "Exclude after age 18" → 18, 13 → 13. The N + 1 of earlier that day (D1206 / D1208 → 19, D1351 → 14) is undone. Code: `jefferson/carriers/cigna/prefill.py` `bpo_blanks` (the `_NEXT_AGE_CODES` block removed).

- **Yearly Max 99999 when not available, Jefferson and Star Cigna** (appt 441252: "If Yearly Maximum is not available or unlimited, need to update 99999"). 99999 whenever no amount is stated: no maximum on the website, "Unlimited" / "No Maximum", N/A, and now also an export with no maximum data at all (left blank before). A stated amount is kept; a stated $0.00 stays 0.
- **Prep / Seat blank when Major is not covered, Jefferson and Star Cigna** (appt 441252). Blank when D2740 is Not Covered (NC / 0%, since 12/22), and now also when D2740 wasn't looked up and Cigna's coinsurance table has the member paying 100% of Major Restorative. D2740's own answer wins over the class. Star: "Are major paid at prep or seat date?" (`star_dental/prefill.py` `_cigna_major_class_not_covered`); Jefferson: "Are Major Services Paid on Prep?" / "-or- Seat?" (`bpo_blanks`).

- **Yes/No fields with no requirement left blank, Jefferson and Star Cigna** (appt 457849: "How come values are updated for these fields? Is there a requirement provided? or else leave them blank").
  - **Jefferson Cigna, blank:** Is Endodontic / Periodontic Treatment / Oral Surgery a Covered Benefit?, If Yes Covered as Major?, Adult Ortho Coverage (and the Subscriber Age Limit? row's Yes/No), Is D8080 / Is D8090 … a covered benefit?, D8040 Limited ortho, D4910 "Perio Maintenance – must be at least 90 days after SRP" (filled since 12/22), and the D4266 / D4267 "be done on the same day as extractions" and D7953 "Are Bonegraft covered on teeth 1,16,17,32" Yes/No. Code: `jefferson/carriers/cigna/prefill.py` `_BLANK_QUESTIONS` / `_BLANK_CELLS`; `_specialties_1223` removed.
  - **Jefferson, every carrier:** the speciality code rows' Yes/No (filled from each code's % on 12/23) is no longer sent. On those rows it is a question of its own (same day as extractions, bone graft teeth), not "is the code covered". Their %, Frequency and History are still filled. (`SPECIALTY_CODES` in `jefferson/prefill.py`.)
  - **Star Cigna, blank:** Is D8090 … a covered benefit? (was Yes / No from the ortho age, 12/18). Star's form has none of the other fields, and Star never sent them.
  - Still answered (not in the list, each from an earlier request): Is Orthodontics a Covered Benefit?, the D1354 / D2991 / D4921 / D9932–D9935 / D0140 Yes/No (Cigna fill report 12/11), and Jefferson's other carriers' D4910 Yes/No (DD MO fill report 12/14). Their D8040 / D8080 / D8090 Yes/No: blank since the next bullet.

- **Jefferson, every carrier, every patient: the 457849 Yes/No fields always blank** (user 12/24, UAT and Prod: "for each and every application ID / patients … should not take any yes / no values, it should remain blank only"). Is Endodontic Treatment / Is Periodontic Treatment / Is Oral Surgery a Covered Benefit?, If Yes Covered as Major?, D4266 be done on the same day as extractions, Are Bonegraft covered on teeth 1,16,17,32 (D7953), Adult Ortho Coverage, and the Yes/No of D4266, D7953, D8040, Is D8080 and Is D8090 … a covered benefit?. Before, only Cigna left them blank: Delta MO / Toolkit / MetLife / Delta Dental answered Adult Ortho Coverage and If Yes Covered as Major?, and the engine answered the rest from the codes' % for every carrier. They are dropped after every carrier's own hooks, and sent in `clear` so the panel empties a value the form already holds (the panel never overwrites a value it didn't write). The codes' %, Frequency and History are still filled. Not in the list, still answered: Is Orthodontics a Covered Benefit?, D4267 same day (Cigna: blank), the Subscriber Age Limit? row, D4910. Code: `jefferson/prefill.py` `ALWAYS_BLANK_QUESTIONS` / `ALWAYS_BLANK_CELLS` / `_always_blank`.
- **Jefferson Cigna, every patient: D7960 Percentage always blank** (user 12/24: "D7960 percentage in Jefferson should be blank, for every patient, every application"; then: "this change should be done for Cigna Jefferson"). Never sent with a value, and the panel empties a value the form already holds. D7960's Frequency and History are kept. Jefferson's other carriers still fill it. Code: `jefferson/carriers/cigna/prefill.py` `_BLANK_CELLS` and `clear_on_form`.

- **Star Cigna: sealant and fluoride "Exclude after age N" → N + 1** (Prod appt 547573: "Topical Sealant Application — Exclude after age 13" → 14; user 12/24: also fluoride D1206 / D1208, "Exclude after age 18" → 19, "Exclude after age 15" → 16). D1351, D1206 and D1208, Star Cigna only (the carrier is checked; no other carrier words it so). Plain numbers, ranges and "up to age N" keep their number; no stated age still gives 99 (12/23). Jefferson Cigna keeps the stated number. Earlier the same day fluoride kept 18 (D1351 only); replaced by this. Code: `sabrina/star_dental/prefill.py` `_NEXT_AGE_KEYS` / `_age_limit(next_age=)` / `_form_value(carrier=)`.

# Sabrina Fill Form: DD INS fixed-dollar plans, every client [12/23]

User 12/23: fix it for every client (found on Affinity's 12/23 DD INS fill report, fixed there in 382630c). Some DD INS plans pay "fixed dollar amounts per dental procedure ... listed in the table of allowance" (Plan Provisions, Basis of Payment). The website then prints a dollar allowance as each code's benefit level ("$0.00" when it doesn't print the amount). It was read as 0%, so every code went Not Covered: Percentage 0, Frequency NC (the 12/09 0% rule), Age Limit 0, class percentages 0.

- **Now, on such a plan:** a dollar level reads blank (it states no percentage), so the frequency is read from the code's limitation and the age from its age limit, as on any covered code. A code the website marks Not Covered / N/A still reads 0. Percentage plans are untouched: the reading needs both the Basis of Payment sentence and a dollar level.
- **Clients:** Smile, Star, Jefferson, Riccobene, Eastern, Marquee, Pearl Street, Willis, Chord, Dentologie and Park Dental (each client's `carriers/delta_dental/portal.py`, `_fixed_dollar_plan`); Affinity already had it.
- **"... a Covered Benefit?" questions** (Jefferson, Riccobene, Pearl Street: `COVERED_BENEFIT_QUESTIONS`): a No read from the question's other codes alone (the Not Covered / N/A ones) is dropped when any of its codes has a dollar allowance on the website (`_fixed_dollar_covered`). Affinity drops every coverage No on these plans (382630c).
- **DCA** is unchanged: its audit shows the dollar level as it is and never turned it into 0%.
- **Stored scrapes:** 333 DD INS scrapes, every client, master against this change. No new errors. The same 8 fixed-dollar fills change on each of the 11 clients; Affinity is unchanged. Examples: code and class percentages 0 → blank, Frequency NC → the stated one (2X1Year, 1X5Years, 1X24Months, ...), D1206 / D1208 / D1351 Age 0 → 19 / 14. Jefferson / Pearl Street Endo, Perio, Oral Surgery, posterior composites and crowns covered No → blank on 7 fills, Riccobene ortho covered No → blank on 1.
- **Tests:** `tests/test_ddins_fixed_dollar_1223.py` (synthetic; all twelve clients).

# Star Toolkit Fill Form: SRP Quads blank, D2610 "Optional" is Pre-D [12/23]

User 12/23. Fill Form only, Star's Toolkit only; the audit is unchanged. Code: `star_dental/carriers/delta_toolkit/prefill.py` `_tracker_rows`. Tests: `tests/test_tracker_1217_followup.py` (synthetic).

- **SRP Quads per day?:** always left blank, also where the website states a same-day count ("two quadrants per day" filled 2). DD NJ's stated count is still filled.
- **D2610 "Optional":** Percentage and Frequency are both Pre-D, always. Before, a % inherited from a covered sibling (50%) or a stated frequency was kept. A D2610 with its own % or Not Covered is unchanged.

# DD Toolkit, every client: "no age limitation" is Age Limit 99 (D1351, D1510) [12/23]

Reviewer 12/23 (Smile): "Missed to update age limit for D1351 & D1510 - left blank"; user: apply to all clients. Fill Form only; the audit is unchanged. Code: `sabrina/toolkit_no_age.py`, called by each client's `carriers/delta_toolkit/prefill.py` (`_NO_AGE_STATED_ROWS`). Tests: `tests/test_toolkit_no_age_limit_1223.py` (synthetic, all 13 clients).

- **Rule:** a covered sealant or space maintainer whose own limitation says "no age limitation(s)" (or "no age or time limitations", "no age, frequency, or time limitations") fills Age Limit 99. A stated age is kept, Not Covered keeps each client's own rule, and a limitation that says nothing about age stays blank.
- **Cells, as each form has them:** D1351 on every client (Chord: the 1st and 2nd molar rows, CDQ0771 / CDQ0772). D1510 on Smile, Dentologie, Marquee and Pearl Street; Chord's D1516. The other forms have no space maintainer age.

# Smile Toolkit: Yearly Max Used under no annual maximum [12/23]

Reviewer 12/23: "Left blank for annual max used amount, missed to update age limit for D1351". Smile's Toolkit only. Tests: `tests/test_smile_toolkit_1223_review.py` (synthetic).

- **Yearly Max Used** (`smile_partners/carriers/delta_toolkit/portal.py` `_portal_yearly_max_paid`, so the **audit's Paid to Date changes too**): the Toolkit writes "no annual maximum" as 99,999,999.99 and still states the used and remaining amounts, so the used amount is filled (145) beside Yearly Max 99999. It was left blank.
- **D1351 Age Limit:** 99 for "no age limitation"; on every client, see the section above.

# Sabrina Fill Form: Star Aetna, ortho age rows from D8080 [12/23]

Mad 12/23. Fill Form only, Star and Aetna only; the audit is unchanged.

- **Dependent Age Limit?** is the Maximum Age on Aetna's D8080 row, in the picked network. It was the plan's non-orthodontic dependent age ("CHLD TO 26").
- **Subscriber Age Limit?** is 99 when D8080's age is 99. Any other age leaves it blank.
- D8080 Not Covered, without an age, or not on the page: both blank.
- Code: `star_dental/carriers/aetna/prefill.py` `_ortho_age_rows`. Test: `tests/test_star_aetna_ortho_age_1223.py` (synthetic).

# Smile DD INS: a frequency the website hides is "Frequency not available" [12/24]

Web Extension Tracker, Apps 404754, 401553, 405125 (D1510 filled 1XLifetime / 1X5Years, D1351 filled 1X24Months). Smile's Fill Form only; the audit and the other clients are unchanged. Tests: `tests/test_smile_ddins_website_frequency_1224.py`, `tests/js/ddins_website_shows_1224.test.js` (synthetic).

- **Cause:** since 12/23 a code the patient cannot use shows "This procedure is covered only for: Dependents Only." (or "ages under 16.") in place of its limitation. The extension reads the plan's own data, which still has the limitation.
- **Rule, from QA's saved answers on the three plans (superseded later on 12/24 for D1206, D1208, D1351, D1510 and D1516, now blank on every client: see "DD INS, every client: no Frequency"):** such a code keeps its frequency only where the website's Download summary PDF prints it (D1206, D1208, D1351 "once per tooth within a 24 month period"). Not on the summary (D1510), or "Limitations apply" there (D1351 with two limitations): "Frequency not available". Percentage, Age Limit and History are unchanged; Not Covered stays NC. Code: `smile_partners/carriers/delta_dental/prefill.py` `_hidden_frequencies`.
- **Extension 1.106** exports both per code, from the page's own data: `not_applicable_reason` (`benefits/benefits-usage`) and `summary_limitation` (listed when `iVRSuppressionIndicator` is false; "Limitations apply" when several limitations bind the network).
- **Older extension:** only D1510 is corrected, from the patient's age against the code's age limit. D1351 needs 1.106.

# Smile Toolkit: Family Met Amount beside a 3 x individual family deductible [12/24]

Web Extension Tracker, App 397792 (Currently Eligible): Family Met Amount filled 0 instead of 25. Smile's Toolkit only (`smile_partners/portals/delta_toolkit.py`), read in the portal reading, so **the audit's family Paid to Date changes too**. Test: `tests/test_smile_toolkit_family_met_1224.py` (synthetic).

- **Rule:** where the website lists only an individual deductible (family $0 / $0) and the family one is three times it, the family amount met is the individual's ($25 of $25 -> family 75, met 25), as on Smile's DD INS and DD RI. A family deductible the website states keeps its own amount met, $0 included.

# Park Place Dental (ClientID 27): yes/no rows from what the website states; unstated ortho amounts 0; grouped rows when the codes agree; Toolkit implants 1X5Years [12/24]

User 12/24, from the 12/24 Park Place fill-report zip (Aetna, Cigna, DD NJ, Toolkit, UCCI). The user chose, for every Park Place carrier:
- the Covered-column (C) rows fill "from what the website states", as Willis / Affinity (12/23) and Pearl Street (12/22). This reverses Madhu's 12/21 blank rule **for Park Place**;
- unstated ortho amounts are 0, as on Smile;
- rows naming several codes fill when the codes the website gives agree, as Chord (12/23);
- the Toolkit implants frequency comes from the website's implants line (**Park Place only**).

DD RI also gets the family deductible as 3 × individual, with a $0 deductible reading Met? Yes. A row the website doesn't state stays blank. This is Fill Form only; the audit reads none of these rows.

Code:
- `sabrina/park_dental/prefill.py`: `WEBSITE_QUESTIONS`, `_RANGE_ROWS`, `_range_cells`, `_website_answers`, `ZERO_IS_MET_CARRIERS`.
- Each carrier's own reading: `sabrina/park_dental/carriers/<carrier>/prefill.py` (`_website_questions_1223`), ported from Willis 127e11d.

Tests: `tests/test_park_zip_1224.py` (synthetic). Madhu's `tests/test_park_place_1221.py` blank-rule checks are updated.

- **Ortho amounts:** ORTHO MAXIMUM $ / ORTHO USED / ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT that the website doesn't give → 0, on every carrier. This is Willis's port, including Cigna's "4,7" class record read as the ortho maximum. A stated amount is kept.
  - **DD NJ:** the All Networks dialog lists covered classes only. When the Eligible Benefits table says "Orthodontics … Not A Covered Benefit", a blank ortho maximum / used now reads 0 (`_ortho_not_covered_benefit`). A maximum the website does state, such as "$1,500.00 max" on 2 stored scrapes, is kept.
  - Guardian is as Smile (blank).
- **Rows naming several codes** ("D7310,D7311,D7320,D7321", "D7953/D6104", "D7961/D7962"; percentage only):
  - filled when every listed code the website gives has the same %, with Not Covered read as 0;
  - a code the website doesn't give is passed over;
  - codes that differ leave the row blank.
  - Each code is read by its own `rng_<code>` spec row. The code's own cell is never sent.
- **Ortho Coverage %:** the D8080 % cell.
- **D1351 Sealants · History:** a new row in the FORM_ONLY_SPEC (the Excel's Park Dental tab has no History tick on D1351, so the audit is unchanged). It takes the carrier's history reading: NH where the website gives no date (Cigna, DD NJ, Toolkit, UCCI and the Smile-rule carriers), or the website's dates.
- **Crowns Pay On:** the paid-on date the website gives. Seat / Completion / delivery → "Seat", Prep → "Prep" (the breakdown's values). This covers DD RI, DD NJ ("paid upon Completion Date"), MetLife and Toolkit ("seat/delivery date").
- **D2391 Composite Fillings downgraded to Amalgam:**
  - first, the carrier's posterior-composite reading;
  - else D2391's downgrade / alternate-benefit wording → Yes;
  - D2391 listed with a % and no such wording → No.
  - Cigna keeps its existing rule: the alternate-benefit phrase on a covered code → Yes.
- **D4346 / D4355 Share Freq, D4910 Shares frequency with Prophy?, D9110 share freq with other exams:** read from the codes' limitations, either naming each other or sharing one group limit:
  - D4346 against D1110 / D1120 / D4910;
  - D4355 against D1110 / D1120 / D4346 / D4910;
  - D4910 against D1110 / D1120;
  - D9110 against D0120 / D0140 / D0150.
  - Sources: Aetna's shared-frequency column (D4910 only against D1110; both covered and neither lists the other → No, as Aetna's shared reading does), DD NJ "Similar Procedures", the DD INS / Toolkit / UCCI wording, DD RI's benefit lines (same line → Yes, separate → No), and MetLife's Cleanings provision.
  - Toolkit D4910 is also Yes when its history equals D1110's.
- **Ortho Payment Timing:** the website's stated timing, only when D8080 is covered.
- **Toolkit D6057 / D6058 frequency:** read from the website's "Implants and/or the restorations are payable once per tooth per five-year period" line → 1X5Years (or 1X7Years etc. as stated). Before, this was Smile's 12/03 "Frequency not available"; Smile and every other client keep that rule. The reading is in `portals/delta_toolkit.py`, so Park Place's Toolkit audit (D6058 is in its spec) reads it too. Willis's D5130 / D6740 phrases came with the port; they have no effect here, since neither code is on Park Place's form or spec.
- **DD NJ plan year:** no stated benefit period and every frequency "Per Calendar Year" → Calendar, January (as Willis).
- **FAMILY DEDUCTIBLE:$ (DD RI):** 3 × the individual deductible when the website lists only an individual one, as Smile's DD RI. A $0 individual or family deductible reads Met? Yes on DD RI (`ZERO_IS_MET_CARRIERS`), as Willis / Affinity.
- **Kept, though the fill reports disagree:**
  - form values the panel keeps (UCCI D9110 %, D1351 age, NAL/99);
  - the D0210 / D0330 shared-history date (Toolkit; Smile / Star fill NH);
  - Not Covered age limits stay blank (DD NJ D1208 / D1351 / ortho age "Not Covered"; age 0 only on Smile-rule carriers).
- **Left blank:**
  - ORTHO MAXIMUM COVERED: the BPO breakdown shows "0", the engine offers Lifetime / Yearly, and the input type is unconfirmed;
  - COB where unstated;
  - SRP Quads;
  - D5510 (not in the portals' code lists);
  - share rows where no limit is stated (Toolkit);
  - Aetna's plan year, yearly maximum, histories and ages (not in the Aetna export).
- **Form input names:** only Missing Tooth and Preventative in Yearly Max are known on Park Place's form. The other rows go out under their label without spaces, for the panel's label search: CrownsPayOn, D2391CompositeFillingsdowngradedtoAmalgam, D4346GingivalTherapy-ShareFreq?, D4355DebridementShareFreq, D4910SharesfrequencywithProphy?, D9110sharefreqwith/otherexams?, OrthoPaymentTiming, plus the grouped rows and OrthoCoverage by Madhu's row names. Ortho Payment Timing option values other than "Quarterly" are unconfirmed: Monthly, Yearly, Semi Yearly, One Time.
- **Stored scrapes** (2,680, Park Place engine, master vs this change):
  - No new errors: Guardian 13 on both.
  - Fills changed: Cigna 1,155, Aetna 386, DD INS 367, MetLife 358, Toolkit 208, UCCI 60, DD NJ 55, DD MO 49, DD RI 27, Guardian 2.
  - Ortho deductible / met blank → 0: Cigna 1,097, Aetna 383, DD INS 340, Toolkit 203.
  - Ortho Coverage % cells on almost every scrape. D1351 history (mostly NH) on every carrier.
  - Toolkit D6058 "Frequency not available" → 1X5Years ×133, 1X7Years ×19, 1X8Years ×6, 1X10Years ×2.
  - DD RI family deductible on 14 (150 ×7, 0 ×7), with Met? (No 7, Yes 7).
  - DD NJ ortho maximum 0 on 28 (blank before) and Calendar / January on 6.

# Dentologie (ClientID 18): the 12/24 fill reports — yes/no rows from the website, ortho amounts 0, grouped rows when the codes agree, Toolkit implants 1X5Years [12/24]

User 12/24, on the 8-carrier Dentologie zip (Aetna, Cigna, DD INS, DD MO, DD NJ, DD RI, Toolkit, UCCI): (1) the yes/no (C) rows and Covered cells fill from what each carrier's website states, as Pearl Street / Willis / Affinity since 12/22-23, reversing Madhu's 12/21 blank rule for Dentologie; a row the website doesn't state stays blank; (2) unstated ortho amounts are 0 like Smile (Marquee cbb1272, as ported to Affinity / Willis); (3) the grouped row "PAs - D0220 and D0230" fills when the codes the website gives agree, else blank (Chord's 12/23 rule); (4) Toolkit D6057 / D6058 read the website's implants line ("Implants and/or the restorations are payable once per tooth per five-year period" → 1X5Years), not Smile's 12/03 "Frequency not available" — Dentologie only. Also DD RI: a $0 deductible reads Met? Yes (as Willis / Affinity; Dentologie's form has no family deductible inputs, so the 3 x individual family amount never reaches it). Affinity's 12/23 carrier readings were ported as is (Dentologie's carrier files were Affinity's pre-12/23 copies). Fill Form only, except the DD RI family deductible, which the audit reads too. Code: `sabrina/dentologie/prefill.py` (`_website_answers`, `_prep_or_seat`, `_downgrade_answer`, `_shares_answer`, `pre_molars_covered`, `subscriber_age_cell`, `plan_age_cells`), each carrier's `_fill_report_1223` in `sabrina/dentologie/carriers/<carrier>/prefill.py`, `portals/delta_toolkit.py` (D5120 / D6250 / D6057 / D6058 phrases). Tests: `tests/test_dentologie_zip_1224.py` (synthetic); Madhu's `tests/test_dentologie_1221.py` blank checks updated to this rule.

- **Ortho amounts:** LIFETIME MAXIMUM $, ORTHO USED, ORTHODONTICS DED AMOUNT $ and ORTHO DED MET AMOUNT the website doesn't give fill 0 on every carrier, as Smile's readers do (DD INS: 0 when ortho is stated Not Covered or the only lifetime maximum is another class's; a DD INS export with no ortho row at all stays blank, as on Smile). DD RI via Affinity's DD RI prefill: also NC frequency on NOT COVERED codes, 0% on LOOKUP UNAVAILABLE codes whose frequency reads NC (e.g. D3220).
- **Yes/No rows (engine, every carrier):**
  - Are major paid at prep or seat date? (BOT-CDQ-001): the paid-on date → Prep / Seat ("Completion" / "Delivery" → Seat); MetLife: blank when Major is not covered (Smile's 12/08 rule).
  - IS ORTHO A COVERED BENEFIT? (benefitsInfo.orthoMaximumCovered) Yes / No only: an ortho code above 0% or an ortho maximum above $0 → Yes, every stated ortho code Not Covered / 0 → No.
  - Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit? (D8090 row): D8090's %.
  - PAs - D0220 and D0230 (D0230 row): % and Yes / No when D0220 and D0230, as the website gives them, agree; a code it doesn't give is ignored; if they differ, blank.
  - D2391-D2394 downgraded to D2140-D2161? (CDQ1804-CDQ1807): the code's %; Yes / No from the posterior-composite reading, else the code's own downgrade wording.
  - Is D2740 Downgraded? and to what code?: the posterior-crown reading, else D2740's / D2752's downgrade wording (Amount cell not filled).
  - D4910 Combined with D1110? (CDQ1814): D4910's %; Yes / No from a carrier's own sharing answer, else D4910's and D1110's limitations naming each other.
  - D0210 / D4381 / D4910 covered benefit? cells: each code's %.
  - Pre-Molars Covered? (BOT-CDQ-017): D1351's limitation ("first and second permanent molars only" → No).
  - Is Endodontic / Periodontic Treatment / Oral Surgery a Covered Benefit? (tab questions): from D3220/D3320/D3330, D4260/D4266/D4277/D4341, D7140/D7210/D7220/D7241. On a DD INS fixed-dollar plan a No read only from Not Covered codes beside dollar allowances is dropped.
  - Missing Tooth as before (Madhu 12/21).
- **Carrier readings (Affinity's 12/23, ported):** DD INS INS PLAN NAME (primary_patient.plan), Student / Dependent ages from the provisions, Subscriber Age NAL for adult ortho with no age limit; DD MO INS PLAN NAME (plan_name as printed), Student age, Subscriber Age from ortho_age; DD NJ Student / Dependent ages, Subscriber Age (one ortho age, none → NAL), Xray_Bitewings from the Bitewing X-Rays class when D0274 reads "0x … Alternate benefit applies"; DD RI Sealants (Pre-Molars) from the Sealants line, Dependent age, Subscriber Age NAL from the scraper's 99 with ortho paid; Toolkit INS PLAN NAME (product), PRE-AUTH REQUIRED? ("not required, but recommended" → Suggested), Prep / Seat, Student / Dependent / Subscriber ages, composites No from "Composite resin … on a posterior tooth is not covered", Partials (D5120) from the dentures line and Bridges (D6250) from the bridgework line; UCCI INS PLAN NAME = the group (UCCI prints no plan name), D4910 sharing, D1351, Subscriber Age; Aetna / Cigna downgrade and sharing rows from their own fields; MetLife as Affinity.
- **New form rows:** PAs - D0220 and D0230 (D0230: % + Yes/No), CDQ1804-CDQ1807 (% + Yes/No), CDQ1814 (% + Yes/No), D8090 (Yes/No), the Yes/No cells of D0210 / D4381 / D4910. Fields: INS PLAN NAME, PRE-AUTH REQUIRED?, IS ORTHO A COVERED BENEFIT?. Questions: BOT-CDQ-001 (Prep / Seat), BOT-CDQ-017 (Pre-Molars), Is D2740 Downgraded?, the three Covered Benefit tab questions. Input names not known on Dentologie's form (the D2740 question, the tab questions) go out with their label patterns for the panel's label search; the first real fill report shows whether any fails to land. CDQ1808 and BOT-CDQ-014/019-022 stay off the map (unknown).
- **Kept against a report (team rules):** kept form values; NH on Smile-rule carriers only (Aetna D1351 / D1208 / D9310 History stay blank); D0210 / D0330 shared frequency and history; DD NJ Not Covered codes' age stays blank (not a Smile-rule carrier; report: "Not Covered"); DD INS ORTHODONTICS DED AMOUNT 0 when the plan's general deductible merely lists Orthodontics among its treatment types (team rule 11-04: only a deductible standing for orthodontics is the ortho deductible; report: 50 / 50); DD MO / Toolkit Dependent Age Limit? 0 and Coverage 0 when the ortho codes are Not Covered / unlisted (Smile's rule); UCCI past-age D8090 blank.
- **Left blank (not stated / not decided):** D2391-D2394 downgrade Yes/No where the carrier gives no downgrade wording (Aetna on this export; DD MO fills No since 12/28); D4910 Combined with D1110 Yes/No on DD MO / Toolkit (website doesn't say); INS PLAN NAME on DD NJ ("PPO Plus Premier" is the network; Affinity's 12/23 decision; report asks for it), DD RI, MetLife, Aetna, Cigna; Is D2740 Downgraded · Amount; Medical EOB, bruxism, SRP Quads (no decision; Smile's 4 not used), PRE-AUTHORIZE OVER $, $/%.
- **DD RI Kensington Hatcher (12/23 export):** every code lookup reads NOT COVERED while the benefit table pays the classes — a scraper failure. Not derived from the benefit table; the code-based answers (Endo / Perio / Oral Surgery No, D0230 0 / No, composites 0 / No) follow the failed lookups until the patient is re-scraped.
- **Stored scrapes** (2,681, Dentologie engine, master bbe71bc vs this change): no new errors (13 before and after). Blanks filled: yes/no questions on 2,654 fills, Covered / downgrade / sharing cells 2,649, grouped / downgrade % 2,641, IS ORTHO A COVERED BENEFIT? 2,646, ortho amounts 0 on 2,177, INS PLAN NAME 668, plan / subscriber ages 670, PRE-AUTH REQUIRED? 208 (Toolkit), DD RI Met? Yes 7. Values that change: Toolkit D5120 "Frequency not available" → the dentures line on 173 fills (1X5Years 148, 1X7Years 18, 1X8Years 5, 1X10Years 2), D6057 / D6058 → the implants line on 164 / 162 (1X5Years 133), D6250 → the bridgework line on 21; DD NJ D0274 0X1Year → 1X1Year on 2. No other client changes.

# DD INS, every client: no Frequency for D1206, D1208, D1351, D1510, D1516 [12/24]

User 12/24: the Delta Dental INS website shows no frequency for these codes, so their Frequency is left blank on every client's Fill Form, for every patient. Code: `sabrina/always_blank.py`, applied by `main.py` `_build_prefill` (both endpoints). Test: `tests/test_ddins_blank_frequency_1224.py` (synthetic).

- **Unchanged:** their Percentage, Age Limit, History and yes/no cells, every other code, the other carriers (DD MO, NJ, RI, Toolkit) and the audit. A Not Covered code keeps Frequency NC.
- **A frequency the form already holds stays:** the cells are not sent, and not listed under `clear`.
- It replaces Smile's 12/24 "Frequency not available" for D1510 / D1351 on DD INS.

# Sabrina Fill Form: DD RI exports whose code lookups all failed, every client [12/24]

User 12/24 ("add the guard for every client"), from Dentologie's 12/24 DD RI fill report (Kensington Hatcher). Some DD RI scrapes come back with every code lookup NOT COVERED or LOOKUP UNAVAILABLE (none COVERED), while the same export's benefit table pays (100% / 60% / 50%). The lookups failed for that member; the plan is not "nothing covered". Six stored scrapes (7626-7644, 12/23-24) have it; the other 22 stored DD RI scrapes have dozens of covered codes.

- **Before:** every code filled 0% / NC / age 0, the class percentages 0, and "... a Covered Benefit?" / ortho covered answered No.
- **Now:** when the export has no COVERED lookup and a benefit-table line pays above 0%, the fill reads the export without its code lookups. Code rows and the answers built from them stay blank. Plan fields (maximums, deductibles, dates, ages) and benefit-table readings still fill, so some cells improve: NC → the benefit line's frequency (D0210 1X60Months), age 0 → the line's age, Prep / Seat from the plan, Star's class % from the benefit table. The panel shows "Left for you: DD RI code rows: the website's code lookups failed for this member ... Scrape DD RI again, then Fill." (`left_for_user`; no extension change). The result also carries `ddri_lookups_failed: true`.
- **Not triggered:** any COVERED lookup; a benefit table that pays nothing (a genuinely not-covered plan); other carriers.
- **Clients:** all 15 (Smile, Star, Jefferson, Riccobene, Eastern, Marquee, Pearl Street, Willis, Affinity, Chord, Dentologie, Park Dental, Henritze, Plum, Beacon): a wrapper at the end of each client's `prefill.py` (`_ddri_failed_holder`, `_without_ddri_lookups`, `DDRI_LOOKUPS_FAILED`). The export may be top level or inside `portal_data`; it is never changed in place.
- **Fill Form only:** the client audits and DCA FORMAT D read the export as it is (the scraper still must not derive values).
- **Stored scrapes:** the 28 DD RI scrapes on every client, master against this change: no new errors; only the 6 failed scrapes change, on every client.
- **Test:** `tests/test_ddri_failed_lookups_1224.py` (synthetic; 120 checks, 60 fail on master).

# Smile's DD INS, DD MO and Toolkit rules on the other clients, second round [12/28]

User 12/28, from a list of what Smile's three Delta prefills do that the others didn't. Smile is unchanged, and so are the other carriers. Shared code: `sabrina/smile_delta_rules.py` (waiting rows, missing tooth, D4910); the rest is in each client's own reader. Test: `tests/test_smile_rules_port_1228.py` (synthetic).

- **DD INS, the 1 / 2 markers** (audit too; the 12 clients besides Smile, Star and Jefferson): Deductible Applies to Preventive reads D1110's card (D0120's when the export has no D1110), Diagnostic reads D0120's card (was D0220's). Preventive in Yearly Max reads D1110's marker 2 first: marker → No, none → Yes. Only with a yearly maximum.
- **DD INS, Waiting Periods** (Fill Form; all 14): Endo, Ortho, Perio and O.S rows beside Basic and Major.
- **DD INS, family met** (audit too; Star): a family deductible worked out as 3 x individual has the individual's met amount. The other clients already did this.
- **Toolkit, Missing Tooth** (Fill Form; all but Marquee, whose yes/no rows stay blank): No when the website leaves the clause unstated and every denture, implant and pontic code is Not Covered or 0%. The audit still reads it as not stated.
- **Toolkit, family met** (audit too; all but Dentologie, which has no such field): as on DD INS.
- **Toolkit, history** (audit too; the 12): a routine row whose Eligible column reads Yes is NH, even where it lists dates.
- **Toolkit, D4910 Frequency** (Fill Form; the 10 other forms that have the cell): Pearl Street's 12/16 rule, not Smile's. D1110's frequency only where D4910 states none, is covered, and both codes list the same service dates.
- **Toolkit, Yearly Max Used** (audit too; all 14): filled on a plan with no annual maximum when the website states what was used.
- **Toolkit, "General including Orthodontic"** (audit too; Star): is the general deductible. The other clients already did this.
- **DD MO, composites downgraded** (audit too; the 12): D2391 covered → Yes with "covered as amalgam", else No; D2391 not covered while D2160 is → Yes. Star already had it, and Jefferson's Fill Form its own No. Not ported: "any D2740 limitation → crowns downgraded".
- **Ortho amounts not stated are 0** (audit too): deductible, met, maximum and used on DD INS, DD MO and the Toolkit for Riccobene, Pearl Street, Henritze, Plum and Beacon; the DD MO maximum and used for Star and Jefferson. A DD INS deductible that merely lists Orthodontics gives 0 too, as Smile's (Riccobene left it blank). Star's DD INS ortho deductible stays blank when unstated; an out-of-network-only amount gives 0 for PPO/Premier instead of carrying the out-of-network amount over. Star's DD MO SHARED rule stays.
- **Not chosen, unchanged:** DD INS full service history (Marquee and Pearl Street have it since 12/29), SRP Quads defaults, Seat default, DD MO payer ID and address, D6057 / D6058.
- **Saved scrapes** (34 DD INS, 23 DD MO, 29 Toolkit, 35 of other carriers; master against this change): no new errors, Smile and the other carriers identical. Per client at most: ortho amounts blank → 0 on 33 / 19 / 25, D4910 on 8 Toolkit, composites on 6 DD MO, waiting rows on 4 DD INS, D0210 / D0330 history NH on 4 Toolkit, Star's DD INS family met on 3, Missing Tooth on 2, Diagnostic, Yearly Max Used and Star's general deductible on 1 each.

# Affinity (ClientID 7) and Riccobene (ClientID 17): the 12/28 "coverage less than 80" reports [12/28]

**Affinity, every carrier: the ortho tab's "Dependent Age Limit?" (CDQD774) goes out by its name only.**
- **Why:** its row label "Dependent Age Limit?*" matched GENERAL BREAKDOWN's "Dependent Age Limit" row (BOT-CDQ-005), because the panel drops the "?". It is sent first, so its NAL landed in the General Breakdown cell, and the plan's own age (26) was then "kept as entered" (DD RI Emma Suneby, DD MO Caroline Ho). The ortho cell stayed blank.
- **Now:** CDQD774 has no `form_labels`. It fills where its name is on the page (the ortho tab) or stays blank. BOT-CDQ-005 keeps its label and gets the plan's age. Values are unchanged.
- No other client sends this pair.

**Affinity DD MO: the crown / bridge downgrade rows.**
- "Is D2752/D2740 is downgraded for posterior teeth?" and "Is D6752/6740 and D6242/D6245 is downgraded to posterior teeth?" (Covered column) read **No** when every one of the row's codes the website lists has a % above 0 and no `other_limitations` wording.
- Any wording on any of them, no code listed, no %, or a code the plan doesn't cover (0%) → blank (the BPO reads it). This is Smile's DD MO reading without its "any D2740 limitation → Yes", which Ronith's 12/28 port also left out.
- **Why:** DD MO has no downgrade field, so the engine's reading never answered. DD MO prints a downgrade in `other_limitations` when there is one (D2391 "Covered as amalgam on molars." on 22 of 44 stored scrapes). It has never printed anything on these codes.
- In Affinity's `carriers/delta_mo/prefill.py` (`_downgrade_rows_1228`); other carriers and clients are unchanged.

**Riccobene: the 12/28 form.**
- **"Calender/Fiscal":** a Calendar plan also sends `option_fallback` "Calender". The Cigna report's dropdown had no "Calendar" option, while UCCI's "Fiscal" landed. The value itself is unchanged.
- **"IS IT A PPO/INDEMNITY/HMO PLAN?":** Plan Type is also looked for by that label (`field_labels`, after "PLAN TYPE"). The DD INS / DD NJ reports had it blank while the server sent PPO.
- **Open:** all four Riccobene fills say SPECIALITIES "title not found on the page; no tabs found on this form", and the plan amounts were read-only. The page is not the breakdown form the panel knows. Needs the page itself (saved HTML or its section titles + input names) before anything else changes. "HMO PLAN CODE" is new, and nothing reads it.

**Stored scrapes (2,082, master against this change):** no new errors.
- Affinity: CDQD774 loses its label on every carrier (values unchanged); both downgrade rows read No on 43 of 44 DD MO scrapes (the 44th lists none of the codes).
- Riccobene: only the two hints are added; values are unchanged.

**Tests:** `tests/test_affinity_1228.py` (12 fail on master), `tests/test_riccobene_1228.py` (2 fail on master); `tests/test_affinity_1216.py` exempts CDQD774 from "every cell carries a label".

# Smile DD MO: D4341's History takes D4342's dates [12/28]

Source: Web Extension Tracker, Smile DDMO row 14 (a currently eligible patient with SRP in all four quadrants, all filed as D4342). User decision 12/28, Smile only. Tests: `tests/test_smile_ddmo_1228_srp_history.py`.

- **Rule:** D4341's History is its own dates plus D4342's, newest first, one way (`_MO_HISTORY_FROM` in `sabrina/smile_partners/portals/delta_mo.py`). The form has one SRP row, D4341, and the team records those visits there. It was the 11/10 team rule; the 12/02 Sharing Histories sheet had dropped it.
- **Audit and Fill Form** both follow it. NH still means nothing inside D4341's frequency window. The fill used to put NH over the team's dates on "Fill as Existing plan".
- **Star, Jefferson and the other clients** keep D4341's own dates only.

# Sabrina panel: a grid cell's or question's visible input is filled, every client [12/29]

- **Why:** Park Place's 12/29 Cigna and Aetna fills were 48.6% and 47.3%, down from 78.5% and 72.7% on 12/24. Every grid cell and question the server sent was logged "filled" (Cigna: 101 filled + 10 not accepted = all 111 sent), yet the rows on screen stayed blank. The server's output for those cells was the same as on 12/24, and the panel had not changed for them. The panel took the first input on the page whose name ends in `_<code>_<column>` (or `_<question>_covered`), and Park Place's form now has a copy of those inputs the BPO does not see.
- **Now:** among the inputs ending in that name, the first visible one is filled; the first one only when none is visible. The order of names is kept (the code before its aliases), and the panel's own inputs are never picked (`firstByEnding` in `Extension/content_sabrina.js`, between `<first-by-ending>` markers).
- **Unchanged:** a page with one input per cell (every other client's fill so far), plain fields (found by their full name), label lookups (visible cells only already), row copies across tabs (Jefferson).
- **Needs an extension build.** The page itself was not seen: if the next Park Place fill is still blank, the saved page is needed.
- **Test:** `tests/js/sabrina_visible_cell_1229.test.js` (`node --test tests/js`).

# Marquee (ClientID 12) and Pearl Street (ClientID 16): the Smile and Star DD INS, DD MO and Toolkit rules they lacked [12/29]

User 12/29, before both clients go to production. The other clients are unchanged. Shared code: `sabrina/smile_delta_rules.py` (`every_service_date`, `adult_ortho_no_age_limit`); the rest is in each client's own reader. Test: `tests/test_marquee_pearl_1229.py` (synthetic).

- **DD INS, History** (Fill Form): every service date on the website, newest first, whether or not it still counts against the code's frequency (Smile's 12/23 rule; replaces 12/28's "not chosen" for these two). NH only where the website has no date. The audit keeps its window.
- **DD INS, Subscriber Age Limit** (Fill Form): NAL where D8090 is covered and its age limits read "None" (Star's 12/17 reading). An age limit, or D8090 Not Covered: blank.
- **DD INS, ortho deductible** (audit too): one listed for other networks only is 0 for the searched network (Star's 12/29 rule).
- **DD MO, Subscriber Age Limit** (Fill Form): NAL where the plan has ortho and the member details read "No age limit.". "Dependents through age 18.": blank.
- **DD MO, D4341's History** (audit too): takes D4342's dates, one way (Smile's 12/28 rule, until now Smile only).
- **Pearl Street's four SRP quadrant rows:** left blank, no longer NH, where the two History rules above give D4341 a date. The website doesn't say which quadrant.
- **Toolkit, Frequency** (audit too), read from the website's own sentence instead of "Frequency not available": the bridgework sentence for Marquee's D6240 and Pearl Street's D6250; the cast restorations sentence for Pearl Street's D2642 and D2751; the dentures sentence for Marquee's D5120 (Pearl Street's since 12/16). D6057 / D6058 keep Smile's 12/03 rule.
- **Saved scrapes** (33 DD INS, 26 DD MO, 43 Toolkit; master against this change): no errors, Smile and Star identical, and both clients' DD INS History now equals Smile's on every shared code. Every change is a blank, an NH or a "Frequency not available" replaced by what the website states, more dates, or a quadrant NH left blank.

# Smile Partners (ClientID 26): Fill Form rows D0367, D4212 and D7953 [12/30]

User 12/30: the three codes were added to Smile's Fill Form. Every carrier Smile fills. Tests: `tests/test_smile_new_rows_1230.py`, `tests/js/smile_new_rows_1230.test.js`.

- **Fill:** % and Frequency, each from its own code only; no other code stands in (`FORM_ONLY_SPEC` in `sabrina/smile_partners/prefill.py`). Not Covered fills 0 and NC, as on the other rows. A scrape made before this change has no D4212, and may lack the other two: the row stays blank. The audit does not read these rows.
- **Not filled:** Age Limit and History on these rows. The live form was not seen.
- **Scrape (extension 1.109):** the three codes are on Smile's list (`tools/client_pdf_codes.json`, `client_codes.js`); D4212 is new to the Aetna, Cigna and Toolkit lists. Guardian searches D0367 and D4212 in its CDT code box, for every client, as D5899. The other payers take the client's list as it is.
- **Panel:** D0367 no longer marks a form as Star's (`FORM_ROWS`, `content_sabrina.js`): with it on Smile's form, a page naming no client would not have been recognized as Smile's.

# Sabrina Fill Form: Jefferson, "Fill as Existing plan" keeps the plan's benefits [12/30]

User 12/30 (Jefferson Sabrina, Prod; a Cigna patient's plan picked on Sabrina and filled as existing; then "this is for jefferson sabrina prod"): "already filled plan benefits (C-questions) are overwritten to blank. Do not disturb existing benefits."

- **The `clear` items are for a new plan only.** The server's list of fields to empty whatever they hold (Jefferson Cigna's Bruxism Only and D7960 %, D8090 Age on every form, the speciality / ortho Yes/No left blank) was also applied on "Fill as Existing plan", so the plan's saved answers were emptied. An existing plan now keeps them; a new plan is still emptied as before.
- **IN OR OON is not set from the scrape on an existing plan.** It is one of the plan's fields, and changing it makes Sabrina reset the benefits after it. The server still uses the portal's network for the visit fields.
- **Jefferson's form only** (ClientID 11, every carrier). Other clients' existing plans as before.
- Unchanged: "Fill as Existing plan" fills visit fields only, and a plan amount only where the form has it blank (12/09).
- Code: `Extension/content_sabrina.js` `<existing-plan-keeps>` (`keepsExistingPlan`, `clearItemsFor`, `setsNetworkFromScrape`); extension 1.110. Test: `tests/js/sabrina_existing_plan_keeps_1230.test.js`.

# Pearl Street Dental Partners (ClientID 16), Cigna: Age Limit 99 for a covered code; SRP quadrant History blank [12/30]

- **Age Limit 99 when a covered code states no age** (user 12/30: "Did not update age of D2991, D2930. If age is not available for a covered code, update 99"). Every code row with an Age Limit cell: D1206, D1208, D1351, D1510, D2751, D2930/D2931, D2991, D9230. Covered = the row's Percentage above 0. A stated age is kept ("Exclude after age 13" → 13); a Not Covered row and a code not looked up stay blank. Cigna only. Code: `pearl_street/prefill.py` `_covered_ages_99`.
- **D4341 Perio Scaling LL / LR / UL / UR History blank** (user 12/30: "Do not update NH in history. This field should be blank"). The four rows (Sabrina039-042) are not sent on Cigna; D4341's own History is still NH / its dates. Other carriers keep NH (12/16 fill reports). Code: `pearl_street/prefill.py` (`_srp_quadrants` skipped for Cigna).
- **ORTHODONTICS DED AMOUNT $ / ORTHO DED MET AMOUNT** (user 12/30: "Need to update from website, if not available on web update 0"). An ortho-only deductible record on the website (class 4) fills its amount / met; none listed, or no deductible data at all, fills 0 (was blank). Code: `pearl_street/carriers/cigna/rules.py` `_cigna_ortho_deductible`.
- **PRE-AUTHORIZE OVER $** (user 12/30: "Update the value available on website"): the website's predetermination amount (`notes.predetermination_amount`, e.g. 200), plan level. None stated: blank. Code: `pearl_street/carriers/cigna/prefill.py` `form_only`.
- **Family Deductible** (user 12/30: "whatever we see on website. No Individual Dedx3 logic applicable. If family deductible is not available then update 0"): the website's family deductible; no family deductible listed → 0. The individual fallbacks (3 x individual, or the individual amount on an INDIVIDUAL account) are gone. Family Met Amount is unchanged (the individual met when no family card). Code: `pearl_street/portals/cigna.py`.
- Note: D2930 / D2931 are only looked up by a scrape made for Pearl Street (the 12/30 export was scraped with the extension set to Jefferson, so D2930 was not on it).
- Test: `tests/test_pearl_cigna_1230.py` (synthetic).

# Pearl Street Dental Partners (ClientID 16), DD Toolkit: tracker rows of App 337852 [12/30]

From Pearl Street's Web Extension Tracker, DD Toolkit tab; the user approved these six on 12/30. Pearl Street's Toolkit only. Test: `tests/test_pearl_toolkit_1230.py` (synthetic).

- **Defaults, whatever the website states:** TIMELY FILING LIMIT 12 Months / 1 Year, PRE-AUTHORIZE OVER:$ 250, $/% Suggested (`insuranceDetails.orthoAmountFlag` on the form). Code: `carriers/delta_toolkit/prefill.py` `_DEFAULTS_1230`.
- **Is this for Bruxism Only?:** D9944 and D9945 both not covered → No, both covered → Yes. One covered and the other not, or a code not looked up: blank (the tracker doesn't say; not decided). Code: `_tracker_1230`.
- **D0274 Frequency is the patient's age band's** ("once in any period of 12 consecutive months age 17 and under and once in any period of 24 consecutive months for age 18 and over": 1X12Months at 17, 1X24Months at 18), age on the export date. This replaces the higher-age-band rule (11/11) for this code; age unknown keeps the higher band. Audit too. Code: `portals/delta_toolkit.py` `_PATIENT_BAND_CODES`.
- **Downgrade questions blank:** Are D2620 / D2630 / D2642 / D2643 Downgraded? (answer, Frequency and %) and Are crowns ( D2740 ) downgraded ? are not sent, reversing 12/22's "fill what the website states" for these five. The Crown D2740 row keeps its Frequency and %. Code: `BLANK_ROWS`, `BLANK_QUESTIONS`.
- **Not changed, waiting for the reviewer:** "Freq not Available or No Frequency" (11 rows; the fill sends Frequency not available), D0277's frequency, D1354.

# Pearl Street Dental Partners (ClientID 16), Cigna: fill report of 12/31

- **Are Major Services Paid on Prep? / -or- Seat?** ("It is default seat when Major (D2740) services are covered. Leave it blank when Major (D2740) services are not covered"): D2740 covered → Prep No, Seat Yes; D2740 Not Covered or not looked up → both blank.
- **If Yes Covered as Major?** and **Is D8670 Comprehensive orthodontic treatment of the adult dentition a covered benefit?**: blank whatever the website states (`BLANK_QUESTIONS`).
- **Are D2620 / D2630 / D2642 / D2643 Downgraded?**: the Yes/No (C-question) cell blank (`BLANK_CELLS`, a new engine hook that blanks one cell of a row); Frequency and Percentage still fill from the website. They fill only when the scrape looked the codes up: the extension must be set to Pearl Street when scraping (only Pearl Street's code list has D2620 / D2630 / D2643).
- **Are Composite Fillings Covered on Posterior Teeth?** ("not a downgrade question but covered one"): D2391 with an alternate benefit → No; without one → Yes; D2391 Not Covered → No; not looked up → blank.
- **Subscriber / Dependent Age Limit?** ("Whenever Ortho age is None, update 99 for both"): the Ortho Age Limitation "None" → 99 on both rows (was NAL on Dependent, blank on Subscriber). A stated ortho age is kept.
- **FAMILY PREVENTATIVE? / FAMILY DIAGNOSTIC?** ("Fields should be default No whenever there is no family deductible"): no family deductible on the website → No / No (was: the individual answers copied). A family deductible still answers from its own classes (class 1 → Yes).
- Code: `pearl_street/carriers/cigna/prefill.py` (`_fill_report_1231`, `BLANK_QUESTIONS`, `BLANK_CELLS`), `pearl_street/prefill.py` (`BLANK_CELLS`). Tests: `tests/test_pearl_cigna_1231.py`.
