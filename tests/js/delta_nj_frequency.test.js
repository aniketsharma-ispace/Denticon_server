"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const source = fs.readFileSync(
    path.join(__dirname, "..", "..", "Extension", "content_D_NJ.js"),
    "utf8"
);
const helperStart = source.indexOf("const isFrequencyLine = ");
const helperEnd = source.indexOf("const sleep =", helperStart);
assert.ok(helperStart >= 0 && helperEnd > helperStart, "frequency-line matcher not found");
const helper = source.slice(helperStart, helperEnd);

const context = {};
vm.runInNewContext(`
    const clean = (s) => (s || "").trim().replace(/\\s+/g, ' ');
    ${helper}
    this.isFrequencyLine = isFrequencyLine;
`, context);

test("captures the two DD NJ as-needed frequency phrases", () => {
    assert.strictEqual(context.isFrequencyLine("Whenever Necessary"), true);
    assert.strictEqual(context.isFrequencyLine("As often as necessary"), true);
});

test("does not mistake plan-pay, deductible, or N/A text for a frequency", () => {
    assert.strictEqual(context.isFrequencyLine("Plan Pays 100%"), false);
    assert.strictEqual(context.isFrequencyLine("No Deductible"), false);
    assert.strictEqual(context.isFrequencyLine("N/A"), false);
});
