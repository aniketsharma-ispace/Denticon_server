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
- **Alternate benefit composite:** No only if “posterior composite resin restorations are covered services”, otherwise Yes.
- **Missing tooth clause:** Yes only if the “payment will be made to replace a tooth missing prior to the effective date” sentence is present.
- **OON benefits:** stated only if the notes say “non-participating” and “may be responsible for more than the percentage indicated”.
  - **[11/09, Star]** Also stated when the plan's network list (`networks.offered_by_plan`) names a non-participating network (“MN Non-NPF Non Par Dentist”, Lisa Rawlinson, whose notes carry no such sentence; from 11/18 also “Non-PPO Dentist”, Robert McDonald).
- **Deductible applies:** it is No when the deductible is 0 or the description exempts the category (“does not apply to…” or “except…”).
- **Ortho:**
  - Not covered if the % is “Not covered” or 0.
  - Payment timing is blanked when ortho isn’t covered.
  - Max type is “Lifetime” if isLifetime.
  - The age cap comes from the sentence “orthodontic age limit … covered for age N”. Otherwise it takes the highest positive cap for the “ppo dentist” network, then ortho_age_limit_under.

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
- **Preventative Included in Yearly Max [11/10, team rule, Mahesh]:** the member record's MAXAdvantage option as it reads: Yes is Yes, No is No. This replaced the 11/02 rule (paid-claims evidence first, otherwise the option inverted).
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

- **D4910 History = D1110's date** whenever the plan combines the frequency limitation for cleanings and periodontal maintenance, whatever combined limit it states, "The combined limit is 0" included. Both codes get every date either carries: D1110 11/19/26 and D4910 "—" fill D4910 11/19/2026. Before, a limit of 0 filled D4910 NH, which on an existing plan overwrote the date already on the form. The audit still shares them only when the limit is above 0 (team rule, 11/20).
- **"We cannot currently provide coverage information on the details shared."** leaves the code blank, so the panel lists it to check. It has only ever been seen on D5899. A stated "*NOT COVERED" is still 0 / NC. The audit still reads the message as Not Covered (team rule, 11/10).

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
- **Waiting period:** the Waiting Periods tab is recorded even when it has already ended (user decision). Each row's begin–end dates give the period in months (12/01/2025–08/31/2026 = 9 Months); Basic (D2160, else D2391) and Major (D2740) get a row when that code is listed. Any row sets "Is there a waiting period" to Yes.
- **Coordination of Benefits (all carriers' prefill):** the portal wording is mapped to the dropdown: non-dup → Non-Duplicate, carve-out → Carve-Out Clause, maintenance of benefits / MOB → Maintenance of Benefits, allowable → Upto the Allowable, traditional → Traditional, standard or "always considered the primary plan" → Standard. Anything else stays blank.
- **Not Covered Add codes (Delta INS only):** ~~D8090, D5995, D6057, D6058, D9310 not covered keep Frequency NC with a **blank** Percentage, not 0.~~ **Superseded 12/03:** Percentage 0, as every other code (see the last section). Main-grid codes (D4381, D5899, D9230, D9243) keep 0.
- **Star (ported 12/02):** Star's DD INS fill now reads the Waiting Periods tab the same way (`star_dental/carriers/delta_dental/prefill.py`, `waiting_periods`). It used to answer "Is there a waiting period" No with no rows on plans with a Basic or Major waiting period (David Vogt: Basic 6 Months; Morgan Averitte: Major 12 Months). Plan Type, Calendar/Fiscal Year and Coordination of Benefits were already on Star. **Not ported (user decision 12/02):** the blank Percentage for not-covered Add codes. Star keeps 0%, which its "Is D8090 … a covered benefit?" row reads as No.
- **Star, "Is D8090 … a covered benefit?" (12/02, Tracie Domino):** the Yes/No beside D8090's Percentage now follows that %, as on Star's Toolkit and DD MO (12/01): above 0% Yes, 0% / Not Covered No. Star's DD INS fill used to leave it blank.

# Delta Dental of Missouri: provider network picked before the crawl [11/27]

- **Extension 1.67:** `content_DD_MO.js` asks PPO / Premier / Non-participating in a pop-up on the portal page before every crawl (the same pop-up as DD Toolkit and DD INS) and exports that network's figures only. The export records `network_choice` (`ppo` | `premier` | `oon`) and `selected_network` (Toolkit's names: PPO Dentist, Premier Dentist, Nonparticipating Dentist). Each listed code carries `benefit_pct` and `deductible_applies` instead of `ppo_pct` / `premier_pct` / `oon_pct`, and `maximum_and_deductible` holds the picked network's accumulators (Premier and out-of-network maximums can be lower than PPO's). `networks_paying` lists the networks the plan pays any sheet code above 0% under, with no figures.
- **Prefill (Smile Partners):** `carriers/delta_mo/prefill.py` sets IN OR OON from the scrape (PPO / Premier → In, Non-participating → Out); a form set to the other network is refused, as for Toolkit and DD INS. The `prefill_export` hook recasts a single-network export into the columns the audit's readers take, so a Premier export fills the Premier percentages. OON Benefits for a PPO or Premier export comes from `networks_paying`. Older three-column exports fill as before.
- **Audit reads both shapes (user decision, 11/27, before shipping extension 1.69):** `portals/delta_mo.py` reads `benefit_pct` / `deductible_applies` on a 1.67+ export and the three columns on an older one (older exports audit exactly as before). The identity gate refuses a 1.67+ export of another network than the sheet records (Premier fee schedule → Premier, In Network Out / UCR → Non-participating, otherwise PPO) and says which network to re-export, as for DD Toolkit. OON Benefits for a PPO or Premier export comes from `networks_paying`, as in the prefill.
- **Open (11/27): maximums on a Premier or out-of-network sheet.** The 11/10 rule (Evan Hopf) reads the PPO maximums and deductibles for an out-of-network sheet, on the basis that every network states the same figures. A 1.67+ export holds the picked network's, which can differ (one plan: PPO $2,000, Premier and out-of-network $1,500), and an out-of-network export no longer states the PPO figures. The audit compares the picked network's; a sheet recording PPO's on such a plan is flagged.

# Delta Dental of Missouri: a family's only dependent [11/30]

- **The crawl takes the dependent named under the radios:** a family with one dependent gets no dependent dropdown on Member Benefits; the portal prints the name under the Subscriber / Dependent radios instead. The crawl used to fall back to the member the page loaded last. The portal loads the subscriber after the dependent, so a dependent's crawl saved the subscriber's benefits and the Fill Form refused it as another patient (Smile, a Child crawled as the Self subscriber). With Dependent picked and no dropdown, the first visible name after the radios is taken. The portal must still return that name for the member crawled, otherwise nothing is saved.
- **Prefill (Smile Partners), from the member details (11/30):** these Fill Form cells were blank although the export states them:
  - **Relation to Insured:** `member_details.relationship`. Self → Self, Spouse or domestic partner → Spouse, Child / Dependent → Dependent. **12/03:** Child / Son / Daughter → Child, Dependent → Dependent, Life Partner → Spouse (see the last section).
  - **Plan Type:** PPO when `program_type` says PPO ("Delta Dental (PPO)"). Any other program is left to the user.
  - **Calendar/Fiscal:** `benefit_cycle` "Calendar Year …" → Calendar; any other year → Fiscal.
  - **Ortho Maximum Covered:** Lifetime for an orthodontic lifetime maximum, Yearly for a yearly one, blank without one.
  - **Ortho Payment Timing:** `ortho_pay_cycle`, mapped to Monthly / Quarterly / Semi Yearly / Yearly / One Time, and only when `has_ortho` is Yes.

# Sabrina Fill Form: frequency not stated → "Frequency not available" (Toolkit 12/01, DD MO 12/02)

Fill Form only; the audit's comparison rules above are unchanged. Smile and Star alike.

- **DD Toolkit [12/01, AI Automation QA 1]:** a covered code whose frequency the Toolkit doesn't state fills the form's "Frequency not available" option instead of "No Frequency" (`carriers/delta_toolkit/prefill.py`, `form_frequency`). A code the Toolkit says has no limit still fills "No Frequency". Smile also fills "When Is First Perio Maintenance Allowed After SRP ?" with "Not available in website" by default.
- **DD MO [12/02, reverted 12/03]:** ~~a code the coverage table lists (covered) with a blank Frequency cell fills "Frequency not available" instead of "No Frequency"~~ It fills "No Frequency" again since 12/03 (see the last section) (`carriers/delta_mo/prefill.py`, `form_frequency`). A code the table doesn't list stays NC; a stated frequency fills as before.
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
- **Cells the NJ spec doesn't read** (`FORM_ONLY_SPEC`): Preventive / Basic / Major % from D0120 / D2160 / D2740; D4381 percentage and frequency; D4260 frequency; D1510 Age Limit (0 when it is not covered); Ortho Coverage Age Limit from the ortho age reader ("Age limit: None" → 99).
- **`form_only`:**
  - **Relation to Insured:** Self when the patient is the subscriber. A dependent can be a spouse or a child, which the portal doesn't say, so it is left to the user (the panel still sets Self when the form's names and DOB match).
  - **Plan Type:** PPO when the plan type says PPO ("PPO Plus Premier"); HMO for DeltaCare / DHMO; any other plan type is left blank.
  - **Calendar/Fiscal:** the service year. Jan 1 – Dec 31 is Calendar; any other year is Fiscal ("May 1, 2026 through Apr 30, 2027").
  - **Ortho Maximum Covered and "Are Major Services Paid on Prep or Seat date?":** the audit's own readings, which NJ's spec keeps under keys the shared form map doesn't know.
- **Not filled:** waiting-period rows. NJ's Eligible Benefits table labels its rows "Unknown", and no real export with a wait has been seen, so there is no Basic / Major mapping yet. "Is there a waiting period" is still answered, and the panel lists the details when it is Yes. The downgrade questions, which the NJ audit doesn't state either. Ortho Payment Timing (not on the portal).
- **Star Dental** has no DD NJ folder; a Star form refuses an NJ scrape, as before.

# Sabrina Fill Form: MetLife plan with no annual maximum → Yearly Max 99999 (Smile Partners) [12/02]

User decision, 12/02. Fill Form only (`carriers/metlife/prefill.py`, `form_only`); the audit is unchanged.

- **When:** the export has no Annual maximum amount (the scraper writes N/A when the page shows no Annual card), while another card on the Maximums & Deductibles tab states an amount (a deductible, or the orthodontic Lifetime card). The tab had loaded, so the plan has no annual maximum. Scrapes 546 and 676 (one member, 12/01 and 12/02: deductible $50, ortho $3,000) now fill Yearly Max 99999.
- **Not when every card is N/A:** that's the tab read before it loaded (fixed in extension 1.76, 11/30), and three such patients had a maximum when crawled again. Yearly Max stays blank, as before, and the panel lists it. The scraper's "0.0" stand-in for a missing Lifetime card doesn't count as a card read.
- **Paid to Date** is left as the portal states it (nothing is read for a plan with no maximum). Every other stored MetLife scrape fills exactly as before.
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
  - **[12/04, Smile only]** D1120 joins D1110 / D4910 (three ways), D1206 ↔ D1208 share, and D0272 → D0274. See the 12/04 section.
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
- **DD MO, "No Frequency" again (rows 29, 35, 36; Smile and Star):** a listed code with a blank Frequency cell fills "No Frequency", as before 12/02. The 12/02 "Frequency not available" was meant for the Toolkit only (Jayarama, Teams 12/03; the insurance representative confirmed No Frequency). The `form_frequency` hook is gone from both DD MO folders.
- **DD MO, Relation to Insured (rows 30, 32, 34):** Child / Son / Daughter → **Child**, Dependent → Dependent, Life Partner → Spouse (was blank). Star already sent Child; it now also maps Life Partner. The panel (extension 1.82) falls back to "Dependent" on a form with no "Child" option.
- **DD INS (rows 38–40; Smile):**
  - **Relation to Insured:** primary_patient's "Member type": Subscriber → Self, Spouse → Spouse, Dependent / Child → Dependent.
  - **Ortho not covered:** Ortho Maximum $ and Used Amount fill 0 when the audit read none.
  - **Ortho Maximum Covered:** Lifetime when a maximum listing Orthodontics is a "Lifetime …" one above $0 (Yearly for any other), only when ortho is covered.
  - **Ortho Payment Timing:** from the "Orthodontic Payment" provision's wording (monthly / quarterly / semi-annual / annual / lump sum). Wording that names no schedule ("the remaining orthodontic benefit will be paid within 12 months") is left to the user. Only when ortho is covered.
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
  - The 12/02 pairs D0120 ↔ D0150 and D0210 ↔ D0330 are unchanged. Star DD MO keeps the 12/02 sheet's three pairs only.
- **Preventative Included in Yearly Max (rows 29, 35, 36: appts 359527, 352876, 352252): not changed.** It stays the member's Max advantage flag as it reads (11/10 rule, Mahesh): Max advantage No is No, Yes is Yes (user 12/04, keep as-is). The three rows remain open as reviewer findings against that rule.
- Relation (rows 30, 32, 34) and "No Frequency" (rows 29, 35, 36) were fixed in 1.82.

# DD Toolkit 12/04 (Smile Partners): AI Extension Findings 12/03, rows 18 and 19

Source: Sanath's "AI Extension Findings.xlsx" (12/03); exports of Apps 353020 and 350005 (user, 12/04). Tests: `tests/test_toolkit_1204_review.py` (synthetic), local `tests/test_ai_findings_1204_local.py`.

- **General deductible named "General including Orthodontic" (App 353020)** (`smile_partners/portals/delta_toolkit.py` `_general_deductible_row`): a Deductible row whose category starts with "General" is the plan's deductible. An exact "General" wins. Before, only "General" was read, so this plan's $50 / $100 deductible was left blank, and with no deductible text Deductible Applies to Preventive / Diagnostic filled Yes. Its "does not apply to oral exams, preventive services … X-rays" now gives No for both. An Orthodontic-only deductible row is not the general one.
- **D4910 and "additional periodontal prophylaxes" (Apps 353020, 352990)**: “Prophylaxes (cleanings) are payable twice per calendar year. Four additional periodontal prophylaxes are payable per calendar year.” no longer gives D4910 the additional count (4X1Year). D4910 has no frequency of its own from that sentence and inherits D1110's 2X1Year (reviewer: “Need to capture frequency for D4910 is 2X1 Year only”). A sentence that states periodontal maintenance's own limit is still read.
- **Missing Tooth Clause when no tooth replacement is covered (reviewer 12/04, Rakesh Arora)** (`_missing_tooth_answer`): the clause comes from the "payment will be made to replace a tooth that has been missing prior to the effective date" sentence: present → No, absent → Yes. The website prints that sentence only for a plan that covers replacing teeth. Where the export lists any of the replacement codes (dentures D5110–D5140, partials D5211–D5214 / D5225 / D5226 / D5282 / D5283, implant D6010, pontics D6240 / D6245) and every one is Not Covered or 0%, the clause is **not stated**: the audit row is not comparable and the Fill Form leaves it blank (it used to say Yes against the sheet's No). With no replacement code in the export, or one covered, the rule is unchanged.
- **Smile only (user 12/04).** Star's DD Toolkit keeps the exact "General" deductible match and reads the additional-periodontal count for D4910.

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
