// Jefferson's Fill Form (12/11, Cigna fill report): "Does Plan has OON
// Benefits?" and "Does Missing Tooth Clause Apply?" were "not on this form"
// while "DOES THE PLAN HAS OON COVERAGE?" and "DOES MISSING TOOTH CLAUSE
// APPLY?" stayed blank. The server now sends the form's own labels
// (`field_labels`) and the panel finds a plain field by the label beside it,
// as its Still blank list prints it, when no input has the field's name.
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

// The page's plain fields as fieldByFormLabel indexes them: the label
// labelOf() reads beside each input, squashed by labelKey.
function fields(g, labels) {
    return labels.map(label => ({ el: label, key: g.labelKey(label).replace(/\*/g, "") }));
}

const PAGE = ["PLAN TYPE", "INS PLAN NAME", "FAMILY MAX:$", "FAMILY PREVENTATIVE?", "FAMILY DIAGNOSTIC?",
              "DOES MISSING TOOTH CLAUSE APPLY?", "DOES THE PLAN HAS OON COVERAGE?", "FAMILY MAX USED"];

test("each field the 12/11 report left blank is found by its label", () => {
    const g = load();
    const page = fields(g, PAGE);
    assert.strictEqual(g.matchFieldLabel(["DOES THE PLAN HAS OON COVERAGE?*", "*PLAN HAS OON COVERAGE*"], page),
                       "DOES THE PLAN HAS OON COVERAGE?");
    assert.strictEqual(g.matchFieldLabel(["PLAN TYPE"], page), "PLAN TYPE");
    assert.strictEqual(g.matchFieldLabel(["FAMILY PREVENTATIVE?*", "FAMILY PREVENTIVE?*"], page), "FAMILY PREVENTATIVE?");
    assert.strictEqual(g.matchFieldLabel(["FAMILY DIAGNOSTIC?*"], page), "FAMILY DIAGNOSTIC?");
    // A question sent for the grid, found as a plain field (any case).
    assert.strictEqual(g.matchFieldLabel(["Does Missing Tooth Clause Apply?*", "*Missing Tooth Clause*"], page),
                       "DOES MISSING TOOTH CLAUSE APPLY?");
});

test("a label matches the whole field label, not a field that only contains it", () => {
    const g = load();
    const page = fields(g, ["INS PLAN TYPE NAME", "PLAN TYPE (OLD)", "FAMILY MAX:$"]);
    assert.strictEqual(g.matchFieldLabel(["PLAN TYPE"], page), null);
    assert.strictEqual(g.matchFieldLabel(["FAMILY PREVENTATIVE?*"], page), null);
});

test("no labels, or no field with them: nothing (the fill lists it, never forces it)", () => {
    const g = load();
    const page = fields(g, PAGE);
    assert.strictEqual(g.matchFieldLabel(undefined, page), null);
    assert.strictEqual(g.matchFieldLabel([], page), null);
    assert.strictEqual(g.matchFieldLabel(["Is Oral Surgery a Covered Benefit?*"], page), null);
});

test("the first label that matches wins", () => {
    const g = load();
    const page = fields(g, ["PLAN HAS OON COVERAGE NOTES", "DOES THE PLAN HAS OON COVERAGE?"]);
    assert.strictEqual(g.matchFieldLabel(["DOES THE PLAN HAS OON COVERAGE?*", "*PLAN HAS OON COVERAGE*"], page),
                       "DOES THE PLAN HAS OON COVERAGE?");
});
