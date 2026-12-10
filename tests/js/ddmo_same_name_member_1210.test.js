// DD MO crawl, a dependent with the subscriber's name (12/10, Observations -
// 10 December, appointment 360512: "scraping information of subscriber instead
// of patient (same name for sub and patient)"). The member shown on screen was
// confirmed by first and last name only, so the subscriber's record (Self)
// passed for the dependent's. The confirmed record must also have the role the
// radios show: Dependent → not Self, Subscriber → Self.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load() {
    const file = path.join(__dirname, "..", "..", "Extension", "content_DD_MO.js");
    const src = fs.readFileSync(file, "utf8");
    const m = src.match(/\/\/ <ddmo-member-role>([\s\S]*?)\/\/ <\/ddmo-member-role>/);
    assert.ok(m, "markers not found");
    const sandbox = {};
    vm.runInNewContext(m[1] + "\nthis.roleMatches = roleMatches;", sandbox);
    return sandbox;
}

const self = { firstName: "ALEX", lastName: "SAMPLE", relationshipDescription: "Self" };
const child = { firstName: "ALEX", lastName: "SAMPLE", relationshipDescription: "Child" };

test("a dependent shown on screen never matches the subscriber's Self record", () => {
    const g = load();
    assert.strictEqual(g.roleMatches(self, "dependent"), false);
    assert.strictEqual(g.roleMatches(child, "dependent"), true);
    assert.strictEqual(g.roleMatches({ relationshipDescription: "Spouse" }, "dependent"), true);
});

test("the subscriber shown on screen matches only a Self record", () => {
    const g = load();
    assert.strictEqual(g.roleMatches(self, "subscriber"), true);
    assert.strictEqual(g.roleMatches(child, "subscriber"), false);
});

test("an unknown role or relationship does not block the match", () => {
    const g = load();
    assert.strictEqual(g.roleMatches(self, null), true);
    assert.strictEqual(g.roleMatches({ firstName: "ALEX" }, "dependent"), true);
    assert.strictEqual(g.roleMatches({ relationshipDescription: "" }, "subscriber"), true);
});
