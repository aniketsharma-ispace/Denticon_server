// Sabrina Fill Form, "Fill as Existing plan" (user 12/30): a plan picked on
// Sabrina and filled as existing had its C-questions and other benefits
// overwritten to blank. The server's `clear` items (Bruxism Only, D8090 Age,
// the Yes/No left blank, D7960 %, ...) empty fields whatever they hold, and
// were applied to existing plans too; and IN OR OON, a plan field whose change
// makes Sabrina reset the benefits after it, was set from the scrape.
// Now both are for a new plan only, on Jefferson's form (ClientID 11, Prod);
// other clients as before.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const FILE = path.join(__dirname, "..", "..", "Extension", "content_sabrina.js");
const SRC = fs.readFileSync(FILE, "utf8");

function load() {
    const m = SRC.match(/\/\/ <existing-plan-keeps>([\s\S]*?)\/\/ <\/existing-plan-keeps>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(m[1] + "\nthis.clearItemsFor = clearItemsFor;" +
                       "\nthis.setsNetworkFromScrape = setsNetworkFromScrape;", sandbox);
    return sandbox;
}

const PREFILL = {
    sabrina_client_id: 11,
    clear: [
        { question: "IsthisforBruxismOnly?", value: "", clear: true },
        { code: "D8090", column: "ageLimit", value: "", clear: true },
        { code: "D8080", column: "covered", value: "", clear: true },
    ],
};

test("Jefferson existing plan: nothing is emptied (the plan's benefits stay)", () => {
    const { clearItemsFor } = load();
    assert.deepStrictEqual(Array.from(clearItemsFor(PREFILL, "existing")), []);
    assert.deepStrictEqual(Array.from(clearItemsFor({ ...PREFILL, sabrina_client_id: "11" }, "existing")), []);
});

test("other clients' existing plans: unchanged (the clear items still emptied)", () => {
    const { clearItemsFor } = load();
    for (const id of [19, "17", 23, undefined]) {
        assert.strictEqual(clearItemsFor({ ...PREFILL, sabrina_client_id: id }, "existing").length, 3, String(id));
    }
});

test("new plan: the server's clear items are still emptied", () => {
    const { clearItemsFor } = load();
    assert.strictEqual(clearItemsFor(PREFILL, "new").length, 3);
    assert.deepStrictEqual(Array.from(clearItemsFor({}, "new")), []);
    assert.deepStrictEqual(Array.from(clearItemsFor(null, "new")), []);
});

test("IN OR OON from the scrape: not on a Jefferson existing plan", () => {
    const { setsNetworkFromScrape } = load();
    const field = { name: "insuranceDetails.network" };
    assert.strictEqual(setsNetworkFromScrape("", field, "new", 11), true);
    assert.strictEqual(setsNetworkFromScrape("", field, "existing", 11), false);
    assert.strictEqual(setsNetworkFromScrape("", field, "existing", "11"), false);
    assert.strictEqual(setsNetworkFromScrape("In", field, "new", 11), false);
    assert.strictEqual(setsNetworkFromScrape("", null, "new", 11), false);
    // Other clients as before: set when blank, new or existing.
    assert.strictEqual(setsNetworkFromScrape("", field, "existing", 19), true);
    assert.strictEqual(setsNetworkFromScrape("", field, "existing", undefined), true);
});

test("the fill uses both helpers (clear list and IN OR OON)", () => {
    assert.match(SRC, /clearList = clearItemsFor\(prefill, mode\);/);
    assert.match(SRC, /if \(setsNetworkFromScrape\(network, nf, mode, prefill\.sabrina_client_id\)\) \{/);
    // The clear loop goes through clearList, not prefill.clear directly.
    assert.doesNotMatch(SRC, /\(prefill\.clear \|\| \[\]\)\s*\n?\s*\.forEach/);
});
