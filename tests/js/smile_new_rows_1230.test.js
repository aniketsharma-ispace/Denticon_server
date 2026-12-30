// Smile Partners' Fill Form got rows for D0367, D4212 and D7953 (12/30):
// its code list has them, each payer list that filters by code knows them, and
// the panel still knows Smile's form by its rows (D0367 used to mean Star's).
// Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");
const read = f => fs.readFileSync(path.join(EXT, f), "utf8");
const NEW = ["D0367", "D4212", "D7953"];

test("Smile Partners' code list has the new rows", () => {
    const box = {};
    box.globalThis = box;
    vm.runInNewContext(read("client_codes.js"), box);
    const smile = box.IAP_CLIENT_CODES.find(c => c.id === 26).codes;
    for (const code of NEW) assert.ok(smile.includes(code), code);
});

test("the payer lists that filter the client's codes know the new rows", () => {
    const listIn = (file, re) => {
        const m = read(file).match(re);
        assert.ok(m, `${file}: list not found`);
        return m[0];
    };
    const lists = {
        aetna: listIn("content_aetna.js", /const PROCEDURE_CODES = \[[\s\S]*?\n\];/),
        cigna: listIn("content_cigna.js", /const CIGNA_ALL_PROCEDURE_CODES = \[[\s\S]*?\n\];/),
        guardian: listIn("content_guardian.js", /const BATCH_1 = [\s\S]*?const CODE_BATCHES/),
        toolkit: listIn("content_DD_Toolkit.js", /const SUPPLEMENTAL_PROCEDURE_CODES = .*/) +
            JSON.stringify(read("toolkit_requirements.generated.js").match(/"mandatory_codes":\s*\[[^\]]*\]/)),
    };
    for (const [payer, list] of Object.entries(lists)) {
        for (const code of NEW) assert.ok(list.includes(code), `${payer}: ${code}`);
    }
});

function clientByRows(codes) {
    const src = read("content_sabrina.js");
    const part = src.slice(src.indexOf("  const FORM_ROWS = {"), src.indexOf("  // \"rows\" when known by the form's rows"));
    const names = codes.flatMap(c => [`x_${c}_percentage`, `x_${c}_frequency`]);
    const box = {
        document: {
            querySelector: sel => {
                const [, op, v] = sel.match(/^\[name([$*])="([^"]*)" i\]$/);
                return names.find(n => (op === "$" ? n.endsWith(v) : n.includes(v))) || null;
            },
        },
    };
    vm.runInNewContext(part + "\nthis.got = clientByRows();", box);
    return box.got;
}

test("Smile's form is still known by its rows with D0367 on it, and Star's by its own", () => {
    const smile = ["D1510", "D2160", "D2980", "D5899", "D5995", "D6750"];
    assert.strictEqual(clientByRows(smile), "26");
    assert.strictEqual(clientByRows([...smile, ...NEW]), "26");
    assert.strictEqual(clientByRows(["D0367", "D0230", "D0240", "D1120", "D2331", "D9222"]), "19");
});
