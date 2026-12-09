// Aetna (ClaimConnect): scrape only the saved client's codes (12/08, user).
// QA waited for all 219 codes (4 searches of 55 + the D0120 check) for every
// patient. The operator now saves their client in the popup, and the crawl
// searches only that client's codes (client_codes.js). No saved client, or one
// with no code list, still searches every code.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function load(saved) {
    const store = {};
    const sandbox = {
        console: { log() {}, warn() {}, error() {} },
        setTimeout() {}, clearTimeout() {},
        window: { location: { href: "https://claimconnect.dentalxchange.com/" } },
        document: { querySelector: () => null, querySelectorAll: () => [] },
        location: { href: "https://claimconnect.dentalxchange.com/" },
        sessionStorage: {
            getItem: k => (k in store ? store[k] : null),
            setItem: (k, v) => { store[k] = String(v); },
            removeItem: k => { delete store[k]; },
        },
        performance: { getEntriesByType: () => [] },
        chrome: {
            storage: { local: { get: async () => (saved ? { iapScrapeClient: saved } : {}) } },
            runtime: { sendMessage() {} },
        },
    };
    sandbox.globalThis = sandbox;
    for (const f of ["client_codes.js", "content_aetna.js"]) {
        const file = path.join(EXT, f);
        vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    }
    return sandbox;
}

const plain = v => JSON.parse(JSON.stringify(v));

test("Smile Partners searches only its codes, then the D0120 check", async () => {
    const t = load({ id: 26, name: "Smile Partners" });
    const all = plain(t.window.__claimConnectProcedureCodes);
    const smile = plain(t.IAP_CLIENT_CODES.find(c => c.id === 26).codes);
    const picked = await t._savedClientCodes();
    assert.deepStrictEqual(plain(picked.client), { id: 26, name: "Smile Partners" });
    assert.ok(picked.codes.length < 70 && picked.codes.length >= 40, picked.codes.length);
    assert.ok(picked.codes.every(c => smile.includes(c)));
    // Kept in the Aetna list's order, and only codes ClaimConnect accepts.
    assert.deepStrictEqual(plain(picked.codes), all.filter(c => picked.codes.includes(c)));
    const batches = plain(t._codeBatches(picked.codes));
    assert.ok(batches.length <= 3, batches.length);
    assert.deepStrictEqual(batches[batches.length - 1], ["D0120"]);
    const searched = batches.slice(0, -1).flat();
    for (const code of ["D0120", "D1110", "D4341", "D8080", "D8090"]) assert.ok(searched.includes(code), code);
    assert.strictEqual(batches.length, 2);   // 41 codes: one search, then the D0120 check
});

test("a client with more than 55 codes is split into even searches", async () => {
    const t = load({ id: 11, name: "Jefferson Dental & Orthodontics" });
    const picked = await t._savedClientCodes();
    const batches = plain(t._codeBatches(picked.codes));
    assert.ok(picked.codes.length > 55);
    assert.ok(batches.slice(0, -1).every(b => b.length <= 55));
    assert.deepStrictEqual(batches.slice(0, -1).flat(), plain(picked.codes));
});

test("no saved client, or Other client, searches every code", async () => {
    for (const saved of [null, { id: 0, name: "Other client (all codes)" }]) {
        const t = load(saved);
        const picked = await t._savedClientCodes();
        assert.strictEqual(picked.codes.length, t.window.__claimConnectProcedureCodes.length);
        // every code in searches of at most 55, then the D0120 check
        assert.strictEqual(t._codeBatches(picked.codes).length, Math.ceil(picked.codes.length / 55) + 1);
    }
});

test("the crawl state's codes drive every batch", () => {
    const t = load(null);
    assert.strictEqual(t._crawlCodes({}).length, t.window.__claimConnectProcedureCodes.length);
    assert.deepStrictEqual(plain(t._crawlCodes({ procedure_codes: ["D0120", "D1110"] })), ["D0120", "D1110"]);
});

test("client_codes.js lists the Sabrina clients by ClientID", () => {
    const t = load(null);
    const ids = t.IAP_CLIENT_CODES.map(c => c.id);
    for (const id of [26, 19, 11, 2, 10]) assert.ok(ids.includes(id), id);
    for (const c of t.IAP_CLIENT_CODES) assert.ok(c.codes.every(code => /^D\d{4}$/.test(code)), c.name);
});

test("a crawl started on the patient's page still searches the saved client's codes", async () => {
    // The operator clicked Crawl on the patient's page, not the eligibility
    // results: the crawl state has no code list yet (12/08 test: all 248 searched).
    const t = load({ id: 26, name: "Smile Partners" });
    const input = { value: "", focus() {}, click() {}, scrollIntoView() {}, dispatchEvent() {},
                    closest: () => form };
    const view = { textContent: "View Benefits", click() { clicked = true; } };
    const form = { querySelectorAll: () => [view] };
    let clicked = false;
    t.document.querySelector = sel => (sel.includes("radio14") ? { checked: true } : sel.includes("procedureCode") ? input : null);
    t.HTMLInputElement = function () {};
    t.Event = function () {};
    t.setTimeout = fn => fn();
    t.sessionStorage.setItem("__claimconnect_aetna_crawl_state_v1", JSON.stringify({ running: true, stage: "patient_details" }));
    await t._submitProcedureCodeSearch();
    const state = JSON.parse(t.sessionStorage.getItem("__claimconnect_aetna_crawl_state_v1"));
    const smile = await t._savedClientCodes();
    assert.ok(clicked);
    assert.deepStrictEqual(state.scraped_for_client, { id: 26, name: "Smile Partners" });
    assert.deepStrictEqual(state.requested_procedure_codes, plain(smile.codes));
    assert.deepStrictEqual(input.value.split(", "), plain(t._codeBatches(smile.codes)[0]));
});

test("maximums from every batch are kept (Ortho lifetime max on the second page)", () => {
    // Smile Partners 12/08: the ortho codes fell in the second search, whose
    // page alone showed the Orthodontics lifetime maximum; only the first
    // page's maximums were kept, so Ortho Lifetime Max was lost.
    const t = load(null);
    const dental = { type: "DENTAL", coverage: "Individual", message: "Calendar Year", amount: "$2,000.00", source: "in_and_out" };
    const ortho = { type: "Orthodontics", coverage: "Individual", message: "Lifetime", amount: "$2,000.00", source: "in_and_out" };
    const page = (maxes, code) => ({
        in_network: { maximums: maxes, deductibles: [], co_insurance: [{ type: "Basic", source: "in_and_out" }],
                      service_level_benefits: [{ procedure_code: code, source: "in_and_out" }] },
        out_of_network: {}, sections_found: [],
    });
    const held = t._mergeBatchPayload(page([dental], "D0120"), page([dental, ortho], "D8080"));
    const maxes = plain(held.in_network.maximums);
    assert.deepStrictEqual(maxes.map(m => m.type), ["DENTAL", "Orthodontics"]);
    assert.strictEqual(held.in_network.co_insurance.length, 1);
    assert.deepStrictEqual(plain(held.in_network.service_level_benefits).map(r => r.procedure_code), ["D0120", "D8080"]);
});
