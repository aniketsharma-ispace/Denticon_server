// DD INS after the website change (12/23). A code the patient cannot use shows
// "This procedure is covered only for: ages under 16." on its card in place of
// the plan's limitation (benefits/benefits-usage), so each code also says what
// the website shows: that sentence, and the line of its Download summary PDF.
// Synthetic data. Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SRC = fs.readFileSync(path.join(__dirname, "..", "..", "Extension", "content_DD_INS.js"), "utf8");
const UNDER_16 = "This procedure is covered only for: ages under 16.";
const SEALANT = "Benefit is limited to once per tooth within a 24 month period";
const LIFETIME = "Benefit is limited to once per lifetime";

function load() {
    const m = SRC.match(/\/\/ <ddins-benefits>([\s\S]*?)\/\/ <\/ddins-benefits>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(`
        const clean = (s) => (s || "").trim().replace(/\\s+/g, ' ');
        const NETWORK_CODES = { ppo: "##PPO", premier: "##PMR", oon: "##NP" };
        const NETWORK_CHOICES = [];
        const UNRECOGNIZED_CODE = "This procedure code could not be recognized.";
    ` + m[1] + "\nthis.run = benefitsFromCaptured; this.usageFrom = usageFrom;", sandbox);
    return sandbox;
}

const limit = (text, networksApplicable = "##NP,##PMR,##PPO") => ({
    networksApplicable, frequencyLimitationText: text,
    sexAgeToothCode: [{ sexAgeCodeDescription: "Child up to and not including age 16" }],
});
const procedure = (code, limitation, inSummary) => ({
    code, description: code, limitation, iVRSuppressionIndicator: !inSummary,
    network: ["##PPO", "##PMR", "##NP"].map(n => ({ code: n, coverageDetail: [{ benefitCoverageLevel: "100.00", amountType: "PERCENT" }] })),
});
const usage = (...procedures) => ({ enrolleeId: "1", benefitsUsage: [{ treatments: [{ procedureClass: [{ procedure: procedures }] }] }] });

function run(procedures, usageBody) {
    const out = load().run(procedures.map(p => p.code), {
        pkg: { member: { defaultNetwork: "##PPO" }, networksAllowed: [], treatment: [{ procedureClass: [{ procedure: procedures }] }] },
        other: { treatment: [] }, history: { procedures: [] }, usage: usageBody,
    }, "ppo");
    return Object.fromEntries(out.answers.map(a => [a.code, a]));
}

test("each code says what its card and the summary show", () => {
    const a = run([
        procedure("D1351", [limit(SEALANT), limit(SEALANT)], true),
        procedure("D1206", [limit(SEALANT)], true),
        procedure("D1510", [limit(LIFETIME)], false),
        procedure("D0120", [limit(LIFETIME)], true),
    ], usage({ code: "D1351", notApplicableReason: UNDER_16 }, { code: "D1206", notApplicableReason: UNDER_16 },
             { code: "D1510", notApplicableReason: "This procedure is covered only for: Dependents Only." }, { code: "D0120" }));
    const shows = Object.fromEntries(Object.entries(a).map(([c, x]) => [c, [x.not_applicable_reason, x.summary_limitation]]));
    assert.deepStrictEqual(shows, {
        D1351: [UNDER_16, "Limitations apply"],
        D1206: [UNDER_16, SEALANT],
        D1510: ["This procedure is covered only for: Dependents Only.", ""],
        D0120: ["", LIFETIME],
    });
    assert.strictEqual(a.D1510.rows[0].limitation, LIFETIME); // the plan's own limit is still exported
});

test("limits of another network do not count in the summary line", () => {
    const a = run([procedure("D1351", [limit(SEALANT), limit(LIFETIME, "##NP")], true)], usage({ code: "D1351" }));
    assert.strictEqual(a.D1351.summary_limitation, SEALANT);
});

test("without the usage answer the card's sentence is left out, not reported as empty", () => {
    const a = run([procedure("D1510", [limit(LIFETIME)], false)], null);
    assert.ok(!("not_applicable_reason" in a.D1510));
});

test("the usage answer: this patient's only, and a refusal ends the wait", () => {
    const { usageFrom } = load(), body = usage({ code: "D1510" });
    assert.strictEqual(usageFrom(undefined, "1").settled, false);
    assert.strictEqual(usageFrom({ status: 200, body }, "1").body, body);
    assert.strictEqual(usageFrom({ status: 200, body }, "2").settled, false);
    assert.deepStrictEqual({ ...usageFrom({ status: 500, body: null, failed: true }, "1") }, { settled: true, body: null });
    assert.deepStrictEqual({ ...usageFrom({ status: 204, body: null, empty: true }, "1") }, { settled: true, body: null });
});

test("the page hook keeps benefits-usage", () => {
    const watched = new RegExp(SRC.match(/const WATCHED = \/(.*)\/;/)[1]);
    const key = u => { const m = u.match(watched); return m && (m[1] || m[2]); };
    assert.strictEqual(key("/provider-tools/v2/api/benefits/benefits-usage"), "benefits-usage");
    assert.strictEqual(key("/provider-tools/v2/api/benefits/benefits-package?x=1"), "benefits-package");
    assert.strictEqual(key("/provider-tools/v2/api/treatment-history"), "treatment-history");
});
