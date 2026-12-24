"""Build Extension/client_codes.js: the CDT codes each Sabrina client reads.

The popup lets the operator save the client they are verifying for, and a
payer script scrapes only that client's codes instead of every client's
(Aetna: 219 codes in 5 searches -> about 45 codes in 2 searches).

A client's codes are the union of:
  1. the codes on its Sabrina Fill Form PDF (tools/client_pdf_codes.json, read
     from one sample PDF per client), or, for a client with no PDF there yet,
     its sheet in the "Sabrina Codes & C Q's Data - All Clients" workbook
     (already in Extension/toolkit_requirements.generated.js), and
  2. for a client this server fills, every code its fill reads: the CDT rows of
     its Fill Form spec (sabrina/<client>/sheet/spec.py) and the codes its
     carrier specs and rules read from the portal (sabrina/<client>/carriers/
     */spec.py, rules.py): a form row can be filled from another code (Ortho
     Coverage from D8080 / D8090 / D8010, Composite from D2391 / D2331 / D2140)
     and history is shared between codes (D1110 with D1120, D0274 with D0272),
     so those codes must be scraped too.

Codes listed for a client under "never" in tools/client_pdf_codes.json are
taken out last (Jefferson's D2194, user 12/24: Aetna says it is invalid).

A client with none of these is left out of the file; the popup offers it
with "all codes". A client listed under "exact" in that file gets its list
as is, with nothing added from (2). To add or update a client: put its form's codes in
tools/client_pdf_codes.json and run this script.

Usage (from the repo root):
    python tools/build_client_codes.py
"""

from __future__ import annotations

import importlib
import json
import re
import sys
import warnings
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
EXTENSION = REPO_ROOT / "Extension"
WORKBOOK_JS = EXTENSION / "toolkit_requirements.generated.js"
OUT = EXTENSION / "client_codes.js"
PDF_CODES = Path(__file__).resolve().parent / "client_pdf_codes.json"

# Sabrina ClientID -> (name shown in the popup, workbook sheets, server form spec).
# Names and IDs as in main.py SABRINA_CLIENT_NAMES.
CLIENTS = {
    26: ("Smile Partners", ["Smile Partner  Dental"], "smile_partners"),
    19: ("Star Dental", ["Star Dental"], "star_dental"),
    11: ("Jefferson Dental & Orthodontics", ["Jefferson Dental", "Jefferson "], "jefferson"),
    27: ("Park Place Dental", ["Park Dental"], "park_dental"),
    2:  ("Absolute Dental", ["Absolute Dental"], None),
    7:  ("Affinity", ["Affinity Dental"], "affinity"),
    10: ("Plum Dental", ["Plum Dental"], "plum"),
    12: ("Marquee Dental", ["Marquee Dental"], "marquee"),
    15: ("Beacon Dental", ["Beacon Dental"], "beacon"),
    16: ("Pearl Street Dental Partners", ["Pearl Street Dental"], "pearl_street"),
    17: ("Riccobene Brush and Floss", ["Riccobene Dental"], "riccobene"),
    18: ("Dentologie", ["Dentologie"], "dentologie"),
    20: ("Chord SDP", ["Chord Dental"], "chord"),
    21: ("Henritze Dental Group", ["Henritze Dental"], "henritze"),
    23: ("Eastern Dental", ["Eastern Dental"], "eastern"),
    24: ("Willis Dentistry", [], "willis"),
}

CDT = re.compile(r"\bD\d{4}\b")


def workbook_codes() -> dict[str, set[str]]:
    text = WORKBOOK_JS.read_text(encoding="utf-8")
    marker = "__DELTA_TOOLKIT_REQUIREMENTS_SPEC__ = deepFreeze("
    start = text.index(marker) + len(marker)
    spec, _ = json.JSONDecoder().raw_decode(text[start:])
    sheets: dict[str, set[str]] = {}
    for req in spec["requirements"]:
        sheets.setdefault(req["sheet_name"], set()).update(req.get("codes") or [])
    return sheets


def form_codes(client_key: str) -> set[str]:
    sys.path.insert(0, str(REPO_ROOT))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        spec = importlib.import_module(f"sabrina.{client_key}.sheet.spec")._SPEC
        # Rows of the live form the sheet doesn't list, which the fill reads
        # from their own code (prefill.py FORM_ONLY_SPEC: Jefferson's D7310,
        # D8220, D8680 on the ORAL SURGERY / ORTHODONTICS tabs, 12/23).
        try:
            extra = getattr(importlib.import_module(f"sabrina.{client_key}.prefill"), "FORM_ONLY_SPEC", [])
        except Exception:
            extra = []
    codes = {c for f in spec for c in CDT.findall(f"{f.get('key', '')} {f.get('label', '')}")}
    for f in extra:
        portal = f.get("portal")
        if isinstance(portal, tuple) and portal and portal[0] in ("code", "codefield"):
            codes |= {c for c in portal[1:] if CDT.fullmatch(c)}
    return codes


def carrier_codes(client_key: str) -> set[str]:
    codes: set[str] = set()
    for name in ("spec.py", "rules.py"):
        for path in (REPO_ROOT / "sabrina" / client_key / "carriers").glob(f"*/{name}"):
            codes |= set(CDT.findall(path.read_text(encoding="utf-8")))
    return codes


def main() -> int:
    sheets = workbook_codes()
    pdf_file = json.loads(PDF_CODES.read_text(encoding="utf-8"))
    pdfs = pdf_file["clients"]
    exact = set(pdf_file.get("exact", []))
    # Codes a client's list never asks for, even when its form or fill reads
    # them (Jefferson's "Amalgam D2194" row: Aetna answers "invalid code").
    never = {cid: set(codes) for cid, codes in (pdf_file.get("never") or {}).items()}
    clients = []
    for cid, (name, sheet_names, form) in CLIENTS.items():
        missing = [s for s in sheet_names if s not in sheets]
        if missing:
            raise SystemExit(f"{name}: workbook sheet(s) not found: {missing}")
        codes: set[str] = set()
        if str(cid) in pdfs:
            codes |= set(pdfs[str(cid)])
            source = "PDF"
        else:
            for s in sheet_names:
                codes |= sheets[s]
            source = "workbook"
        if str(cid) in exact:
            source += ", exact"
        elif form:
            codes |= form_codes(form) | carrier_codes(form)
            source += " + fill"
        codes -= never.get(str(cid), set())
        if not codes:
            print(f"  {name} (ClientID {cid}): no code list, popup offers all codes")
            continue
        clients.append({"id": cid, "name": name, "codes": sorted(codes)})
        print(f"  {name} (ClientID {cid}): {len(codes)} codes ({source})")

    clients.sort(key=lambda c: c["name"].lower())
    body = "[\n" + ",\n".join("  " + json.dumps(c) for c in clients) + "\n]"
    OUT.write_text(
        "// Generated by tools/build_client_codes.py; do not edit by hand.\n"
        "// Each Sabrina client's CDT codes: the popup saves the operator's client\n"
        "// and the payer scripts scrape only these codes.\n"
        f"globalThis.IAP_CLIENT_CODES = Object.freeze({body});\n",
        encoding="utf-8", newline="\n")
    print(f"Wrote {OUT.relative_to(REPO_ROOT)} ({len(clients)} clients)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
