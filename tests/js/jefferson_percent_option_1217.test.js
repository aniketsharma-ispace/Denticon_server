// Jefferson DD INS (tracker 12/17): the ortho "$/%" dropdown is "%" by default.
// Option matching drops "%" ("80" is "80%"), which left nothing of "%" itself:
// it equalled the empty value of "--Select--", and the field stayed blank.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const src = fs.readFileSync(path.join(__dirname, "..", "..", "Extension", "content_sabrina.js"), "utf8")
    .replace(/\r\n/g, "\n");
const forms = src.match(/ {2}function frequencyForms[\s\S]*?\n {2}}\n/);
const pick = src.match(/ {2}const pickOption = [\s\S]*?\n {2}};\n/);
assert.ok(forms && pick, "pickOption not found");
const g = {};
vm.runInNewContext(forms[0] + pick[0] + "this.pickOption = pickOption;", g);
const select = pairs => ({ options: pairs.map(([value, text]) => ({ value, text })) });

test("'%' picks the % option, whatever its value", () => {
    assert.strictEqual(g.pickOption(select([["", "--Select--"], ["$", "$"], ["%", "%"]]), "%"), "%");
    assert.strictEqual(g.pickOption(select([["", "--Select--"], ["Amount", "$"], ["Percent", "%"]]), "%"), "Percent");
    assert.strictEqual(g.pickOption(select([["", "--Select--"], ["Amount", "$"], ["Percent", "%"]]), "$"), "Amount");
});

test("a form with no % option is left alone", () => {
    assert.strictEqual(g.pickOption(select([["", "--Select--"], ["M", "Mandatory"], ["S", "Suggested"]]), "%"), undefined);
});

test("percentages and frequencies match as before", () => {
    const pct = select([["", "--Select--"], ["80", "80 %"], ["0", "0"]]);
    assert.strictEqual(g.pickOption(pct, "80%"), "80");
    assert.strictEqual(g.pickOption(pct, "0"), "0");
    assert.strictEqual(g.pickOption(select([["a", "1X3 Years"], ["b", "1X24Months"]]), "1X3Year"), "a");
});
