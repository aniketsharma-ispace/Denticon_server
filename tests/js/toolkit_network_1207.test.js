// DD Toolkit extension, provider network pop-up (12/07, user).
// A plan with "Michigan TriState Advantage" and "Nonparticipating Dentist" and no
// PPO / Premier could not be crawled: every name that is not exactly PPO or
// Premier counted as Non-participating. The pop-up now offers the plan's own
// networks; only a non-participating name is Out, every other network is In.
// Option A (user): an in-network plan network that is neither PPO nor Premier is
// exported as selected_network "PPO Dentist", its real name in plan_network.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

function load() {
    const file = path.join(__dirname, "..", "..", "Extension", "content_DD_Toolkit.js");
    let api = null;
    const sandbox = { console, setTimeout, clearTimeout, __DDTK_TEST_HOOK__: fns => { api = fns; } };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    assert.ok(api, "test hook not called");
    return api;
}

const TRISTATE = [{ name: "Michigan TriState Advantage" }, { name: "Nonparticipating Dentist" }];
const THREE = [{ name: "PPO Dentist" }, { name: "Premier Dentist" }, { name: "Nonparticipating Dentist" }];
const NON_PPO = [{ name: "PPO Dentist" }, { name: "Nonparticipating Dentist", alternateName: "Non-PPO Dentist" }];
const MN = [{ name: "PPO Dentist" }, { name: "MN Non-NPF Non Par Dentist" }];

const eq = (a, b) => assert.deepStrictEqual(JSON.parse(JSON.stringify(a)), b);
const keys = (t, networks) => t.popupNetworkChoices(networks).map(c => `${c.key}:${c.name}`);

test("pop-up lists the plan's own networks", () => {
    const t = load();
    eq(keys(t, TRISTATE), ["other:Michigan TriState Advantage", "oon:Nonparticipating Dentist"]);
    eq(keys(t, THREE), ["ppo:PPO Dentist", "premier:Premier Dentist", "oon:Nonparticipating Dentist"]);
    eq(keys(t, NON_PPO), ["ppo:PPO Dentist", "oon:Nonparticipating Dentist"]);
    eq(keys(t, MN), ["ppo:PPO Dentist", "oon:MN Non-NPF Non Par Dentist"]);
});

test("only a non-participating name is Out", () => {
    const t = load();
    const inNet = t.popupNetworkChoices(TRISTATE).map(c => c.inNetwork);
    eq(inNet, [true, false]);
    eq(t.popupNetworkChoices(THREE).map(c => c.inNetwork), [true, true, false]);
});

test("no network list: the three fixed choices", () => {
    const t = load();
    eq(keys(t, []), ["ppo:PPO Dentist", "premier:Premier Dentist", "oon:Nonparticipating Dentist"]);
});

test("TriState pick matches TriState only and exports as PPO Dentist (option A)", () => {
    const t = load();
    t.useSelectedNetwork("other", { name: "Michigan TriState Advantage" });
    assert.strictEqual(t.isSelectedNetworkName("Michigan TriState Advantage"), true);
    assert.strictEqual(t.isSelectedNetworkName({ name: "Michigan TriState Advantage" }), true);
    assert.strictEqual(t.isSelectedNetworkName("Nonparticipating Dentist"), false);
    assert.strictEqual(t.isSelectedNetworkName("PPO Dentist"), false);
    eq(t.exportNetworkFields({ networks: TRISTATE }), {
        selected_network: "PPO Dentist", network_choice: "other", plan_network: "Michigan TriState Advantage"
    });
    eq(t.selectedNetworkTabNames({ networks: TRISTATE }), ["michigan tristate advantage"]);
});

test("Non-participating pick on the TriState plan leaves TriState out", () => {
    const t = load();
    t.useSelectedNetwork("oon", { name: "Nonparticipating Dentist" });
    assert.strictEqual(t.isSelectedNetworkName("Nonparticipating Dentist"), true);
    assert.strictEqual(t.isSelectedNetworkName("Michigan TriState Advantage"), false);
    eq(t.exportNetworkFields({ networks: TRISTATE }), {
        selected_network: "Nonparticipating Dentist", network_choice: "oon", plan_network: "Nonparticipating Dentist"
    });
});

test("Non-PPO tab: the pick matches either spelling", () => {
    const t = load();
    t.useSelectedNetwork("oon", NON_PPO[1]);
    assert.strictEqual(t.isSelectedNetworkName("Non-PPO Dentist"), true);
    assert.strictEqual(t.isSelectedNetworkName("Nonparticipating Dentist"), true);
    assert.strictEqual(t.isSelectedNetworkName("PPO Dentist"), false);
    eq(t.selectedNetworkTabNames({ networks: NON_PPO }), ["nonparticipating dentist", "non-ppo dentist"]);
});

test("ordinary plans unchanged", () => {
    const t = load();
    t.useSelectedNetwork("premier");
    assert.strictEqual(t.isSelectedNetworkName("Premier Dentist"), true);
    assert.strictEqual(t.isSelectedNetworkName("PPO Dentist"), false);
    assert.strictEqual(t.isSelectedNetworkName("Nonparticipating Dentist"), false);
    eq(t.exportNetworkFields({ networks: THREE }), {
        selected_network: "Premier Dentist", network_choice: "premier", plan_network: "Premier Dentist"
    });
    t.useSelectedNetwork("oon");
    assert.strictEqual(t.isSelectedNetworkName("MN Non-NPF Non Par Dentist"), true);
    assert.strictEqual(t.isSelectedNetworkName("PPO Dentist"), false);
});

test("an in-network pick without a plan network is refused", () => {
    const t = load();
    assert.throws(() => t.useSelectedNetwork("other"), /network/i);
});
