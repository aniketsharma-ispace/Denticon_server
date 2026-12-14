// Jefferson's Fill Form (12/14 DD MO fill report; 12/11 Cigna report): the
// whole ORAL SURGERY tab stayed blank. The panel's "tabs opened" line read
// ENDODONTICS, PERIODONTICS, ORTHODONTICS, Diagnostic, Dentures: "Diagnostic"
// and "Dentures" headings elsewhere on the page were taken for tabs, so the
// tab bar was never found and only the exactly-titled tabs were opened.
// Star's titles now find the bar; every tab in it is opened, whatever it is
// called. Run: node --test tests/js
"use strict";
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

// A small stand-in for the page: elements with text, attributes, children.
class El {
    constructor(tag, opts = {}, kids = []) {
        this.tagName = tag.toUpperCase();
        this.attrs = opts.attrs || {};
        this.ownText = opts.text || "";
        this.children = [];
        this.parentElement = null;
        kids.forEach(k => { k.parentElement = this; this.children.push(k); });
    }
    get innerText() {
        return this.children.length ? this.children.map(c => c.innerText).filter(Boolean).join("\n") : this.ownText;
    }
    get textContent() { return this.innerText; }
    getAttribute(n) { return n in this.attrs ? this.attrs[n] : null; }
    matches(sel) {
        if (sel === "*") return true;
        let m = sel.match(/^\[([\w-]+)="([^"]*)"\]$/);
        if (m) return this.attrs[m[1]] === m[2];
        m = sel.match(/^#(.+)$/);
        if (m) return this.attrs.id === m[1];
        throw new Error("selector not supported: " + sel);
    }
    closest(sel) {
        for (let e = this; e; e = e.parentElement) if (e.matches(sel)) return e;
        return null;
    }
    contains(n) {
        for (let e = n; e; e = e.parentElement) if (e === this) return true;
        return false;
    }
    querySelectorAll(sel) {
        const out = [];
        const walk = e => e.children.forEach(c => { if (c.matches(sel)) out.push(c); walk(c); });
        walk(this);
        return out;
    }
}
const el = (text, attrs) => new El("div", { text, attrs });
const box = (kids, attrs) => new El("div", { attrs }, kids);

function load(body) {
    const file = path.join(__dirname, "..", "..", "Extension", "content_sabrina.js");
    const src = fs.readFileSync(file, "utf8");
    const header = src.match(/function sectionHeader\(title\) \{[\s\S]*?\n {2}\}\n/);
    const tabs = src.match(/\/\/ <speciality-tabs>([\s\S]*?)\/\/ <\/speciality-tabs>/);
    assert.ok(header && tabs, "markers not found");
    const sandbox = { document: { body, querySelectorAll: s => body.querySelectorAll(s) } };
    vm.runInNewContext(header[0] + tabs[1] +
                       "\nthis.specialityTabs = specialityTabs;\nthis.titled = titled;\nthis.tabText = tabText;",
                       sandbox);
    return sandbox;
}

// Jefferson's SPECIALITIES: five tab boxes with no role="tab", the fourth
// titled otherwise than Star's, and "Diagnostic" / "Dentures" group headings
// on the General Breakdown grid.
function jeffersonPage(oralSurgeryTitle) {
    const bar = box([
        box([el("GENERAL BREAKDOWN")]), box([el("ENDODONTICS")]), box([el("PERIODONTICS")]),
        box([el(oralSurgeryTitle)]), box([el("ORTHODONTICS")]),
    ]);
    const grid = box([el("Diagnostic"), box([el("D0120")]), el("Dentures"), box([el("D5110")])]);
    return { body: new El("body", {}, [box([box([el("SPECIALITIES")]), bar, grid])]), bar };
}

test("Jefferson's form: every tab in the bar, ORAL SURGERY too, no stray headings", () => {
    for (const title of ["ORAL SURGERY & EXTRACTIONS", "ORAL & MAXILLOFACIAL SURGERY", "SURGERY"]) {
        const { body, bar } = jeffersonPage(title);
        const g = load(body);
        const got = g.specialityTabs().map(g.tabText);
        assert.deepStrictEqual(got, ["GENERAL BREAKDOWN", "ENDODONTICS", "PERIODONTICS", title, "ORTHODONTICS"]);
        assert.ok(g.specialityTabs().every(t => bar.contains(t)));
    }
});

test("role=tab tabs: the bar's tabs, not role=tab elements elsewhere on the page", () => {
    const tab = t => el(t, { role: "tab" });
    const bar = box([tab("GENERAL BREAKDOWN"), tab("ENDODONTICS"), tab("PERIODONTICS"),
                     tab("ORAL SURGERY / EXTRACTIONS"), tab("ORTHODONTICS")]);
    // A pop-up layer at the page's top level with tabs of its own.
    const overlay = box([tab("Diagnostic"), tab("Dentures")]);
    const g = load(new El("body", {}, [box([bar]), overlay]));
    assert.deepStrictEqual(g.specialityTabs().map(g.tabText),
                           ["GENERAL BREAKDOWN", "ENDODONTICS", "PERIODONTICS", "ORAL SURGERY / EXTRACTIONS", "ORTHODONTICS"]);
});

test("Star's form (exact titles, a tablist): the same five tabs as before", () => {
    const tab = t => el(t, { role: "tab" });
    const names = ["GENERAL BREAKDOWN", "ENDODONTICS", "PERIODONTICS", "ORAL SURGERY", "ORTHODONTICS"];
    const g = load(new El("body", {}, [box([box(names.map(tab), { role: "tablist" })])]));
    assert.deepStrictEqual(g.specialityTabs().map(g.tabText), names);
    // Star's form without role="tab": the bar's children.
    const g2 = load(new El("body", {}, [box([box(names.map(n => box([el(n)])))])]));
    assert.deepStrictEqual(g2.specialityTabs().map(g2.tabText), names);
});

test("a title, or a longer one starting with it; not a word that only starts the same", () => {
    const g = load(new El("body"));
    assert.ok(g.titled(el("Oral Surgery & Extractions"), ["ORAL SURGERY"]));
    assert.ok(g.titled(el("PERIODONTICS (IMPLANTS)"), ["PERIODONTICS"]));
    assert.ok(g.titled(el("General Breakdown"), ["GENERAL BREAKDOWN"]));
    assert.ok(!g.titled(el("ORAL SURGERYX"), ["ORAL SURGERY"]));
    assert.ok(!g.titled(el("ENDODONTICS NOTES?"), ["ORTHODONTICS"]));
});

test("only the longer list's names when Star's titles aren't there (Jefferson's 12/03 guess still works)", () => {
    const bar = box([box([el("DIAGNOSTIC")]), box([el("PREVENTIVE")]), box([el("RESTORATIVE")])]);
    const g = load(new El("body", {}, [box([bar])]));
    assert.deepStrictEqual(g.specialityTabs().map(g.tabText), ["DIAGNOSTIC", "PREVENTIVE", "RESTORATIVE"]);
});
