// MetLife crawl with no provider picked (12/10, BPO appointment 368492): the
// provider box on Benefit & Coverage Details still read "Select Provider", all
// 95 searches came back empty and the Fill Form's code grid was blank. The
// crawl now stops on that placeholder only; a box the page doesn't show reads
// "N/A" and the crawl runs as before.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load() {
    const file = path.join(__dirname, "..", "..", "Extension", "content_metlife.js");
    const src = fs.readFileSync(file, "utf8");
    const m = src.match(/\/\/ <metlife-provider-guard>([\s\S]*?)\/\/ <\/metlife-provider-guard>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(m[1] + "\nthis.noProviderSelected = noProviderSelected;" +
                       "\nthis.NO_PROVIDER_MESSAGE = NO_PROVIDER_MESSAGE;" +
                       "\nthis.noProceduresMessage = noProceduresMessage;", sandbox);
    return sandbox;
}

test("the Select Provider placeholder stops the crawl", () => {
    const g = load();
    assert.strictEqual(g.noProviderSelected("Select Provider"), true);
    assert.strictEqual(g.noProviderSelected("  select a provider "), true);
});

test("a picked provider, a box not found (N/A) or nothing read lets it run", () => {
    const g = load();
    for (const name of ["Carolyn Leung", "Select Dental Care", "Selectadent Group", "N/A", "", null, undefined]) {
        assert.strictEqual(g.noProviderSelected(name), false, String(name));
    }
});

test("the messages tell the user what to do", () => {
    const g = load();
    assert.match(g.NO_PROVIDER_MESSAGE, /Select Provider/);
    assert.match(g.NO_PROVIDER_MESSAGE, /Nothing was sent to the server/);
    assert.match(g.noProceduresMessage(95), /none of the 95 procedure codes/);
});
