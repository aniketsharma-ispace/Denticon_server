// Sabrina Fill Form, Park Place (12/29 Cigna and Aetna fill reports): every
// grid cell and question was "filled", yet the rows on screen stayed blank.
// The panel took the first input whose name ends in "_<code>_<column>", and
// the form now has a copy of those inputs the BPO does not see. The visible
// one is filled; the first one only when none is visible.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load(page) {
    const file = path.join(__dirname, "..", "..", "Extension", "content_sabrina.js");
    const src = fs.readFileSync(file, "utf8");
    const m = src.match(/\/\/ <first-by-ending>([\s\S]*?)\/\/ <\/first-by-ending>/);
    assert.ok(m, "markers not found");
    const document = {
        querySelectorAll(sel) {
            const end = sel.match(/^\[name\$="(.+)" i\]$/)[1].toLowerCase();
            return page.filter(el => el.name.toLowerCase().endsWith(end));
        },
    };
    const sandbox = { document, CSS: { escape: s => s } };
    vm.runInNewContext(m[1] + "\nthis.firstByEnding = firstByEnding;", sandbox);
    return sandbox.firstByEnding;
}

function input(name, shown, inPanel = false) {
    return {
        name,
        getClientRects: () => (shown ? [{}] : []),
        closest: sel => (inPanel && sel === "#iap-sabrina-panel" ? {} : null),
    };
}

const G1 = "11111111-1111-1111-1111-111111111111";
const G2 = "22222222-2222-2222-2222-222222222222";

test("a hidden copy first: the visible input is filled", () => {
    const hidden = input(`${G1}_D0120_percentage`, false);
    const shown = input(`${G2}_D0120_percentage`, true);
    assert.strictEqual(load([hidden, shown])(["_D0120_percentage"]), shown);
});

test("only a hidden input: that one, as before", () => {
    const hidden = input(`${G1}_D0120_percentage`, false);
    assert.strictEqual(load([hidden])(["_D0120_percentage"]), hidden);
});

test("two visible inputs: the first, as before", () => {
    const a = input(`${G1}_D0120_percentage`, true);
    const b = input(`${G2}_D0120_percentage`, true);
    assert.strictEqual(load([a, b])(["_D0120_percentage"]), a);
});

test("the code's name is still tried before its aliases", () => {
    const code = input(`${G1}_D8080_percentage`, false);
    const alias = input(`${G1}_Orthocoverage_percentage`, true);
    assert.strictEqual(load([code, alias])(["_D8080_percentage", "_Orthocoverage_percentage"]), code);
    assert.strictEqual(load([alias])(["_D8080_percentage", "_Orthocoverage_percentage"]), alias);
});

test("the panel's own inputs are never picked", () => {
    assert.strictEqual(load([input("x_D0120_percentage", true, true)])(["_D0120_percentage"]), null);
});

test("nothing on the page: null", () => {
    assert.strictEqual(load([])(["_D0120_percentage"]), null);
});
