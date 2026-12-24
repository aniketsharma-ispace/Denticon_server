"""
Beacon's breakdown, read from its Excel worksheet into the same fields a PDF
client's parser returns.

Beacon has no breakdown PDF: Sabrina gives it an .xlsx laid out by cell (Mad's
sample of 12/23; its one visible sheet is "Blank manual", the others are fee
tables). A label's value is the cell just right of the label's merged range; the
benefit rows are read under their own column headings. Labels are found by their
text, not by address, so an added row doesn't shift the reading.

As filled in (Mad's second sample of 12/23, Delta Dental of Georgia):
  * Benefit Year says "Calendar" (or Fiscal), not a month; each carrier's
    compare.py holds it against the portal's plan year month;
  * D0367's and D0380's frequency is typed over their Procedure cell, in place
    of "CBCT Xray";
  * the missing tooth clause is typed beside "If yes, explain:". Only the "no
    missing tooth clause" wording has been seen: any other is passed on as
    written, never turned into a Yes or No;
  * Last CNS holds several dates in one cell.
A code's 0% is the worksheet's own starting value, so it counts only when
another cell of that row (Covered / Eligible, Ded, Frequency) is filled.
"""

from __future__ import annotations

import datetime
import io
import re
from zipfile import BadZipFile

from .spec import _SPEC

_CODE = re.compile(r"D\d{4}", re.IGNORECASE)

# Spec key → (label, which one from the top when the label repeats).
_LABELS: dict[str, tuple[str, int]] = {
    "ins_name":        ("ins co", 0),
    "ins_address":     ("claim address", 0),
    "patient_name":    ("patient's name", 0),
    "patient_dob":     ("dob", 0),
    "group_number":    ("group #", 0),
    "payor_id":        ("payor id", 0),
    "subscriber_name": ("subscriber's name", 0),
    "subscriber_dob":  ("dob", 1),
    "member_id":       ("id or ss #", 0),
    "in_network":      ("in network?", 0),
    "eff_date":        ("effective date", 0),
    "plan_year_start": ("benefit year", 0),
    "waiting_period":  ("is there a waiting period or pre-existing clause?", 0),
    "indiv_ded":       ("individual", 0),
    "family_ded":      ("family", 0),
    "ortho_max":       ("ortho max", 0),
    "yearly_max":      ("benefit max", 0),
    # CNS is the consult, D0140 "Limited Eval"; PANO is D0330.
    "d0140__freq":     ("cns limit", 0),
    "d0140__hist":     ("last cns", 0),
    "d0330__freq":     ("pano limit", 0),
    "d0330__hist":     ("last pan", 0),
}
# The amount met / used is the row under its own heading ("- Met", "- Used").
_BELOW = {"indiv_ded": "indiv_ded_paid", "family_ded": "family_ded_paid",
          "ortho_max": "ortho_max_paid", "yearly_max": "yearly_max_paid"}
# The frequency of these two is typed over their Procedure cell's own text.
_PROCEDURE_CELL = {"D0367": "cbct xray", "D0380": "cbct xray"}
_MARKERS = ("patient's name", "subscriber's name", "id or ss #", "ortho max", "benefit max",
            "cns limit", "pano limit", "what network is used to process claims?")
_MIN_MARKERS = 4


def _norm(value) -> str:
    text = re.sub(r"\s+", " ", str(value).replace("\u2019", "'")).strip().lower()
    return text.rstrip(":").strip()


def _text(value) -> str | None:
    """A cell as the audit's text: dates as MM/DD/YYYY, 1000.0 as 1000."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (datetime.datetime, datetime.date)):
        return value.strftime("%m/%d/%Y")
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return re.sub(r"\s+", " ", str(value)).strip() or None


def _percent(value) -> str | None:
    """0.8 (shown 80%) → '80%', 80 → '80%', '80%' as it is."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        n = round(value * 100 if value <= 1 else value, 2)
        return "0" if n == 0 else f"{n:g}%"
    return _text(value)


class _Sheet:
    def __init__(self, ws):
        self.ws = ws
        self.ends = {(r.min_row, r.min_col): r.max_col for r in ws.merged_cells.ranges}
        self.labels: dict[str, list] = {}
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.strip():
                    self.labels.setdefault(_norm(cell.value), []).append(cell)

    def right_of(self, row: int, col: int):
        """The cell after the label's merged range."""
        return self.ws.cell(row, self.ends.get((row, col), col) + 1).value

    def find(self, label: str, nth: int = 0):
        cells = self.labels.get(label) or []
        return cells[nth] if len(cells) > nth else None


def _missing_tooth(explained) -> str | None:
    """The missing tooth answer in the "If yes, explain:" cell, which may hold other notes."""
    text = _text(explained) or ""
    if re.search(r"\bno\s+missing\s+tooth\s+clause\b", text, re.IGNORECASE):
        return "No missing tooth clause"
    if re.search(r"missing\s+tooth", text, re.IGNORECASE):
        return f"Explained: {text}"         # shown as written, for a person to read
    return None


def _benefit_rows(sheet: _Sheet) -> dict[str, dict]:
    """Each code's row, under the headings of the table it sits in."""
    ws, rows, columns = sheet.ws, {}, {}
    for r in range(1, ws.max_row + 1):
        cells = {c: ws.cell(r, c).value for c in range(1, ws.max_column + 1)}
        heads = {_norm(v): c for c, v in cells.items() if isinstance(v, str)}
        if "code" in heads and "procedure" in heads:
            pct = heads.get("covered ins %") or heads.get("ins cov %")
            # Ded comes twice on the first table: the first is the plan's answer.
            ded = min((c for c, v in cells.items() if isinstance(v, str)
                       and _norm(v).rstrip(".") == "ded"), default=None)
            columns = {"code": heads["code"], "procedure": heads["procedure"], "percentage": pct, "ded": ded,
                       "covered": heads.get("covered") or heads.get("eligible"),
                       "frequency": heads.get("frequency")}
            continue
        if not columns:
            continue
        code = str(cells.get(columns["code"]) or "").strip().upper()
        if not _CODE.fullmatch(code):
            continue
        row = {k: _text(cells.get(columns[k])) if columns[k] else None
               for k in ("covered", "ded", "frequency")}
        if code in _PROCEDURE_CELL and not row["frequency"]:
            typed = _text(cells.get(columns["procedure"]))
            row["frequency"] = typed if typed and _norm(typed) != _PROCEDURE_CELL[code] else None
        pct = _percent(cells.get(columns["percentage"])) if columns["percentage"] else None
        if pct in ("0", "0%") and not any(row.values()):
            pct = None                  # the worksheet's starting value
        rows[code.lower()] = {"frequency": row["frequency"], "percentage": pct, "age_limit": None,
                      "history": None, "history_wrapped": None,
                      "covered": row["covered"], "ded": row["ded"]}
    return rows


def parse_beacon_workbook(data: bytes) -> dict:
    """
    {"fields", "benefit_rows", "labels_not_found", "text", "marker_count", …}, as
    the PDF clients' parse_sabrina_pdf returns it. Raises ValueError for a file
    that is not an Excel workbook.
    """
    from openpyxl import load_workbook
    from openpyxl.utils.exceptions import InvalidFileException
    try:
        book = load_workbook(io.BytesIO(data), data_only=True)
    except (BadZipFile, InvalidFileException, KeyError, OSError) as e:
        raise ValueError("This file could not be opened as an Excel workbook (.xlsx). Upload the "
                         "breakdown Excel downloaded from Sabrina.") from e

    sheets = [_Sheet(ws) for ws in book.worksheets if ws.sheet_state == "visible"]
    if not sheets:
        raise ValueError("This Excel workbook has no visible sheet to read.")
    markers, sheet = max(((sum(m in s.labels for m in _MARKERS), s) for s in sheets), key=lambda x: x[0])

    keys = {f["key"] for f in _SPEC}
    values: dict[str, str | None] = {f["key"]: None for f in _SPEC}
    missing = []
    for key, (label, nth) in _LABELS.items():
        cell = sheet.find(label, nth)
        if cell is None:
            missing.append(label)
            continue
        values[key] = _text(sheet.right_of(cell.row, cell.column))
        if key in _BELOW:
            under = sheet.ws.cell(cell.row + 1, cell.column).value
            if _norm(under or "") in ("- met", "- used"):
                values[_BELOW[key]] = _text(sheet.right_of(cell.row + 1, cell.column))
            else:
                missing.append(f"{label} - met / used")

    def beside(label):
        cell = sheet.find(label)
        return sheet.right_of(cell.row, cell.column) if cell else None

    values["missing_tooth"] = _missing_tooth(beside("if yes, explain"))
    # The network the claims are processed under ("Delta Dental PPO", "… Premier")
    # picks the Delta benefits to compare with, as Fee Schedule does on the PDFs.
    values["fee_schedule"] = _text(beside("what network is used to process claims?"))

    rows = _benefit_rows(sheet)
    for key, row in rows.items():
        if key not in keys:
            continue
        values[key] = row["percentage"]
        if row["frequency"] and f"{key}__freq" in keys:
            values[f"{key}__freq"] = row["frequency"]
    missing += [f["label"] for f in _SPEC
                if f["section"] == "Coverage by CDT Code" and not f.get("derived") and f["key"] not in rows]

    text = "\n".join(" ".join(str(c.value).split()) for row in sheet.ws.iter_rows() for c in row
                     if c.value is not None and str(c.value).strip())
    return {"fields": values, "benefit_rows": rows, "labels_not_found": missing,
            "fee_schedule": values["fee_schedule"],
            "verification_date": _text(beside("benefits as of date")),
            "worksheet": True, "line_count": sheet.ws.max_row, "text": text, "marker_count": markers}


def is_beacon_sheet(text: str) -> bool:
    """True when the text read off a workbook is Beacon's worksheet."""
    lines = {_norm(line) for line in (text or "").split("\n")}
    return sum(m in lines for m in _MARKERS) >= _MIN_MARKERS
