"""
Henritze Dental Group — the Sabrina client (ClientID 21).

Built 12/22/2026 on Smile Partners' carrier layer (its 10 payers: Aetna,
Cigna, Delta Dental INS, DD NJ, DD RI, DD MO, DD Toolkit, Guardian, MetLife,
UCCI), copied from Dentologie's copy into this folder so a change here never
reaches another client. Henritze's own:

  * each carrier's `spec.py` is Henritze's sheet (the "Henritze Dental" tab of
    the All Clients Excel, labelled as its Insurance Plan Breakdown prints it),
    generated so a row reads its value the way Smile's copy of that carrier does;
  * `transforms.py` turns a carrier's reading into what Henritze asks (Prep / Seat);
  * `prefill.py` sends everything onto Henritze's Fill Form (the live form's
    input names, console list of 12/22) and leaves out what it has no row for;
  * `plan_day.py` reads the plan year's start Day;
  * Smile's own business decisions are left out: the rules about reading a
    portal stay, Smile's team defaults do not.
"""

from .sheet import core_fields, is_sabrina_pdf, parse_sabrina_pdf, sabrina_marker_count
from .carriers import CARRIERS, carrier_rules, detect_carrier


def compare_sabrina_to_portal(sabrina_parsed: dict, portal_raw: dict) -> dict:
    """
    Audit an already-parsed sheet with the folder of the carrier whose portal
    export this is. The result names that folder as `carrier`.

    Raises ValueError for an export from a portal with no folder.
    """
    key, rules = carrier_rules(portal_raw)
    result = rules.compare_sabrina_to_portal(sabrina_parsed, portal_raw)
    result["carrier"] = key
    return result


def read_portal_pdf(pdf_bytes: bytes) -> dict | None:
    """
    A carrier PDF this client reads itself, as that carrier's export — or None
    to leave it to the shared PDF parser.

    Guardian's Dental Eligibility page saved as a PDF is read into the same
    shape the extension downloads (`portals/guardian_pdf.py`); the shared
    parser's Guardian reading is DCA's, too thin for this audit.
    """
    from .portals.guardian_pdf import read_guardian_eligibility_pdf
    return read_guardian_eligibility_pdf(pdf_bytes)


async def audit_sabrina_pdf(pdf_bytes: bytes, portal_raw: dict) -> dict:
    """
    Full path: Sabrina PDF bytes + portal export → comparison payload, run
    entirely by the folder of the carrier whose export this is — it reads the
    sheet with its own parser, too.

    Raises ValueError (→ HTTP 422) when the export is from a portal with no
    folder, or when the upload is not a Sabrina breakdown.
    """
    if not portal_raw:
        raise ValueError("Upload the insurance portal export (JSON or PDF) to compare against.")
    key, rules = carrier_rules(portal_raw)
    result = await rules.audit_sabrina_pdf(pdf_bytes, portal_raw)
    result["carrier"] = key
    return result


__all__ = [
    "CARRIERS",
    "audit_sabrina_pdf",
    "carrier_rules",
    "compare_sabrina_to_portal",
    "core_fields",
    "detect_carrier",
    "is_sabrina_pdf",
    "parse_sabrina_pdf",
    "read_portal_pdf",
    "sabrina_marker_count",
]
