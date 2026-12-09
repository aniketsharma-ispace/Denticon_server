// UCCI: look up only the saved client's codes (12/08, user). UCCI looks up
// each code with its own request, so the client's list sets the time. The
// popup sends the client and its codes with START_CRAWL.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function load() {
    const sandbox = {
        console: { log() {}, warn() {}, error() {}, table() {} },
        setTimeout() {}, clearTimeout() {},
        window: { location: { href: "https://www.unitedconcordia.com/" } },
        location: { href: "https://www.unitedconcordia.com/" },
        document: { querySelector: () => null, querySelectorAll: () => [], body: null },
        performance: { now: () => 0 },
        chrome: {
            runtime: { sendMessage() {}, onMessage: { addListener() {} } },
        },
    };
    sandbox.globalThis = sandbox;
    for (const f of ["client_codes.js", "content_ucci.js"]) {   // client_codes.js: the popup's copy
        const file = path.join(EXT, f);
        vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    }
    return sandbox;
}

const plain = v => JSON.parse(JSON.stringify(v));

test("Smile Partners looks up only its codes", async () => {
    const t = load();
    const smile = plain(t.IAP_CLIENT_CODES.find(c => c.id === 26).codes);
    const picked = t.getClientProcedureCodes({ client: { id: 26, name: "Smile Partners" }, clientCodes: smile });
    assert.deepStrictEqual(plain(picked.client), { id: 26, name: "Smile Partners" });
    assert.deepStrictEqual(plain(picked.codes).sort(), smile.slice().sort());
    for (const code of ["D1110", "D4341", "D4342", "D8080", "D0272"]) assert.ok(picked.codes.includes(code), code);
});

test("another client looks up its own codes, even ones not in the UCCI list", async () => {
    const t = load();
    const star = plain(t.IAP_CLIENT_CODES.find(c => c.id === 19).codes);
    const ucci = plain(t.getTargetProcedureCodes());
    const picked = t.getClientProcedureCodes({ client: { id: 19, name: "Star Dental" }, clientCodes: star });
    assert.deepStrictEqual(plain(picked.codes).sort(), star.slice().sort());
    assert.ok(picked.codes.some(c => !ucci.includes(c)));
});

test("no saved client, Other client, or scrapeUcci() from the console looks up the UCCI list as before", async () => {
    for (const msg of [{ command: "START_CRAWL" }, { command: "START_CRAWL", client: { id: 0, name: "Other client (all codes)" }, clientCodes: [] }, undefined]) {
        const t = load();
        const picked = t.getClientProcedureCodes(msg);
        assert.deepStrictEqual(plain(picked.codes), plain(t.getTargetProcedureCodes()));
    }
});
