// Scrape upload retry (12/30). On 12/29 the BPO saw "Scrape finished but was
// NOT sent to the server: Cannot reach the Insurance Auditor server" and
// "Server answered 500" in Chrome and Firefox; a server restart takes it down
// for about 10 seconds. The scrape is now sent up to 4 times over about 25
// seconds when the server can't be reached or fails (5xx), with a "trying
// again" note after the first miss. A refusal (4xx) is final.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const SRC = fs.readFileSync(path.join(__dirname, "..", "..", "Extension", "scrape_delivery.js"), "utf8");

// Loads scrape_delivery.js with a fake browser. `answers` is what each fetch
// gets: "down" (no connection) or [status, body].
function load(answers) {
    const seen = { fetches: 0, waits: [], notes: [], listener: null };
    const store = {};
    const sandbox = {
        chrome: {
            storage: { local: {
                get: async keys => { const o = {}; keys.forEach(k => { if (k in store) o[k] = store[k]; }); return o; },
                set: async o => { Object.assign(store, o); },
                remove: async k => { delete store[k]; },
            } },
            runtime: { onMessage: { addListener: fn => { seen.listener = fn; } } },
            scripting: { executeScript: async opts => { seen.notes.push(opts.args); } },
        },
        fetch: async () => {
            const a = answers[Math.min(seen.fetches, answers.length - 1)];
            seen.fetches += 1;
            if (a === "down") throw new TypeError("Failed to fetch");
            return { ok: a[0] < 400, status: a[0], json: async () => { if (a[1] === null) throw new Error("no JSON"); return a[1]; } };
        },
        setTimeout: (fn, ms) => { seen.waits.push(ms); Promise.resolve().then(fn); },
        Promise, Object, JSON, String, Error, TypeError, Date, encodeURIComponent,
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(SRC, sandbox);
    seen.send = () => new Promise(resolve => seen.listener(
        { type: "SCRAPE_DONE", carrier: "cigna", data: { patient: { name: "Test Patient" } } },
        { tab: { id: 1 }, frameId: 0 }, resolve));
    return seen;
}

const SAVED = [200, { id: 5, carrier: "cigna", member_id: "W000111222", dob: "02/03/1990" }];

test("server up: sent at once, no waiting note", async () => {
    const s = load([SAVED]);
    const r = await s.send();
    assert.strictEqual(r.ok, true);
    assert.strictEqual(s.fetches, 1);
    assert.deepStrictEqual(s.waits, []);
    assert.deepStrictEqual(s.notes.map(n => n[1]), ["ok"]);
});

test("server restarting (down twice): sent on the third try, after 3 s and 7 s", async () => {
    const s = load(["down", "down", SAVED]);
    const r = await s.send();
    assert.strictEqual(r.ok, true);
    assert.strictEqual(s.fetches, 3);
    assert.deepStrictEqual(s.waits, [3000, 7000]);
    assert.deepStrictEqual(s.notes.map(n => n[1]), ["wait", "ok"]);
    assert.match(s.notes[0][0], /Trying again for up to 25 seconds/);
    assert.match(s.notes[1][0], /^Sent to the server: cigna scrape for member W000111222/);
});

test("server crash (500, no message) then up: sent on the second try", async () => {
    const s = load([[500, null], SAVED]);
    const r = await s.send();
    assert.strictEqual(r.ok, true);
    assert.strictEqual(s.fetches, 2);
    assert.deepStrictEqual(s.waits, [3000]);
});

test("server down the whole time: 4 tries over 25 s, then the error note says so", async () => {
    const s = load(["down"]);
    const r = await s.send();
    assert.strictEqual(r.ok, false);
    assert.strictEqual(s.fetches, 4);
    assert.deepStrictEqual(s.waits, [3000, 7000, 15000]);
    assert.deepStrictEqual(s.notes.map(n => n[1]), ["wait", "error"]);
    assert.match(s.notes[1][0], /^Scrape finished but was NOT sent to the server \(tried 4 times\): Cannot reach the Insurance Auditor server at http:\/\/10\.30\.10\.67:8000/);
    assert.match(s.notes[1][0], /Download button to save the JSON\.$/);
});

test("refused (422 with a reason): no retry, the reason shown as before", async () => {
    const s = load([[422, { detail: "This portal export states neither a member ID nor a DOB, so it cannot be matched to a Fill Form." }]]);
    const r = await s.send();
    assert.strictEqual(r.ok, false);
    assert.strictEqual(s.fetches, 1);
    assert.deepStrictEqual(s.waits, []);
    assert.deepStrictEqual(s.notes.map(n => n[1]), ["error"]);
    assert.match(s.notes[0][0], /^Scrape finished but was NOT sent to the server: This portal export states neither/);
});

test("validation error (422, no text): still final", async () => {
    const s = load([[422, { detail: [{ type: "missing" }] }], SAVED]);
    const r = await s.send();
    assert.strictEqual(r.ok, false);
    assert.strictEqual(s.fetches, 1);
});
