// DD RI and DD NJ: look up only the saved client's codes (12/09, user). The
// popup sends the client and its codes with START_CRAWL.
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function load(file, href, hostname) {
    const noop = () => {};
    const loc = { href, hostname, origin: `https://${hostname}`, pathname: "/" };
    const sandbox = {
        console: { log: noop, warn: noop, error: noop, info: noop },
        setTimeout: noop, clearTimeout: noop, setInterval: noop,
        window: { location: loc, addEventListener: noop }, location: loc,
        document: { querySelector: () => null, querySelectorAll: () => [], addEventListener: noop, body: null },
        chrome: { storage: { local: { get: noop, set: noop, remove: noop } },
                  runtime: { id: "x", sendMessage: noop, onMessage: { addListener: noop } } },
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(path.join(EXT, "client_codes.js"), "utf8"), sandbox);
    vm.runInNewContext(fs.readFileSync(path.join(EXT, file), "utf8"), sandbox, { filename: file });
    return sandbox;
}

const plain = v => JSON.parse(JSON.stringify(v));

for (const [file, href, host] of [
    ["content_DD_RI.js", "https://www.deltadentalri.com/x", "www.deltadentalri.com"],
    ["content_D_NJ.js", "https://www.deltadentalnj.com/x", "www.deltadentalnj.com"],
]) {
    test(`${file}: Smile Partners looks up exactly its codes`, () => {
        const t = load(file, href, host);
        const smile = plain(t.IAP_CLIENT_CODES.find(c => c.id === 26).codes);
        const picked = t.clientCrawlCodes({ command: "START_CRAWL", client: { id: 26, name: "Smile Partners" }, clientCodes: smile });
        assert.deepStrictEqual(plain(picked.client), { id: 26, name: "Smile Partners" });
        assert.deepStrictEqual(plain(picked.codes), smile);
    });
    test(`${file}: no codes sent looks up the full list`, () => {
        const t = load(file, href, host);
        for (const msg of [{ command: "START_CRAWL" }, null, { command: "START_CRAWL", client: { id: 0, name: "Other" }, clientCodes: [] }]) {
            assert.strictEqual(t.clientCrawlCodes(msg).codes, null);
        }
    });
}
