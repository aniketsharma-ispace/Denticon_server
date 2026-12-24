"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load(overrides = {}) {
    const file = path.join(__dirname, "..", "..", "Extension", "content_D_NJ.js");
    let api = null;
    const window = {
        location: {
            hostname: "www.deltadentalnj.com",
            pathname: overrides.pathname || "/",
        },
        sessionStorage: { getItem() { return null; }, removeItem() {} },
        alert: overrides.alert || (() => {}),
    };
    window.top = window;
    const sandbox = {
        console,
        Date,
        window,
        document: overrides.document || {
            body: { innerText: "" },
            querySelector() { return null; },
            querySelectorAll() { return []; },
        },
        chrome: { runtime: { onMessage: { addListener() {} } } },
        __DDNJ_TEST_HOOK__: fns => { api = fns; },
        setTimeout,
        clearTimeout,
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    assert.ok(api, "test hook not called");
    return api;
}

const eq = (actual, expected) => {
    assert.deepStrictEqual(JSON.parse(JSON.stringify(actual)), expected);
};

test("roster parser captures relationship for each family member", () => {
    const { parseNjPatientRosterRows } = load();
    const patients = parseNjPatientRosterRows(
        ["Patient Name", "Subscriber ID", "Date of Birth", "Relationship"],
        [
            { values: ["Sura Krishnapillay", "8537182491", "Mar 6, 1979", "Subscriber"], href: "/benefits/1" },
            { values: ["Meena Chithambarakut", "8537182491", "Jul 5, 1979", "Spouse"], href: "/benefits/2" },
            { values: ["Hanish Sura Jimeena", "8537182491", "Jun 18, 2015", "Dependent"], href: "/benefits/3" },
        ]
    );

    eq(patients.map(({ patient_name, subscriber_number, date_of_birth, relationship }) =>
        ({ patient_name, subscriber_number, date_of_birth, relationship })), [
        {
            patient_name: "Sura Krishnapillay",
            subscriber_number: "8537182491",
            date_of_birth: "Mar 6, 1979",
            relationship: "Subscriber",
        },
        {
            patient_name: "Meena Chithambarakut",
            subscriber_number: "8537182491",
            date_of_birth: "Jul 5, 1979",
            relationship: "Spouse",
        },
        {
            patient_name: "Hanish Sura Jimeena",
            subscriber_number: "8537182491",
            date_of_birth: "Jun 18, 2015",
            relationship: "Dependent",
        },
    ]);
});

test("roster parser refuses a table without a relationship column", () => {
    const { parseNjPatientRosterRows } = load();
    assert.throws(
        () => parseNjPatientRosterRows(
            ["Patient Name", "Date of Birth"],
            [{ values: ["Meena Chithambarakut", "Jul 5, 1979"] }]
        ),
        /Relationship column/
    );
});

test("NJ crawl uses exactly the selected client's codes", () => {
    const { getAllNjProcedureCodes, selectNjProcedureCodes } = load();
    const codesFile = path.join(__dirname, "..", "..", "Extension", "client_codes.js");
    const clientScope = {};
    clientScope.globalThis = clientScope;
    vm.runInNewContext(fs.readFileSync(codesFile, "utf8"), clientScope, { filename: codesFile });
    const smilePartners = clientScope.IAP_CLIENT_CODES.find(client => client.name === "Smile Partners");
    const selectedCodes = selectNjProcedureCodes(smilePartners, smilePartners.codes);
    const allCodes = getAllNjProcedureCodes();

    assert.strictEqual(smilePartners.codes.length, 45);
    assert.deepStrictEqual(
        JSON.parse(JSON.stringify(selectedCodes)),
        JSON.parse(JSON.stringify(smilePartners.codes))
    );
    assert.ok(selectedCodes.includes("D0270"));
    assert.strictEqual(allCodes.length, 223);
    assert.strictEqual(selectNjProcedureCodes(null, null).length, 223);
    assert.throws(
        () => selectNjProcedureCodes(smilePartners, []),
        /No procedure codes were provided/
    );
});

test("patient selection uses the expected browser alert and arms the patient links", () => {
    const alerts = [];
    const anchor = {
        href: "https://www.deltadentalnj.com/private/dentist/benefits/123",
        dataset: {},
        listeners: {},
        addEventListener(type, listener, capture) {
            this.listeners[type] = { listener, capture };
        },
    };
    const makeCell = (text, link = null) => ({
        innerText: text,
        textContent: text,
        querySelector(selector) {
            return selector === "a[href]" ? link : null;
        },
    });
    const headerRow = {
        cells: ["Patient Name", "Subscriber ID", "Date of Birth", "Relationship"]
            .map(value => makeCell(value)),
    };
    const patientRow = {
        cells: [
            makeCell("Meena Chithambarakut", anchor),
            makeCell("8537182491"),
            makeCell("Jul 5, 1979"),
            makeCell("Spouse"),
        ],
    };
    const table = {
        querySelector(selector) {
            return selector === "thead tr" ? headerRow : null;
        },
        querySelectorAll(selector) {
            if (selector === "tr") return [headerRow, patientRow];
            if (selector === "tbody tr") return [patientRow];
            return [];
        },
    };
    const document = {
        querySelectorAll(selector) {
            return selector === "table" ? [table] : [];
        },
    };
    const { prepareNjPatientSelection } = load({
        document,
        alert: message => alerts.push(message),
    });

    prepareNjPatientSelection();

    assert.deepStrictEqual(alerts, ["Select the patient you want to crawl."]);
    assert.strictEqual(anchor.dataset.ddNjPatientCrawlBound, "1");
    assert.strictEqual(anchor.listeners.click.capture, true);
});

test("benefits-page detection recognizes the portal's visible title outside heading tags", () => {
    const { isNjBenefitsPage } = load({
        pathname: "/private/dentist/check-patient-benefits-search/check-patient-benefit-details",
        document: {
            body: { innerText: "Patient Benefit Details\nBenefits for SCOTTIE FROST\nMember ID: 3468041797" },
            querySelector() { return null; },
            querySelectorAll() { return []; },
        },
    });

    assert.strictEqual(isNjBenefitsPage(), true);
});

test("patient search detection excludes the nested patient-benefit details route", () => {
    const { isNjPatientSearchPage } = load({
        pathname: "/private/dentist/check-patient-benefits-search",
    });
    const { isNjPatientSearchPage: isDetailsPageSearch } = load({
        pathname: "/private/dentist/check-patient-benefits-search/check-patient-benefit-details",
    });

    assert.strictEqual(isNjPatientSearchPage(), true);
    assert.strictEqual(isDetailsPageSearch(), false);
});

test("patient info uses plan deductibles and ignores unique deductible rows", () => {
    const makeRow = (label, value) => ({
        querySelector(selector) {
            if (selector === ".cpbDetailLabel") return { innerText: label };
            if (selector === ".cpbDetailResultRight, .cpbDetailResult") return { innerText: value };
            return null;
        },
    });
    const rows = [
        makeRow("Individual deductible (Unique Deductible (Call Customer Service))", "$100 per year"),
        makeRow("Family deductible (Unique Deductible (Call Customer Service))", "$300 per year"),
        makeRow("Individual deductible (Plan Deductible - Delta Dental PPO)", "$75 per year"),
        makeRow("Family deductible (Plan Deductible - Delta Dental PPO)", "$150 per year"),
        makeRow("Individual deductible (Unique Deductible (Call Customer Service))", "$125 per year"),
        makeRow("Family deductible (Unique Deductible (Call Customer Service))", "$350 per year"),
    ];
    const rightPanel = {
        querySelectorAll(selector) {
            return selector === ".cpbResultsRowRight3" ? rows : [];
        },
    };
    const { scrapePatientInfo } = load({
        document: {
            body: { innerText: "" },
            querySelector(selector) {
                return selector === '[data-js="patientBenefitDeductibles"]' ? rightPanel : null;
            },
            querySelectorAll() { return []; },
        },
    });

    const info = scrapePatientInfo();
    assert.strictEqual(info.individual_deductible, "$75 per year");
    assert.strictEqual(info.family_deductible, "$150 per year");
});

test("patient info reads complete row text when result cells are partial", () => {
    const makeLeftRow = (label, value, rowText = `${label}: ${value}`) => ({
        innerText: rowText,
        querySelector(selector) {
            if (selector === ".cpbDetailLabel1") return { innerText: label };
            if (selector === ".cpbDetailResult1") return { innerText: value };
            return null;
        },
    });
    const makeRightRow = (label, value, rowText = `${label}: ${value}`) => ({
        innerText: rowText,
        querySelector(selector) {
            if (selector === ".cpbDetailLabel") return { innerText: label };
            if (selector === ".cpbDetailResultRight, .cpbDetailResult") return { innerText: value };
            return null;
        },
    });
    const leftRows = [
        makeLeftRow("Effective Date", "", "Effective Date: Jan 1, 2026"),
        makeLeftRow("Plan Type", "PPO Plus Premier"),
        makeLeftRow("Group Number", "GP-42"),
        makeLeftRow("Group Name", "Smile Partners"),
        makeLeftRow("COB Coverage Type", "Primary"),
    ];
    const rightRows = [
        makeRightRow("Service year", "through", "Service year: Jan 1, 2026 through Dec 31, 2026"),
        makeRightRow("Plan Maximum", "$125 used - $2,000 max"),
        makeRightRow("Orthodontic Maximum", "$100 used - $1,500 max"),
        makeRightRow("Individual deductible (Unique Deductible)", "$999 per year"),
        makeRightRow("Individual deductible (Plan Deductible - Delta Dental PPO)", "$100 per year, $50 remains"),
        makeRightRow("Family deductible (Unique Deductible)", "$9999 per year"),
        makeRightRow("Family deductible (Plan Deductible - Delta Dental PPO)", "$300 per year, $250 remains"),
    ];
    const { scrapePatientInfo } = load({
        document: {
            body: { innerText: "" },
            querySelector() { return null; },
            querySelectorAll(selector) {
                if (selector === ".cpbResultsRow") return leftRows;
                if (selector === ".cpbResultsRowRight3") return rightRows;
                return [];
            },
        },
    });

    const info = scrapePatientInfo();

    assert.strictEqual(info.effective_date, "Jan 1, 2026");
    assert.strictEqual(info.plan_type, "PPO Plus Premier");
    assert.strictEqual(info.group_number, "GP-42");
    assert.strictEqual(info.group_name, "Smile Partners");
    assert.strictEqual(info.cob_coverage_type, "Primary");
    assert.strictEqual(info.service_year, "Jan 1, 2026 through Dec 31, 2026");
    assert.strictEqual(info.individual_annual_maximum, "$125 used - $2,000 max");
    assert.strictEqual(info.orthodontic_maximum, "$100 used - $1,500 max");
    assert.strictEqual(info.individual_deductible, "$100 per year, $50 remains");
    assert.strictEqual(info.family_deductible, "$300 per year, $250 remains");
});

test("summary readiness requires populated plan data before scraping", () => {
    const { isNjPatientSummaryReady } = load({
        document: {
            body: {
                innerText: [
                    "Member ID: 2835120547",
                    "Effective date: Jan 1, 2026",
                    "Service year: Jan 1, 2026 through Dec 31, 2026",
                    "Plan Maximum: $246.00 used - $1,500.00 max",
                ].join("\n"),
            },
            querySelector() { return null; },
            querySelectorAll() { return []; },
        },
    });

    assert.strictEqual(isNjPatientSummaryReady(), true);

    const { isNjPatientSummaryReady: isIncompleteSummaryReady } = load({
        document: {
            body: { innerText: "Member ID: 2835120547\nEffective date:\nService year: through" },
            querySelector() { return null; },
            querySelectorAll() { return []; },
        },
    });
    assert.strictEqual(isIncompleteSummaryReady(), false);
});

test("selected roster relationship is carried into patient info and mismatched patients are rejected", () => {
    const { mergeSelectedNjPatientInfo } = load();
    const selected = {
        patient_name: "Meena Chithambarakut",
        subscriber_number: "8537182491",
        date_of_birth: "Jul 5, 1979",
        relationship: "Spouse",
    };

    for (const portalDate of ["07/05/1979", "Jul 5, 1979 (Age 47)", "5 July 1979", "1979-07-05"]) {
        eq(mergeSelectedNjPatientInfo(
            { patient_name: "Meena Chithambarakut", date_of_birth: portalDate },
            selected
        ).date_of_birth, "Jul 5, 1979");
    }
    eq(mergeSelectedNjPatientInfo(
        { patient_name: "MEENA CHITHAMBARAKUTT", date_of_birth: "07/05/1979" },
        selected
    ).patient_name, selected.patient_name);

    assert.throws(
        () => mergeSelectedNjPatientInfo(
            { patient_name: "Meena Chithambarakut", date_of_birth: "06/05/1979" },
            selected
        ),
        /DOB/
    );

    assert.throws(
        () => mergeSelectedNjPatientInfo(
            { patient_name: "Hanish Sura Jimeena", date_of_birth: "DOB not available" },
            selected
        ),
        /does not match/
    );
});
