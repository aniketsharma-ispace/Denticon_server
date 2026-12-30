// ============================================================================
// Sabrina Fill Form — "Fill from portal" panel (Dental Benefits Assistant)
//
// On Sabrina's Fill Form this adds a small panel. The user picks IN OR OON
// when the form has that field; single-network scrapes can supply it instead.
// The form is filled from the portal scrape sent by scrape_delivery.js. Nothing is saved:
// the user reviews and clicks Save / Submit as always, which marks the scrape
// used so a later appointment never picks it up.
//
// All server calls go through the background (scrape_delivery.js).
// ============================================================================

(function () {
  if (window.__iapSabrinaPanel) return;
  window.__iapSabrinaPanel = true;

  // ── page helpers ──────────────────────────────────────────────────────────
  const byName = n => document.querySelector(`[name="${CSS.escape(n)}"]`);
  // Other names the same row or question has on another version of the Fill
  // Form (production vs UAT, 11/2026). Tried in order; a question whose
  // options lack the portal's answer is reported, never forced.
  const GRID_ALIASES = {
    D8080: ["Orthocoverage"],                                   // Ortho Coverage row
  };
  const QUESTION_ALIASES = {
    "ArePosteriorCrownsDowngraded?": ["PosteriorCrownsDowngradedTo"],
  };
  // <first-by-ending>
  // Several inputs may end in the same name: the visible one is filled, the
  // first one only when none is visible. Park Place's form (12/29 Cigna and
  // Aetna fill reports): every grid cell and question was "filled" (101 + 10
  // not accepted = all 111 sent), yet the rows on screen stayed blank, where
  // on 12/24 they had filled: the first match was a copy the BPO does not
  // see. The name order (code first, then its aliases) is kept.
  const firstByEnding = endings => {
    for (const end of endings) {
      const all = [...document.querySelectorAll(`[name$="${CSS.escape(end)}" i]`)]
        .filter(el => !el.closest("#iap-sabrina-panel"));
      if (all.length) return all.find(el => el.getClientRects().length > 0) || all[0];
    }
    return null;
  };
  // </first-by-ending>
  // `more`: other names the server sends for this client's form (Star Dental's
  // "Diagnostic: XraysBitewings" row for D0274), tried last.
  const gridEl = (code, col, more = []) =>
    firstByEnding([code, ...(GRID_ALIASES[code] || []), ...more].map(c => `_${c}_${col}`));
  const questionEl = (q, more = []) =>
    firstByEnding([q, ...(QUESTION_ALIASES[q] || []), ...more].map(x => `_${x}_covered`));

  // Whose Fill Form this is: Sabrina's ClientID (19 Star Dental, 26 Smile
  // Partners, 11 Jefferson), from the page address (…?clientId=19) or a field
  // on the page.
  // The server fills the form by that client's rules. "" when the page
  // doesn't say: the client picked in Settings is used then.
  const CLIENT_NAMES = { "19": "Star Dental", "26": "Smile Partners", "11": "Jefferson Dental & Orthodontics",
                         "17": "Riccobene Brush and Floss",
                         "23": "Eastern Dental",
                         "16": "Pearl Street Dental Partners",
                         "12": "Marquee Dental",
                         "24": "Willis Dentistry",
                         "7": "Affinity Dental",
                         "20": "Chord SDP",
                         "27": "Park Place Dental",
                         "18": "Dentologie",
                         "21": "Henritze Dental Group",
                         "15": "Beacon Dental",
                         "10": "Plum Dental" };
  const CLIENT_IDS_BY_SETTING = {
    smile_partners: "26", star_dental: "19", jefferson: "11", riccobene: "17",
    eastern: "23", pearl_street: "16", marquee: "12", willis: "24",
    affinity: "7", chord: "20", park_dental: "27", dentologie: "18",
    henritze: "21", beacon: "15", plum: "10",
  };
  function effectiveClientId(pageId, seenBy, setting) {
    if (pageId) return pageId;
    if (seenBy === "other") return "";
    return CLIENT_IDS_BY_SETTING[setting] || "";
  }
  // Neither the address nor a field says (Star Dental's UAT form, 11/30: filled
  // by Smile's rules from Settings): each form is known by its own benefit rows.
  // Star's grid has these rows and none of Smile's below, and the other way
  // round. Seen once SPECIALITIES is open (Fill opens it before asking).
  const FORM_ROWS = {
    // D0367 left this list 12/30: Smile's form has that row too now.
    "19": ["D0230", "D0240", "D1120", "D2331", "D2140", "D5511", "D5650",
           "D9222", "D9239", "D9612", "D9946"],
    "26": ["D1510", "D2160", "D2980", "D5899", "D5995", "D6750"],
  };
  // Rows on other clients' Fill Forms that neither Star's nor Smile's has
  // (BPO's check of the live UAT forms, 30-Nov-2026: Jefferson, Plum, Beacon,
  // KidsCare, Marquee). Those forms share some of Star's rows above (Beacon:
  // D0367, D9222, D9612; KidsCare: D9222, D9612, …), so without these a form
  // with no ClientID could be read as Star's and filled by Star's rules.
  const OTHER_CLIENT_ROWS = [
    "D0180", "D0364", "D0380", "D1354", "D2194", "D2520", "D2930", "D2933", "D2991", "D3320",
    "D5940", "D7220", "D7241", "D7250", "D7251", "D7280", "D7282", "D7283", "D7285", "D7286",
    "D7410", "D7411", "D7450", "D7451", "D7510", "D7921", "D7922", "D7952", "D7956", "D7961",
    "D7963", "D7970", "D7971", "D8040", "D9311", "D9430", "D9910", "D9932", "D9934", "D9936"];
  let otherRows = [];         // OTHER_CLIENT_ROWS seen on this form (another client's form)
  function clientByRows() {
    otherRows = [];
    const has = code => !!document.querySelector(`[name$="_${code}_percentage" i]`);
    const star = FORM_ROWS["19"].filter(has).length, smile = FORM_ROWS["26"].filter(has).length;
    // Smile's form first: never refused, whatever else its grid holds.
    if (smile >= 3 && !star) return "26";
    // Any column: some of these rows have no Percentage cell ("D1354 Coverage").
    const other = OTHER_CLIENT_ROWS.filter(code => document.querySelector(`[name*="_${code}_" i]`));
    if (other.length >= 2) { otherRows = other; return ""; }
    if (star >= 3 && !smile) return "19";
    return "";
  }
  // "rows" when known by the form's rows (shown on the Client line); "other"
  // when the rows say it is neither Star's nor Smile's form (nothing is filled).
  let clientSeenBy = "";
  // Sabrina's header names the client the user is working in ("Star Dental |
  // Ronithkumar Annojwal | Supervisor"), on every page, whether or not
  // SPECIALITIES is drawn yet (12/02, DD INS Tracie Domino: SPECIALITIES not
  // drawn when Fill chose the client, so Star's form was filled by Smile's
  // rules from Settings, 33 cells "not on this form").
  // Jefferson (12/03): "Jefferson Dental & Orthodontics", or Jefferson alone.
  // Its form shares rows with Plum, Beacon, KidsCare and Marquee (below), so
  // it is known by its ClientID or this header only, never by its rows.
  const HEADER_CLIENTS = [[/^star\s*dental$/i, "19"], [/^smile\s*partners$/i, "26"],
                          [/^jefferson(\s+dental)?(\s*(&|and)\s*orthodontics)?$/i, "11"],
                          // Riccobene (12/14): "Riccobene Brush and Floss-test" on UAT.
                          [/^riccobene(\s+brush\s*(&|and)\s*floss)?(\s*-?\s*test)?$/i, "17"],
                          // Eastern Dental (12/14), "Eastern Dental-test" on UAT.
                          [/^eastern(\s+dental)?(\s*-?\s*test)?$/i, "23"],
                          // Pearl Street Dental Partners (12/15).
                          [/^pearl\s*street(\s+dental)?(\s+partners)?(\s*-?\s*test)?$/i, "16"],
                          // Marquee Dental (12/15).
                          [/^marquee(\s+dental)?(\s*-?\s*test)?$/i, "12"],
                          // Willis Dentistry (12/15).
                          [/^willis(\s+dentistry)?(\s*-?\s*test)?$/i, "24"],
                          // Affinity Dental (12/16).
                          [/^affinity(\s+dental)?(\s*-?\s*test)?$/i, "7"],
                          // Chord SDP (12/21): "Chord SDP", "Chord Dental".
                          [/^chord(\s+(sdp|dental))?(\s*-?\s*test)?$/i, "20"],
                          // Park Place Dental (12/21): "Park Place Dental", "Park Dental".
                          [/^park(\s+place)?(\s+dental)?(\s+group)?(\s*-?\s*test)?$/i, "27"],
                          // Dentologie (12/21).
                          [/^dentologie(\s+dental)?(\s*-?\s*test)?$/i, "18"],
                          // Henritze Dental Group (12/22).
                          [/^henritze(\s+dental)?(\s+group)?(\s*-?\s*test)?$/i, "21"],
                          // Beacon Dental (12/23).
                          [/^beacon(\s+dental)?(\s+group)?(\s*-?\s*test)?$/i, "15"],
                          // Plum Dental (12/23).
                          [/^plum(\s+dental)?(\s+group)?(\s*-?\s*test)?$/i, "10"]];
  function clientByHeader() {
    for (const el of document.querySelectorAll("span, div, p, a, b, strong")) {
      if (el.children.length || el.closest("#iap-sabrina-panel")) continue;
      const parts = (el.textContent || "").split("|").map(t => t.trim());
      if (parts.length < 3) continue;
      const hit = HEADER_CLIENTS.find(([re]) => re.test(parts[0]));
      if (hit) return hit[1];
    }
    return "";
  }
  function sabrinaClientId() {
    clientSeenBy = "";
    try {
      for (const q of [location.search || "", String(location.hash || "").split("?")[1] || ""]) {
        for (const [k, v] of new URLSearchParams(q)) {
          if (/^client_?id$/i.test(k) && /^\d+$/.test(String(v).trim())) return String(v).trim();
        }
      }
      const el = [...document.querySelectorAll("input[name], select[name]")]
        .find(e => /(^|\.)client_?id$/i.test(e.name) && /^\d+$/.test(String(e.value).trim()));
      if (el) return String(el.value).trim();
      const byHeader = clientByHeader();
      if (byHeader) { clientSeenBy = "header"; return byHeader; }
      const id = clientByRows();
      if (id) clientSeenBy = "rows";
      else if (otherRows.length) clientSeenBy = "other";
      return id;
    } catch (_) {
      return "";       // never block a fill: the Settings client is used
    }
  }
  const pageVal = n => (byName(n)?.value || "").trim();
  const normId = s => String(s || "").replace(/[^A-Za-z0-9]/g, "").toUpperCase();
  // A DOB as MM/DD/YYYY. A DOB is in the past, so '02/03/90' is 1990 (the same
  // rule as the server's scrape_store.norm_dob).
  const normDate = s => {
    const text = String(s || "").trim();
    const iso = text.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (iso) return `${iso[2]}/${iso[3]}/${iso[1]}`;
    const m = text.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/);
    if (!m) return "";
    const y = m[3].length === 2
      ? (+m[3] <= new Date().getFullYear() % 100 ? "20" : "19") + m[3]
      : m[3];
    return `${m[1].padStart(2, "0")}/${m[2].padStart(2, "0")}/${y}`;
  };
  function identityMismatchDetails(formMemberId, formDob, portalMemberId, portalDob) {
    const rows = [];
    if (portalMemberId && normId(formMemberId) !== normId(portalMemberId)) {
      rows.push({
        label: "MEMBER#",
        status: "mismatch",
        value: `Fill Form: ${formMemberId || "not stated"}; portal: ${portalMemberId}`,
      });
    }
    const formDate = normDate(formDob);
    const portalDate = normDate(portalDob);
    if (formDate && portalDate && formDate !== portalDate) {
      rows.push({
        label: "Patient DOB",
        status: "mismatch",
        value: `Fill Form: ${formDate}; portal: ${portalDate}`,
      });
    }
    return rows;
  }
  function ddNjSmilePartnersMismatchMessage(carrier, clientId) {
    if (String(carrier || "").toLowerCase() !== "delta_dental_nj" ||
        String(clientId || "") !== "26") {
      return null;
    }
    return "DETAILS MISMATCH: Patient details on Sabrina and Delta Dental NJ differ. Review Details to Check before saving.";
  }
  function insuranceDetailsProbe(clientId, networkField, riccobeneField) {
    return networkField || (String(clientId || "") === "17" ? riccobeneField : null);
  }
  function insuranceNetworkGate(clientId, sectionFailed, hasNetworkField) {
    if (sectionFailed) {
      const instruction = String(clientId || "") === "17" || !hasNetworkField
        ? "Open it and click Fill again."
        : "Open it, pick IN OR OON, and click Fill again.";
      return { ok: false, message: `Could not open INSURANCE DETAILS. ${instruction}` };
    }
    if (!hasNetworkField && String(clientId || "") !== "17") {
      return { ok: false, message: "This form has no IN OR OON field. Check the Client setting and re-scrape the portal with the network selected." };
    }
    return { ok: true, message: "" };
  }
  function missingNetworkChoiceMessage(clientId, hasNetworkField) {
    if (hasNetworkField) return "";
    const form = String(clientId || "") === "17" ? "Riccobene" : "This";
    return `${form} form has no IN OR OON field, and the scrape did not include a network. ` +
      "Re-scrape the portal with the network selected.";
  }
  if (typeof window.__IAP_SABRINA_TEST_HOOK__ === "function") {
    window.__IAP_SABRINA_TEST_HOOK__({
      identityMismatchDetails,
      ddNjSmilePartnersMismatchMessage,
      insuranceDetailsProbe,
      insuranceNetworkGate,
      missingNetworkChoiceMessage,
      effectiveClientId,
    });
    return;
  }
  // The Fill Form page itself, whether or not its sections are open yet.
  const onFillForm = () => /fillform/i.test(location.pathname);

  // ── opening collapsed sections ────────────────────────────────────────────
  // Sabrina leaves a collapsed section's inputs off the page, so they cannot
  // be filled until it is opened. Each section is found by its title and opened
  // only when one of its own fields is missing: a section that is already
  // open is never clicked (that would close it).
  const sectionsForClient = clientId => [
    { title: "DEMOGRAPHIC",       probe: () => byName("demographic.memberId") },
    { title: "INSURANCE DETAILS", probe: () => insuranceDetailsProbe(
      clientId, byName("insuranceDetails.network"), byName("insuranceDetails.groupName")) },
    { title: "BENEFIT INFO",      probe: () => byName("benefitsInfo.yearlyMaxUsed") },
    // Any visible grid cell: the first match in the page may be a hidden one.
    { title: "SPECIALITIES",      also: ["SPECIALTIES"],
      probe: () => [...document.querySelectorAll('[name$="_D0120_percentage"],[name$="_frequency"]')]
        .find(el => !el.closest("#iap-sabrina-panel") && visible(el)) || null },
    // Eligibility notes live here; nothing is filled in it, it is opened so
    // the Details list can see whether the notes are written. Not every form
    // has it, so a miss is not reported.
    { title: "NOTE INFO",         optional: true,
      probe: () => [...document.querySelectorAll("label, span, div, p, h4, h5, h6")].find(e =>
        e.children.length <= 2 && !e.closest("#iap-sabrina-panel") &&
        /^eligibility\s*notes?$/i.test((e.textContent || "").replace("*", "").trim())) },
  ];
  const visible = el => !!el && el.getClientRects().length > 0;
  const sleep = ms => new Promise(r => setTimeout(r, ms));

  function sectionHeader(title) {
    // The smallest element whose own text is the title, outside our panel.
    const want = title.toUpperCase();
    let best = null;
    for (const el of document.body.querySelectorAll("*")) {
      if (el.closest("#iap-sabrina-panel")) continue;
      const text = (el.innerText || "").trim().toUpperCase();
      if (text !== want) continue;
      if (!best || best.contains(el)) best = el;
    }
    return best;
  }

  // A full mouse click, as a user's would be: some pages listen for the
  // pointer/mouse events rather than for `click` alone.
  function realClick(el) {
    const r = el.getBoundingClientRect();
    const at = { bubbles: true, cancelable: true, view: window,
                 clientX: r.left + Math.min(10, r.width / 2), clientY: r.top + r.height / 2 };
    for (const type of ["pointerdown", "mousedown", "pointerup", "mouseup", "click"]) {
      const E = type.startsWith("pointer") && window.PointerEvent ? PointerEvent : MouseEvent;
      el.dispatchEvent(new E(type, at));
    }
  }

  // What to try clicking for one section, most likely first: the title, the
  // header row around it, and any arrow / toggle icon in that row.
  function clickTargets(title, also = []) {
    const t = [title, ...also].map(sectionHeader).find(Boolean);
    if (!t) return [];
    const out = [t];
    let p = t.parentElement;
    for (let i = 0; i < 3 && p && p !== document.body; i++, p = p.parentElement) {
      out.push(p);
      // Icons by name first, then every other small element in the row (an
      // unnamed ▶ span counts) — but never a form field.
      const named = [...p.querySelectorAll('svg, i, img, [class*="arrow"], [class*="toggle"], [class*="icon"], [class*="caret"], [class*="chevron"]')];
      const rest = [...p.querySelectorAll("*")].filter(x => x.children.length === 0);
      [...named, ...rest].slice(0, 12)
        .forEach(x => { if (!out.includes(x) && !x.closest("input,select,textarea,button[type=submit]")) out.push(x); });
      // Stop at the section box: past it are other sections' headers.
      if (/card|panel|accordion|section/i.test(p.className || "")) break;
    }
    return out;
  }

  async function waitFor(check, ms) {
    for (let waited = 0; waited < ms; waited += 100) {
      if (check()) return true;
      await sleep(100);
    }
    return check();
  }

  // Which of the click targets opened a section last time; the sections share
  // one layout, so it is tried first on the next.
  let workedAt = 0;

  // The page's own form fields (not the panel's).
  const pageFields = () => [...document.querySelectorAll("input, select, textarea")]
    .filter(el => !el.closest("#iap-sabrina-panel"));

  // The box around a section's title, where a click on the right control
  // shows at once (an arrow turned, aria-expanded set, a spinner, rows).
  function sectionBox(header) {
    let p = header;
    for (let i = 0; i < 4 && p.parentElement && p.parentElement !== document.body; i++) {
      p = p.parentElement;
      if (/card|panel|accordion|section/i.test(p.className || "")) break;
    }
    return p;
  }

  async function openSections(clientId) {
    const opened = [], failed = [], why = {};
    const names = list => list.map(el => el.name || el.id).filter(Boolean).slice(0, 3).join(", ");
    for (const s of sectionsForClient(clientId)) {
      if (visible(s.probe())) continue;
      const targets = clickTargets(s.title, s.also);
      if (!targets.length) {
        if (!s.optional) { failed.push(s.title); why[s.title] = "its title was not found on the page"; }
        continue;
      }
      targets[0].scrollIntoView({ block: "center" });
      const box = sectionBox(targets[0]);
      const order = targets.map((el, i) => i);
      if (workedAt < targets.length) order.unshift(...order.splice(workedAt, 1));
      let ok = false, reacted = false, drew = [], gone = [];
      for (const i of order) {
        const before = pageFields(), seen = new Set(before), html = box.outerHTML;
        realClick(targets[i]);
        ok = await waitFor(() => visible(s.probe()), 1200);
        if (ok) { workedAt = i; break; }
        const now = pageFields(), present = new Set(now);
        drew = now.filter(el => !seen.has(el));
        gone = before.filter(el => !present.has(el));
        reacted = drew.length > 0 || gone.length > 0 || box.outerHTML !== html;
        if (!reacted) continue;                  // not the section's control: try the next
        // This was the control. SPECIALITIES draws ~100 rows and can take
        // longer than 1.2 s (12/01: "Could not open: SPECIALITIES", every grid
        // cell then "not on this form"), and clicking the next target closed
        // it again. Wait for it instead, and click nothing else.
        if (!gone.length) ok = await waitFor(() => visible(s.probe()), 8000);
        if (ok) { workedAt = i; break; }
        drew = pageFields().filter(el => !seen.has(el));
        // It was open already (its fields named otherwise) and this closed it:
        // open it again for the user.
        if (gone.length) realClick(targets[i]);
        break;
      }
      if (ok) opened.push(s.title);
      else if (!s.optional) {
        failed.push(s.title);
        // For the Details list: which of these it was.
        why[s.title] =
          gone.length ? `it was open, but none of its fields has the expected name (first ones: ${names(gone)})`
          : drew.length ? `it opened, but none of its ${drew.length} fields has the expected name (first ones: ${names(drew)})`
          : reacted ? "it reacted to the click but showed no fields within 9 seconds"
          : "clicking its title opened nothing";
      }
    }
    return { opened, failed, why };
  }

  // Reloading or updating the extension cuts this copy of the panel off from
  // it: the page keeps running the old copy, but its chrome.runtime is gone
  // (Chrome then answers "Cannot read properties of undefined (reading
  // 'sendMessage')" or "Extension context invalidated"). Chrome does not put
  // the new copy into open tabs; only a page refresh does.
  const RELOADED = "The extension was reloaded or updated after this page opened, so this panel " +
                   "can no longer reach it. Save your work, then refresh this page (F5).";
  const disconnected = () => {
    try { return !globalThis.chrome?.runtime?.id; } catch (_) { return true; }
  };
  const cutOff = text => /context invalidated/i.test(String(text || ""));

  function send(message) {
    if (disconnected()) return Promise.resolve({ ok: false, error: RELOADED, reloaded: true });
    return new Promise(resolve => {
      try {
        chrome.runtime.sendMessage(message, reply => {
          const err = chrome.runtime.lastError;
          if (err) resolve(cutOff(err.message) ? { ok: false, error: RELOADED, reloaded: true }
                                               : { ok: false, error: err.message });
          else resolve(reply || { ok: false, error: "no answer from the extension" });
        });
      } catch (e) {
        const text = String(e && e.message || e);
        resolve(cutOff(text) || disconnected() ? { ok: false, error: RELOADED, reloaded: true }
                                               : { ok: false, error: text });
      }
    });
  }

  // ── filling (same rules as tools/sabrina_fill_console.js) ─────────────────
  // Set a value the way a user's typing would: focus, keys, input, change,
  // leaving the field. Sabrina (React) keeps its own copy of each field and
  // works out others from it (INS PLAN NAME from the deductibles, max and %),
  // so a value it doesn't "see" being typed counts as missing on Save.
  const setVal = (el, v) => {
    const value = String(v);
    const proto = el.tagName === "SELECT" ? HTMLSelectElement.prototype
                : el.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype
                : HTMLInputElement.prototype;
    const fire = (type, init = {}) => {
      const E = type.startsWith("key") ? KeyboardEvent
              : type.startsWith("focus") || type === "blur" ? FocusEvent
              : type === "input" ? InputEvent : Event;
      el.dispatchEvent(new E(type, Object.assign({ bubbles: type !== "focus" && type !== "blur", cancelable: true }, init)));
    };
    try { el.focus({ preventScroll: true }); } catch (_) { /* not focusable */ }
    fire("focus"); fire("focusin");
    // React compares against the last value it saw: make it see a change.
    // A dropdown set back to "" (clearOne) needs another stale value than "".
    const tracker = el._valueTracker;
    if (tracker) tracker.setValue(el.tagName === "SELECT" && value !== "" ? "" : "\u0000");
    Object.getOwnPropertyDescriptor(proto, "value").set.call(el, value);
    if (el.tagName !== "SELECT") fire("keydown", { key: value.slice(-1) || "Unidentified" });
    fire("input", { inputType: "insertText", data: value });
    if (el.tagName !== "SELECT") fire("keyup", { key: value.slice(-1) || "Unidentified" });
    fire("change");
    fire("blur"); fire("focusout");
    try { el.blur(); } catch (_) { /* nothing focused */ }
  };
  // Frequencies Sabrina may spell differently from the portal: Year / Years,
  // and the same span in months or years ("1X3Year" ↔ "1X3Years" ↔ "1X36Months").
  // Same wording first, then the equivalent.
  function frequencyForms(want) {
    const m = String(want).replace(/\s+/g, "").match(/^(\d+)X(\d+)(years?|months?|days?)$/i);
    if (!m) return [];
    const n = m[1], span = +m[2], unit = m[3].toLowerCase().replace(/s$/, "");
    const forms = [`${n}X${span}${unit}`];
    if (unit === "year") forms.push(`${n}X${span * 12}month`);
    if (unit === "month" && span % 12 === 0) forms.push(`${n}X${span / 12}year`);
    return forms;
  }

  const pickOption = (sel, want) => {
    // "%" itself (the ortho "$/%" dropdown) stays "%", never the empty value
    // of "--Select--".
    const norm = s => { const t = String(s).toLowerCase().replace(/\s/g, ""); return t.replace(/%/g, "") || t; };
    const opts = [...sel.options];
    const exact = opts.find(o => o.value === String(want))
               || opts.find(o => norm(o.value) === norm(want))
               || opts.find(o => norm(o.text) === norm(want));
    if (exact) return exact.value;
    // "1x3 years" and "1X3Year" read the same: drop spaces, case and a trailing s.
    const freqKey = s => norm(s).replace(/s$/, "");
    for (const form of frequencyForms(want)) {
      const hit = opts.find(o => freqKey(o.text) === freqKey(form) || freqKey(o.value) === freqKey(form));
      if (hit) return hit.value;
    }
    return undefined;
  };
  // Empty: no value, or a dropdown still on its "--Select--" line, whatever
  // value Sabrina gives that line ("", "0", "-1"…).
  const isEmpty = el => {
    if (!el.value || el.value === "--Select--") return true;
    if (el.tagName === "SELECT") {
      const opt = el.options[el.selectedIndex];
      return !opt || /^[\s-]*select[\s-]*$/i.test(opt.text);
    }
    return false;
  };

  // What this panel wrote, per field, so switching In ↔ Out may overwrite our
  // own values but never one the user (or the PMS) entered.
  let written = {};
  const OPTION_FALLBACK = { child: "Dependent" };

  // `alt`: the item's own second choice for a dropdown that lacks its value
  // (Cigna FAMILY PREVENTATIVE? / DIAGNOSTIC?, 12/22: "0", else "No").
  function fillOne(el, value, key, label, overwrite, log, alt) {
    if (!el) return log.push({ status: "not on this form", label, value });
    if (el.disabled || el.readOnly) return log.push({ status: "read-only", label, value });
    const ours = written[key] !== undefined && el.value === written[key];
    if (!isEmpty(el) && !overwrite && !ours) {
      if (normId(el.value) === normId(value)) return log.push({ status: "already same", label, value });
      return log.push({ status: "kept existing", label, value: `${el.value} (portal: ${value})` });
    }
    if (el.tagName === "SELECT") {
      let v = pickOption(el, value);
      // A form with no "Child" option takes "Dependent" (DD MO relation, 12/03).
      const fallback = OPTION_FALLBACK[String(value).trim().toLowerCase()];
      if (v === undefined && fallback) v = pickOption(el, fallback);
      if (v === undefined && alt) v = pickOption(el, alt);
      if (v === undefined) return log.push({ status: "no matching option", label, value });
      setVal(el, v);
    } else {
      // A number box takes no "%": "90%" would leave it blank (12/14,
      // Jefferson's PAs - D0220 and D0230 % row stayed blank at 90%).
      const v = el.type === "number" ? String(value).replace(/\s*%\s*$/, "") : value;
      setVal(el, v);
      // The page refused the value: say so, rather than "filled" with nothing.
      if (!el.value && String(v).trim()) return log.push({ status: "not accepted", label, value });
    }
    written[key] = el.value;
    log.push({ status: "filled", label, value: el.value });
  }

  // ── a field the server wants empty (`prefill.clear`) ──────────────────────
  // Jefferson Cigna's "Is this for Bruxism Only?" (user 12/23, UAT and Prod:
  // always blank): a "Yes" already on the form stayed, since fillOne never
  // overwrites a value. A dropdown goes back to its "--Select--" line, a box
  // to "". Not listed under Details, nor as "Still blank" (keptBlank).
  let keptBlank = new Set();
  function clearOne(el, key, label, log) {
    if (!el) return log.push({ status: "not on this form", label, value: "blank" });
    keptBlank.add(el.name);
    if (isEmpty(el)) return log.push({ status: "left blank", label, value: "blank" });
    if (el.disabled || el.readOnly) return log.push({ status: "read-only", label, value: `${el.value} (portal: blank)` });
    const was = el.value;
    if (el.tagName === "SELECT") {
      const opt = [...el.options].find(o => /^[\s-]*select[\s-]*$/i.test(o.text))
               || [...el.options].find(o => !String(o.value).trim());
      if (!opt) return log.push({ status: "no blank option", label, value: `${was} (portal: blank)` });
      setVal(el, opt.value);
    } else {
      setVal(el, "");
    }
    if (!isEmpty(el)) return log.push({ status: "not cleared", label, value: `${el.value} (portal: blank)` });
    written[key] = el.value;
    log.push({ status: "cleared", label, value: `blank (was ${was})` });
  }
  // A first-pass cell (fillMissed, fillOnTabs): filled, or emptied.
  const fillCell = (el, m, log) => m.clear ? clearOne(el, m.key, m.label, log)
                                           : fillOne(el, m.value, m.key, m.label, m.overwrite, log, m.alt);

  // ── a cell by the label on its row ────────────────────────────────────────
  // Star Dental's form names some rows its own way (11/30, Tyler Wright: the
  // question rows, Coverage, "Is D8090 … a covered benefit?" were "not on this
  // form" under the names the server knows). The server then also sends the
  // row's label as the operator sees it (`form_labels`, as the Details list
  // shows it, `*` = anything); a grid cell must also be in the item's column.
  // Only grid cells (<GUID>_<row>_<column>) are looked at.
  let labelIndex = null;                      // rebuilt whenever the page's rows change
  const labelKey = s => String(s).toLowerCase().replace(/[^a-z0-9*]/g, "");
  function byFormLabel(labels, column) {
    if (!labels || !labels.length) return null;
    if (!labelIndex) {
      labelIndex = [...document.querySelectorAll("input[name], select[name], textarea[name]")]
        .filter(el => !el.closest("#iap-sabrina-panel") && GRID_NAME.test(el.name) && visible(el))
        .map(el => ({ el, row: rowLabel(el).toLowerCase().replace(/[^a-z0-9]/g, ""),
                      col: el.name.match(GRID_NAME)[2].toLowerCase() }));
    }
    for (const label of labels) {
      const want = new RegExp("^" + labelKey(label).split("*").join(".*") + "$");
      const hits = labelIndex.filter(x => x.row && want.test(x.row) &&
                                          (!column || x.col === column.toLowerCase()));
      if (hits.length) return (hits.find(x => x.el.tagName === "SELECT") || hits[0]).el;
    }
    return null;
  }

  // ── a plain field by the label beside it ──────────────────────────────────
  // Jefferson's form (12/11, Cigna fill report): "Does Plan has OON
  // Benefits?" and "Does Missing Tooth Clause Apply?" were "not on this form"
  // while "DOES THE PLAN HAS OON COVERAGE?" and "DOES MISSING TOOTH CLAUSE
  // APPLY?" stayed blank: plain fields under names the server doesn't know.
  // The server then sends `field_labels`, the label as the Still blank list
  // prints it (labelOf); tried only after the name, and only for an item
  // that has them (Jefferson's server is the only one sending them).
  // <plain-field-labels>
  // A label of symbols only ("$/%", the ortho maximum's $ or %: DD INS /
  // Toolkit fill reports, 12/14) keeps nothing through labelKey: it is matched
  // on the label's own text, spaces, "*" and ":" aside, and only when one
  // field on the page has it (never a guess between two).
  const symbolKey = s => String(s).replace(/[\s*:]/g, "");
  function matchFieldLabel(labels, candidates) {
    if (!labels || !labels.length) return null;
    for (const label of labels) {
      if (!/[a-z0-9]/i.test(label)) {
        const want = symbolKey(label);
        const hits = want ? candidates.filter(c => c.text != null && symbolKey(c.text) === want) : [];
        if (hits.length === 1) return hits[0].el;
        continue;
      }
      const want = new RegExp("^" + labelKey(label).split("*").join(".*") + "$");
      const hit = candidates.find(c => c.key && want.test(c.key));
      if (hit) return hit.el;
    }
    return null;
  }
  // </plain-field-labels>
  let fieldIndex = null;                      // rebuilt with labelIndex
  function fieldByFormLabel(labels) {
    if (!labels || !labels.length) return null;
    if (!fieldIndex) {
      fieldIndex = [...document.querySelectorAll("input[name], select[name], textarea[name]")]
        .filter(el => !el.closest("#iap-sabrina-panel") && !GRID_NAME.test(el.name) && visible(el)
                      && !/^(hidden|checkbox|radio|button|submit)$/i.test(el.type || ""))
        .map(el => { const text = labelOf(el); return { el, text, key: labelKey(text).replace(/\*/g, "") }; });
    }
    return matchFieldLabel(labels, fieldIndex);
  }
  const fieldEl = f => byName(f.name) || fieldByFormLabel(f.field_labels);

  // Grid cells and questions not on the page at the first pass, to try again
  // on each SPECIALITIES tab (fillOnTabs):
  // { byName, byLabel, value, key, label, overwrite, at }.
  let offPage = [];
  const findCell = m => m.byName() || m.byLabel();
  // Code cells filled already, for a copy of the same row on another tab
  // (Jefferson, 12/14: D0140 is on GENERAL BREAKDOWN and again on ORAL
  // SURGERY, "D0140 Yes, 100%"). Found by the input's name only (<GUID>_<code>
  // _<column>), never by a label: a question's wording repeats on several
  // tabs with different answers. { copies, els, value, key, label }.
  let filledCells = [];
  const allByEnding = endings =>
    endings.flatMap(end => [...document.querySelectorAll(`[name$="${CSS.escape(end)}" i]`)]);
  const copiesOf = g => /^D\d{4}$/i.test(String(g.code))
    ? () => allByEnding([g.code, ...(GRID_ALIASES[g.code] || []), ...(g.aliases || [])].map(c => `_${c}_${g.column}`))
    : null;

  // <existing-plan-amounts>
  // Sabrina keeps a used / met amount only when the plan amount beside it is
  // at least as large (its form rules: Yearly Max >= Yearly Max Used, Family
  // Deductible >= Family Met Amount, ...; a blank plan amount counts as 0 and
  // the used amount is cleared). "Fill as Existing plan" fills visit fields
  // only, so on a plan whose form had no Yearly Max or deductibles the used
  // and met amounts were thrown away (12/09, DD Toolkit 377960944: Yearly Max
  // Used 128.80 left blank). The plan amount is filled too, only where the
  // form has it blank (an amount already on the plan stays).
  const PLAN_AMOUNT_FOR = {
    "benefitsInfo.yearlyMaxUsed": "insuranceDetails.yearlyMaxAmount",
    "benefitsInfo.individualMetAmount": "insuranceDetails.individualDeductible",
    "benefitsInfo.familyMetAmount": "insuranceDetails.familyDeductible",
    "benefitsInfo.orthoUsedAmount": "benefitsInfo.orthoMaximumAmount",
    "benefitsInfo.orthoDedMetAmount": "benefitsInfo.orthoDedAmount",
  };
  function existingPlanAmounts(fields, blankOnForm) {
    const visit = new Set(fields.filter(f => f.level === "appointment" && f.value !== "" && f.value != null)
                                .map(f => f.name));
    const needed = new Set(Object.entries(PLAN_AMOUNT_FOR)
                                 .filter(([used]) => visit.has(used)).map(([, plan]) => plan));
    return fields.filter(f => f.level !== "appointment" && needed.has(f.name) && blankOnForm(f));
  }
  // </existing-plan-amounts>

  // <existing-plan-keeps>
  // "Fill as Existing plan" never disturbs the plan's own benefits (user
  // 12/30: a plan picked on Sabrina, filled as existing, had its C-questions
  // and other benefits overwritten to blank). The server's `clear` items
  // (Bruxism Only, D8090 Age, the Yes/No left blank, ...) are for a new plan
  // only, and IN OR OON, one of the plan's fields whose change makes Sabrina
  // reset the benefits after it, is not set from the scrape.
  // Jefferson's form only (ClientID 11, Prod; user 12/30): other clients as before.
  const keepsExistingPlan = (clientId, mode) => mode === "existing" && String(clientId || "") === "11";
  const clearItemsFor = (prefill, mode) =>
    keepsExistingPlan(prefill && prefill.sabrina_client_id, mode) ? [] : ((prefill && prefill.clear) || []);
  const setsNetworkFromScrape = (network, field, mode, clientId) =>
    !network && !!field && !keepsExistingPlan(clientId, mode);
  // </existing-plan-keeps>

  function applyPrefill(prefill, mode) {
    const existing = mode === "existing";
    // existing_only: a cell for "Fill as Existing plan" only, e.g. NH on an
    // Aetna code left blank because it is Not Covered (BPO feedback 12/03).
    const ddriOverride = x => prefill.carrier === "delta_dental_ri" &&
      ((x.name === "insuranceDetails.individualDeductibleAppliesPrev" &&
        (x.value === "Yes" || x.value === "No")) ||
       (x.code === "D4346" &&
        ((x.column === "percentage" && x.value === "NA") ||
         (x.column === "frequency" && x.value === "Frequency not available"))) ||
       (x.code === "D4341" && x.column === "quads" && x.value === "--Select--"));
    const wanted = x => existing
      ? x.level === "appointment" || ddriOverride(x)
      : !x.existing_only;
    const log = [];
    offPage = [];
    tabBlanks = [];
    filledCells = [];
    labelIndex = null;
    fieldIndex = null;
    keptBlank = new Set();
    // Jefferson: new plans only, an existing plan keeps its benefits (user 12/30).
    clearList = clearItemsFor(prefill, mode);
    const cell = (m) => {
      const el = findCell(m);
      if (!el) offPage.push(Object.assign(m, { at: log.length }));
      else if (m.copies) filledCells.push(Object.assign(m, { els: new Set([el]) }));
      fillCell(el, m, log);
    };
    const isSelect = f => fieldEl(f)?.tagName === "SELECT";
    // Existing plan: the plan amounts a filled used / met amount needs, where
    // the form has them blank (12/09), before the amounts that need them.
    const planAmounts = existing
      ? existingPlanAmounts(prefill.fields || [], f => {
          const el = fieldEl(f);
          return !!el && isEmpty(el);
        })
      : [];
    // Dropdowns first: changing one can reset the amounts after it.
    [...planAmounts, ...(prefill.fields || []).filter(wanted)]
      .sort((a, b) => (isSelect(a) ? 0 : 1) - (isSelect(b) ? 0 : 1))
      .forEach(f => {
        const el = fieldEl(f);
        // A plain field found by its label may sit on a SPECIALITIES tab not
        // open yet (Jefferson Cigna BPO 12/22: ORTHO MAXIMUM COVERED left
        // blank): tried again on each tab, as the grid cells are.
        if (!el && f.field_labels && f.field_labels.length) {
          return cell({ byName: () => byName(f.name), byLabel: () => fieldByFormLabel(f.field_labels),
                        value: f.value, key: f.name, label: f.label || f.name,
                        overwrite: existing && f.level === "appointment", alt: f.option_fallback });
        }
        fillOne(el, f.value, f.name, f.label || f.name, existing && f.level === "appointment", log,
                f.option_fallback);
      });
    (prefill.questions || []).filter(wanted)
      .forEach(q => cell({ byName: () => questionEl(q.question, q.aliases || []),
                           byLabel: () => byFormLabel(q.form_labels, null) || fieldByFormLabel(q.field_labels),
                           value: q.value, key: "q:" + q.question, label: q.label || q.question,
                           overwrite: false, clear: q.clear === true }));
    (prefill.grid || []).filter(wanted)
      .forEach(g => cell({ byName: () => gridEl(g.code, g.column, g.aliases || []),
                           byLabel: () => byFormLabel(g.form_labels, g.column),
                           copies: copiesOf(g),
                           value: g.value, key: `g:${g.code}:${g.column}`, label: `${g.code} ${g.column}`,
                           overwrite: ddriOverride(g) || (existing && g.level === "appointment") }));
    // Questions and cells the server wants empty, whatever the form holds
    // (Jefferson Cigna's Bruxism Only; D8090 Age on every form; user 12/23):
    // on "new" fills; on Jefferson's existing plans not (user 12/30).
    clearList
      .forEach(q => cell(q.code
        ? { byName: () => gridEl(q.code, q.column, q.aliases || []),
            byLabel: () => byFormLabel(q.form_labels, q.column),
            clear: true, value: "", key: `g:${q.code}:${q.column}`, label: q.label || `${q.code} ${q.column}` }
        : { byName: () => questionEl(q.question, q.aliases || []),
            byLabel: () => byFormLabel(q.form_labels, null) || fieldByFormLabel(q.field_labels),
            clear: true, value: "", key: "q:" + q.question, label: q.label || q.question }));
    // Boxes always ticked on a filled form (business team, 11/2026).
    ALWAYS_TICK.forEach(([name, label]) => tick(byName(name), label, log));
    return log;
  }

  // ── SPECIALITIES tabs (Star Dental's form) ────────────────────────────────
  // Star's SPECIALITIES is split into tabs (General Breakdown, Endodontics,
  // Periodontics, Oral Surgery, Orthodontics) and only the open tab's rows are
  // on the page (UAT, 11/30: the four other tabs stayed blank). Each tab is
  // opened in turn and the cells that were not on the page are filled there;
  // then the tab that was open is shown again.
  // <speciality-tabs>
  // Star's five titles find the tab bar; the other names count only inside
  // it. Jefferson's form (12/14, DD MO and 12/11 Cigna fill reports) has
  // "Diagnostic" and "Dentures" elsewhere on the page: taken for tabs, they
  // kept the bar from being found, only the exactly-titled tabs were opened,
  // and ORAL SURGERY (titled otherwise) never was. Clicking them did nothing
  // (15 cells before and after, 0 filled).
  // Riccobene's form (12/14) writes Oral Surgery as one word: "ORALSURGERY".
  const CORE_TABS = ["GENERAL BREAKDOWN", "ENDODONTICS", "PERIODONTICS", "ORAL SURGERY", "ORTHODONTICS",
                     "ORALSURGERY"];
  const SPECIALITY_TABS = [...CORE_TABS,
                           // Jefferson's breakdown sections (12/03), in case its form tabs them.
                           "DIAGNOSTIC", "PREVENTIVE", "RESTORATIVE", "CROWNS", "DENTURES", "ADJUNCTIVE SERVICES"];
  const tabText = el => (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
  // The title, or a longer one starting with it ("ORAL SURGERY & EXTRACTIONS").
  const titled = (el, names) => {
    const t = tabText(el).toUpperCase();
    return names.some(n => t === n || (t.startsWith(n) && /^[\s&/,(-]/.test(t.slice(n.length))));
  };
  // The smallest box holding all these tabs: their tablist, else the first
  // box around them all; null when only the page itself holds them all.
  function boxAround(tabs) {
    let bar = tabs[0].closest('[role="tablist"]');
    if (bar && tabs.every(t => bar.contains(t))) return bar;
    bar = tabs[0].parentElement;
    while (bar && bar !== document.body && !tabs.every(t => bar.contains(t))) bar = bar.parentElement;
    return bar && bar !== document.body ? bar : null;
  }

  // The innermost element of a tab box that carries its whole title (a click
  // there reaches the tab's own handler as it bubbles up).
  function tabTarget(box) {
    const title = tabText(box);
    if (!title || title.length > 40) return null;
    let el = box;
    for (let next = el; next; ) {
      el = next;
      next = [...el.children].find(c => tabText(c) === title);
    }
    return el;
  }

  function specialityTabs() {
    const roleTabs = [...document.querySelectorAll('[role="tab"]')].filter(t => !t.closest("#iap-sabrina-panel"));
    // Star's titles when two or more are there (12/14); the longer list else.
    const core = roleTabs.filter(t => titled(t, CORE_TABS));
    const named = core.length >= 2 ? core : roleTabs.filter(t => titled(t, SPECIALITY_TABS));
    if (named.length) {
      // The whole tab bar, so a tab this list doesn't name ("PERIODONTICS &
      // …") is opened too: the tablist, else the box holding all named tabs.
      const bar = boxAround(named);
      const all = bar ? [...bar.querySelectorAll('[role="tab"]')] : [];
      return all.length >= named.length ? all : named;
    }
    // No role="tab" (11/30, Cigna: Periodontics and Oral Surgery were never
    // opened): the box holding two of the known titles is the tab bar, and
    // each of its children is a tab, whatever it is called. Star's titles
    // first, so a stray "Diagnostic" elsewhere can't stand in for a tab (12/14).
    const coreFound = CORE_TABS.map(sectionHeader).filter(Boolean);
    const found = coreFound.length >= 2 ? coreFound : SPECIALITY_TABS.map(sectionHeader).filter(Boolean);
    if (found.length >= 2) {
      let bar = found[0].parentElement;
      while (bar && bar !== document.body && !bar.contains(found[1])) bar = bar.parentElement;
      if (bar && bar !== document.body) {
        const tabs = [...bar.children].map(box => found.find(f => box.contains(f)) || tabTarget(box))
                                      .filter(Boolean);
        if (tabs.length >= found.length && tabs.length <= 12) return tabs;
      }
    }
    return found;
  }
  // </speciality-tabs>
  // Open: aria-selected / an "active" or "selected" class on the tab or the
  // two boxes around it.
  const tabIsOpen = t => {
    for (let el = t, i = 0; el && i < 3; el = el.parentElement, i++) {
      if (el.getAttribute("aria-selected") === "true" ||
          /\b(active|selected)\b/i.test(el.getAttribute("class") || "")) return true;
    }
    return false;
  };
  // Which grid cells are on the page: changes when another tab opens.
  const gridOnPage = () => [...document.querySelectorAll("input[name], select[name]")]
    .filter(el => GRID_NAME.test(el.name) && !el.closest("#iap-sabrina-panel") && visible(el));

  // The cells of the first pass that are on the page now (a section opened
  // since): fill them in place of their "not on this form" line.
  function fillMissed(log) {
    labelIndex = null;
    fieldIndex = null;
    const still = [];
    for (const m of offPage) {
      const el = findCell(m);
      if (!el) { still.push(m); continue; }
      const one = [];
      fillCell(el, m, one);
      log[m.at] = one[0];
      if (m.copies) filledCells.push(Object.assign(m, { els: new Set([el]) }));
    }
    const filled = offPage.length - still.length;
    offPage = still;
    return filled;
  }

  // A copy of a filled code cell on the tab now open: visible, blank, not
  // filled already (Jefferson only, 12/14).
  function fillCopies(log, where) {
    let again = 0;
    for (const m of filledCells) {
      const el = m.copies().find(x => !x.closest("#iap-sabrina-panel") && visible(x) && !m.els.has(x) && isEmpty(x));
      if (!el) continue;
      m.els.add(el);
      const one = [];
      fillOne(el, m.value, `${m.key}@${where}`, `${m.label} (${where})`, false, one);
      log.push(one[0]);
      if (one[0].status === "filled") again++;
    }
    return again;
  }

  // Blank cells seen on the other SPECIALITIES tabs (Star, BPO 12/18: Subscriber
  // Age Limit? and "Is D8090 …" on ORTHODONTICS were blank but not listed,
  // since only the open tab's rows are on the page): { name, label, tab }.
  let tabBlanks = [];
  async function fillOnTabs(log, copies = false, scanBlanks = false) {
    const opened = [], seen = [];
    const tabs = offPage.length || (copies && filledCells.length) || scanBlanks ? specialityTabs() : [];
    if (!tabs.length) return { opened, seen };
    // The open tab's cells were tried in the first pass: General Breakdown
    // when no tab says which is open.
    const start = tabs.find(tabIsOpen) || tabs.find(t => titled(t, ["GENERAL BREAKDOWN"]));
    const homeCell = [...document.querySelectorAll('[name$="_percentage"]')]
      .find(el => !el.closest("#iap-sabrina-panel") && visible(el));
    let clicked = false;
    for (const tab of tabs) {
      // Jefferson goes through every tab for copies of filled rows (12/14).
      if (!offPage.length && !copies && !scanBlanks) break;
      if (tab === start) continue;
      const before = gridOnPage().map(el => el.name).join("|");
      tab.scrollIntoView({ block: "center" });
      realClick(tab);
      clicked = true;
      // The tab's rows appear a moment after the click: wait until the page's
      // cells change (or one we want shows up), then a little more.
      await waitFor(() => offPage.some(m => m.byName()) ||
                          gridOnPage().map(el => el.name).join("|") !== before, 3000);
      await sleep(300);
      labelIndex = null;
      fieldIndex = null;
      const still = [];
      for (const m of offPage) {
        const el = findCell(m);
        if (!el) { still.push(m); continue; }
        const one = [];
        fillCell(el, m, one);
        log[m.at] = one[0];
        if (copies && m.copies) filledCells.push(Object.assign(m, { els: new Set([el]) }));
      }
      const filled = offPage.length - still.length;
      offPage = still;
      const again = copies ? fillCopies(log, tabText(tab)) : 0;
      // The `clear` cells on this tab, after its Yes/No etc. were set (D8090 Age, 12/23).
      if (clearList.length) { await sleep(300); clearAgain(); }
      if (scanBlanks) {
        stillBlank().filter(el => GRID_NAME.test(el.name) && !tabBlanks.some(b => b.name === el.name))
          .forEach(el => tabBlanks.push({ name: el.name, label: labelOf(el), tab }));
      }
      seen.push(`${tabText(tab)} (${gridOnPage().length} cells, ${filled} filled` +
                (again ? `, ${again} again from another tab` : "") + ")");
      if (filled || again) opened.push(tabText(tab));
    }
    // Show the first tab again, unless its rows never left the page.
    const home = start || tabs[0];
    if (clicked && home && !visible(homeCell)) {
      home.scrollIntoView({ block: "center" });
      realClick(home);
      await sleep(300);
    }
    return { opened, seen };
  }

  const ALWAYS_TICK = [
    ["demographic.appointmentNote", "Appointment Note"],
    ["noteInfo.isOnline", "Mode of verification: Online"],   // the data came from a portal
  ];

  // A checkbox is ticked with a real click (only when it is not ticked yet):
  // React ignores a checkbox whose `checked` is changed silently.
  function tick(el, label, log) {
    if (!el) return log.push({ status: "not on this form", label, value: "ticked" });
    if (el.disabled) return log.push({ status: "read-only", label, value: "ticked" });
    if (el.checked) return log.push({ status: "already same", label, value: "ticked" });
    el.click();
    // Sabrina ticks a moment after the click: the Details list looks again,
    // at the box of that name on the page (a re-render may replace `el`).
    log.push({ status: el.checked ? "filled" : "not ticked", label, value: "ticked", el, name: el.name });
  }
  // Whether a box the fill clicked is ticked now (Cigna 12/02: "Appointment
  // Note: not ticked" listed after the fill).
  const tickedNow = r => { const box = (r.name && byName(r.name)) || r.el; return !!(box && box.checked); };

  // ── waiting period rows (Period · Months/Years · Applies To) ─────────────
  // The first row is on the form; "+ Add" makes more, whose field names we
  // don't rely on: each row's three dropdowns are recognized by their options.
  const optionTexts = s => [...s.options].map(o => o.text.trim().toLowerCase());
  const isPeriodSel = s => { const t = optionTexts(s); return t.includes("6") && t.includes("12"); };
  const isUnitSel = s => { const t = optionTexts(s).filter(x => x && x !== "--select--");
                           return t.length > 0 && t.every(x => x === "months" || x === "years"); };
  const isAppliesSel = s => { const t = optionTexts(s); return t.includes("basic") && t.includes("major"); };

  function waitingRows() {
    const rows = [];
    let cur = null;
    for (const s of document.querySelectorAll("select")) {
      if (s.closest("#iap-sabrina-panel")) continue;
      if (isPeriodSel(s)) cur = { period: s };
      else if (cur && !cur.unit && isUnitSel(s)) cur.unit = s;
      else if (cur && cur.unit && isAppliesSel(s)) { cur.applies = s; rows.push(cur); cur = null; }
    }
    return rows;
  }

  function addRowButton(after) {
    const buttons = [...document.querySelectorAll("button")]
      .filter(b => !b.closest("#iap-sabrina-panel") && /^\+?\s*add$/i.test((b.textContent || "").trim()));
    // The Add button that follows the waiting period rows.
    return buttons.find(b => after && (after.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING))
        || buttons[0] || null;
  }

  // Returns the boxes it set, for the final keep pass (setAllAndKeep).
  async function fillWaitingPeriods(wanted, log) {
    const set = [];
    if (!wanted || !wanted.length) return set;
    await waitFor(() => waitingRows().length && !waitingRows()[0].period.disabled, 1500);
    for (const w of wanted) {
      const label = `Waiting period ${w.applies_to}`;
      let rows = waitingRows();
      if (!rows.length) { log.push({ status: "not on this form", label, value: `${w.period} ${w.unit}` }); continue; }
      // A row already for this category, else an empty row, else a new one.
      let row = rows.find(r => (r.applies.value || "").toLowerCase() === w.applies_to.toLowerCase())
             || rows.find(r => isEmpty(r.applies) && isEmpty(r.period));
      if (!row) {
        const add = addRowButton(rows[rows.length - 1].applies);
        if (!add) { log.push({ status: "no Add button", label, value: `${w.period} ${w.unit}` }); continue; }
        add.click();
        const before = rows.length;
        if (!(await waitFor(() => waitingRows().length > before, 2000))) {
          log.push({ status: "row not added", label, value: `${w.period} ${w.unit}` });
          continue;
        }
        rows = waitingRows();
        row = rows[rows.length - 1];
      }
      for (const [el, value, part, what] of [[row.period, w.period, "period", "period"],
                                             [row.unit, w.unit, "unit", "months/years"],
                                             [row.applies, w.applies_to, "applies", "applies to"]]) {
        const key = `wp:${w.applies_to}:${part}`;
        const before = log.length;
        fillOne(el, value, key, `${label}: ${what}`, false, log);
        if (log[before] && log[before].status === "filled") {
          set.push({ el, name: key, value: el.value, text: value, label: `${label}: ${what}` });
        }
      }
    }
    return set;
  }

  // ── panel ─────────────────────────────────────────────────────────────────
  let host, ui, applied = null, appliedNetwork = null;

  function buildPanel() {
    host = document.createElement("div");
    host.id = "iap-sabrina-panel";
    host.style.cssText = "position:fixed;left:16px;bottom:16px;z-index:2147483646";
    const root = host.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>
        :host { all: initial; }
        .box { width: 330px; font: 13px/1.45 system-ui, "Segoe UI", Arial, sans-serif; color: #1d2939;
               background: #fff; border: 1px solid #d0d5dd; border-radius: 10px;
               box-shadow: 0 8px 24px rgba(16,24,40,.18); overflow: hidden; }
        .head { display: flex; align-items: center; gap: 8px; padding: 9px 12px; background: #1f4e79; color: #fff;
                cursor: pointer; user-select: none; }
        .head b { flex: 1; font-size: 13px; }
        .body { padding: 10px 12px; display: grid; gap: 8px; }
        .collapsed .body { display: none; }
        .row { display: flex; justify-content: space-between; gap: 8px; }
        .muted { color: #667085; }
        .seg { display: flex; border: 1px solid #d0d5dd; border-radius: 6px; overflow: hidden; }
        .seg button { flex: 1; border: 0; padding: 5px 6px; background: #fff; cursor: pointer; font: inherit; }
        .seg button.on { background: #e8f0fb; color: #1f4e79; font-weight: 600; }
        .go { border: 0; border-radius: 6px; padding: 8px; background: #1f4e79; color: #fff; font: 600 13px system-ui;
              cursor: pointer; }
        .go:disabled { background: #98a2b3; cursor: not-allowed; }
        .msg { padding: 7px 9px; border-radius: 6px; background: #f2f4f7; }
        .msg.ok { background: #ecfdf3; color: #067647; }
        .msg.warn { background: #fffaeb; color: #b54708; }
        .msg.err { background: #fef3f2; color: #b42318; }
        details summary { cursor: pointer; color: #1f4e79; }
        ul { margin: 6px 0 0; padding-left: 18px; max-height: 160px; overflow: auto; }
        li { margin: 2px 0; }
        input[type=text], select { width: 100%; box-sizing: border-box; padding: 5px 7px; border: 1px solid #d0d5dd;
                                   border-radius: 6px; font: inherit; background: #fff; }
        label.chk { display: flex; gap: 6px; align-items: center; }
        .acts { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
        .acts .go { display: grid; gap: 1px; background: #fff; color: #1f4e79; border: 1px solid #1f4e79; }
        .acts .go small { font: 400 11px system-ui; color: #667085; }
        .acts .go.suggested { background: #1f4e79; color: #fff; }
        .acts .go.suggested small { color: #d1e0f2; }
        .acts .go.suggested::after { content: "suggested"; font: 600 10px system-ui; color: #d1e0f2; }
        .acts .go:disabled { background: #f2f4f7; color: #98a2b3; border-color: #d0d5dd; }
      </style>
      <div class="box">
        <div class="head" id="head"><b>Dental Benefits Assistant<small style="display:block;font-weight:400;font-size:11px;opacity:.85">Fill from portal</small></b><span id="caret">▾</span></div>
        <div class="body">
          <div class="row"><span class="muted">Client</span><span id="client">—</span></div>
          <div class="row"><span class="muted">Patient</span><span id="patient">—</span></div>
          <div class="row"><span class="muted">Portal scrape</span><span id="scrape">—</span></div>
          <div class="row"><span class="muted">IN OR OON</span><span id="network">—</span></div>
          <div class="acts" id="mode">
            <button class="go" data-mode="new">Fill as New plan<small>all fields</small></button>
            <button class="go" data-mode="existing">Fill as Existing plan<small>visit fields only</small></button>
          </div>
          <div class="msg" id="msg">Open a patient's Fill Form to fill it from the portal.</div>
          <details id="details" hidden><summary id="dsum">Details</summary><ul id="list"></ul></details>
          <details><summary>Settings</summary>
            <div style="display:grid;gap:6px;margin-top:6px">
              <span class="muted">Server</span>
              <input type="text" id="server" spellcheck="false">
              <span class="muted">Client, when the Fill Form doesn't state its ClientID</span>
              <select id="clientPick">
                <option value="smile_partners">Smile Partners</option>
                <option value="star_dental">Star Dental</option>
                <option value="jefferson">Jefferson Dental &amp; Orthodontics</option>
                <option value="riccobene">Riccobene Brush and Floss</option>
                <option value="eastern">Eastern Dental</option>
                <option value="pearl_street">Pearl Street Dental Partners</option>
                <option value="marquee">Marquee Dental</option>
                <option value="willis">Willis Dentistry</option>
                <option value="affinity">Affinity Dental</option>
                <option value="chord">Chord SDP</option>
                <option value="park_dental">Park Place Dental</option>
                <option value="dentologie">Dentologie</option>
                <option value="henritze">Henritze Dental Group</option>
                <option value="beacon">Beacon Dental</option>
                <option value="plum">Plum Dental</option>
              </select>
              <button class="go" id="saveSettings" style="padding:5px">Save settings</button>
            </div>
          </details>
        </div>
      </div>`;
    document.documentElement.appendChild(host);
    const $ = id => root.getElementById(id);
    ui = { root, $, box: root.querySelector(".box") };

    $("head").onclick = () => {
      ui.box.classList.toggle("collapsed");
      $("caret").textContent = ui.box.classList.contains("collapsed") ? "▸" : "▾";
    };
    // One click does it all: open the sections, then fill as that plan type.
    root.querySelectorAll("#mode button").forEach(b => b.onclick = () => { setMode(b.dataset.mode); onFill(); });
    $("saveSettings").onclick = async () => {
      const r = await send({ type: "IAP_SET_SETTINGS", settings: {
        serverUrl: $("server").value.trim(),
        client: $("clientPick").value,
      } });
      if (r.ok) { settingsClient = r.settings.client; showClient(); }
      say(r.ok ? "Settings saved." : r.error, r.ok ? "ok" : "err");
    };
    setMode(detectMode());
    loadSettings();
  }

  function detectMode() {
    // planId is the plan ticked in Search Plan: 0 = none (a new plan), any
    // other number = an existing plan. Sabrina's planType says "newplan" in
    // both cases, so it is not used.
    const id = new URLSearchParams(location.search).get("planId");
    return !id || id === "0" ? "new" : "existing";
  }

  let mode = "new";
  function setMode(m) {
    mode = m;
  }

  // Mark the plan type the URL suggests, so the user sees which to click.
  function markSuggested() {
    const s = detectMode();
    ui.root.querySelectorAll("#mode button").forEach(b => b.classList.toggle("suggested", b.dataset.mode === s));
  }

  function setButtons(enabled) {
    ui.root.querySelectorAll("#mode button").forEach(b => { b.disabled = !enabled; });
  }

  async function loadSettings() {
    const r = await send({ type: "IAP_GET_SETTINGS" });
    if (!r.ok) {
      if (r.reloaded) { setButtons(false); return say(r.error, "err"); }
      return say("The extension's background is not answering: " + r.error, "err");
    }
    ui.$("server").value = r.settings.serverUrl || "";
    settingsClient = r.settings.client || "";
    if (settingsClient) ui.$("clientPick").value = settingsClient;
    showClient();
    showLastScrape(r.lastScrape || null);
  }

  // The client whose rules fill this form: the page's ClientID, else Settings.
  let settingsClient = "";
  function activeClientId() {
    const pageId = sabrinaClientId();
    return effectiveClientId(pageId, clientSeenBy, settingsClient);
  }
  function showClient() {
    if (!ui) return;
    const id = sabrinaClientId();
    const picked = ui.$("clientPick");
    const pickedName = picked.options[picked.selectedIndex]?.text || settingsClient || "—";
    ui.$("client").textContent = id
      ? `${CLIENT_NAMES[id] || "ClientID " + id} (ClientID ${id}${clientSeenBy === "rows" ? ", known by the form's rows" : clientSeenBy === "header" ? ", from Sabrina's header" : ""})`
      : clientSeenBy === "other" ? `Another client's form (rows ${otherRows.slice(0, 3).join(", ")})`
      : `${pickedName} (from Settings)`;
  }
  const OTHER_CLIENT_FORM = () =>
    `This Fill Form is not Star Dental's or Smile Partners' (it has ${otherRows.slice(0, 3).join(", ")}, ` +
    "which neither of their forms has), and the page doesn't say whose it is. Fill from portal is set up " +
    "for Star Dental, Smile Partners, Jefferson, Riccobene, Eastern Dental, Pearl Street, Marquee, Willis, Affinity, Chord and Park Place; their forms are known by " +
    "their ClientID or by Sabrina's header naming the client. Nothing was filled.";

  // ── is the last scrape this patient? ──────────────────────────────────────
  // The panel fills only from the scrape this browser made last, and only when
  // that scrape is the patient on this form. When the form and the scrape both
  // state a DOB, the DOB decides: family members often share the subscriber's
  // member ID (Delta, Cigna, MetLife), and a portal may word the ID differently.
  // Without both DOBs, the member ID decides.
  let lastScrape = null, scrapeLoaded = false, matchState = null;

  function showLastScrape(last) {
    lastScrape = last;
    scrapeLoaded = true;
    matchState = null;                               // re-evaluate on the next refresh
    if (!ui) return;
    ui.$("scrape").textContent = last
      ? `${last.carrier || "portal"} · ${scrapeWho(last)} · ${new Date(last.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`
      : "none from this browser · Fill checks your other browser";
  }

  function scrapeMatch() {
    if (!scrapeLoaded) return "loading";
    if (!lastScrape) return "none";
    const formMember = normId(pageVal("demographic.memberId"));
    const formDob = normDate(pageVal("demographic.patientDOB"));
    if (!formMember && !formDob) return "unknown";   // Demographic closed: checked again on Fill
    const scrapeDob = normDate(lastScrape.dob);
    if (formDob && scrapeDob) return formDob === scrapeDob ? "match" : "other";
    if (formMember && normId(lastScrape.member_id) === formMember) return "match";
    return "other";
  }

  // Some portals give no member ID (Guardian, some Toolkit and MetLife
  // exports): the scrape is then known by the patient's DOB.
  function scrapeWho(s) {
    return s.member_id ? `member ${s.member_id}` : s.dob ? `DOB ${s.dob}` : "unknown patient";
  }

  function otherPatientText() {
    const formMember = pageVal("demographic.memberId");
    const formDob = normDate(pageVal("demographic.patientDOB"));
    if (formMember && normId(formMember) === normId(lastScrape.member_id) && formDob && lastScrape.dob) {
      return `Your last portal scrape is for member ${lastScrape.member_id} born ${lastScrape.dob}, ` +
             `but this form's patient was born ${formDob}: another family member on the same ` +
             `member ID. Run the extension on this patient's portal page first.`;
    }
    return `Your last portal scrape is for ${scrapeWho(lastScrape)}, not this patient ` +
           `(${pageVal("demographic.memberId") || "this form"}). Run the extension on this patient's ` +
           `portal page first.`;
  }

  // A scrape made in another tab while this form is open updates the panel.
  try {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area === "local" && changes.iapLastScrape) showLastScrape(changes.iapLastScrape.newValue || null);
    });
  } catch (_) { /* no storage events here */ }

  function say(text, kind) {
    const m = ui.$("msg");
    m.textContent = text;
    m.className = "msg" + (kind ? " " + kind : "");
  }

  // ── what is still blank after a fill ──────────────────────────────────────
  // BPO feedback (11/2026): "Details (0 to check)" while COB, Relation, the
  // C questions… were still empty. Every visible, editable field left blank
  // is listed, by the label the operator sees on the form.
  const COLUMN_NAMES = { frequency: "Frequency", percentage: "Percentage", history: "History",
                         ageLimit: "Age Limit", quads: "Quads", amount: "Amount", covered: "" };
  const words = s => {
    const t = String(s).replace(/([a-z])([A-Z])/g, "$1 $2").replace(/[._]+/g, " ").trim();
    return t.charAt(0).toUpperCase() + t.slice(1);
  };

  // Never listed as blank (BPO, 11/2026): not the verifier's job on this form.
  // Not required on the Fill Form, so never listed as "Still blank"
  // (Provider Specialty: BPO feedback, 11/25).
  const NOT_CHECKED = new Set(["demographic.providerNpi", "benefitsInfo.expirationDate",
                               "demographic.speciality"]);
  // Labels that don't say where the field is.
  const LABEL_FOR = { "noteInfo.eligibilityResult": "Eligibility (NOTE INFO section, bottom of the form)" };

  const GRID_NAME = /^[0-9a-f-]{20,}_(.+)_([A-Za-z]+)$/i;   // <GUID>_<CODE>_<column>
  // A grid cell's row label: the first line of its row ("D5995 …", "Does
  // Missing Tooth Clause Apply?"), "" when none is found.
  function rowLabel(el) {
    let row = el.parentElement;
    for (let i = 0; i < 6 && row; i++, row = row.parentElement) {
      const first = (row.innerText || "").split("\n").map(t => t.trim()).find(Boolean) || "";
      if (first && !/^--select--$/i.test(first) && row.querySelectorAll("input,select").length <= 8) return first;
    }
    return "";
  }

  function labelOf(el) {
    if (LABEL_FOR[el.name]) return LABEL_FOR[el.name];
    const grid = el.name.match(GRID_NAME);
    if (grid) {
      const col = COLUMN_NAMES[grid[2]] ?? words(grid[2]);
      return [rowLabel(el) || words(grid[1]), col].filter(Boolean).join(" · ");
    }
    const byFor = el.id && document.querySelector(`label[for="${CSS.escape(el.id)}"]`);
    if (byFor) return byFor.textContent.replace("*", "").trim();
    const wrap = el.closest("label");
    if (wrap && wrap.textContent.trim()) return wrap.textContent.replace("*", "").trim();
    // The field's own box: the closest container holding this control only.
    let up = el.parentElement;
    for (let i = 0; i < 4 && up; i++, up = up.parentElement) {
      if (up.querySelectorAll("input,select,textarea").length > 1) break;
      const lab = up.querySelector("label");
      if (lab && lab.textContent.trim()) return lab.textContent.replace("*", "").trim();
    }
    return words(el.name.split(".").pop());
  }

  function stillBlank() {
    const seen = new Set();
    return [...document.querySelectorAll("input[name], select[name], textarea[name]")]
      .filter(el => !el.closest("#iap-sabrina-panel") && el.type !== "hidden" && el.type !== "checkbox"
                    && el.type !== "radio" && el.type !== "button" && el.type !== "submit"
                    && !el.disabled && !el.readOnly && el.offsetParent !== null && isEmpty(el)
                    && !NOT_CHECKED.has(el.name) && !keptBlank.has(el.name))
      .filter(el => !seen.has(el.name) && seen.add(el.name));
  }

  // What the portal suggests for a field the panel doesn't fill itself
  // ("Pick yourself"), shown next to that field while it is blank.
  const HINT_FIELDS = {
    "PMS Payer Name": ["PMSPayerName"],
    "INS E-Claim Payer ID": ["insuranceDetails.payerId"],
    "Insurance address": ["insuranceDetails.street1"],
  };
  // The server's "left for the user" reminders, by the form fields they are
  // about: shown only when that field can't be checked on this form (the
  // "Still blank" list covers it otherwise). Waiting period (the form asks
  // Yes/No itself) and Mode of verification (Online is ticked) are never shown.
  const LEFT_FIELDS = {
    "IN OR OON": ["insuranceDetails.network"],
    "INS Fee Schedule": ["feeschedulename"],
    "PMS Payer Name / INS E-Claim Payer ID": ["PMSPayerName", "insuranceDetails.payerId"],
    "Eligibility": ["noteInfo.eligibilityResult"],
    // Jefferson (BPO 12/17): left blank on purpose; "Still blank" lists it.
    "Relation to Insured": ["demographic.relationToInsured"],
    "Waiting period details (Period / Applies To)": null,
    "Mode of verification": null,
    "Eligibility notes": null,
  };
  // Boxes with no usable name (the notes editor): found by the label next to
  // them and listed while empty, gone once written in. Not found: not listed.
  const BLANK_BY_LABEL = { "Eligibility notes": /^eligibility\s*notes?\b/i };

  function fieldByLabel(re) {
    for (const lab of document.querySelectorAll("label, h4, h5, h6, span, div, p")) {
      if (lab.closest("#iap-sabrina-panel") || lab.children.length > 2) continue;
      const t = (lab.textContent || "").replace("*", "").trim();
      if (t.length > 40 || !re.test(t)) continue;
      // The label's own box: the closest container holding exactly one field.
      let box = lab;
      for (let i = 0; i < 5 && box; i++, box = box.parentElement) {
        const fields = box.querySelectorAll("textarea, [contenteditable='true'], select, " +
                                            "input:not([type=checkbox]):not([type=radio]):not([type=hidden])");
        if (fields.length === 1 && !fields[0].closest("#iap-sabrina-panel")) return fields[0];
        if (fields.length > 1) break;
      }
    }
    return null;
  }
  const boxEmpty = f => f.isContentEditable ? !(f.innerText || "").trim() : isEmpty(f);

  // The last fill's details, so the list can follow the operator's edits:
  // a field filled by hand drops off "Still blank" (and the count) at once.
  let lastDetails = null;
  let detailsTimer = null;
  const recheckDetails = () => {
    if (!lastDetails) return;
    clearTimeout(detailsTimer);
    detailsTimer = setTimeout(() => {
      const before = ui.$("dsum").textContent;
      const blank = showDetails(lastDetails.log, lastDetails.prefill, lastDetails.options);
      if (ui.$("dsum").textContent !== before) {
        say(blank ? `${blank} field${blank === 1 ? " is" : "s are"} still blank (see Details). Review, then Save or Submit.`
                  : "Nothing left blank. Review, then Save or Submit.", blank ? "warn" : "ok");
      }
    }, 300);
  };
  ["input", "change", "keyup"].forEach(type => document.addEventListener(type, e => {
    if (e.target && e.target.closest && !e.target.closest("#iap-sabrina-panel")) recheckDetails();
  }, true));

  function showDetails(log, prefill, options = {}) {
    lastDetails = { log, prefill, options };
    // Values for cells this form has no row for are not listed under Details,
    // for every carrier (user 12/23: "if it is not on form, then don't
    // highlight, don't show"; DD NJ only before, PR #97). They stay in the log.
    // Fields emptied on the server's word (cleared / left blank) are not issues.
    const issues = log.filter(r => r.status !== "not on this form"
                                   && r.status !== "filled" && r.status !== "already same"
                                   && r.status !== "cleared" && r.status !== "left blank"
                                   && !(r.status === "not ticked" && tickedNow(r)));
    const blankEls = options.onlyMismatches ? [] : stillBlank();
    // A blank field the portal has a suggestion for: say it once, with the value.
    const hintFor = new Map();
    if (!options.onlyMismatches) {
      Object.entries(prefill.hints || {}).forEach(([label, value]) =>
        (HINT_FIELDS[label] || []).forEach(name => hintFor.set(name, value)));
    }
    const blank = blankEls.map(el => labelOf(el) + (hintFor.has(el.name) ? ` (portal says: ${hintFor.get(el.name)})` : ""));
    const list = ui.$("list");
    list.innerHTML = "";
    issues.forEach(r => {
      const li = document.createElement("li");
      li.textContent = `${r.label}: ${r.status} (${r.value})`;
      list.appendChild(li);
    });
    // Click a "Still blank" line to go to that field.
    const goTo = el => () => {
      el.scrollIntoView({ block: "center" });
      const was = el.style.outline;
      el.style.outline = "3px solid #f79009";
      try { el.focus({ preventScroll: true }); } catch (_) { /* not focusable */ }
      setTimeout(() => { el.style.outline = was; }, 2500);
    };
    const blankLine = (label, el) => {
      const li = document.createElement("li");
      li.textContent = `Still blank: ${label}`;
      li.title = "Click to go to this field";
      li.style.cursor = "pointer";
      li.onclick = goTo(el);
      list.appendChild(li);
    };
    blank.forEach((label, i) => blankLine(label, blankEls[i]));
    let extraBlank = 0;
    if (!options.onlyMismatches) {
      // Blank on another tab (Star): listed until filled; a click opens the tab.
      const listed = new Set(blankEls.map(el => el.name));
      tabBlanks.forEach(b => {
        if (listed.has(b.name)) return;
        const here = byName(b.name);
        if (here && visible(here) && !isEmpty(here)) return;     // filled since
        const li = document.createElement("li");
        li.textContent = `Still blank (${tabText(b.tab)} tab): ${b.label}`;
        li.title = "Click to open the tab and go to this field";
        li.style.cursor = "pointer";
        li.onclick = async () => {
          b.tab.scrollIntoView({ block: "center" });
          realClick(b.tab);
          await sleep(400);
          const el = byName(b.name);
          if (el) goTo(el)();
        };
        list.appendChild(li);
        extraBlank++;
      });
    }
    if (!options.onlyMismatches) {
      Object.entries(BLANK_BY_LABEL).forEach(([label, re]) => {
        const box = fieldByLabel(re);
        if (box && boxEmpty(box)) { blankLine(label, box); extraBlank++; }
      });
      // Hints whose field isn't on this form at all: still worth showing.
      Object.entries(prefill.hints || {}).forEach(([k, v]) => {
        if ((HINT_FIELDS[k] || []).some(name => byName(name))) return;
        const li = document.createElement("li");
        li.textContent = `Pick yourself: ${k} = ${v}`;
        list.appendChild(li);
      });
      (prefill.left_for_user || []).forEach(t => {
        const fields = LEFT_FIELDS[t];
        if (fields === null) return;                                   // never shown
        if (fields && fields.some(name => byName(name))) return;       // "Still blank" covers it
        const li = document.createElement("li");
        li.textContent = `Left for you: ${t}`;
        list.appendChild(li);
      });
    }
    ui.$("dsum").textContent = `Details (${issues.length + blank.length + extraBlank} to check)`;
    ui.$("details").hidden = !list.children.length;
    return blank.length + extraBlank;
  }

  // ── fill ──────────────────────────────────────────────────────────────────
  let pendingFill = false, filling = false;

  async function onFill() {
    if (filling) return;
    filling = true;
    try { await fillNow(); } finally { filling = false; }
  }

  async function fillNow() {
    if (!onFillForm()) return say("Open a patient's Fill Form first.", "warn");
    setButtons(false);
    say("Opening the form's sections…");
    const sectionClientId = activeClientId();
    const sections = await openSections(sectionClientId);
    // SPECIALITIES not drawn yet (page still loading): wait for its title and
    // try once more before anything else reads the form.
    if (sections.failed.includes("SPECIALITIES")) {
      await waitFor(() => clickTargets("SPECIALITIES", ["SPECIALTIES"]).length > 0, 10000);
      const again = await openSections(sectionClientId);
      if (!again.failed.includes("SPECIALITIES")) sections.failed = sections.failed.filter(t => t !== "SPECIALITIES");
    }
    setButtons(true);
    const clientId = activeClientId();
    showClient();
    if (!clientId && clientSeenBy === "other") return say(OTHER_CLIENT_FORM(), "warn");
    const networkField = byName("insuranceDetails.network");
    const networkGate = insuranceNetworkGate(
      clientId, sections.failed.includes("INSURANCE DETAILS"), !!networkField
    );
    if (!networkGate.ok) return say(networkGate.message, "warn");
    // A scrape may state its own network (Cigna, DD NJ, Toolkit); the server
    // uses that choice when the form's IN OR OON field is empty or absent.
    let network = pageVal("insuranceDetails.network");
    if (network !== "In" && network !== "Out") network = "";
    pendingFill = false;
    if (networkField) networkField.style.outline = "";
    const memberId = pageVal("demographic.memberId");
    const dob = normDate(pageVal("demographic.patientDOB"));
    if (!memberId) return say("MEMBER# is empty on this form.", "warn");
    // No scrape of this patient in this browser: the server still looks for
    // one made in another browser (portal scraped in Firefox, Fill Form open
    // here in Edge) for the same MEMBER# and DOB in the last 60 minutes, and
    // answers 404/409 with the reason when there is none.

    // Another client's form, known by its rows (no ClientID on the page): the
    // Settings client's rules must not fill it.
    setButtons(false);
    say("Fetching portal data…");
    const r = await send({ type: "IAP_GET_PREFILL", member_id: memberId, dob, network,
                           client_id: clientId });
    setButtons(true);
    if (!r.ok && !network && /Choose In or Out/i.test(r.error || "")) {
      // This scrape holds both networks (Aetna, …): the user picks.
      // Point at the field and carry on by ourselves once it is picked.
      const f = byName("insuranceDetails.network");
      if (!f) return say(missingNetworkChoiceMessage(clientId, false), "warn");
      f.scrollIntoView({ block: "center" });
      f.style.outline = "3px solid #f79009";
      f.focus();
      pendingFill = true;
      return say("Pick IN OR OON (highlighted). Filling starts as soon as you pick it.", "warn");
    }
    if (!r.ok) {
      if (r.reloaded) setButtons(false);
      if (String(r.identityMismatch && r.identityMismatch.carrier || "").toLowerCase() === "delta_dental_nj") {
        const mismatch = r.identityMismatch;
        const rows = identityMismatchDetails(
          mismatch.form_member_id, mismatch.form_dob, mismatch.portal_member_id, mismatch.portal_dob
        );
        if (!rows.length) {
          rows.push({ label: "Patient identity", status: "mismatch", value: r.error || "Patient details differ." });
        }
        showDetails(rows, { carrier: mismatch.carrier }, { onlyMismatches: true });
        const mismatchMessage = ddNjSmilePartnersMismatchMessage(mismatch.carrier, clientId);
        return mismatchMessage
          ? say(mismatchMessage, "warn")
          : say(`${r.error} Mismatch details are listed under Details to Check.`, "err");
      }
      return say(r.error, "err");
    }
    const prefill = r.prefill;

    // Patient check. A DOB that differs is another patient even when the
    // member ID agrees (family members share it); a member ID that differs
    // needs the DOB to agree.
    const c = prefill.checks || {};
    const memberSame = !c.member_id || normId(c.member_id) === normId(memberId);
    const portalDob = normDate(c.patient_dob);
    const dobKnown = !!(portalDob && dob);
    const dobSame = dobKnown && portalDob === dob;
    const identityMismatchMessage = ddNjSmilePartnersMismatchMessage(
      prefill.carrier,
      prefill.sabrina_client_id || clientId
    );
    if ((dobKnown && !dobSame) || (!memberSame && !dobSame)) {
      if (String(prefill.carrier || "").toLowerCase() === "delta_dental_nj") {
        const rows = identityMismatchDetails(memberId, dob, c.member_id, c.patient_dob);
        if (!rows.length) {
          rows.push({
            label: "Patient identity",
            status: "mismatch",
            value: `Fill Form: member ${memberId || "not stated"}, DOB ${dob || "not stated"}; ` +
                   `portal: member ${c.member_id || "not stated"}, DOB ${c.patient_dob || "not stated"}`,
          });
        }
        showDetails(rows, prefill, { onlyMismatches: true });
      }
      if (identityMismatchMessage) return say(identityMismatchMessage, "warn");
      const family = memberSame && dobKnown
        ? ` (born ${dob}): another family member on the same member ID. Scrape this patient on the portal first.`
        : ".";
      return say(`Stopped: the portal data is for ${c.patient_name || "another patient"} ` +
                 `(member ${c.member_id || "not stated"}, DOB ${c.patient_dob || "not stated"}), ` +
                 `not this form's patient${family}`, "err");
    }

    // If the form has IN OR OON, set a single-network scrape's choice before
    // anything else, since changing that dropdown can reset the fields after it.
    let netNote = "";
    if (prefill.network_from_scrape) {
      const nf = byName("insuranceDetails.network");
      // Not on an existing plan (user 12/30, <existing-plan-keeps>); the
      // server still uses the portal's network for the visit fields.
      if (setsNetworkFromScrape(network, nf, mode, prefill.sabrina_client_id)) {
        const v = pickOption(nf, prefill.network);
        if (v !== undefined) {
          setVal(nf, v);
          await new Promise(res => setTimeout(res, 300));
          netNote = ` IN OR OON set to ${prefill.network} from the portal's network.`;
        }
      }
      network = prefill.network;
    }
    const log = applyPrefill(prefill, mode);
    // SPECIALITIES not on the page when the sections were opened (12/02, DD
    // INS 333704 David Vogt: "could not open (its title was not found on the
    // page)", every grid cell then "not on this form"): the form draws it
    // late, after the fields above are set. Wait for its title, open it and
    // fill the cells the first pass missed.
    if (sections.failed.includes("SPECIALITIES") && offPage.length) {
      say("Opening SPECIALITIES…");
      setButtons(false);
      await waitFor(() => clickTargets("SPECIALITIES", ["SPECIALTIES"]).length > 0, 10000);
      const again = await openSections(sectionClientId);
      setButtons(true);
      if (!again.failed.includes("SPECIALITIES")) {
        sections.failed = sections.failed.filter(t => t !== "SPECIALITIES");
        await sleep(300);
        fillMissed(log);
      } else {
        sections.why.SPECIALITIES = again.why.SPECIALITIES || sections.why.SPECIALITIES;
      }
    }
    // Star Dental's SPECIALITIES tabs: only the open one is on the page.
    // Jefferson's form (12/03) is tried the same way; a form without tabs
    // just lists the cells it could not find. Dentologie (12/22): its
    // Endodontics / Periodontics / Oral Surgery % stayed blank until its
    // ClientID was added here.
    let tabsNote = "";
    // Jefferson: every tab, for a copy of a filled row too (12/14).
    const copies = String(prefill.sabrina_client_id) === "11";
    // Star: every tab, to list its blank cells under Details too (BPO 12/18).
    const scanBlanks = String(prefill.sabrina_client_id) === "19";
    if (["19", "11", "17", "23", "16", "12", "24", "7", "18", "21", "15", "10"].includes(String(prefill.sabrina_client_id)) && (offPage.length || (copies && filledCells.length) || scanBlanks)) {
      say("Filling the SPECIALITIES tabs…");
      setButtons(false);
      const { opened, seen } = await fillOnTabs(log, copies, scanBlanks);
      setButtons(true);
      if (opened.length) tabsNote = ` Also filled on the ${opened.join(", ")} tab${opened.length > 1 ? "s" : ""}.`;
      // Cells still not found: which tabs were opened and what was on them,
      // so a missed tab or a row named otherwise shows in the Details list.
      if (offPage.length) {
        log.push({ status: "tabs opened", label: "SPECIALITIES",
                   value: seen.length ? seen.join("; ") : "no tabs found on this form" });
      }
    }
    // A section that would not open, and why, at the top of the Details list.
    sections.failed.forEach(title => log.unshift({ status: "could not open", label: title,
                                                    value: sections.why[title] || "unknown" }));
    // Plan-level rows: new plans only (an existing plan already has its own).
    const waitingSet = mode !== "existing" ? await fillWaitingPeriods(prefill.waiting_periods, log) : [];
    // ELIGIBILITY "New Plan" is set last (below): Sabrina clears it while the
    // rest of the form is being changed.
    const wantEligibility = mode === "new" && isEmpty(byName("noteInfo.eligibilityResult") || { value: "x" });
    applied = prefill;
    appliedNetwork = network;
    const n = s => log.filter(x => x.status === s).length;
    const whose = prefill.client_label ? `, ${prefill.client_label} form` : "";
    let text = `Filled ${n("filled")} from the ${prefill.carrier} portal (${network}-network, ${mode} plan${whose}).`;
    const extra = [];
    if (n("kept existing")) extra.push(`${n("kept existing")} kept as entered`);
    if (n("no matching option")) extra.push(`${n("no matching option")} with no matching option`);
    if (n("not accepted")) extra.push(`${n("not accepted")} not accepted by the form`);
    // Emptied on the server's word (Jefferson Cigna's Bruxism Only, 12/23).
    const emptied = log.filter(x => x.status === "cleared").map(x => x.label);
    if (emptied.length) extra.push(`emptied ${emptied.join(", ")}`);
    // "not on this form" is no longer counted or listed (user 12/23).
    if (extra.length) text += " " + extra.join(", ") + ".";
    text += tabsNote;
    text += netNote;
    if (!memberSame) text += ` Note: member ID differs (portal ${c.member_id}), DOB matches.`;
    // The portal scrape was made for another client (saved in the extension
    // popup): only that client's codes were scraped, so some rows of this
    // form may be missing (12/08).
    const scrapedFor = prefill.scraped_for_client;
    const wrongClient = Boolean(scrapedFor && scrapedFor.id && prefill.sabrina_client_id
      && String(scrapedFor.id) !== String(prefill.sabrina_client_id));
    if (wrongClient) {
      text += ` Note: this portal scrape was made for ${scrapedFor.name}, not ${prefill.client_label || "this form's client"}:` +
        " some codes may be missing. Save the right client in the extension popup and scrape again.";
    }
    if (sections.failed.length) {
      text += ` Could not open: ${sections.failed.join(", ")}. Open it and click Fill again.`;
    }
    // Let the form settle (React re-renders, sections that grew) before
    // listing what is still blank.
    await new Promise(res => setTimeout(res, 400));
    // Set last, together, and again while Sabrina clears them as the form settles.
    const late = [relationFromForm(log, prefill.keep_blank || []), mode === "new" ? eligibilityNewPlan(log, wantEligibility) : null]
      .filter(Boolean);
    // The waiting period row too (12/02, DD INS 333704 David Vogt): on a fill
    // that set IN OR OON itself, Sabrina emptied PERIOD / Months / APPLIES TO
    // a moment after they were filled. They are set again until they stay.
    const kept = await setAllAndKeep([...waitingSet, ...late], netNote && waitingSet.length ? 6 : 1);
    late.forEach(item => log.push({ status: kept.has(item.name) ? "filled" : "not kept by Sabrina",
                                    label: item.label, value: item.text }));
    waitingSet.filter(item => !kept.has(item.name))
      .forEach(item => log.push({ status: "not kept by Sabrina", label: item.label, value: item.text }));
    // The `clear` cells once more, after Sabrina's own reactions (12/23).
    if (clearList.length) {
      clearAgain();
      await new Promise(res => setTimeout(res, 700));
      clearAgain();
    }
    const blank = showDetails(log, prefill);
    if (blank) text += ` ${blank} field${blank === 1 ? " is" : "s are"} still blank (see Details).`;
    text += " Review, then Save or Submit.";
    if (identityMismatchMessage && !memberSame) {
      say(identityMismatchMessage, "warn");
    } else {
      say(text, n("no matching option") || !memberSame || wrongClient || blank ? "warn" : "ok");
    }
    // Sabrina ticks checkboxes late, with no event the list listens for: look again.
    setTimeout(recheckDetails, 1500);
  }

  // Relation to Insured the portal didn't give: Self when this form's patient
  // is the insured (same first name, last name and DOB on the form). Not when
  // the server says the client leaves it blank (`keep_blank`: Jefferson, BPO
  // 12/17).
  function relationFromForm(log, keepBlank = []) {
    if (keepBlank.includes("demographic.relationToInsured")) return null;
    const rel = byName("demographic.relationToInsured");
    if (!rel || !isEmpty(rel)) return null;
    const text = f => (f ? (f.isContentEditable ? f.innerText : f.value) : "").trim().toLowerCase();
    const pFirst = text(fieldByLabel(/^patient first name$/i)), pLast = text(fieldByLabel(/^patient last name$/i));
    const iFirst = pageVal("demographic.insuredFirstName").trim().toLowerCase()
                   || text(fieldByLabel(/^insured first name$/i));
    const iLast = pageVal("demographic.insuredLastName").trim().toLowerCase()
                  || text(fieldByLabel(/^insured last name$/i));
    const pDob = normDate(pageVal("demographic.patientDOB")), iDob = normDate(pageVal("demographic.insuredDob"));
    if (!pFirst || !pLast || !pDob || pFirst !== iFirst || pLast !== iLast || pDob !== iDob) return null;
    const v = pickOption(rel, "Self");
    if (v === undefined) return null;
    return { name: "demographic.relationToInsured", value: v, text: "Self",
             label: "Relation to Insured (patient is the insured)" };
  }

  // The server's `clear` cells emptied again once the form has settled, every
  // copy on the page: Sabrina may refill one when its row's other cells change
  // (D8090 Age beside its Yes/No, user 12/23: "blank even if it has Yes/No").
  // Returns how many were emptied again.
  let clearList = [];                         // the open fill's `clear` items
  function clearAgain() {
    let again = 0;
    clearList.forEach(q => {
      const els = q.code
        ? allByEnding([q.code, ...(GRID_ALIASES[q.code] || []), ...(q.aliases || [])].map(c => `_${c}_${q.column}`))
        : [questionEl(q.question, q.aliases || [])].filter(Boolean);
      els.filter(el => !el.closest("#iap-sabrina-panel") && !isEmpty(el)).forEach(el => {
        const one = [];
        clearOne(el, q.code ? `g:${q.code}:${q.column}` : "q:" + q.question, q.label, one);
        if (one[0] && one[0].status === "cleared") again++;
      });
    });
    return again;
  }

  // Set these dropdowns, wait, and set again any Sabrina cleared (it resets
  // some boxes as other fields change, including each other) until all stay.
  // Returns the names that stayed.
  // `minRounds`: keep checking at least this many rounds even when all stayed
  // (Sabrina's reset after IN OR OON changes can come a few seconds later).
  async function setAllAndKeep(items, minRounds = 1) {
    const stayed = new Set();
    for (let round = 0; round < Math.max(6, minRounds) && items.length; round++) {
      const boxOf = it => (it.el && it.el.isConnected ? it.el : byName(it.name));
      items.forEach(it => { const box = boxOf(it); if (box && box.value !== it.value) setVal(box, it.value); });
      await new Promise(res => setTimeout(res, 700));
      stayed.clear();
      items.forEach(it => { const box = boxOf(it); if (box && box.value === it.value) stayed.add(it.name); });
      if (stayed.size === items.length && round + 1 >= minRounds) break;
    }
    return stayed;
  }

  // Fill as New plan → ELIGIBILITY "New Plan" (BPO team, 11/2026), only when
  // it was empty before the fill (an operator's pick stays). Sabrina clears
  // this box when other fields change, so it is set after everything else and
  // set again if it was cleared a moment later.
  function eligibilityNewPlan(log, wanted) {
    const label = "Eligibility";
    const elig = byName("noteInfo.eligibilityResult");
    if (!elig) { log.push({ status: "not on this form", label, value: "New Plan" }); return null; }
    if (!wanted) { log.push({ status: "kept existing", label, value: "New Plan" }); return null; }
    const v = pickOption(elig, "New Plan");
    if (v === undefined) { log.push({ status: "no matching option", label, value: "New Plan" }); return null; }
    return { name: "noteInfo.eligibilityResult", value: v, text: "New Plan", label };
  }

  // ── keep the panel in step with the form ──────────────────────────────────
  // Sabrina's own pages only (the content script also matches other ispace.com sites).
  const onSabrina = () => /sabrina/i.test(location.hostname);
  let wasOnForm = null, cutOffShown = false;

  function refresh() {
    if (!onSabrina()) return;
    const onForm = onFillForm();
    // The panel lives on the Fill Form only; other Sabrina pages stay clean.
    if (!onForm) {
      if (host) host.style.display = "none";
      wasOnForm = false;
      pendingFill = false;
      return;
    }
    if (!host) buildPanel();
    host.style.display = "";
    // The extension was reloaded or updated while this tab stayed open: say
    // so as soon as it happens, not on the next click.
    if (disconnected()) {
      if (!cutOffShown) { cutOffShown = true; setButtons(false); say(RELOADED, "err"); }
      return;
    }
    if (onForm !== wasOnForm) {
      wasOnForm = onForm;
      pendingFill = false;
      applied = null; lastDetails = null;
      written = {};
      matchState = null;
      scrapeLoaded = false;
      ui.$("details").hidden = true;
      setButtons(false);
      say("Checking the portal scrape…");
      loadSettings();
    }

    // Buttons stay on without a scrape of this patient in this browser: Fill
    // can still use one made in another browser (Firefox → Edge).
    if (!filling) {
      const state = scrapeMatch();
      if (state !== matchState) {
        matchState = state;
        setButtons(state !== "loading");
        if (state === "none") {
          say("No portal scrape from this browser. Fill uses this patient's scrape from your other " +
              "browser (e.g. Firefox) if it was made in the last 60 minutes.", "warn");
        } else if (state === "other") {
          say(otherPatientText() + " Fill can still use this patient's scrape from your other " +
              "browser (e.g. Firefox) if it was made in the last 60 minutes.", "warn");
          applied = null; lastDetails = null;
        } else if ((state === "match" || state === "unknown") && !applied) {
          say("Ready. Pick New or Existing below. Sections are opened and filled for you.");
        }
      }
    }
    if (!onForm) {
      ui.$("network").textContent = "—";
      ui.$("patient").textContent = "—";
      return;
    }
    markSuggested();
    const networkField = byName("insuranceDetails.network");
    const network = pageVal("insuranceDetails.network");
    const picked = network === "In" || network === "Out";
    const scrapeNetwork = applied?.network_from_scrape && applied.network
      ? `${applied.network} (from portal)` : "";
    let networkLabel = network;
    if (!picked) {
      if (scrapeNetwork) networkLabel = scrapeNetwork;
      else if (networkField) networkLabel = "not picked";
      else networkLabel = activeClientId() === "17" ? "not on this form" : "section closed";
    }
    ui.$("network").textContent = networkLabel;
    ui.$("patient").textContent = pageVal("demographic.memberId") || ui.$("patient").textContent || "—";
    if (pendingFill && picked && !filling) {
      pendingFill = false;
      onFill();
      return;
    }
    if (applied && picked && network !== appliedNetwork) {
      if (applied.network_from_scrape) {
        // Cigna: the scrape holds one network only; there is nothing to switch to.
        say(`IN OR OON changed to ${network}, but this ${applied.carrier} scrape is ${applied.network}-network ` +
            `only. Set it back to ${applied.network}, or re-scrape with ${network === "Out" ? "Out-of-Network" : "an in-network option"} ` +
            `picked on the portal.`, "err");
      } else {
        say(`IN OR OON changed to ${network}. Click the same Fill button again to switch the benefits.`, "warn");
      }
      appliedNetwork = network;
    }
  }

  // Sabrina's own Save / Submit: the scrape has been used.
  document.addEventListener("click", e => {
    const b = e.target && e.target.closest && e.target.closest("button");
    if (!b || !applied || !applied.scrape_id) return;
    if (!/^\s*(save|submit)\s*$/i.test(b.textContent || "")) return;
    const id = applied.scrape_id;
    send({ type: "IAP_MARK_USED", scrape_id: id }).then(r => {
      if (!r.ok) {
        // Sabrina saved; only our "used" mark failed. Never claim it was made.
        if (ui) say(r.reloaded ? r.error
                    : `Sabrina saved, but this portal scrape could not be marked used: ${r.error}`, "warn");
        return;
      }
      applied = null; lastDetails = null;
      written = {};
      if (ui) { say("Saved. This portal scrape is now marked used."); loadSettings(); }
    });
  }, true);

  // Sabrina is a single-page app: the Fill Form appears without a page load.
  setInterval(refresh, 1000);
  refresh();
})();