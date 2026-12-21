// content_D_NJ.js - Delta Dental NJ (deltadentalnj.com Provider Portal) Scraper

const clean = (s) => (s || "").trim().replace(/\s+/g, ' ');
const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));
const waitUntil = async (predicate, timeoutMs, intervalMs = 25) => {
    const deadline = Date.now() + timeoutMs;
    while (Date.now() < deadline) {
        if (predicate()) return true;
        await sleep(Math.min(intervalMs, deadline - Date.now()));
    }
    return Boolean(predicate());
};
const readNjDateRange = value => {
    const dates = String(value || '').match(
        /\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2},?\s+\d{4})\b/gi
    ) || [];
    return dates.length >= 2 ? `${dates[0]} through ${dates[1]}` : '';
};
const isNjPatientSummaryReady = () => {
    const text = document.body?.innerText || '';
    const effectiveDate = /\bEffective date\s*:?\s*(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2},?\s+\d{4})/i.test(text);
    const serviceYearPosition = text.toLowerCase().indexOf('service year');
    const hasServiceYear = serviceYearPosition >= 0
        && Boolean(readNjDateRange(text.slice(serviceYearPosition, serviceYearPosition + 300)));
    const hasPlanMaximum = /\bPlan Maximum\s*:?\s*\$?\s*[\d,]+(?:\.\d{1,2})?\s+used\b/i.test(text);
    const hasPlanDeductible = /\b(?:Individual|Family) deductible\s*\(Plan Deductible\b[^:]*\)\s*:?\s*\$?\s*\d/i.test(text);
    return effectiveDate && (hasServiceYear || hasPlanMaximum || hasPlanDeductible);
};

// CDT codes — grouped into batches of 10
// Portal only allows 5 codes per search, so each batch is further split below
const BATCH_1 = ["D0120", "D0180", "D0140", "D0150", "D0274", "D0210", "D0330", "D0220", "D0364", "D0431"];
const BATCH_2 = ["D1110", "D1120", "D1206", "D1351", "D1510", "D2391", "D2740", "D2950", "D2962", "D6750"];
const BATCH_3 = ["D5110", "D9110", "D9222", "D9230", "D9243", "D9310", "D9944", "D4341", "D4355", "D4346"];
const BATCH_4 = ["D4910", "D4381", "D4260", "D4249", "D3310", "D3330", "D7140", "D7210", "D7240", "D7953"];
const BATCH_5 = ["D6010", "D6056", "D2160", "D2791", "D0603", "D3331", "D3320", "D3332", "D3346", "D3347"];
const BATCH_6 = ["D3348", "D3351", "D3353", "D3410", "D3421", "D3430", "D4240", "D4261", "D4263", "D4264"];
const BATCH_7 = ["D4266", "D4274", "D4320", "D6100", "D7250", "D7220", "D7230", "D7280", "D7283", "D7285"];
const BATCH_8 = ["D7286", "D7310", "D7311", "D7320", "D7510", "D7511", "D7951", "D7960", "D7963", "D7970"];
const BATCH_9 = ["D9223", "D9610", "D9612", "D8020", "D8050", "D8060", "D8070", "D8080", "D8090", "D4342"];
const BATCH_10 = ["D6240", "D5211", "D2954", "D2392", "D2393", "D2394", "D6740", "D6245", "D3110", "D3220"];
const BATCH_11 = ["D3240", "D4273", "D4275", "D4277", "D4321", "D6013", "D6057", "D6065", "D7241", "D7961"];
const BATCH_12 = ["D0367", "D0380", "D7251", "D6104", "D7921", "D7952", "D7956", "D0230", "D1208", "D9945"];
const BATCH_13 = ["D2140", "D2150", "D2161", "D2961", "D4267", "D5810", "D5925", "D5511", "D6058", "D0240"];
const BATCH_14 = ["D0272", "D1330", "D1354", "D1516", "D1575", "D2330", "D2335", "D2929", "D2930", "D2933"];
const BATCH_15 = ["D2934", "D2952", "D7962", "D9244", "D9247", "D9420", "D9920", "D0365", "D0366", "D0368"];
const BATCH_16 = ["D0801", "D1352", "D2331", "D3221", "D5911", "D9239", "D2991", "D3425", "D7410", "D7411"];
const BATCH_17 = ["D7450", "D7451", "D5730", "D2920", "D6106", "D9910", "D9911", "D0277", "D2751", "D2931"];
const BATCH_18 = ["D5120", "D5130", "D5140", "D5212", "D5750", "D5751", "D5225", "D5226", "D5731", "D7111"];
const BATCH_19 = ["D6061", "D0350", "D8670", "D0160", "D6110", "D6190", "D3120", "D2610", "D2642", "D2750"];
const BATCH_20 = ["D5650", "D5821", "D5912", "D9630", "D9946", "D9947", "D4921", "D8220", "D8680", "D5995"];
const BATCH_21 = ["D5899", "D2980", "D2520", "D2194", "D5940", "D9311", "D8040", "D9932", "D5510", "D7950"];
const BATCH_22 = ["D7971", "D2959", "D2620", "D5860", "D5740", "D5982", "D6194", "D7259", "D9430", "D8010"];
const BATCH_23 = ["D2332", "D9245", "D9246"];

const MAX_PER_SEARCH = 5; // portal hard limit
const NJ_NETWORK_CLASS_BY_CODE = {
    D2160: "Amalgam",
    D2391: "Amalgam",
    D2740: "Dental Crowns",
    D2950: "Dental Crowns",
    D2980: "Dental Crowns",
    D3310: "Endodontics",
    D4260: "Surgical Perio",
    D4341: "Root Plane/Scale",
    D5110: "Dentures and Partials",
    D5212: "Dentures and Partials",
    D6010: "Implants",
    D6057: "Implants",
    D6058: "Implants",
    D6750: "Fixed Partial Dentures",
    D7140: "Simple Extractions",
    D7210: "Amalgam",
    D9243: "IV Sedation",
    D9944: "Occlusal Guard",
};

console.log("Delta Dental NJ scraper initialized");

// ══════════════════════════════════════════════════════════════════════════
// STATE DETECTION — this script is shared across NJ/MA/WA/AR (and any other
// state on the same Smile/Provider Portal platform). Every hostname follows
// the same pattern: deltadental<state>.com (e.g. deltadentalma.com,
// deltadentalnj.com). Extract the 2-letter code from the CURRENT page's own
// hostname rather than hardcoding one state, so the same script produces the
// correct filename/source label on whichever site it's actually running on.
// ══════════════════════════════════════════════════════════════════════════

function getStateCode() {
    const m = window.location.hostname.match(/deltadental([a-z]{2})\.com/i);
    if (m) return m[1].toUpperCase();
    console.warn(`[DeltaDentalState] Could not detect state code from hostname "${window.location.hostname}" — falling back to "NJ".`);
    return "NJ"; // this build targets deltadentalnj.com
}

const STATE_CODE = getStateCode();
console.log(`Delta Dental scraper running on state: ${STATE_CODE}`);

// ══════════════════════════════════════════════════════════════════════════
// SECTION 1: PATIENT INFO
// ══════════════════════════════════════════════════════════════════════════

function scrapePatientInfo() {
    const info = {};
    const readSummaryValue = (labelText, requireDateRange = false) => {
        const label = labelText.toLowerCase();
        const labelElement = Array.from(document.querySelectorAll(
            'label, span, strong, b, td, th, p, div'
        )).find(el =>
            clean(el.innerText).replace(/:$/, '').toLowerCase() === label
        );

        let current = labelElement;
        for (let depth = 0; depth < 5 && current; depth++, current = current.parentElement) {
            const rowText = clean(current.innerText);
            if (rowText.length > 250) continue;
            const value = rowText.replace(
                new RegExp(`^${labelText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*:?\\s*`, 'i'),
                ''
            ).trim();
            if (value && value.length < rowText.length) {
                if (!requireDateRange) return value;
                const dateRange = readNjDateRange(value);
                if (dateRange) return dateRange;
            }
        }

        // Some portal summary rows render the label and value as adjacent
        // text without a label-only element. Fall back to the rendered page
        // text so those rows are still captured.
        const escapedLabel = labelText.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        const pageText = document.body?.innerText || '';
        if (requireDateRange) {
            const labelPosition = pageText.toLowerCase().indexOf(label);
            return labelPosition < 0
                ? ''
                : readNjDateRange(pageText.slice(labelPosition, labelPosition + 300));
        }
        const match = pageText.match(new RegExp(
            `(?:^|\\n)\\s*${escapedLabel}\\s*:?\\s*([^\\r\\n]+)`,
            'i'
        ));
        return match ? clean(match[1]) : '';
    };
    const rowLabel = (row, selector) => {
        const labelText = clean(row.querySelector(selector)?.innerText || '');
        if (labelText) return clean(labelText.split(':', 1)[0]).toLowerCase();
        const rowText = clean(row.innerText || row.textContent || '');
        return rowText.includes(':') ? clean(rowText.split(':', 1)[0]).toLowerCase() : '';
    };
    const rowValue = (row, label, valueElement) => {
        const value = clean(valueElement?.innerText || '');
        const rowText = clean(row.innerText || row.textContent || '');
        if (!label || !rowText) return value;
        const escapedLabel = label.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
        const completeValue = rowText.replace(
            new RegExp(`^${escapedLabel}\\s*:?\\s*`, 'i'),
            ''
        ).trim();
        return completeValue.length > value.length ? completeValue : (value || completeValue);
    };

    // Page title: "Benefits for [Name]"
    document.querySelectorAll('h1, h2, h3').forEach(el => {
        const m = clean(el.innerText).match(/Benefits for (.+)/i);
        if (m && !info.patient_name) info.patient_name = m[1].trim();
    });

    // ── Left panel: div[data-js="providerPatientSubscriptionDetails"] ──
    // Each row: .cpbResultsRow → .cpbDetailLabel1 (label) + .cpbDetailResult1 (value)
    const leftPanel = document.querySelector('[data-js="providerPatientSubscriptionDetails"]');
    const leftRows = [
        ...(leftPanel ? Array.from(leftPanel.querySelectorAll('.cpbResultsRow')) : []),
        ...Array.from(document.querySelectorAll('.cpbResultsRow')),
    ];
    Array.from(new Set(leftRows)).forEach(row => {
        const label = rowLabel(row, '.cpbDetailLabel1');
        const valueEl = row.querySelector('.cpbDetailResult1');
        if (!label) return;
        const value = rowValue(row, label, valueEl);

        if (label.includes('request date'))                             info.request_date = value;
        else if (label.includes('subscriber name'))                     info.subscriber_name = value;
        else if (label.includes('relationship'))                        info.relationship = value;
        else if (
            label.includes('member id') ||
            label.includes('member #') ||
            label === 'member number' ||
            label.includes('subscriber #') ||
            label === 'subscriber number'
        ) info.subscriber_number = value;
        else if (label.includes('date of birth')) {
            // Value contains date + optional "Age: 58" span
            const ageMatch = value.match(/Age:\s*(\d+)/);
            if (ageMatch) {
                info.age = ageMatch[1];
                info.date_of_birth = value.replace(/\s*Age:\s*\d+/, '').trim();
            } else {
                info.date_of_birth = value;
            }
        }
        else if (label.includes('coverage is'))                        info.coverage_status = value;
        else if (label.includes('effective date'))                      info.effective_date = value;
        else if (label.includes('eligible through'))                    info.eligible_through = value;
        else if (label.includes('coverage level'))                      info.coverage_level = value;
        else if (label.includes('payment level'))                       info.payment_level = value;
        else if (label.includes('cob coverage type'))                   info.cob_coverage_type = value;
        else if (label.includes('plan type'))                           info.plan_type = value;
        else if (label.includes('group #') || label === 'group number') info.group_number = value;
        else if (label.includes('group name'))                          info.group_name = value;
        else if (label.includes('claim submit'))                        info.claim_submit_time_limit_days = value;
    });
    info.relationship = info.relationship ||
        readSummaryValue('Relationship to Subscriber') ||
        readSummaryValue('Relationship');

    // ── Right panel: div[data-js="patientBenefitDeductibles"] ──
    // Rows: .cpbResultsRowRight3 → .cpbDetailLabel + .cpbDetailResult / .cpbDetailResultRight
    const rightPanel = document.querySelector('[data-js="patientBenefitDeductibles"]');
    const rightRows = [
        ...(rightPanel ? Array.from(rightPanel.querySelectorAll('.cpbResultsRowRight3')) : []),
        ...Array.from(document.querySelectorAll('.cpbResultsRowRight3')),
    ];
    const planDeductibleFound = {
        individual: false,
        family: false,
    };
    Array.from(new Set(rightRows)).forEach(row => {
        const label = rowLabel(row, '.cpbDetailLabel');
        const valueEl = row.querySelector('.cpbDetailResultRight, .cpbDetailResult');
        if (!label) return;
        const value = rowValue(row, label, valueEl);

        if (label.includes('benefit period') || label.includes('service year')) info.benefit_period = value;
        else if (label.includes('orthodontic maximum') || label.includes('ortho maximum')) {
            info.orthodontic_maximum = value;
        }
        else if (label.includes('annual maximum') || label.includes('plan maximum')) {
            info.individual_annual_maximum = value;
        }
        else if (label.includes('deductible') && !label.includes('unique deductible')) {
            const isFamily = label.includes('family');
            const field = isFamily ? 'family_deductible' : 'individual_deductible';
            const key = isFamily ? 'family' : 'individual';
            const isPlanDeductible = label.includes('plan deductible');
            if (!info[field] || (isPlanDeductible && !planDeductibleFound[key])) {
                info[field] = value;
                planDeductibleFound[key] = isPlanDeductible;
            }
        }
        else if (label.includes('dependent eligibility')) info.dependent_eligibility = value;
        else if (label.includes('student eligibility'))   info.student_eligibility = value;
    });

    const readFirstSummaryValue = (...labels) => {
        for (const label of labels) {
            const value = readSummaryValue(label);
            if (value) return value;
        }
        return '';
    };

    // The benefit-year range is printed above the maximums, outside the
    // deductible panel. Read it from its own result row rather than guessing
    // the plan year from the member's effective date.
    info.service_year = readSummaryValue('Service year', true)
        || readSummaryValue('Benefit period', true)
        || readNjDateRange(info.benefit_period);
    info.effective_date = info.effective_date
        || readFirstSummaryValue('Effective Date', 'Patient Effective Date');
    info.plan_type = info.plan_type || readFirstSummaryValue('Plan Type');
    info.group_number = info.group_number || readFirstSummaryValue('Group Number', 'Group #');
    info.group_name = info.group_name || readFirstSummaryValue('Group Name');
    info.cob_coverage_type = info.cob_coverage_type
        || readFirstSummaryValue('COB Coverage Type', 'Coordination of Benefits');
    info.individual_annual_maximum = readFirstSummaryValue('Plan Maximum', 'Annual Maximum')
        || info.individual_annual_maximum;
    info.orthodontic_maximum = info.orthodontic_maximum
        || readFirstSummaryValue('Orthodontic Maximum', 'Ortho Maximum');

    return info;
}

const NJ_PENDING_PATIENT_KEY = "dd_nj_pending_patient_crawl";
const NJ_PENDING_PATIENT_MAX_AGE_MS = 10 * 60 * 1000;
let njSelectedPatientCrawlActive = false;

function parseNjPatientRosterRows(headers, rows) {
    const normalizeHeader = value => clean(value).toLowerCase().replace(/[^a-z0-9]/g, "");
    const normalizedHeaders = headers.map(normalizeHeader);
    const nameIndex = normalizedHeaders.findIndex(value => value === "patientname" || value === "name");
    const subscriberIndex = normalizedHeaders.findIndex(value =>
        value.includes("subscriberid") || value.includes("memberid")
    );
    const birthDateIndex = normalizedHeaders.findIndex(value =>
        value === "dob" || value.includes("dateofbirth") || value.includes("birthdate")
    );
    const relationshipIndex = normalizedHeaders.findIndex(value => value.includes("relationship"));

    if (nameIndex < 0 || birthDateIndex < 0 || relationshipIndex < 0) {
        throw new Error(
            "The patient results table is missing a required Patient Name, Date of Birth, or Relationship column."
        );
    }

    return rows.map((row, rowIndex) => {
        const values = row.values || [];
        return {
            patient_name: clean(values[nameIndex] || ""),
            subscriber_number: subscriberIndex < 0 ? "" : clean(values[subscriberIndex] || ""),
            date_of_birth: clean(values[birthDateIndex] || ""),
            relationship: clean(values[relationshipIndex] || ""),
            row_index: rowIndex,
        };
    }).filter(patient => patient.patient_name && patient.date_of_birth);
}

function getNjPatientRoster() {
    for (const table of document.querySelectorAll("table")) {
        const allRows = Array.from(table.querySelectorAll("tr"));
        const headerRow = table.querySelector("thead tr") ||
            allRows.find(row => row.querySelector("th")) || allRows[0];
        if (!headerRow) continue;

        const headerCells = Array.from(headerRow.cells || []);
        const headers = headerCells.map(cell => clean(cell.innerText || cell.textContent || ""));
        const nameIndex = headers.findIndex(value =>
            ["patientname", "name"].includes(value.toLowerCase().replace(/[^a-z0-9]/g, ""))
        );
        try {
            parseNjPatientRosterRows(headers, []);
        } catch (_error) {
            continue;
        }

        const dataRows = Array.from(table.querySelectorAll("tbody tr"))
            .filter(row => row !== headerRow);
        const rows = (dataRows.length ? dataRows : allRows.filter(row => row !== headerRow))
            .map(row => {
                const cells = Array.from(row.cells || []);
                const nameCell = cells[nameIndex];
                const patientLink = nameCell?.querySelector("a[href]");
                return {
                    values: cells.map(cell => clean(cell.innerText || cell.textContent || "")),
                    link: patientLink || null,
                };
            });

        const patients = parseNjPatientRosterRows(headers, rows);
        if (patients.length) {
            return patients.map(patient => {
                patient.link = rows[patient.row_index]?.link || null;
                delete patient.row_index;
                return patient;
            });
        }
    }

    throw new Error("No patient results table with family member details was found.");
}

function normalizeNjPatientName(value) {
    return clean(value).normalize("NFD").replace(/[\u0300-\u036f]/g, "")
        .toLowerCase().replace(/[^a-z0-9]/g, "");
}

function normalizeNjDate(value) {
    const text = clean(value);
    const months = {
        jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6,
        jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12,
    };
    const toKey = (year, month, day) => {
        const date = new Date(Date.UTC(Number(year), Number(month) - 1, Number(day)));
        if (date.getUTCFullYear() !== Number(year) ||
            date.getUTCMonth() !== Number(month) - 1 ||
            date.getUTCDate() !== Number(day)) return "";
        return [
            String(year).padStart(4, "0"),
            String(month).padStart(2, "0"),
            String(day).padStart(2, "0"),
        ].join("-");
    };

    const iso = text.match(/\b(\d{4})-(\d{1,2})-(\d{1,2})\b/);
    if (iso) return toKey(iso[1], iso[2], iso[3]);

    const numeric = text.match(/\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b/);
    if (numeric) return toKey(numeric[3], numeric[1], numeric[2]);

    const monthPattern = "(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|" +
        "Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)";
    const monthFirst = text.match(new RegExp(
        `\\b${monthPattern}\\s+(\\d{1,2})(?:st|nd|rd|th)?[,]?\\s+(\\d{4})\\b`, "i"
    ));
    if (monthFirst) {
        return toKey(monthFirst[3], months[monthFirst[1].slice(0, 3).toLowerCase()], monthFirst[2]);
    }

    const dayFirst = text.match(new RegExp(
        `\\b(\\d{1,2})(?:st|nd|rd|th)?\\s+${monthPattern}[,]?\\s+(\\d{4})\\b`, "i"
    ));
    if (dayFirst) {
        return toKey(dayFirst[3], months[dayFirst[2].slice(0, 3).toLowerCase()], dayFirst[1]);
    }

    return "";
}

function mergeSelectedNjPatientInfo(scrapedInfo, selectedPatient) {
    const scrapedName = normalizeNjPatientName(scrapedInfo.patient_name);
    const selectedName = normalizeNjPatientName(selectedPatient.patient_name);
    const scrapedDob = normalizeNjDate(scrapedInfo.date_of_birth);
    const selectedDob = normalizeNjDate(selectedPatient.date_of_birth);
    if (scrapedDob && selectedDob && scrapedDob !== selectedDob) {
        throw new Error(
            `Selected patient DOB (${selectedPatient.date_of_birth}) does not match the benefits page DOB (${scrapedInfo.date_of_birth}).`
        );
    }
    const dobMatches = Boolean(scrapedDob && selectedDob && scrapedDob === selectedDob);
    if (scrapedName && selectedName && scrapedName !== selectedName && !dobMatches) {
        throw new Error(
            `Selected patient "${selectedPatient.patient_name}" does not match the benefits page patient "${scrapedInfo.patient_name}".`
        );
    }

    return {
        ...scrapedInfo,
        patient_name: selectedPatient.patient_name || scrapedInfo.patient_name,
        subscriber_number: selectedPatient.subscriber_number || scrapedInfo.subscriber_number,
        date_of_birth: selectedPatient.date_of_birth || scrapedInfo.date_of_birth,
        relationship: selectedPatient.relationship || scrapedInfo.relationship,
    };
}

function isNjPatientSearchPage() {
    return STATE_CODE === "NJ" &&
        /^\/private\/dentist\/check-patient-benefits-search\/?$/i.test(window.location.pathname);
}

function isNjBenefitsPage() {
    const pageText = document.body?.innerText || "";
    return Boolean(
        document.querySelector('[data-js="providerPatientSubscriptionDetails"]') ||
        Array.from(document.querySelectorAll("h1, h2, h3"))
            .some(el => /^Benefits for\s+.+/i.test(clean(el.innerText))) ||
        /(?:^|\n)\s*Benefits for\s+\S+/i.test(pageText) ||
        (/check-patient-benefit-details/i.test(window.location.pathname) &&
            /Member (?:name|ID)\s*:/i.test(pageText))
    );
}

function readPendingNjPatient() {
    try {
        const raw = window.sessionStorage.getItem(NJ_PENDING_PATIENT_KEY);
        return raw ? JSON.parse(raw) : null;
    } catch (error) {
        console.error("Could not read the selected Delta Dental NJ patient:", error);
        return null;
    }
}

function clearPendingNjPatient() {
    window.sessionStorage.removeItem(NJ_PENDING_PATIENT_KEY);
}

function prepareNjPatientSelection(crawlOptions = {}) {
    const roster = getNjPatientRoster();
    const selectable = roster.filter(patient => patient.link);
    if (!selectable.length) {
        throw new Error("No patient name links were found in the results table.");
    }

    selectable.forEach(patient => {
        const link = patient.link;
        if (link.dataset.ddNjPatientCrawlBound === "1") return;
        link.dataset.ddNjPatientCrawlBound = "1";
        link.addEventListener("click", event => {
            if (!patient.relationship) {
                event.preventDefault();
                event.stopImmediatePropagation();
                window.alert("The selected patient's relationship was blank on the results page. Crawl cancelled.");
                return;
            }

            const pending = {
                patient_name: patient.patient_name,
                subscriber_number: patient.subscriber_number,
                date_of_birth: patient.date_of_birth,
                relationship: patient.relationship,
                client: crawlOptions.client || null,
                clientCodes: Array.isArray(crawlOptions.clientCodes)
                    ? crawlOptions.clientCodes
                    : [],
                created_at: Date.now(),
            };
            try {
                window.sessionStorage.setItem(NJ_PENDING_PATIENT_KEY, JSON.stringify(pending));
            } catch (error) {
                event.preventDefault();
                event.stopImmediatePropagation();
                console.error("Could not save the selected Delta Dental NJ patient:", error);
                window.alert("Could not preserve the patient selection for navigation. Crawl cancelled.");
                return;
            }

            link.target = "_self";
            waitUntil(isNjBenefitsPage, 30000, 250).then(ready => {
                if (!ready) {
                    clearPendingNjPatient();
                    window.alert("The selected patient's benefits page did not open. No crawl was started.");
                    return;
                }
                return resumePendingNjPatientCrawl();
            }).catch(error => {
                clearPendingNjPatient();
                console.error("Could not open the selected Delta Dental NJ patient's benefits:", error);
                window.alert(error.message || String(error));
            });
        }, true);
    });

    window.alert("Select the patient you want to crawl.");
}

async function resumePendingNjPatientCrawl() {
    if (STATE_CODE !== "NJ" || window.top !== window || njSelectedPatientCrawlActive) return;
    const pending = readPendingNjPatient();
    if (!pending) return;
    if (!pending.created_at || Date.now() - pending.created_at > NJ_PENDING_PATIENT_MAX_AGE_MS) {
        clearPendingNjPatient();
        return;
    }

    const ready = await waitUntil(isNjBenefitsPage, 30000, 250);
    if (!ready) {
        clearPendingNjPatient();
        throw new Error("The selected patient's benefits page did not load. No crawl was started.");
    }

    const currentPending = readPendingNjPatient();
    if (!currentPending || currentPending.created_at !== pending.created_at) return;
    clearPendingNjPatient();
    njSelectedPatientCrawlActive = true;
    try {
        await runAudit({
            selectedPatient: pending,
            client: pending.client,
            clientCodes: pending.clientCodes,
        });
    } finally {
        njSelectedPatientCrawlActive = false;
    }
}

function askDeltaDentalNetwork() {
    return new Promise(resolve => {
        document.getElementById("dd-nj-network-choice")?.remove();

        const overlay = document.createElement("div");
        overlay.id = "dd-nj-network-choice";
        overlay.style.cssText = [
            "position:fixed", "inset:0", "z-index:2147483647", "display:flex",
            "align-items:center", "justify-content:center", "background:rgba(15,23,42,.55)",
            "font:14px/1.45 Arial,sans-serif"
        ].join(";");

        const dialog = document.createElement("div");
        dialog.setAttribute("role", "dialog");
        dialog.setAttribute("aria-modal", "true");
        dialog.style.cssText = [
            "width:380px", "max-width:calc(100vw - 32px)", "background:#fff",
            "color:#172033", "border-radius:10px", "box-shadow:0 12px 36px rgba(0,0,0,.28)",
            "padding:20px"
        ].join(";");

        const title = document.createElement("div");
        title.textContent = "Select provider network";
        title.style.cssText = "font-weight:700;font-size:18px;margin-bottom:8px;color:#087c32";
        const description = document.createElement("div");
        description.textContent =
            "Choose the network to use for procedure benefit comparisons. " +
            "All network values will also be saved in the export.";
        description.style.cssText = "margin-bottom:16px;color:#475569";
        dialog.append(title, description);

        const options = [
            { key: "ppo", label: "PPO" },
            { key: "premier", label: "Premier" },
            { key: "out_of_network", label: "Out of Network" },
        ];
        options.forEach(option => {
            const button = document.createElement("button");
            button.type = "button";
            button.textContent = option.label;
            button.style.cssText = [
                "display:block", "width:100%", "margin:0 0 9px", "padding:11px 12px",
                "border:1px solid #9db3c7", "border-radius:7px", "background:#f8fafc",
                "color:#172033", "cursor:pointer", "font:inherit", "text-align:left"
            ].join(";");
            button.addEventListener("click", () => {
                overlay.remove();
                resolve(option.key);
            });
            dialog.appendChild(button);
        });

        overlay.appendChild(dialog);
        document.body.appendChild(overlay);
        dialog.querySelector("button")?.focus();
    });
}

// ══════════════════════════════════════════════════════════════════════════
// SECTION 2: ELIGIBLE BENEFITS
// ══════════════════════════════════════════════════════════════════════════

function scrapeEligibleBenefits() {
    const categories = [];

    document.querySelectorAll('.eligible-benefits-category').forEach(catEl => {
        const categoryName = clean(
            catEl.querySelector('.eligible-benefits-category-name')?.innerText ||
            catEl.querySelector('h3')?.innerText ||
            "Unknown"
        );

        const rows = [];
        const standardRows = catEl.querySelectorAll('.rowResults');
        const rowElements = standardRows.length
            ? standardRows
            : catEl.querySelectorAll('tbody tr, [role="row"]');
        rowElements.forEach(rowEl => {
            const cells = rowEl.querySelectorAll('.cell, td, [role="cell"]');
            if (cells.length < 4) return;

            const benefit_class = clean(
                cells[0].querySelector('.benefitClassName')?.innerText ||
                cells[0].innerText
            );

            // % Plan Pays — first cell after benefit class
            const plan_pays = clean(cells[1]?.innerText) || "N/A";

            // Deductible
            const deductible = clean(cells[2]?.innerText) || "N/A";

            // Waiting Period
            const waiting_period = clean(cells[3]?.innerText) || "N/A";

            // Services and Usage — join multiple <span> lines with newlines
            let services_and_usage = "N/A";
            if (cells[4]) {
                const lines = [];
                const spans = cells[4].querySelectorAll('span[data-bind*="$data"]');
                (spans.length ? spans : cells[4].querySelectorAll('span')).forEach(span => {
                    const t = clean(span.innerText);
                    if (t && !lines.includes(t)) lines.push(t);
                });
                if (lines.length > 0) {
                    services_and_usage = lines.join('\n');
                } else {
                    services_and_usage = clean(cells[4].innerText) || "N/A";
                }
            }

            if (benefit_class) {
                rows.push({ benefit_class, plan_pays, deductible, waiting_period, services_and_usage });
            }
        });

        if (rows.length > 0) {
            categories.push({ category: categoryName, rows });
        }
    });

    return categories;
}

function parseAllNetworkBenefitRows(rows) {
    const benefits = [];
    const seen = new Set();
    const networkPattern =
        /(?:Delta Dental\s+)?(PPO|Premier|Out of Network)\s*:\s*([\s\S]*?)(?=(?:Delta Dental\s+)?(?:PPO|Premier|Out of Network)\s*:|$)/gi;

    rows.forEach(row => {
        const cells = Array.from(row.querySelectorAll('td, th, [role="cell"]'));
        const rowText = row.innerText || '';
        const benefit_class = clean(cells[0]?.innerText || rowText.split(/\r?\n/)[0]);
        if (!benefit_class || /^benefit class$/i.test(benefit_class)) return;

        const networks = {};
        const networkText = cells.length > 1
            ? cells.slice(1).map(cell => cell.innerText || '').join('\n')
            : rowText;
        networkPattern.lastIndex = 0;
        let match;
        while ((match = networkPattern.exec(networkText))) {
            const network = match[1].toLowerCase().replace(/\s+/g, '_');
            networks[network] = clean(match[2]);
        }

        const key = benefit_class.toLowerCase();
        if (Object.keys(networks).length > 0 && !seen.has(key)) {
            seen.add(key);
            benefits.push({ benefit_class, networks });
        }
    });

    return benefits;
}

function parseAllNetworkBenefitText(text) {
    const benefits = [];
    let benefitClass = '';
    let networks = {};
    const finishRow = () => {
        if (benefitClass && Object.keys(networks).length) {
            benefits.push({ benefit_class: benefitClass, networks });
        }
        networks = {};
    };

    String(text || '').split(/\r?\n/).forEach(line => {
        const value = clean(line);
        if (!value) return;
        if (/^benefit class$/i.test(value) ||
            /^%?\s*plan pays per network participation$/i.test(value) ||
            /^all networks$/i.test(value)) return;

        const networkPattern =
            /(?:Delta Dental\s+)?(PPO|Premier|Out of Network)\s*:\s*([\s\S]*?)(?=(?:Delta Dental\s+)?(?:PPO|Premier|Out of Network)\s*:|$)/gi;
        let match;
        let foundNetwork = false;
        while ((match = networkPattern.exec(value))) {
            foundNetwork = true;
            networks[match[1].toLowerCase().replace(/\s+/g, '_')] = clean(match[2]);
        }
        if (foundNetwork) return;

        finishRow();
        benefitClass = value;
    });
    finishRow();
    return benefits;
}

async function scrapeAllNetworkBenefits() {
    const link = Array.from(document.querySelectorAll('a, button, [role="button"]'))
        .find(el => /benefit coverage levels for all networks/i.test(clean(el.innerText)));

    const visible = el => {
        if (!el) return false;
        const style = window.getComputedStyle(el);
        return style.display !== 'none' && style.visibility !== 'hidden';
    };
    const findNetworkModal = () => {
        const candidates = Array.from(document.querySelectorAll(
            '[role="dialog"], [class*="modal"], [class*="Modal"], section, main, div'
        )).filter(el => {
            if (!visible(el)) return false;
            const text = clean(el.innerText);
            return /all networks/i.test(text)
                && /benefit class/i.test(text)
                && /network participation/i.test(text)
                && /Delta Dental PPO:/i.test(text);
        });
        return candidates.sort(
            (a, b) => clean(a.innerText).length - clean(b.innerText).length
        )[0] || null;
    };

    // Reuse an already-open dialog. Clicking its link again can toggle or
    // reload the portal modal and may trigger the portal's generic error.
    let modal = findNetworkModal();
    if (!modal) {
        if (!link) {
            throw new Error("NJ: couldn't find the All Networks benefits link. No network-specific data was exported.");
        }
        link.click();
        for (let attempt = 0; attempt < 20 && !modal; attempt++) {
            await sleep(250);
            modal = findNetworkModal();
        }
    }
    const modalText = modal?.innerText || '';

    if (!modalText) {
        throw new Error("NJ: the All Networks dialog opened, but its benefit rows couldn't be read. No procedure comparison was exported.");
    }

    const benefits = parseAllNetworkBenefitText(modalText);
    const close = modal && modal.querySelector(
        'button[aria-label*="close" i], button[title*="close" i], ' +
        '[data-dismiss="modal"], .close'
    );
    if (close && visible(close)) close.click();
    if (!benefits.length) {
        throw new Error("NJ: the All Networks table was found but contained no readable network values. No procedure comparison was exported.");
    }
    return benefits;
}

function applySelectedNetwork(auditData) {
    const network = auditData.selected_network;
    if (!["ppo", "premier", "out_of_network"].includes(network)) {
        throw new Error(`NJ: unsupported selected network "${network || "(blank)"}".`);
    }

    const benefitsByClass = new Map(
        (auditData.eligible_benefits_all_networks || [])
            .map(row => [clean(row.benefit_class).toLowerCase(), row.networks || {}])
    );
    const missing = [];
    (auditData.procedure_lookup || []).forEach(row => {
        const benefitClass = NJ_NETWORK_CLASS_BY_CODE[row.code];
        if (!benefitClass) return;
        const networkValues = benefitsByClass.get(benefitClass.toLowerCase());
        const selectedValue = networkValues?.[network];
        if (!selectedValue) {
            missing.push(`${row.code} (${benefitClass})`);
            row.plan_pays_default_network = row.plan_pays;
            row.plan_pays = "";
            row.selected_network = network;
            row.network_data_missing = true;
            return;
        }
        row.plan_pays_default_network = row.plan_pays;
        row.plan_pays = selectedValue;
        row.selected_network = network;
    });
    if (missing.length) {
        const warning =
            `NJ: ${network} values are missing from the All Networks table for: ${missing.join(", ")}. ` +
            "Those procedure values were left blank; PPO values were not used.";
        auditData.data_warnings = auditData.data_warnings || [];
        auditData.data_warnings.push(warning);
        console.warn(warning);
    }
}

// ══════════════════════════════════════════════════════════════════════════
// SECTION 3: PROCEDURE CODE LOOKUP
// ══════════════════════════════════════════════════════════════════════════

class PortalLookupError extends Error {
    constructor(details) {
        super(details.message);
        this.name = "PortalLookupError";
        this.details = details;
    }
}

function findPortalLookupError() {
    const marker = "an error has occurred. please try again.";
    const isVisible = el => {
        if (!el) return false;
        const style = window.getComputedStyle(el);
        return style.display !== "none" && style.visibility !== "hidden";
    };
    const dialogs = Array.from(document.querySelectorAll(
        '[role="dialog"], [class*="modal"], [class*="Modal"], div'
    )).filter(el => isVisible(el) && clean(el.innerText).toLowerCase().includes(marker));
    const withOkButton = dialogs.filter(el =>
        Array.from(el.querySelectorAll("button, [role='button']"))
            .some(button => /^ok$/i.test(clean(button.innerText || button.textContent)))
    );
    const dialog = (withOkButton.length ? withOkButton : dialogs).sort(
        (a, b) => clean(a.innerText).length - clean(b.innerText).length
    )[0];
    if (!dialog) return null;

    const text = dialog.innerText || "";
    const id = text.match(/\bId:\s*([0-9a-f-]{20,})/i)?.[1] || "";
    const date = text.match(/\bDate:\s*([^\r\n]+)/i)?.[1]?.trim() || "";
    const okButton = Array.from(dialog.querySelectorAll("button, [role='button']"))
        .find(button => /^ok$/i.test(clean(button.innerText || button.textContent)));
    if (okButton) okButton.click();

    return {
        message: "Delta Dental portal returned an application error during procedure lookup.",
        id,
        date,
    };
}

async function clearProcedureChips() {
    const chipSelector = '[data-js="procedure-lookup-control"] .chip';
    const deadline = Date.now() + 3000;
    while (document.querySelectorAll(chipSelector).length) {
        const chip = document.querySelector(chipSelector);
        const close = chip?.querySelector('.close, i');
        if (!close) {
            throw new Error("NJ: a procedure chip could not be cleared.");
        }
        const previousCount = document.querySelectorAll(chipSelector).length;
        close.click();
        const cleared = await waitUntil(
            () => document.querySelectorAll(chipSelector).length < previousCount,
            Math.min(1000, Math.max(0, deadline - Date.now()))
        );
        if (!cleared && Date.now() >= deadline) {
            throw new Error("NJ: timed out clearing procedure chips.");
        }
    }
}

async function addProcedureChip(code) {
    const input = document.querySelector('[data-test-id="proceduresCodeInput"]');
    if (!input) return false;
    const chipSelector = '[data-js="procedure-lookup-control"] .chip';
    const previousCount = document.querySelectorAll(chipSelector).length;

    input.focus();
    input.value = code;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    await sleep(25);

    // Press Enter to commit the chip (Knockout listens on keydown/keyup)
    for (const type of ['keydown', 'keypress', 'keyup']) {
        input.dispatchEvent(new KeyboardEvent(type, {
            key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true
        }));
    }
    return waitUntil(() => {
        const chips = Array.from(document.querySelectorAll(chipSelector));
        return chips.length > previousCount &&
            chips.some(chip => clean(chip.innerText).includes(code));
    }, 1500);
}

function parseProcedurePane(paneEl) {
    const code = clean(paneEl.id || paneEl.querySelector('.procedureCode')?.innerText || "");
    if (!code) return null;

    // Error states — Knockout sets display:none on hidden divs
const isVisible = el => {
    if (!el) return false;
    const s = window.getComputedStyle(el);
    return s.display !== 'none' && s.visibility !== 'hidden';
};    if (isVisible(paneEl.querySelector('[data-test-id="ErrorNotCovered"]')))
        return { code, status: "Not covered under plan" };
    if (isVisible(paneEl.querySelector('[data-test-id="ErrorNotFound"]')))
        return { code, status: "No procedure code found" };
    if (isVisible(paneEl.querySelector('[data-test-id="ErrorInvalid"]')))
        return { code, status: "Invalid procedure code" };
    if (isVisible(paneEl.querySelector('[data-test-id="ProviderNotSupported"]')))
        return { code, status: "Not supported for out-of-state providers" };

    const bg = paneEl.querySelector('.procedureCodeBackground');
    if (!bg) return { code, status: "No data" };

    const cols = bg.querySelectorAll('.colHeader');
    if (cols.length < 4) return { code, status: "No data" };

    // ── Column 0: Benefit class + Description ──
    const col0Divs = Array.from(cols[0].querySelectorAll('div'));
    const benefit_class  = clean(col0Divs[0]?.innerText || "");
    const description    = clean(col0Divs[1]?.innerText || "");

    // Optional tooth type (only visible if set)
 const toothTypeEl = cols[0].querySelector('[data-bind*="ToothType"]');
const tooth_type = isVisible(toothTypeEl)
    ? clean(toothTypeEl.innerText).replace(/^Tooth Type:\s*/i, '')
    : null;
    // ── Column 1: Coverage details ──
    // innerText naturally excludes display:none elements
const col1Text = cols[1].innerText;

const coverage_type = clean(cols[1].querySelector('.font-weight-bold, b, strong')?.innerText || "");

// BUG-001: Target the Plan Pays element directly to avoid capturing
const planPaysEl = Array.from(cols[1].querySelectorAll('div, span')).find(el =>
    isVisible(el) && /^\s*Plan Pays\s+/i.test(el.innerText)
);
const planPaysMatch = planPaysEl
    ? clean(planPaysEl.innerText).match(/Plan Pays\s+(.+)/i)
    : col1Text.match(/Plan Pays\s+([^\n]+)/i);
const plan_pays = planPaysMatch ? clean(planPaysMatch[1]) : "N/A";

    // Deductible — visible div containing "Deductible"
    const deductible_el = Array.from(cols[1].querySelectorAll('div')).find(d =>
        /deductible/i.test(d.innerText) && d.style.display !== 'none'
    );
    const deductible = deductible_el ? clean(deductible_el.innerText) : "N/A";

    // Frequency + Remaining — last visible non-header line
    // Spans inside the frequency div
const freqDiv = Array.from(cols[1].querySelectorAll('div')).find(d =>
    isVisible(d) &&
    /\bper\b|time limits|remaining/i.test(d.innerText) &&
    !/plan pays|allowed amount|deductible/i.test(d.innerText)
);
const frequency = freqDiv ? clean(freqDiv.innerText) : "N/A";

// ── Column 2: Variations ──
const variationsSeen = new Set();
const variations = [];
Array.from(cols[2].querySelectorAll('div')).forEach(d => {
    if (!isVisible(d)) return;                          // BUG-008
    if (d.querySelector('div')) return;                 // skip non-leaf
    const t = clean(d.innerText);
    if (!t || /^Variations$/i.test(t)) return;
    if (variationsSeen.has(t)) return;                  // BUG-003 dedupe
    variationsSeen.add(t);
    variations.push(t);
});

    // ── Column 3: Treatment History ──
const histSeen = new Set();
const histLines = [];
Array.from(cols[3].querySelectorAll('div')).forEach(d => {
    if (!isVisible(d)) return;                          // BUG-008
    if (d.querySelector('div')) return;                 // skip non-leaf
    const t = clean(d.innerText);
    if (!t || /^Treatment History$/i.test(t)) return;
    if (histSeen.has(t)) return;                        // BUG-005 dedupe
    histSeen.add(t);
    histLines.push(t);
});
const treatment_history = histLines.length > 0 ? histLines.join('; ') : "N/A";

    const result = {
        code,
        benefit_class,
        description,
        coverage_type,
        plan_pays,
        deductible,
        frequency,
        variations: variations.length > 0 ? variations : ["N/A"],
        treatment_history,
    };
    if (tooth_type) result.tooth_type = tooth_type;
    return result;
}

function procedurePaneReady(paneEl) {
    const isVisible = el => {
        if (!el) return false;
        const style = window.getComputedStyle(el);
        return style.display !== 'none' && style.visibility !== 'hidden';
    };
    const terminalStatus = [
        '[data-test-id="ErrorNotCovered"]',
        '[data-test-id="ErrorNotFound"]',
        '[data-test-id="ErrorInvalid"]',
        '[data-test-id="ProviderNotSupported"]',
    ];
    if (terminalStatus.some(selector => isVisible(paneEl.querySelector(selector)))) {
        return true;
    }

    const background = paneEl.querySelector('.procedureCodeBackground');
    const columns = background?.querySelectorAll('.colHeader');
    return Boolean(
        columns?.length >= 4 &&
        clean(columns[0].innerText) &&
        clean(columns[1].innerText)
    );
}

async function waitForProcedureResults(codes, timeoutMs) {
    return waitUntil(() => {
        const container = document.querySelector(
            '[data-js="procedure-lookup-results-display"]'
        );
        if (!container) return false;

        const panes = new Map();
        container.querySelectorAll('.tab-pane').forEach(pane => {
            const code = clean(
                pane.id || pane.querySelector('.procedureCode')?.innerText || ""
            ).toUpperCase();
            if (code) panes.set(code, pane);
        });
        return codes.every(code => {
            const pane = panes.get(code.toUpperCase());
            return pane && procedurePaneReady(pane);
        });
    }, timeoutMs, 25);
}

async function searchProcedureBatch(codes) {
    await clearProcedureChips();

    for (const code of codes) {
        const ok = await addProcedureChip(code);
        if (!ok) {
            throw new Error(`NJ: could not add procedure chip for ${code}.`);
        }
    }

    const submitBtn = document.querySelector(
        '[data-test-id="ProcedureLookupButton"], [data-js="submit"]'
    );
    if (!submitBtn) {
        throw new Error("NJ: procedure lookup submit button was not found.");
    }
    submitBtn.click();

    const ready = await waitForProcedureResults(codes, 2000 + codes.length * 500);

    const portalError = findPortalLookupError();
    if (portalError) throw new PortalLookupError(portalError);

    if (!ready) {
        throw new PortalLookupError({
            message: `Timed out waiting for procedure results: ${codes.join(", ")}.`,
            id: "",
            date: "",
            incomplete: true,
        });
    }

    const resultsContainer = document.querySelector('[data-js="procedure-lookup-results-display"]');
    if (!resultsContainer) {
        throw new PortalLookupError({
            message: "Timed out waiting for the procedure results panel.",
            id: "",
            date: "",
            incomplete: true,
        });
    }

    // Only the codes just searched: a code retried on its own after a batch
    // timed out can find the batch's panes still on the page.
    const wanted = new Set(codes.map(code => code.toUpperCase()));
    const results = [];
    resultsContainer.querySelectorAll('.tab-pane').forEach(pane => {
        const parsed = parseProcedurePane(pane);
        if (parsed && wanted.has(String(parsed.code).toUpperCase())) results.push(parsed);
    });
    return results;
}

function getAllNjProcedureCodes() {
    return [
        ...BATCH_1, ...BATCH_2, ...BATCH_3, ...BATCH_4, ...BATCH_5,
        ...BATCH_6, ...BATCH_7, ...BATCH_8, ...BATCH_9, ...BATCH_10,
        ...BATCH_11, ...BATCH_12, ...BATCH_13, ...BATCH_14, ...BATCH_15,
        ...BATCH_16, ...BATCH_17, ...BATCH_18, ...BATCH_19, ...BATCH_20,
        ...BATCH_21, ...BATCH_22, ...BATCH_23,
    ];
}

// The saved client's codes, sent by the popup with START_CRAWL (12/09): only
// those are searched, 5 per search (a failed search is retried code by code,
// so a code the portal does not know fails on its own). No codes sent
// ("Other client (all codes)", no saved client): every code in the batches.
function clientCrawlCodes(message) {
    const client = message?.client || null;
    const codes = [...new Set((message?.clientCodes || [])
        .map(code => String(code).trim().toUpperCase())
        .filter(code => /^D\d{4}$/.test(code)))];
    if (codes.length) console.log(`${client?.name || "Saved client"}: searching ${codes.length} codes`);
    return { client, codes: codes.length ? codes : null };
}

function selectNjProcedureCodes(client, clientCodes) {
    const allCodes = getAllNjProcedureCodes();
    if (!client || client.id === 0 || client.name === "Other client (all codes)") {
        return allCodes;
    }

    const requested = Array.isArray(clientCodes)
        ? Array.from(new Set(clientCodes.map(code => clean(code).toUpperCase()).filter(Boolean)))
        : [];
    if (!requested.length) {
        throw new Error(`No procedure codes were provided for ${client.name || "the selected client"}.`);
    }
    return requested;
}

async function scrapeAllProcedureCodes(codes = null) {
    const allCodes = codes || getAllNjProcedureCodes();

    // Split into sub-batches of MAX_PER_SEARCH
    const batches = [];
    for (let i = 0; i < allCodes.length; i += MAX_PER_SEARCH) {
        batches.push(allCodes.slice(i, i + MAX_PER_SEARCH));
    }

    const allResults = [];
    const lookupErrors = [];
    for (let i = 0; i < batches.length; i++) {
        const batch = batches[i];
        console.log(`NJ Procedure lookup ${i + 1}/${batches.length}: ${batch.join(', ')}`);
        try {
            allResults.push(...await searchProcedureBatch(batch));
        } catch (error) {
            if (!(error instanceof PortalLookupError)) throw error;

            console.error(
                `NJ portal error for batch ${batch.join(", ")}; retrying individually.`,
                error.details
            );
            for (const code of batch) {
                try {
                    allResults.push(...await searchProcedureBatch([code]));
                } catch (singleError) {
                    if (!(singleError instanceof PortalLookupError)) throw singleError;
                    lookupErrors.push({
                        code,
                        attempted_batch: batch,
                        message: singleError.details.message,
                        portal_error_id: singleError.details.id,
                        portal_error_date: singleError.details.date,
                    });
                    allResults.push({
                        code,
                        status: "Portal lookup failed",
                        portal_error_id: singleError.details.id,
                    });
                    console.error(`NJ portal lookup failed for ${code}.`, singleError.details);
                }
                await sleep(1000);
            }
        }
        if (i < batches.length - 1) await sleep(100);
    }

    console.log(`NJ Procedure lookup complete: ${allResults.length} codes`);
    return { results: allResults, errors: lookupErrors };
}

function scrapeProcedureNotes() {
    const text = document.body?.innerText || '';
    const notes = text.split(/\r?\n/)
        .map(line => clean(line))
        .filter(line => /missing tooth/i.test(line));
    return Array.from(new Set(notes));
}

// ══════════════════════════════════════════════════════════════════════════
// DOWNLOAD
// ══════════════════════════════════════════════════════════════════════════

function triggerDownload(auditData) {
    const sanitize = s => (s || "").trim().replace(/[^a-z0-9]+/gi, "_").replace(/^_|_$/g, "").toLowerCase();
    // Prefer the actual PATIENT's name (scraped from the page's own "Benefits
    // for <name>" heading) over the subscriber's name — they're often
    // different people (e.g. a dependent child's benefits looked up under a
    // parent's account), and the file should be named for whoever the
    // benefits actually belong to, not just whoever the account holder is.
    const patient = sanitize(
        auditData.patient_info?.patient_name ||
        auditData.patient_info?.subscriber_name ||
        auditData.patient_info?.subscriber_number ||
        "patient"
    ) || "patient";
    // Filename now reflects whichever state this script actually ran on
    // (STATE_CODE detected from the page's own hostname), instead of always
    // hardcoding "AR" regardless of the real site.
    const filename = `${patient}_Delta_Dental_${STATE_CODE}.json`;

    const blob = new Blob([JSON.stringify(auditData, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.style.display = 'none';
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    URL.revokeObjectURL(url);
    document.body.removeChild(a);
    console.log(`✓ Downloaded: ${filename}`);
}

// ══════════════════════════════════════════════════════════════════════════
// MAIN
// ══════════════════════════════════════════════════════════════════════════

async function runAudit({ selectedPatient = null, client = null, clientCodes = null } = {}) {
    console.log(`=== Delta Dental ${STATE_CODE} Scraper Starting ===`);
    const picked = clientCrawlCodes({ client, clientCodes });
    const requestedCodes = selectNjProcedureCodes(picked.client, picked.codes);
    const auditData = {
        // "source" now reflects the detected state too, not a hardcoded "AR"
        // label regardless of which of the 4 sites this actually ran on.
        source: `Delta Dental ${STATE_CODE}`,
        state_code: STATE_CODE,
        scraped_at: new Date().toISOString(),
        data_warnings: [],
        requested_procedure_codes: requestedCodes,
    };
    auditData.scraped_for_client = picked.client;   // the client saved in the popup

    const patientSummaryReady = await waitUntil(isNjPatientSummaryReady, 15000, 200);
    if (!patientSummaryReady) {
        console.warn("Delta Dental NJ patient summary did not finish loading before the crawl; capturing available details.");
    }

    console.log("Scraping patient info...");
    const scrapedPatientInfo = scrapePatientInfo();
    auditData.patient_info = selectedPatient
        ? mergeSelectedNjPatientInfo(scrapedPatientInfo, selectedPatient)
        : scrapedPatientInfo;

    const selectedNetwork = await askDeltaDentalNetwork();
    auditData.selected_network = selectedNetwork;

    console.log("Scraping all-network coverage before procedure lookup...");
    try {
        auditData.eligible_benefits_all_networks = await scrapeAllNetworkBenefits();
    } catch (error) {
        const warning = error.message || String(error);
        auditData.eligible_benefits_all_networks = [];
        auditData.data_warnings.push(warning);
        console.warn("All Networks data was unavailable for this patient:", warning);
    }

    console.log("Scraping procedure code lookup...");
    const procedureLookup = await scrapeAllProcedureCodes(requestedCodes);
    auditData.procedure_lookup = procedureLookup.results;
    auditData.procedure_lookup_errors = procedureLookup.errors;
    if (procedureLookup.errors.length) {
        auditData.data_warnings.push(
            `${procedureLookup.errors.length} procedure lookup(s) failed; see procedure_lookup_errors for details.`
        );
    }
    auditData.procedure_notes = scrapeProcedureNotes();

    console.log("Scraping eligible benefits...");
    auditData.eligible_benefits = scrapeEligibleBenefits();
    if (STATE_CODE === "NJ" && !auditData.eligible_benefits.length) {
        const warning = "NJ: the Eligible Benefits table contained no readable rows for this patient.";
        auditData.data_warnings.push(warning);
        console.warn(warning);
    }

    applySelectedNetwork(auditData);

    console.log(`=== Delta Dental ${STATE_CODE} Scraper Complete ===`);
    console.log("Audit data:", auditData);

    chrome.storage.local.get("audit_context", (result) => {
        let context = result.audit_context || {};
        // Storage key is now per-state too (delta_dental_ma_data,
        // delta_dental_nj_data, etc.) instead of always
        // "delta_dental_ar_data" regardless of which state actually ran —
        // avoids one state's data silently overwriting another's key if a
        // user has multiple patient records queued across states.
        context[`delta_dental_${STATE_CODE.toLowerCase()}_data`] = auditData;
        chrome.storage.local.set({ audit_context: context }, () => {
            console.log(`✓ Delta Dental ${STATE_CODE} data stored`);
            // Sent to the server for the Sabrina Fill Form, as every other
            // payer's scrape (scrape_delivery.js, 12/02); the popup's Download
            // JSON button saves it. Downloaded here only when the extension's
            // background could not take it at all.
            chrome.runtime.sendMessage(
                { type: "SCRAPE_DONE", carrier: `delta_${STATE_CODE.toLowerCase()}`, data: auditData },
                (response) => {
                    if (chrome.runtime.lastError || !response) {
                        console.warn("Scrape not handed to the extension background; downloading instead.",
                                     chrome.runtime.lastError?.message);
                        triggerDownload(auditData);
                    }
                });
            if (auditData.data_warnings.length) {
                window.alert(
                    `Delta Dental ${STATE_CODE} data was scraped with ${auditData.data_warnings.length} warning(s). ` +
                    "Unavailable values are left blank. See data_warnings in the JSON (popup: Download JSON) and the console for details."
                );
            }
        });
    });

    return auditData;
}

// ══════════════════════════════════════════════════════════════════════════
// MESSAGE LISTENER
// ══════════════════════════════════════════════════════════════════════════

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
    if (message.command === "START_CRAWL") {
        if (window.top !== window) return false;
        if (isNjPatientSearchPage()) {
            try {
                prepareNjPatientSelection({
                    client: message.client || null,
                    clientCodes: message.clientCodes,
                });
                sendResponse({ status: "Select a patient on the page.", selectionRequired: true });
            } catch (error) {
                sendResponse({ status: error.message || String(error), started: false });
                window.alert(error.message || String(error));
            }
            return true;
        }

        sendResponse({ status: "started", started: true });
        runAudit({
            client: message.client || null,
            clientCodes: message.clientCodes,
        }).catch(err => {
            console.error(`Delta Dental ${STATE_CODE} scraper error:`, err);
            window.alert(err.message || String(err));
        });
    }
    return true;
});

if (STATE_CODE === "NJ" && window.top === window) {
    resumePendingNjPatientCrawl().catch(error => {
        console.error("Could not resume the selected Delta Dental NJ patient crawl:", error);
        window.alert(error.message || String(error));
    });
}

if (typeof globalThis.__DDNJ_TEST_HOOK__ === "function") {
    globalThis.__DDNJ_TEST_HOOK__({
        scrapePatientInfo,
        isNjPatientSummaryReady,
        parseNjPatientRosterRows,
        mergeSelectedNjPatientInfo,
        prepareNjPatientSelection,
        isNjPatientSearchPage,
        isNjBenefitsPage,
        getAllNjProcedureCodes,
        selectNjProcedureCodes,
    });
}