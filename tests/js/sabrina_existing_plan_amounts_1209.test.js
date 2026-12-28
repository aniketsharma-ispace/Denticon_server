// Sabrina Fill Form, "Fill as Existing plan" (12/09, DD Toolkit 377960944):
// Sabrina clears a used / met amount the plan amount beside it doesn't cover
// (a blank plan amount counts as 0), so Yearly Max Used 128.80 was thrown away
// on a plan whose form had no Yearly Max. The plan amount is filled too, only
// where the form has it blank.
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
    const m = src.match(/\/\/ <existing-plan-amounts>([\s\S]*?)\/\/ <\/existing-plan-amounts>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(m[1] + "\nthis.existingPlanAmounts = existingPlanAmounts;", sandbox);
    return sandbox.existingPlanAmounts;
}

const FIELDS = [
    { name: "insuranceDetails.yearlyMaxAmount", value: "3000", level: "plan" },
    { name: "benefitsInfo.yearlyMaxUsed", value: "128.80", level: "appointment" },
    { name: "insuranceDetails.individualDeductible", value: "0", level: "plan",
      field_labels: ["Individual Deductible($)"] },
    { name: "benefitsInfo.individualMetAmount", value: "0", level: "appointment" },
    { name: "insuranceDetails.familyDeductible", value: "150", level: "plan" },
    { name: "benefitsInfo.familyMetAmount", value: "75", level: "appointment" },
    { name: "insuranceDetails.planType", value: "PPO", level: "plan" },
];
const names = r => r.map(f => f.name);

test("plan amounts the form has blank are filled with the used amounts", () => {
    const pick = load();
    assert.deepStrictEqual(names(pick(FIELDS, () => true)), [
        "insuranceDetails.yearlyMaxAmount", "insuranceDetails.individualDeductible",
        "insuranceDetails.familyDeductible"]);
});

test("a plan amount already on the form stays", () => {
    const pick = load();
    assert.deepStrictEqual(names(pick(FIELDS, f => f.name !== "insuranceDetails.yearlyMaxAmount")), [
        "insuranceDetails.individualDeductible", "insuranceDetails.familyDeductible"]);
});

test("no used amount sent: its plan amount is not filled; other plan fields never", () => {
    const pick = load();
    const only = FIELDS.filter(f => f.name !== "benefitsInfo.familyMetAmount");
    assert.deepStrictEqual(names(pick(only, () => true)), [
        "insuranceDetails.yearlyMaxAmount", "insuranceDetails.individualDeductible"]);
});

test("blank checks receive the whole plan field for label-based lookup", () => {
    const pick = load();
    const checked = [];
    pick(FIELDS, f => {
        checked.push(f);
        return f.field_labels && f.field_labels.includes("Individual Deductible($)");
    });
    assert.equal(checked.some(f => f.name === "insuranceDetails.individualDeductible"), true);
});
