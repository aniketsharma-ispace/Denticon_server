"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function loadNetworkHelpers() {
    const file = path.join(EXT, "content_sabrina.js");
    let api = null;
    const sandbox = {
        Date,
        window: { __IAP_SABRINA_TEST_HOOK__: value => { api = value; } },
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    assert.ok(api, "Sabrina network test hook not called");
    return api;
}

test("Riccobene recognizes its Insurance Details section without an IN OR OON field", () => {
    const { insuranceDetailsProbe } = loadNetworkHelpers();
    const networkField = { name: "insuranceDetails.network" };
    const riccobeneField = { name: "insuranceDetails.groupName" };

    assert.strictEqual(insuranceDetailsProbe("17", null, riccobeneField), riccobeneField);
    assert.strictEqual(insuranceDetailsProbe("17", networkField, riccobeneField), networkField);
    assert.strictEqual(insuranceDetailsProbe("11", null, riccobeneField), null);
});

test("only Riccobene may proceed without a Sabrina network field, and only if its section opened", () => {
    const { insuranceNetworkGate } = loadNetworkHelpers();

    assert.strictEqual(insuranceNetworkGate("17", false, false).ok, true);
    assert.strictEqual(insuranceNetworkGate("17", true, false).ok, false);
    assert.strictEqual(insuranceNetworkGate("11", false, false).ok, false);
    assert.strictEqual(insuranceNetworkGate("11", false, true).ok, true);
    assert.match(insuranceNetworkGate("11", false, false).message, /Check the Client setting/);
    assert.doesNotMatch(insuranceNetworkGate("11", false, false).message, /pick IN OR OON/i);
});

test("the selected Settings client is used when the page has no client ID", () => {
    const { effectiveClientId, insuranceDetailsProbe, insuranceNetworkGate } = loadNetworkHelpers();
    const groupName = { name: "insuranceDetails.groupName" };
    const id = effectiveClientId("", "", "riccobene");

    assert.strictEqual(id, "17");
    assert.strictEqual(insuranceDetailsProbe(id, null, groupName), groupName);
    assert.strictEqual(insuranceNetworkGate(id, false, false).ok, true);
    assert.strictEqual(effectiveClientId("11", "", "riccobene"), "11");
    assert.strictEqual(effectiveClientId("", "other", "riccobene"), "");
});

test("a missing network on a fieldless Riccobene form instructs the user to recrawl", () => {
    const { missingNetworkChoiceMessage } = loadNetworkHelpers();

    assert.match(missingNetworkChoiceMessage("17", false), /Re-scrape the portal with the network selected/);
    assert.strictEqual(missingNetworkChoiceMessage("17", true), "");
});
