"""
Beacon Dental — the Sabrina client (ClientID 15).

Built 12/23/2026 on Smile Partners' carrier layer (its 10 payers: Aetna,
Cigna, Delta Dental INS, DD NJ, DD RI, DD MO, DD Toolkit, Guardian, MetLife,
UCCI), copied from Henritze's copy into this folder so a change here never
reaches another client. Beacon's own:

  * each carrier's `spec.py` holds the rows of Beacon's worksheet (audited) and
    the Fill Form's other cells, read as Smile's copy of that carrier does;
  * `sheet/excel.py` reads the breakdown: Beacon's is an Excel worksheet, not a
    PDF, so the carriers' own PDF parsers are not used here;
  * `prefill.py` sends everything onto Beacon's Fill Form (the live form's input
    names, console list of 12/23) and leaves out what it has no row for;
  * Smile's own business decisions are left out: the rules about reading a
    portal stay, Smile's team defaults do not.
"""

from .carriers import CARRIERS, carrier_rules, detect_carrier
from .sheet import core_fields
from .sheet.excel import _MIN_MARKERS, is_beacon_sheet as is_sabrina_pdf, parse_beacon_workbook

# The names main.py calls on every client; the file is Beacon's Excel.
parse_sabrina_pdf = parse_beacon_workbook


def compare_sabrina_to_portal(sabrina_parsed: dict, portal_raw: dict) -> dict:
    """
    Audit an already-read worksheet with the folder of the carrier whose portal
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
    shape the extension downloads (`portals/guardian_pdf.py`).
    """
    from .portals.guardian_pdf import read_guardian_eligibility_pdf
    return read_guardian_eligibility_pdf(pdf_bytes)


async def audit_sabrina_pdf(sheet_bytes: bytes, portal_raw: dict) -> dict:
    """
    Full path: Beacon's Excel bytes + portal export → comparison payload.

    Raises ValueError (→ HTTP 422) when the export is from a portal with no
    folder, or when the upload is not Beacon's worksheet.
    """
    if not portal_raw:
        raise ValueError("Upload the insurance portal export (JSON or PDF) to compare against.")
    parsed = parse_beacon_workbook(sheet_bytes)
    if parsed["marker_count"] < _MIN_MARKERS:
        raise ValueError(
            "This Excel doesn't look like Beacon's breakdown worksheet (matched only "
            f"{parsed['marker_count']} of the expected labels). Upload the breakdown Excel "
            "downloaded from Sabrina.")
    return compare_sabrina_to_portal(parsed, portal_raw)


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
]
