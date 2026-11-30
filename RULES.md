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
  - D6056/57/58 match “implants and/or the restorations”. **[11/25]** Smile now does the same (user: D6057/D6058 are 1X5Years).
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

- **“Frequency Not Available” / “Not Available”:** equal only if both sides say it. There is no “No Frequency” alias.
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
  - **Radiograph history** (Star since 10/23, **[NEW]** for Smile): FMX and Pano share history when a sentence mentions both full mouth and panorex/panoramic. A blank D0330 takes D0210’s date (and the reverse); a code with its own date keeps it. Bitewings (D0272/D0274) are not shared.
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

# Delta Dental of Missouri comparator rules (Smile Partners only) [10/30]

The rules live in `sabrina/smile_partners/portals/delta_mo.py` (reading the export of providers.deltadentalmo.com, made by the extension’s `content_DD_MO.js`) and `sabrina/smile_partners/carriers/delta_mo/` (the audit, begun as a copy of `delta_dental/`; this portal’s own rules are in its `rules.py`). Star Dental has no Delta Dental of Missouri folder, so it refuses these exports.

- **Recognized by** `carrier: "DELTA_MO"` (or a source naming Delta Dental of Missouri) and a `coverage_levels` list. The plan’s own insurer is the carrier name (a “Delta Dental South Carolina” plan is served by this portal too); the carrier row compares the Delta Dental brand.
- **Network:** each coverage row states PPO, Premier and out-of-network percentages. An Out sheet reads the out-of-network ones, an in-network sheet whose fee schedule names Premier (not Premier Lite) reads Premier, anything else PPO. **[11/10, team rule]** The export holds the PPO accumulators only; an Out sheet reads them too (the portal's Out of Network column states the same figures, and the team reads them: Evan Hopf). This replaced the 11/02 rule that left an Out sheet's maximums and deductibles not on portal.
- **Not covered:** a requested code with `listed: false` is missing from the plan’s coverage table, which lists every procedure the plan pays for. It reads Not Covered, frequency NC, and its age is 0 where the sheet states one. A code absent from `coverage_levels` altogether (exports made before the code was requested) is not stated. **[11/10]** Exception: orthodontic codes left out for a member of a plan whose member record reads Ortho coverage: Yes (an adult past the ortho age, Anna Hayes) keep the plan's ortho age; **[11/11, user decision]** their percentage is 0%, as for any code the table leaves out (Gaye Stewart-Tooson, Tammy Swank: 0 matches; Anna Hayes: 50% is a mismatch).
- **Frequency:** “N per Calendar/Benefit/Plan Year” is NX1Year, “N every K Months …” NXKMonths, “N every K Years” NXKYears, “N per Lifetime” NXLifetime, “N per Day” NX1Day. A listed code with no frequency is No Frequency. Any other wording is passed through and reads not comparable.
- **Age limit:** “0 to 18” is 0-18 (ceiling 18), “14+” is 14-99 (a floor, never “no limit”), none is 99. Orthodontic codes take the plan’s ortho age: “No age limit.” is 99, “Dependents through age 18.” is 18.
- **Date of birth:** the portal masks the year (“08/17/XXXX”). The year is the one that gives the stated age on the day the portal was read. The portal states no subscriber date of birth for a dependent; it is not on portal (the shared extraction would otherwise copy the patient’s), which the team confirms (11/10: keep it blank). **[11/11, team rule, Mahesh]** For a patient who is not the subscriber, that row is not checked (status not stated, with a note), so it no longer sits among the Fields To Review. **[11/10]** A dependent whose export lists no Self family member (Tia Hoehne) has the subscriber name not on portal rather than the patient's own.
- **History [11/10, team rule, Mahesh]:** a code's history is the dates billed under it plus those of its pair: D0120 and D0150 share, D0210 and D0330 share, D1206 and D1208 share. One way only: D1110 takes D4910's dates and D4341 takes D4342's (the sheets keep D4910 NH when the portal has prophies only). A limitation that says two codes share a limit (“also applies to D0330”, “shared with D1208”, “combined with D0150”) links them too. This replaced the 11/02 rule that nothing is shared. A sheet listing more dates than the portal still agrees where the dates overlap, and a sheet NH is held to the frequency window, as on the Delta Dental path (team confirmed 11/10: Evan's D0274 NH with only last year's date is right). (Placed in the DD Toolkit section by mistake on 11/10; moved here 11/12.)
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

# Sabrina Fill Form: Delta Dental INS prefill (DDINS QA sheet) [11/26]

- **Plan Type:** the member's plan (`primary_patient.plan`, else a family member's) naming PPO → PPO. Any other product is left to the user.
- **Calendar/Fiscal Year:** Delta INS states no plan year. Benefit limitations saying "calendar year" → Calendar; "contract / benefit / plan / policy / fiscal year" → Fiscal; both or neither → blank.
- **Waiting period:** the Waiting Periods tab is recorded even when it has already ended (user decision). Each row's begin–end dates give the period in months (12/01/2025–08/31/2026 = 9 Months); Basic (D2160, else D2391) and Major (D2740) get a row when that code is listed. Any row sets "Is there a waiting period" to Yes.
- **Coordination of Benefits (all carriers' prefill):** the portal wording is mapped to the dropdown: non-dup → Non-Duplicate, carve-out → Carve-Out Clause, maintenance of benefits / MOB → Maintenance of Benefits, allowable → Upto the Allowable, traditional → Traditional, standard or "always considered the primary plan" → Standard. Anything else stays blank.
- **Not Covered Add codes (Delta INS only):** D8090, D5995, D6057, D6058, D9310 not covered keep Frequency NC with a **blank** Percentage, not 0. Main-grid codes (D4381, D5899, D9230, D9243) keep 0.

# Delta Dental of Missouri: provider network picked before the crawl [11/27]

- **Extension 1.67:** `content_DD_MO.js` asks PPO / Premier / Non-participating in a pop-up on the portal page before every crawl (the same pop-up as DD Toolkit and DD INS) and exports that network's figures only. The export records `network_choice` (`ppo` | `premier` | `oon`) and `selected_network` (Toolkit's names: PPO Dentist, Premier Dentist, Nonparticipating Dentist). Each listed code carries `benefit_pct` and `deductible_applies` instead of `ppo_pct` / `premier_pct` / `oon_pct`, and `maximum_and_deductible` holds the picked network's accumulators (Premier and out-of-network maximums can be lower than PPO's). `networks_paying` lists the networks the plan pays any sheet code above 0% under, with no figures.
- **Prefill (Smile Partners):** `carriers/delta_mo/prefill.py` sets IN OR OON from the scrape (PPO / Premier → In, Non-participating → Out); a form set to the other network is refused, as for Toolkit and DD INS. The `prefill_export` hook recasts a single-network export into the columns the audit's readers take, so a Premier export fills the Premier percentages. OON Benefits for a PPO or Premier export comes from `networks_paying`. Older three-column exports fill as before.
- **Audit reads both shapes (user decision, 11/27, before shipping extension 1.69):** `portals/delta_mo.py` reads `benefit_pct` / `deductible_applies` on a 1.67+ export and the three columns on an older one (older exports audit exactly as before). The identity gate refuses a 1.67+ export of another network than the sheet records (Premier fee schedule → Premier, In Network Out / UCR → Non-participating, otherwise PPO) and says which network to re-export, as for DD Toolkit. OON Benefits for a PPO or Premier export comes from `networks_paying`, as in the prefill.
- **Open (11/27): maximums on a Premier or out-of-network sheet.** The 11/10 rule (Evan Hopf) reads the PPO maximums and deductibles for an out-of-network sheet, on the basis that every network states the same figures. A 1.67+ export holds the picked network's, which can differ (one plan: PPO $2,000, Premier and out-of-network $1,500), and an out-of-network export no longer states the PPO figures. The audit compares the picked network's; a sheet recording PPO's on such a plan is flagged.

# Delta Dental of Missouri: a family's only dependent [11/30]

- **The crawl takes the dependent named under the radios:** a family with one dependent gets no dependent dropdown on Member Benefits; the portal prints the name under the Subscriber / Dependent radios instead. The crawl used to fall back to the member the page loaded last. The portal loads the subscriber after the dependent, so a dependent's crawl saved the subscriber's benefits and the Fill Form refused it as another patient (Smile, a Child crawled as the Self subscriber). With Dependent picked and no dropdown, the first visible name after the radios is taken. The portal must still return that name for the member crawled, otherwise nothing is saved.
- **Prefill (Smile Partners), from the member details (11/30):** these Fill Form cells were blank although the export states them:
  - **Relation to Insured:** `member_details.relationship`. Self → Self, Spouse or domestic partner → Spouse, Child / Dependent → Dependent.
  - **Plan Type:** PPO when `program_type` says PPO ("Delta Dental (PPO)"). Any other program is left to the user.
  - **Calendar/Fiscal:** `benefit_cycle` "Calendar Year …" → Calendar; any other year → Fiscal.
  - **Ortho Maximum Covered:** Lifetime for an orthodontic lifetime maximum, Yearly for a yearly one, blank without one.
  - **Ortho Payment Timing:** `ortho_pay_cycle`, mapped to Monthly / Quarterly / Semi Yearly / Yearly / One Time, and only when `has_ortho` is Yes.
