// DD INS crawl, review 12/15 (Smile Partners).
//  - Appt 372993: a "Manual deny" claim (07/15/2024) filled D0210 / D1206 service
//    dates; only "System denied" was skipped. The card says None.
//  - Appt 376906: ortho is PPO only. Under Non-Delta Dental Dentist the search
//    answers D8080 / D8090 "could not be recognized", but the export gave them
//    the plan's description with N/A, so the audit never read them as not covered.
// Synthetic data. Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load() {
    const file = path.join(__dirname, "..", "..", "Extension", "content_DD_INS.js");
    const src = fs.readFileSync(file, "utf8");
    const m = src.match(/\/\/ <ddins-benefits>([\s\S]*?)\/\/ <\/ddins-benefits>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    const prelude = `
        const clean = (s) => (s || "").trim().replace(/\\s+/g, ' ');
        const NETWORK_CODES = { ppo: "##PPO", premier: "##PMR", oon: "##NP" };
        const NETWORK_CHOICES = [];
        const UNRECOGNIZED_CODE = "This procedure code could not be recognized.";
    `;
    vm.runInNewContext(prelude + m[1] + "\nthis.benefitsFromCaptured = benefitsFromCaptured;", sandbox);
    return sandbox;
}

const procedure = (code, networks) => ({
    code,
    description: `Procedure ${code}`,
    network: networks.map(n => ({ code: n, coverageDetail: [{ benefitCoverageLevel: "50.00", amountType: "PERCENT" }] })),
    limitation: [],
});

function captured(services) {
    return {
        pkg: {
            member: { defaultNetwork: "##PPO" },
            networksAllowed: [],
            treatment: [{ procedureClass: [{ procedure: [
                procedure("D0210", ["##PPO", "##PMR", "##NP"]),
                procedure("D8080", ["##PPO"]),
            ] }] }],
        },
        other: { treatment: [] },
        history: { procedures: [{ code: "D0210", services }] },
    };
}

test("a manually denied claim is not a service date", () => {
    const g = load();
    const out = g.benefitsFromCaptured(["D0210"], captured([
        { serviceDate: "07/15/2024", statusCodeDescription: "Manual deny" },
        { serviceDate: "07/24/2025", statusCodeDescription: "System denied" },
        { serviceDate: "10/27/2026", statusCodeDescription: "System approved" },
    ]), "ppo");
    assert.strictEqual(out.answers[0].rows[0].service_date, "10/27/2026");
});

test("only denied claims: the card's None", () => {
    const g = load();
    const out = g.benefitsFromCaptured(["D0210"], captured([
        { serviceDate: "07/15/2024", statusCodeDescription: "Manual deny" },
    ]), "ppo");
    assert.strictEqual(out.answers[0].rows[0].service_date, "None");
});

test("a plan procedure without the picked network is 'could not be recognized'", () => {
    const g = load();
    const out = g.benefitsFromCaptured(["D8080"], captured([]), "oon");
    const answer = out.answers[0];
    assert.strictEqual(answer.benefit_level, "N/A");
    assert.strictEqual(answer.rows[0].description, "This procedure code could not be recognized.");
    assert.deepStrictEqual([...out.unrecognized], ["D8080"]);
});

test("the same procedure under its own network keeps its benefit", () => {
    const g = load();
    const out = g.benefitsFromCaptured(["D8080"], captured([]), "ppo");
    assert.strictEqual(out.answers[0].benefit_level, "50%");
    assert.strictEqual(out.answers[0].rows[0].description, "Procedure D8080");
});
