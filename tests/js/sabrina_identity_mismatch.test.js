"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const EXT = path.join(__dirname, "..", "..", "Extension");

function loadMismatchDetails() {
    const file = path.join(EXT, "content_sabrina.js");
    let api = null;
    const sandbox = {
        Date,
        window: { __IAP_SABRINA_TEST_HOOK__: value => { api = value; } },
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    assert.ok(api, "Sabrina mismatch test hook not called");
    return api;
}

function loadDeliveryHandler(carrier) {
    const file = path.join(EXT, "scrape_delivery.js");
    let listener;
    const sandbox = {
        URLSearchParams,
        location: { protocol: "moz-extension:" },
        chrome: {
            storage: {
                local: {
                    async get() {
                        return {
                            iapSettings: { serverUrl: "http://localhost", client: "smile_partners" },
                            iapLastScrape: {
                                id: 8,
                                carrier,
                                member_id: "PORTAL-123",
                                dob: "01/02/2000",
                            },
                        };
                    },
                },
            },
            runtime: { onMessage: { addListener(callback) { listener = callback; } } },
        },
        fetch: async () => ({
            ok: false,
            status: 409,
            async json() { return { detail: "Scrape belongs to another patient." }; },
        }),
    };
    sandbox.globalThis = sandbox;
    vm.runInNewContext(fs.readFileSync(file, "utf8"), sandbox, { filename: file });
    assert.ok(listener, "scrape delivery listener not registered");
    return new Promise(resolve => {
        listener(
            { type: "IAP_GET_PREFILL", member_id: "FORM-456", dob: "03/04/2001" },
            {},
            resolve
        );
    });
}

test("identity mismatch details identify mismatched member ID and DOB", () => {
    const { identityMismatchDetails } = loadMismatchDetails();
    assert.deepStrictEqual(
        JSON.parse(JSON.stringify(identityMismatchDetails(
            "FORM-456", "3/4/2001", "PORTAL-123", "2000-01-02"
        ))),
        [
            {
                label: "MEMBER#",
                status: "mismatch",
                value: "Fill Form: FORM-456; portal: PORTAL-123",
            },
            {
                label: "Patient DOB",
                status: "mismatch",
                value: "Fill Form: 03/04/2001; portal: 01/02/2000",
            },
        ]
    );
    assert.deepStrictEqual(
        JSON.parse(JSON.stringify(identityMismatchDetails(
            "FORM-456", "03/04/2001", "FORM456", "3/4/2001"
        ))),
        []
    );
});

test("details mismatch banner is limited to Delta Dental NJ on Smile Partners forms", () => {
    const { ddNjSmilePartnersMismatchMessage } = loadMismatchDetails();

    assert.match(
        ddNjSmilePartnersMismatchMessage("delta_dental_nj", "26"),
        /^DETAILS MISMATCH:/
    );
    assert.strictEqual(ddNjSmilePartnersMismatchMessage("delta_dental_nj", "11"), null);
    assert.strictEqual(ddNjSmilePartnersMismatchMessage("metlife", "26"), null);
});

test("prefill 409 carries identity mismatch metadata only for Delta Dental NJ", async () => {
    const nj = await loadDeliveryHandler("delta_dental_nj");
    assert.strictEqual(nj.identityMismatch.carrier, "delta_dental_nj");
    assert.strictEqual(nj.identityMismatch.portal_member_id, "PORTAL-123");
    assert.strictEqual(nj.identityMismatch.form_member_id, "FORM-456");

    const other = await loadDeliveryHandler("aetna");
    assert.strictEqual(other.identityMismatch, undefined);
});
