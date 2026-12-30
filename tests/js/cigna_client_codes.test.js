// Cigna: search only the saved client's codes (12/08, user). The popup sends
// the client and its codes with START_CRAWL; the dedicated batches (implants,
// D0210 + D0330, D0120 + D0140 + D0150, D4910, D7140) always go whole.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function load() {
    const noop = () => {};
    const sandbox = {
        console: { log: noop, warn: noop, error: noop, info: noop, debug: noop, table: noop },
        setTimeout: noop, clearTimeout: noop, setInterval: noop, clearInterval: noop,
        window: { location: { href: "https://cignaforhcp.cigna.com/" }, addEventListener: noop },
        location: { href: "https://cignaforhcp.cigna.com/" },
        document: { querySelector: () => null, querySelectorAll: () => [], addEventListener: noop,
                    createElement: () => ({ style: {}, appendChild: noop, setAttribute: noop }), body: null },
        MutationObserver: function () { return { observe: noop, disconnect: noop }; },
        performance: { now: () => 0 },
        crypto: { randomUUID: () => "x" },
        chrome: {
            storage: { local: { get: noop, set: noop, remove: noop } },
            runtime: { id: "x", sendMessage: noop, onMessage: { addListener: noop } },
        },
    };
    sandbox.globalThis = sandbox;
    sandbox.self = sandbox;
    for (const f of ["client_codes.js", "content_cigna.js"]) {   // client_codes.js: the popup's copy
        const file = path.join(EXT, f);
        vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    }
    return sandbox;
}

const plain = v => JSON.parse(JSON.stringify(v));
const DEDICATED = ["D6194", "D6010", "D6065", "D6056", "D0210", "D0330", "D0120", "D0140", "D0150", "D1110", "D4910", "D7140"];

test("Smile Partners searches its codes plus the dedicated batches, in the Cigna order", () => {
    const t = load();
    const all = plain(t.cignaCrawlCodes({}).codes);
    const smile = plain(t.IAP_CLIENT_CODES.find(c => c.id === 26).codes);
    const picked = t.cignaCrawlCodes({ client: { id: 26, name: "Smile Partners" }, clientCodes: smile });
    assert.deepStrictEqual(plain(picked.client), { id: 26, name: "Smile Partners" });
    assert.ok(picked.codes.length < 60, picked.codes.length);
    for (const code of DEDICATED) assert.ok(picked.codes.includes(code), code);
    assert.ok(picked.codes.every(code => all.includes(code) && (smile.includes(code) || DEDICATED.includes(code))));
    assert.deepStrictEqual(plain(picked.codes), all.filter(code => picked.codes.includes(code)));
});

test("the dedicated batches still build whole from a client's codes", () => {
    const t = load();
    const riccobene = plain(t.IAP_CLIENT_CODES.find(c => c.id === 17).codes);
    const picked = t.cignaCrawlCodes({ client: { id: 17, name: "Riccobene" }, clientCodes: riccobene });
    const batches = t.buildBenefitBatches(picked.codes.map(code => ({ code })));
    assert.deepStrictEqual(plain(batches.flat().map(b => b.code)).sort(), plain(picked.codes).slice().sort());
});

test("no codes sent searches every code", () => {
    const t = load();
    const all = plain(t.cignaCrawlCodes({}).codes);
    assert.strictEqual(all.length, 240);   // 223 + 16 Jefferson codes (12/18) + D4212 (Smile 12/30)
    for (const msg of [{ command: "START_CRAWL" }, { command: "START_CRAWL", client: { id: 0, name: "Other client (all codes)" }, clientCodes: [] }]) {
        assert.deepStrictEqual(plain(t.cignaCrawlCodes(msg).codes), all);
    }
});
