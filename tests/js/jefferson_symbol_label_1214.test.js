// Jefferson's Fill Form (12/14, DD INS / Toolkit fill reports): "$/% (ortho)"
// stayed blank. The input's name is not known, so the server sends its label,
// "$/%", which labelKey squashes to nothing. The panel matches a label of
// symbols only on its own text, and only when one field on the page has it.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load() {
    const file = path.join(__dirname, "..", "..", "Extension", "content_sabrina.js");
    const src = fs.readFileSync(file, "utf8");
    const key = src.match(/const labelKey = [^\n]+/);
    const m = src.match(/\/\/ <plain-field-labels>([\s\S]*?)\/\/ <\/plain-field-labels>/);
    assert.ok(key && m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(key[0] + "\n" + m[1] +
                       "\nthis.matchFieldLabel = matchFieldLabel;\nthis.labelKey = labelKey;", sandbox);
    return sandbox;
}

// The page's plain fields as fieldByFormLabel indexes them: the label text
// labelOf() reads beside each input, and that text squashed by labelKey.
function fields(g, labels) {
    return labels.map(text => ({ el: text, text, key: g.labelKey(text).replace(/\*/g, "") }));
}

test("the ortho $/% field is found by its symbols-only label", () => {
    const g = load();
    const page = fields(g, ["LIFETIME MAXIMUM $", "$/%", "ORTHO MAXIMUM COVERED", "FAMILY MAX:$"]);
    assert.strictEqual(g.matchFieldLabel(["$/%"], page), "$/%");
});

test("spaces, a required-field star and a colon around the symbols are ignored", () => {
    const g = load();
    assert.strictEqual(g.matchFieldLabel(["$/%"], fields(g, ["LIFETIME MAXIMUM $", " $ / % :"])), " $ / % :");
});

test("two fields with the same symbols: neither is guessed", () => {
    const g = load();
    assert.strictEqual(g.matchFieldLabel(["$/%"], fields(g, ["$/%", "LIFETIME MAXIMUM $", "$/%"])), null);
});

test("a symbols-only label never matches a field whose label has words", () => {
    const g = load();
    // "LIFETIME MAXIMUM $" and "FAMILY MAX:$" are not "$", nor "$/%".
    const page = fields(g, ["LIFETIME MAXIMUM $", "FAMILY MAX:$", "%"]);
    assert.strictEqual(g.matchFieldLabel(["$/%"], page), null);
    assert.strictEqual(g.matchFieldLabel(["$"], page), null);
    // An index built before 12/14 has no text: no match, no error.
    assert.strictEqual(g.matchFieldLabel(["$/%"], [{ el: "x", key: "" }]), null);
});

test("word labels match as before", () => {
    const g = load();
    const page = fields(g, ["$/%", "INS PLAN NAME", "FAMILY PREVENTATIVE?"]);
    assert.strictEqual(g.matchFieldLabel(["INS PLAN NAME*"], page), "INS PLAN NAME");
    assert.strictEqual(g.matchFieldLabel(["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"], page), "FAMILY PREVENTATIVE?");
});
