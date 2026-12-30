window.__content_aetna_loaded = true;
console.log("[Aetna] content script loaded on: " + window.location.href);

const clean = (s) => (s || "").trim().replace(/\s+/g, ' ');

// ══════════════════════════════════════════════════════════════════════════
// CLAIMCONNECT CRAWL FLOW — manual member selection -> procedure search -> results
// Existing extraction/output behavior below is intentionally kept intact.
// ══════════════════════════════════════════════════════════════════════════

// Every code a Sabrina client's sheet reads: the portal is scraped before
// anyone knows whose Fill Form it will fill, so one search asks for all of them
// (each client's fill reads only its own rows).
const PROCEDURE_CODES = [
    // Smile Partners
    "D0220","D0120","D0140","D0150","D0210","D0330","D0274","D1110","D1206",
    "D1208","D1351","D1510","D2160","D2391","D2740","D2950","D2980","D3310",
    "D4260","D4341","D4346","D4355","D4381","D4910","D5110","D5212","D5899",
    "D6010","D6750","D7140","D7210","D9110","D9230","D9243","D9944","D5995",
    "D6057","D6058","D9310","D8080","D8090",
    // Star Dental's sheet rows not above (BPO data check 11/27: 37 of its 72
    // code rows were never requested, so half its grid stayed blank)
    "D0230","D0240","D1120","D0367","D1516","D2331","D2140","D2610","D2642",
    "D2750","D5511","D5650","D5810","D5821","D5912","D6104","D6190","D6056",
    "D6240","D6245","D9222","D9239","D9612","D9630","D9946","D9947","D3221",
    "D3330","D3346","D3348","D4921","D7230","D7240","D7310","D7953","D8220",
    "D8680",
    // Every other client code row (full list 11/30). D2194 and D2959 are left
    // out: ClaimConnect rejects them as "Invalid codes" and the search fails.
    "D2791","D0180","D0603","D3331","D3320","D3332","D3347","D3351","D3353",
    "D3410","D3421","D3430","D4240","D4249","D4261","D4263","D4264","D4266",
    "D4274","D4320","D6100","D7250","D7220","D7280","D7283","D7285","D7286",
    "D7311","D7320","D7510","D7511","D7951","D7960","D7963","D7970","D9223",
    "D9610","D8020","D8050","D8060","D8070","D4342","D5211","D2954","D2392",
    "D2393","D2394","D6740","D3110","D3220","D3240","D4273","D4275","D4277",
    "D4321","D6013","D6065","D7241","D7961","D0380","D7251","D7921","D7952",
    "D7956","D9945","D2150","D2161","D2961","D4267","D5925","D0272","D1330",
    "D1354","D1575","D2330","D2335","D2929","D2930","D2933","D2934","D2952",
    "D7962","D9244","D9247","D9420","D9920","D0364","D0365","D0366","D0368",
    "D0801","D1352","D5911","D2991","D3425","D7410","D7411","D7450","D7451",
    "D5730","D2920","D6106","D9910","D9911","D0277","D2751","D2931","D5120",
    "D5130","D5140","D5750","D5751","D5225","D5226","D5731","D7111","D6061",
    "D0350","D8670","D0160","D6110","D3120","D2520","D5940","D9311","D8040",
    "D9932","D5510","D7950","D7971","D2620","D5860","D5740","D5982","D6194",
    "D7259","D9430","D8010","D2332","D9245","D9246",
    // Client PDF codes ClaimConnect answered in a test search (12/08)
    "D0431","D2630","D6250","D9934","D0171","D0270","D0351","D0460","D0601",
    "D0602","D1526","D1527","D2510","D2643","D2752","D2794","D5213","D5214",
    "D5520","D5760","D5761","D6059","D6066","D6067","D6242","D6752","D9933",
    "D9935","D9936", "D6069",
    // Smile Partners' Fill Form row added 12/30
    "D4212"
];

// ClaimConnect takes at most 55 codes per search (its box says "including up
// to 55 codes"; more ends in "No Response received - Transaction Terminated"),
// so the codes are searched in batches of at most CODE_BATCH_SIZE. After each batch's benefits
// page is read, the crawl clicks "View Patient", searches the next batch, and
// adds that page's Service Level Benefits rows to the first page's scrape.
const CODE_BATCH_SIZE = 55;

function _codeBatches(codes) {
    codes = codes && codes.length ? codes : PROCEDURE_CODES;
    var n = Math.ceil(codes.length / CODE_BATCH_SIZE);
    var size = Math.ceil(codes.length / n);   // even batches (219 -> 55, 55, 55, 54)
    var out = [];
    for (var i = 0; i < codes.length; i += size) out.push(codes.slice(i, i + size));
    out.push(PREV_MAX_CHECK_CODES.slice());   // last: D0120 on its own
    return out;
}

// "Preventative Included in Yearly Max?" (business rule): D0120 is searched on
// its own as the last search. If that page shows a Maximums section, preventive
// counts toward the yearly max (Yes); no Maximums section means No. The page's
// maximums are kept as d0120_only_search; its rows are not merged again.
const PREV_MAX_CHECK_CODES = ["D0120"];

// The client the operator saved in the popup (client_codes.js has each
// client's codes). The crawl searches only that client's codes, in the order
// above: Smile Partners is 42 codes in one search instead of 219 in four.
// No saved client, or one with no code list, searches every code.
async function _savedClientCodes() {
    var saved = null;
    try {
        saved = (await chrome.storage.local.get("iapScrapeClient")).iapScrapeClient || null;
    } catch (e) {
        console.warn("[Aetna] Could not read the saved client", e);
    }
    var list = (globalThis.IAP_CLIENT_CODES || []).find(function(c) { return saved && c.id === saved.id; });
    if (!list) {
        console.log("[Aetna] No client code list" + (saved ? " for " + saved.name : "") + "; searching every code.");
        return { client: saved, codes: PROCEDURE_CODES.slice() };
    }
    var wanted = new Set(list.codes);
    var codes = PROCEDURE_CODES.filter(function(code) { return wanted.has(code); });
    var unsearched = list.codes.filter(function(code) { return PROCEDURE_CODES.indexOf(code) < 0; });
    console.log("[Aetna] " + list.name + ": searching " + codes.length + " of " + PROCEDURE_CODES.length + " codes" +
        (unsearched.length ? " (not in the Aetna list: " + unsearched.join(", ") + ")" : ""));
    return { client: { id: list.id, name: list.name }, codes: codes };
}

function _crawlCodes(state) {
    return (state && state.procedure_codes && state.procedure_codes.length) ? state.procedure_codes : PROCEDURE_CODES;
}

function _isPrevMaxCheckBatch(state) {
    return (state.code_batch || 0) === (state.code_batch_count || 0) - 1 && (state.code_batch_count || 0) > 1;
}

function _prevMaxCheck(page) {
    var rows = [];
    ["in_network", "out_of_network"].forEach(function(bucket) {
        ((page[bucket] || {}).maximums || []).forEach(function(r) {
            rows.push(Object.assign({ network: bucket }, r));
        });
    });
    return {
        codes: PREV_MAX_CHECK_CODES.slice(),
        maximums_shown: rows.length > 0,
        maximums: rows
    };
}

const CLAIMCONNECT_CRAWL_KEY = "__claimconnect_aetna_crawl_state_v1";

function _getCrawlState() {
    try {
        return JSON.parse(sessionStorage.getItem(CLAIMCONNECT_CRAWL_KEY) || "{}") || {};
    } catch (e) {
        console.warn("[Aetna] Could not read crawl state", e);
        return {};
    }
}

// A crawl with no progress for this long is treated as abandoned.
const CRAWL_IDLE_LIMIT_MS = 2 * 60 * 1000;

function _saveCrawlState(state) {
    if (state && state.running) state.last_step_at = Date.now();
    sessionStorage.setItem(CLAIMCONNECT_CRAWL_KEY, JSON.stringify(state || {}));
}

function _clearCrawlState() {
    sessionStorage.removeItem(CLAIMCONNECT_CRAWL_KEY);
}

function _waitFor(selector, timeoutMs) {
    timeoutMs = timeoutMs || 15000;
    return new Promise(function(resolve, reject) {
        var existing = document.querySelector(selector);
        if (existing) return resolve(existing);

        var done = false;
        var observer = new MutationObserver(function() {
            var el = document.querySelector(selector);
            if (el && !done) {
                done = true;
                observer.disconnect();
                clearTimeout(timer);
                resolve(el);
            }
        });

        observer.observe(document.documentElement, { childList: true, subtree: true });
        var timer = setTimeout(function() {
            if (done) return;
            done = true;
            observer.disconnect();
            reject(new Error("Timed out waiting for " + selector));
        }, timeoutMs);
    });
}

function _legendByText(text) {
    var legends = document.querySelectorAll("legend");
    for (var i = 0; i < legends.length; i++) {
        if (clean(legends[i].textContent).toLowerCase() === text.toLowerCase()) return legends[i];
    }
    return null;
}

function _tableBelowLegend(text) {
    var legend = _legendByText(text);
    if (!legend) return null;
    var container = legend.parentElement;
    return container ? container.querySelector("table") : null;
}

function _keyFromLabel(label) {
    return clean(label).replace(/:$/, "").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "");
}

function _extractLabeledTable(legendText) {
    var table = _tableBelowLegend(legendText);
    var result = {};
    if (!table) return result;

    var rows = table.querySelectorAll("tr");
    rows.forEach(function(row) {
        var cells = Array.from(row.querySelectorAll(":scope > td"));
        for (var i = 0; i < cells.length; i++) {
            var bolds = cells[i].querySelectorAll("b");
            if (!bolds.length) continue;

            bolds.forEach(function(bold) {
                var label = clean(bold.textContent);
                if (!label) return;
                var value = "";

                // Standard ClaimConnect layout: label is in one cell and its
                // value is in the immediately following cell.
                if (bolds.length === 1 && clean(cells[i].textContent) === label && cells[i + 1]) {
                    value = clean(cells[i + 1].textContent);
                } else {
                    // Coverage Details nests Plan Number / Network Type as
                    // adjacent divs inside the same table cell.
                    var labelContainer = bold.parentElement;
                    if (labelContainer && labelContainer.nextElementSibling) {
                        value = clean(labelContainer.nextElementSibling.textContent);
                    }
                }

                if (value) result[_keyFromLabel(label)] = value;
            });
        }
    });

    return result;
}

function _extractStartPage() {
    var subscriber = {};
    var members = [];

    var summaryTables = document.querySelectorAll("table");
    summaryTables.forEach(function(table) {
        var text = clean(table.textContent);
        if (!text.includes("Employee Name:") || !text.includes("Subscriber Member ID or SSN:")) return;
        var cells = table.querySelectorAll("td");
        cells.forEach(function(cell) {
            var cellText = clean(cell.textContent);
            if (cellText.startsWith("Employee Name:")) {
                subscriber.name = clean(cellText.replace(/^Employee Name:\s*/i, ""));
            }
            if (cellText.startsWith("Subscriber Member ID or SSN:")) {
                subscriber.member_id_or_ssn = clean(cellText.replace(/^Subscriber Member ID or SSN:\s*/i, ""));
            }
        });
    });

    var memberTable = null;
    document.querySelectorAll("table").forEach(function(table) {
        var header = clean((table.querySelector("thead") || {}).textContent || "");
        if (header.includes("Name") && header.includes("Relationship") && header.includes("Group/Policy")) {
            memberTable = table;
        }
    });

    if (memberTable) {
        memberTable.querySelectorAll("tbody tr").forEach(function(row) {
            var cells = row.querySelectorAll(":scope > td");
            if (cells.length < 5) return;
            var link = cells[0].querySelector("a");
            members.push({
                name: clean(cells[0].textContent),
                relationship: clean(cells[1].textContent),
                date_of_birth: clean(cells[2].textContent),
                group_policy_number: clean(cells[3].textContent),
                status: clean(cells[4].textContent),
                _link: link || null
            });
        });
    }

    return { subscriber: subscriber, members: members };
}

function _attachManualMemberSelection(members) {
    var selectable = members.filter(function(member) { return !!member._link; });
    if (!selectable.length) throw new Error("No selectable patient was found");

    selectable.forEach(function(member) {
        if (member._link.dataset.claimConnectCrawlerBound === "1") return;
        member._link.dataset.claimConnectCrawlerBound = "1";

        // The operator chooses the member. Capture that exact row before
        // ClaimConnect's existing Wicket click handler navigates away.
        member._link.addEventListener("click", function() {
            var state = _getCrawlState();
            state.running = true;
            state.stage = "selected_patient";
            state.selected_member = _publicMember(member);
            state.target_patient_name = member.name;
            state.selected_at = new Date().toISOString();
            _saveCrawlState(state);
        }, true);
    });
}

function _publicMember(member) {
    if (!member) return null;
    return {
        name: member.name,
        relationship: member.relationship,
        date_of_birth: member.date_of_birth,
        group_policy_number: member.group_policy_number,
        status: member.status
    };
}

function _isEligibilityResultsPage() {
    var text = document.body ? document.body.innerText : "";
    return text.includes("Click on a patient's name to view detailed information") &&
           text.includes("Relationship") && text.includes("Group/Policy #");
}

function _isPatientDetailsPage() {
    return !!_legendByText("Patient Information") && !!_legendByText("Benefits Search");
}

function _capturePatientDetails() {
    return {
        patient_information: _extractLabeledTable("Patient Information"),
        provider_details: _extractLabeledTable("Provider Details"),
        coverage_details: _extractLabeledTable("Coverage Details")
    };
}

function _setNativeValue(input, value) {
    var descriptor = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value");
    if (descriptor && descriptor.set) descriptor.set.call(input, value);
    else input.value = value;
    input.dispatchEvent(new Event("input", { bubbles: true }));
    input.dispatchEvent(new Event("change", { bubbles: true }));
}

function _sleep(ms) {
    return new Promise(function(resolve) { setTimeout(resolve, ms); });
}

async function _activateProcedureInput(input) {
    // Match the working manual action: after the CSV is inserted, focus and
    // click the populated entry box once. This fires ClaimConnect's own
    // Wicket onclick handler without changing the entered procedure codes.
    try {
        input.scrollIntoView({ block: "center", inline: "nearest" });
    } catch (e) {
        // Older browsers may not support the options object.
        input.scrollIntoView();
    }

    input.focus();
    if (typeof input.setSelectionRange === "function") {
        var end = input.value.length;
        input.setSelectionRange(end, end);
    }

    input.click();

    // Give the Wicket click callback time to finish before submitting the
    // benefits form, just as a user naturally pauses between the two clicks.
    await _sleep(800);
}

async function _submitProcedureCodeSearch() {
    var radio = document.querySelector('input[name="selectContainer:searchOptionRadioGroup"][value="radio14"]');
    if (!radio) {
        var labels = Array.from(document.querySelectorAll("label"));
        var label = labels.find(function(el) { return clean(el.textContent) === "Procedure Code"; });
        if (label && label.htmlFor) radio = document.getElementById(label.htmlFor);
    }
    if (!radio) throw new Error("Procedure Code radio button was not found");

    if (!radio.checked) radio.click();

    // A crawl started on the patient's page (not the eligibility results)
    // has not read the saved client yet: read it before the first search.
    var pre = _getCrawlState();
    if (!pre.procedure_codes || !pre.procedure_codes.length) {
        var picked = await _savedClientCodes();
        pre.scraped_for_client = picked.client;
        pre.procedure_codes = picked.codes;
        _saveCrawlState(pre);
    }

    var batches = _codeBatches(_crawlCodes(_getCrawlState()));
    var batchIndex = _getCrawlState().code_batch || 0;
    var codes = batches[batchIndex] || _crawlCodes(_getCrawlState());

    var input = await _waitFor('input[name="selectContainer:procedureSelect:procedureCode"]', 15000);
    _setNativeValue(input, codes.join(", "));
    await _activateProcedureInput(input);

    var form = input.closest("form");
    var viewButton = form ? Array.from(form.querySelectorAll("a,button,input[type=submit]")).find(function(el) {
        return clean(el.textContent || el.value) === "View Benefits";
    }) : null;

    if (!viewButton) throw new Error("View Benefits button was not found");

    var state = _getCrawlState();
    state.requested_procedure_codes = _crawlCodes(state).slice();
    state.code_batch = batchIndex;
    state.code_batch_count = batches.length;
    state.stage = "submitted_procedure_codes";
    _saveCrawlState(state);

    viewButton.click();
}

// ══════════════════════════════════════════════════════════════════════════
// FINISH
// ══════════════════════════════════════════════════════════════════════════

function _clickByText(text) {
    var wanted = text.toLowerCase();
    var els = Array.from(document.querySelectorAll("a, button, input[type=submit], input[type=button]"));
    var el = els.find(function(e) {
        return clean(e.textContent || e.value).toLowerCase() === wanted;
    });
    if (!el) return false;
    el.click();
    return true;
}

function _finishCrawl(payload) {
    chrome.runtime.sendMessage({ type: "SCRAPE_DONE", carrier: "aetna", data: payload });
    _clearCrawlState();
}

// ══════════════════════════════════════════════════════════════════════════
// NETWORK CHOICE — once the patient's benefits page is open, the operator
// picks In or Out network here. The JSON keeps both networks' tables (the
// audit needs them) plus network_choice, so the Sabrina fill sets IN OR OON
// by itself. "Decide in Sabrina" leaves it unset, as before.
// ══════════════════════════════════════════════════════════════════════════

function _askNetworkChoice() {
    var box = document.createElement("div");
    box.id = "iap-network-choice";
    box.style.cssText = "position:fixed;top:16px;right:16px;z-index:2147483647;" +
        "background:#fff;border:2px solid #1f6fb2;border-radius:8px;padding:14px 16px;" +
        "box-shadow:0 4px 16px rgba(0,0,0,.25);font:14px Arial,sans-serif;color:#222;max-width:300px";
    box.innerHTML =
        '<div style="font-weight:bold;margin-bottom:6px">Dental Benefits Assistant</div>' +
        '<div style="margin-bottom:10px">Is this office <b>In</b> or <b>Out</b> of network for this patient?</div>' +
        '<button data-net="In" style="margin-right:8px;padding:6px 14px;cursor:pointer">In Network</button>' +
        '<button data-net="Out" style="padding:6px 14px;cursor:pointer">Out of Network</button>' +
        '<div style="margin-top:10px"><a href="#" data-net="" style="font-size:12px;color:#555">Decide in Sabrina</a></div>';
    box.addEventListener("click", function(e) {
        var t = e.target.closest("[data-net]");
        if (!t) return;
        e.preventDefault();
        box.remove();
        _networkChosen(t.getAttribute("data-net") || null);
    });
    (document.body || document.documentElement).appendChild(box);
}

function _networkChosen(choice) {
    var state = _getCrawlState();
    var data = state.pending_payload;
    if (!data) { _clearCrawlState(); return; }
    data.network_choice = (choice === "In" || choice === "Out") ? choice : null;
    _finishCrawl(data);
}

// ══════════════════════════════════════════════════════════════════════════
// CODE BATCHES — helpers
// ══════════════════════════════════════════════════════════════════════════

function _searchErrorText() {
    var text = document.body ? document.body.innerText : "";
    var m = text.match(/No Response received[^\n]*/i) || text.match(/Invalid codes?[^\n]*/i);
    return m ? clean(m[0]) : "the search failed";
}

function _searchFailedOnPage() {
    var text = document.body ? document.body.innerText : "";
    return /Please fix the following errors/i.test(text);
}

// Later batches add only their Service Level Benefits rows (and the legends
// they came from); maximums, deductibles, co-insurance, remarks and the
// patient blocks are the same on every page, so the first page's are kept.
function _batchRowKey(kind, r) {
    if (kind === "co_insurance") return [r.type, r.source].join("|");
    return [r.type, r.coverage, r.message, r.source].join("|");
}

function _mergeBatchPayload(held, page) {
    ["in_network", "out_of_network"].forEach(function(bucket) {
        var a = held[bucket] || (held[bucket] = {});
        var b = (page[bucket] || {}).service_level_benefits || [];
        var seen = {};
        (a.service_level_benefits || []).forEach(function(r) { seen[r.procedure_code + "|" + r.source] = true; });
        a.service_level_benefits = (a.service_level_benefits || []).concat(b.filter(function(r) {
            return !seen[r.procedure_code + "|" + r.source];
        }));
        // Each batch's page shows only the maximums / deductibles its codes
        // touch (the Orthodontics lifetime maximum appears only on a page
        // that searched ortho codes), so every batch's rows are kept, once.
        ["maximums", "deductibles", "co_insurance"].forEach(function(kind) {
            var rows = a[kind] || [];
            var have = {};
            rows.forEach(function(r) { have[_batchRowKey(kind, r)] = true; });
            ((page[bucket] || {})[kind] || []).forEach(function(r) {
                var key = _batchRowKey(kind, r);
                if (!have[key]) { have[key] = true; rows.push(r); }
            });
            a[kind] = rows;
        });
    });
    held.sections_found = (held.sections_found || []).concat((page.sections_found || []).map(function(s) {
        return Object.assign({ batch: true }, s);
    }));
    held.code_batches_read = (held.code_batches_read || 1) + 1;
    return held;
}

// A batch could not be searched: nothing is sent (a scrape missing some
// codes would fill those rows as "not on the portal"); the operator reruns.
function _stopBatchCrawl(state, reason) {
    console.warn("[Aetna] Crawl stopped: " + reason);
    _clearCrawlState();
    try { window.alert("Dental Benefits Assistant: Aetna crawl stopped. " + reason + ". Please run it again."); } catch (e) {}
}

async function continueAetnaCrawl() {
    if (window.__aetnaCrawlBusy) return;
    window.__aetnaCrawlBusy = true;

    try {
        if (_isEligibilityResultsPage()) {
            var start = _extractStartPage();
            var existingState = _getCrawlState();
            var picked = await _savedClientCodes();
            var state = {
                running: true,
                scraped_for_client: picked.client,
                procedure_codes: picked.codes,
                stage: "awaiting_manual_patient_selection",
                started_at: existingState.started_at || new Date().toISOString(),
                subscriber: start.subscriber,
                eligibility_members: start.members.map(_publicMember),
                selected_member: null,
                target_patient_name: null
            };
            _saveCrawlState(state);
            _attachManualMemberSelection(start.members);

            // Show a native browser message at the manual patient-selection step.
            // The operator closes the message and then clicks the required patient.
            window.alert("Select the patient you want to crawl.");

            console.log("[Aetna] Crawl ready. Select the required member manually.");
            return;
        }

        if (_getCrawlState().stage === "awaiting_network_choice" && !isBenefitsPage()) {
            // Waiting for In/Out on the patient page (the D0120-only check failed).
            if (!document.getElementById("iap-network-choice")) _askNetworkChoice();
            return;
        }

        if (_isPatientDetailsPage() && _searchFailedOnPage()) {
            var failed = _getCrawlState();
            if (failed.stage === "submitted_procedure_codes" || failed.stage === "next_batch") {
                // Aetna did not answer this batch. Try it once more, then stop.
                failed.batch_retries = (failed.batch_retries || 0) + 1;
                if (failed.batch_retries > 1) {
                    if (_isPrevMaxCheckBatch(failed) && failed.pending_payload) {
                        // Every code is already read; only the D0120-only check
                        // failed. Leave it unstated and finish as usual.
                        failed.pending_payload.d0120_only_search = { codes: PREV_MAX_CHECK_CODES.slice(),
                            failed: "ClaimConnect: " + _searchErrorText() };
                        failed.stage = "awaiting_network_choice";
                        _saveCrawlState(failed);
                        _askNetworkChoice();
                        return;
                    }
                    _stopBatchCrawl(failed, "ClaimConnect: " + _searchErrorText());
                    return;
                }
                console.warn("[Aetna] Batch " + ((failed.code_batch || 0) + 1) + " got no response; retrying once.");
                _saveCrawlState(failed);
                await _sleep(1500);
                await _submitProcedureCodeSearch();
                return;
            }
        }

        if (_isPatientDetailsPage() && _getCrawlState().stage === "next_batch") {
            await _submitProcedureCodeSearch();
            return;
        }

        if (_isPatientDetailsPage()) {
            var detailsState = _getCrawlState();
            // Started right on the patient page: the search found one member
            // and ClaimConnect skipped the results list, so the patient is the
            // subscriber (Relation to Insured = Self; BPO 12/09). Started from
            // the results list, the row the operator clicked says who it is.
            var direct = !detailsState.selected_member && detailsState.stage !== "selected_patient";
            detailsState.running = true;
            detailsState.stage = "patient_details";
            Object.assign(detailsState, _capturePatientDetails());
            if (direct) {
                var info = detailsState.patient_information || {};
                detailsState.selected_member = {
                    name: info.name || "", date_of_birth: info.date_of_birth || "",
                    relationship: "Self", source: "direct_patient_page"
                };
            }
            _saveCrawlState(detailsState);
            await _submitProcedureCodeSearch();
            return;
        }

        if (isBenefitsPage()) {
            var bs = _getCrawlState();
            if (bs.stage === "awaiting_network_choice") {
                // Already asked on this page (the crawl was re-triggered).
                if (!document.getElementById("iap-network-choice")) _askNetworkChoice();
                return;
            }
            // Read this batch; if more batches are left, go search the next one.
            var pagePayload = buildAetnaPayload();
            if (_isPrevMaxCheckBatch(bs) && bs.pending_payload) {
                bs.pending_payload.d0120_only_search = _prevMaxCheck(pagePayload);
            } else {
                bs.pending_payload = bs.pending_payload ? _mergeBatchPayload(bs.pending_payload, pagePayload) : pagePayload;
            }
            var nextBatch = (bs.code_batch || 0) + 1;
            if (nextBatch < (bs.code_batch_count || 1)) {
                bs.code_batch = nextBatch;
                bs.batch_retries = 0;
                bs.stage = "next_batch";
                _saveCrawlState(bs);
                if (!_clickByText("View Patient")) {
                    _stopBatchCrawl(bs, "View Patient not found for the next code batch");
                }
                return;
            }
            // Hold the scrape and ask the operator In or Out on this page.
            bs.stage = "awaiting_network_choice";
            _saveCrawlState(bs);
            _askNetworkChoice();
            return;
        }

        var lost = _getCrawlState();
        if (lost.running) {
            console.warn("[Aetna] Crawl stopped: not a ClaimConnect crawl page.");
            _clearCrawlState();
        }
        throw new Error("This is not a supported ClaimConnect crawl page");
    } finally {
        // Navigation normally destroys this page. Resetting also allows a
        // manual retry when ClaimConnect rejects or does not navigate.
        setTimeout(function() { window.__aetnaCrawlBusy = false; }, 1000);
    }
}

// ══════════════════════════════════════════════════════════════════════════
// GUARD
// ══════════════════════════════════════════════════════════════════════════

function isBenefitsPage() {
    return document.body?.innerText?.includes("Service Level Benefits");
}

// ══════════════════════════════════════════════════════════════════════════
// PATIENT / PAYER / DATES
// ══════════════════════════════════════════════════════════════════════════

function getMultiTabValues(labelText) {
    var rows = document.querySelectorAll("tr");
    for (var i = 0; i < rows.length; i++) {
        var cells = rows[i].querySelectorAll("td");
        for (var j = 0; j < cells.length; j++) {
            var text = cells[j].innerText;
            if (text.includes(labelText)) {
                var parts = text.split("\t");
                var labels = parts[0].split("\n").map(function(s) { return s.trim(); });
                var values = parts[1] ? parts[1].split("\n").map(function(s) { return s.trim(); }) : [];
                var result = {};
                labels.forEach(function(l, idx) {
                    if (l) result[l.replace(":", "").toLowerCase().replace(/ /g, "_")] = values[idx] || "N/A";
                });
                return result;
            }
        }
    }
    return {};
}

// ══════════════════════════════════════════════════════════════════════════
// BENEFIT TABLES — legend-anchored, split by network
// ══════════════════════════════════════════════════════════════════════════
// Every benefit table sits under a legend that names its type and network:
//   <div class="well ...">
//     <legend class="legend">Co-Insurance - In Network</legend>
//     <div><table>...rows...</table></div>
//   </div>
//
// Types:    Maximums, Deductibles, Co-Insurance, Service Level Benefits
// Networks: "In Network", "In and Out of Network", "Out of Network"
//
// Output has two buckets, in_network and out_of_network. A row from an
// "In and Out of Network" table applies to both, so it goes into BOTH
// buckets. Each row keeps a "source" field ("in", "in_and_out", "out")
// so you can still tell which table it came from.
//
// A legend with a type but no network wording is treated as applying to
// both networks, with source "unlabeled".

function _legendKind(text) {
    if (/service\s+level\s+benefits/i.test(text)) return "service_level_benefits";
    if (/co-?\s*insurance/i.test(text))           return "co_insurance";
    if (/maximums?/i.test(text))                  return "maximums";
    if (/deductibles?/i.test(text))               return "deductibles";
    return null;
}

function _legendNetwork(text) {
    // "in and out of network" is checked FIRST, because "out of network"
    // is a plain substring of it.
    if (/in\s+and\s+out\s+of\s+network/i.test(text)) return "in_and_out";
    if (/out\s*of\s*network/i.test(text))            return "out";
    if (/in\s*network/i.test(text))                  return "in";
    return "unlabeled";
}

function _tableRowsUnderLegend(legendEl) {
    var container = legendEl.parentElement;
    var table = container ? container.querySelector("table") : null;
    return table ? Array.from(table.querySelectorAll("tr")) : [];
}

// Maximums / Deductibles: usually Type | Coverage | Amount | Remaining | Message,
// but some plans drop the Type column. Columns are matched by their header
// text, so a missing column can't shift the values into the wrong fields.
function _parseAmountRows(rows) {
    var out = [];
    var col = null;   // header name -> column index
    rows.forEach(function(r) {
        var cells = r.querySelectorAll("th, td");
        if (!cells.length) return;
        var texts = Array.from(cells).map(function(c) { return clean(c.innerText); });
        var lower = texts.map(function(t) { return t.toLowerCase(); });
        if (lower.indexOf("amount") !== -1 && lower.indexOf("remaining") !== -1) {
            col = {};
            lower.forEach(function(t, i) { col[t] = i; });
            return;   // header row
        }
        if (cells.length < 3) return;
        var pick = function(name, fallback) {
            var i = (col && col[name] !== undefined) ? col[name] : fallback;
            return (i === -1 || i === undefined || i >= texts.length) ? "" : texts[i];
        };
        var hasType = !col || col["type"] !== undefined;
        var row = {
            type:      hasType ? pick("type", 0) : "",
            coverage:  pick("coverage", 1),
            amount:    pick("amount", 2),
            remaining: pick("remaining", 3),
            message:   pick("message", 4)
        };
        if (/^D\d{4}/.test(row.type)) return;
        if (!row.type && !row.coverage && !row.amount) return;
        out.push(row);
    });
    return out;
}

// Co-Insurance: Type | Percentage (Pat% / Ins%)
function _parseCoInsuranceRows(rows) {
    var out = [];
    rows.forEach(function(r) {
        var cells = r.querySelectorAll("td");
        if (cells.length < 2) return;
        var t = clean(cells[0].innerText);
        if (!t || t === "Type") return;
        out.push({
            type:       t,
            percentage: clean(cells[1].innerText)
        });
    });
    return out;
}

// Service Level Benefits: Procedure Code | Percentage | Frequency & Limitations | Message
// Service Level Benefits. Usually
//   Procedure Code | Percentage | Frequency & Limitations | Message
// but some plans add a column (a waiting period such as "12 months") and
// some Not Covered tables have only Procedure Code | Message. Columns are
// matched by their header text so an extra or missing column can't shift
// values into the wrong fields. A column that is not one of the four known
// ones is kept under other_columns, by its header.
function _serviceColumns(texts) {
    var col = { code: -1, pct: -1, freq: -1, msg: -1, other: {} };
    texts.forEach(function(t, i) {
        var h = t.toLowerCase();
        if (/procedure/.test(h) && col.code === -1) col.code = i;
        else if (/percentage|co-?pay/.test(h) && col.pct === -1) col.pct = i;
        else if (/frequency|limitation/.test(h) && col.freq === -1) col.freq = i;
        else if (/message|remark/.test(h) && col.msg === -1) col.msg = i;
        else col.other[i] = t || ("column " + (i + 1));
    });
    return col;
}

function _parseServiceRows(rows) {
    var out = [];
    // Positional default (the usual 4-column table) until a header is seen.
    var col = { code: 0, pct: 1, freq: 2, msg: 3, other: {} };
    for (var i = 0; i < rows.length; i++) {
        var text = rows[i].innerText.trim();
        var cells = Array.from(rows[i].querySelectorAll("th, td"));
        if (!cells.length) continue;
        var raw = cells.map(function(c) { return c.innerText || ""; });

        if (/^procedure\s*code/i.test(clean(raw[0]))) {   // header row
            col = _serviceColumns(raw.map(clean));
            continue;
        }
        if (cells.length < 2 && !text.includes("PAYMENT IS BASED")) continue;

        var cell = function(idx) { return (idx >= 0 && idx < raw.length) ? raw[idx] : ""; };
        var code = clean(cell(col.code));
        if (!/^D\d{4}/i.test(code)) {
            // The "PAYMENT IS BASED ..." footer ends the table. Only a row with
            // no procedure code is the footer: Out-of-Network rows carry the
            // same words in their Message column ("PAYMENT IS BASED ON ..."),
            // and stopping there left the whole Out table unread (12/14,
            // Allison Roach: 52 rows on the page, 0 in the scrape).
            if (text.includes("PAYMENT IS BASED")) break;
            continue;
        }

        var freqText = cell(col.freq);
        var msgText = cell(col.msg);
        var sharesMatch = msgText.match(/Shares? frequenc(?:y|ies) with\s*([^\n]+)/i);
        var row = {
            procedure_code:         code,
            percentage_copay:       clean(cell(col.pct)),
            frequency:              (freqText.match(/Frequency:\s*([^\n]+)/) || [])[1] || "N/A",
            history:                (freqText.match(/History:\s*([^\n]+)/)   || [])[1] || "N/A",
            age_limit:              (freqText.match(/Age Limitation:\s*([^\n]+)/) || [])[1] || "N/A",
            shares_frequency_with:  sharesMatch ? clean(sharesMatch[1]) : "",
            message:                clean(msgText)
        };
        var others = {};
        Object.keys(col.other).forEach(function(idx) {
            var v = clean(cell(Number(idx)));
            if (v) others[col.other[idx]] = v;
        });
        if (Object.keys(others).length) {
            row.other_columns = others;
            var waitKey = Object.keys(others).find(function(h) { return /wait/i.test(h); });
            var waitVal = waitKey ? others[waitKey]
                : Object.values(others).find(function(v) { return /\d+\s*(month|year|day)/i.test(v); });
            if (waitVal) row.waiting_period = waitVal;
        }
        out.push(row);
    }
    return out;
}

function _emptyBucket() {
    return { maximums: [], deductibles: [], co_insurance: [], service_level_benefits: [] };
}

function scrapeBenefitTables() {
    var inNet  = _emptyBucket();
    var outNet = _emptyBucket();
    var sectionsFound = [];

    document.querySelectorAll("legend").forEach(function(lg) {
        var text = clean(lg.textContent);
        var kind = _legendKind(text);
        if (!kind) return;

        var network = _legendNetwork(text);
        var rows = _tableRowsUnderLegend(lg);
        var parsed;
        if (kind === "service_level_benefits") parsed = _parseServiceRows(rows);
        else if (kind === "co_insurance")      parsed = _parseCoInsuranceRows(rows);
        else                                   parsed = _parseAmountRows(rows);

        parsed.forEach(function(row) { row.source = network; });
        sectionsFound.push({ legend: text, kind: kind, network: network, rows: parsed.length });

        var goesIn  = network !== "out";
        var goesOut = network !== "in";
        if (goesIn)  inNet[kind]  = inNet[kind].concat(parsed.map(function(r) { return Object.assign({}, r); }));
        if (goesOut) outNet[kind] = outNet[kind].concat(parsed.map(function(r) { return Object.assign({}, r); }));
    });

    return { in_network: inNet, out_of_network: outNet, sections_found: sectionsFound };
}

// ══════════════════════════════════════════════════════════════════════════
// CLAIM ADDRESS — Provider Information block
//   Information Type: Claim Address
//   Name:             Aetna Medicare
//   Address:          PO Box 981106
//                     El Paso, TX 79998
// ══════════════════════════════════════════════════════════════════════════

function scrapeClaimAddress() {
    var legend = _legendByText("Provider Information");
    var container = legend ? legend.parentElement : null;
    if (!container) return null;
    var rows = Array.from(container.querySelectorAll("tr"));
    var inClaim = false, inAddress = false;
    var result = { name: "", address_lines: [] };
    rows.forEach(function(r) {
        var cells = r.querySelectorAll("td");
        if (cells.length < 2) return;
        var label = clean(cells[0].innerText).replace(/:$/, "").toLowerCase();
        var value = clean(cells[1].innerText);
        if (label === "information type") {
            inClaim = /claim\s+address/i.test(value);
            inAddress = false;
            return;
        }
        if (!inClaim) return;
        if (label === "name") { result.name = value; inAddress = false; return; }
        // An address can wrap inside one cell or run on into a row with an
        // empty label; keep each line either way.
        var lines = String(cells[1].innerText || "").split("\n").map(clean).filter(Boolean);
        if (label === "address") { result.address_lines = result.address_lines.concat(lines); inAddress = true; return; }
        if (!label && inAddress && lines.length) { result.address_lines = result.address_lines.concat(lines); return; }
        inAddress = false;
    });
    if (!result.address_lines.length) return null;
    return { name: result.name, address: result.address_lines.join(", ") };
}

// ══════════════════════════════════════════════════════════════════════════
// PLAN LEVEL REMARKS
// Simple text rows that appear before the first benefit table header.
// ══════════════════════════════════════════════════════════════════════════

function scrapeRemarks() {
    var allRows = document.querySelectorAll("tr");
    var remarks = [];

    for (var i = 0; i < allRows.length; i++) {
        var text = allRows[i].innerText.trim();
        var cols = allRows[i].querySelectorAll("td");

        // Stop at the first benefit table header of any kind
        var isSvcHeader = text.includes("Procedure Code") && text.includes("Percentage") &&
                          text.includes("Frequency") && text.includes("Message");
        var isCoHeader  = text.includes("Type") && text.includes("Pat%") && !text.includes("Procedure");
        var isAmtHeader = text.includes("Type") && text.includes("Coverage") && text.includes("Amount") &&
                          text.includes("Remaining") && text.includes("Message");
        if (isSvcHeader || isCoHeader || isAmtHeader) break;

        if (cols.length <= 1 && text.length > 3 &&
            !text.includes("Patient") && !text.includes("Payer") &&
            !text.includes("Dates") && !text.includes("Plan Begin") &&
            !text.includes("Information Type") && !text.includes("Related Entity") &&
            !text.includes("Name:") && !text.includes("Address:") &&
            !text.includes("Type") && text !== "Plan Level Remarks") {
            remarks.push(text);
        }
    }

    return remarks;
}

// ══════════════════════════════════════════════════════════════════════════
// BUILD FULL PAYLOAD
// ══════════════════════════════════════════════════════════════════════════

function buildAetnaPayload() {
    var bt = scrapeBenefitTables();
    var st = _getCrawlState();
    return {
        source:    "ClaimConnect - Extended Plan Benefits",
        timestamp: new Date().toISOString(),
        patient:   getMultiTabValues("Member ID or SSN:"),
        payer:     getMultiTabValues("Coverage:"),
        dates:     getMultiTabValues("Plan Begin:"),
        subscriber:              st.subscriber || {},
        eligibility_members:     st.eligibility_members || [],
        selected_member:         st.selected_member || null,
        patient_information:     st.patient_information || {},
        provider_details:        st.provider_details || {},
        coverage_details:        st.coverage_details || {},
        requested_procedure_codes: st.requested_procedure_codes || _crawlCodes(st).slice(),
        scraped_for_client:      st.scraped_for_client || null,   // the client saved in the popup
        plan_level_remarks:      scrapeRemarks(),
        claim_address:           scrapeClaimAddress(),   // Provider Information > Claim Address
        in_network:              bt.in_network,      // In Network + In and Out of Network tables
        out_of_network:          bt.out_of_network,  // Out of Network + In and Out of Network tables
        sections_found:          bt.sections_found   // which legends were read, for checking
    };
}

// ══════════════════════════════════════════════════════════════════════════
// DOWNLOAD
// ══════════════════════════════════════════════════════════════════════════

function downloadAetnaJSON(data) {
    var patientName = (data.patient && data.patient.name
        ? data.patient.name : "patient")
        .replace(/[^a-z0-9]/gi, "_").toLowerCase();
    var blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url;
    a.download = patientName + "_aetna_benefits.json";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
}

// ══════════════════════════════════════════════════════════════════════════
// INIT — expose scrape+download function for popup to trigger
// ══════════════════════════════════════════════════════════════════════════

window.__aetnaDownload = function() {
    return continueAetnaCrawl().catch(function(error) {
        console.error("[Aetna] Crawl failed:", error);
        window.__aetnaCrawlBusy = false;
        throw error;
    });
};

// Optional clearer alias; the existing popup can continue using
// window.__aetnaDownload() without any changes.
window.__claimConnectCrawl = window.__aetnaDownload;
window.__claimConnectProcedureCodes = PROCEDURE_CODES.slice();

// Stop a crawl that should not continue: the page was reloaded by the user,
// or the crawl has made no progress for CRAWL_IDLE_LIMIT_MS. A scrape that
// was complete and only waiting for the In/Out pick is still sent (with no
// network picked); one stopped mid-batches is not, as it misses codes.
function _stopCrawl(reason) {
    var state = _getCrawlState();
    if (!state.running) return;
    console.warn("[Aetna] Crawl stopped: " + reason);
    if (state.pending_payload && state.stage === "awaiting_network_choice") {
        state.pending_payload.network_choice = null;
        _finishCrawl(state.pending_payload);
    } else {
        _clearCrawlState();
    }
}

function _pageWasReloaded() {
    try {
        var nav = performance.getEntriesByType && performance.getEntriesByType("navigation")[0];
        if (nav) return nav.type === "reload";
        return performance.navigation && performance.navigation.type === 1;
    } catch (e) {
        return false;
    }
}

// Continue automatically after Wicket navigates to the next crawl page.
setTimeout(function() {
    var state = _getCrawlState();
    if (state.running && _pageWasReloaded()) {
        _stopCrawl("the page was reloaded");
        return;
    }
    if (state.running && state.last_step_at && Date.now() - state.last_step_at > CRAWL_IDLE_LIMIT_MS) {
        _stopCrawl("no progress for 2 minutes");
        return;
    }
    // Keep going on every crawl page except the results page (the operator
    // picks the patient there).
    if (state.running && !_isEligibilityResultsPage()) {
        continueAetnaCrawl().catch(function(error) {
            console.error("[Aetna] Automatic crawl continuation failed:", error);
            window.__aetnaCrawlBusy = false;
        });
    }
}, 500);