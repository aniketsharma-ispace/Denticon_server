"""
Plum's Insurance Plan Breakdown, put into the label / value lines the parsers
read (every carrier folder's parser calls `plum_lines` first).

Plum's sheet (Mad's PDF of 12/23) is laid out unlike the other clients':

  * the patient's name and "DOB - Gender" stand at the top with no label;
  * Insurance Name is printed twice, first in the page's title;
  * Yearly Max and the deductibles are a table, "On Plan" then "Used";
  * Waiting Period is a number, 0 for none;
  * the column headers read "Frequency%", "AgeLimit", "Covered %";
  * a long cell wraps, its broken line ending in a space (or a hyphen).
"""

from __future__ import annotations

import re

# Printed on Plum's breakdown but not compared: they end the value before them.
PRINTED_ONLY = (
    # Headers
    "Demographics - Office&Patient/Subscriberinformatinon", "Coverage Information", "General Benefits",
    "Special Benefit Details", "Codes", "Exams", "Xray", "Cleanings +", "Crown/Bridges/Implants",
    "On Plan", "Used", "Eligibility Requirement", "Covered %", "Deductible", "(Remains)",
    # Top rows (UCCI's folder reads no Payor ID)
    "Payor ID", "If OON - Does the carrier assign benefits to the office?", "PT Relation to Subscriber", "OfficeName",
    "Staff:", "Date:",
    # Questions of General Benefits that are not in the "Plum Dental" Excel tab
    "Are Four Bitewings D0274 Downgraded to Two Bitewings D0272?", "Does plan allow 4 quads in one visit?",
    "Maximum teeth per visit", "Are D9932 and D9934 considered inclusive of D1110?",
    "Is it considered inclusive of D1110?",
    # Orthodontics
    "Waiting Period:Months", "Amount or Percent Paid on Initial Install", "Payment Timing",
)

_HEADERS = {"Frequency%": "Frequency", "AgeLimit": "Age Limit"}
_PATIENT = re.compile(r"^(\d{1,2}/\d{1,2}/\d{4})\s*-\s*\w*$")
_AMOUNT = re.compile(r"^\$?[\d,]+(?:\.\d+)?$")
_PLAN_USED = ("Yearly Max", "Individual Deductible", "Family Deductible")


def _joined(text: str) -> list[str]:
    """The sheet's lines, with a wrapped cell put back on one line."""
    out: list[str] = []
    open_cell = False
    for raw in (text or "").replace("\r", "").split("\n"):
        line = re.sub(r"\s+", " ", raw).strip()
        if not line:
            open_cell = False
            continue
        if open_cell:
            out[-1] += line if out[-1].endswith("-") else f" {line}"
        else:
            out.append(line)
        open_cell = (raw != raw.rstrip() and not line.endswith(":")) or bool(re.search(r"\w-$", line))
    return out


def plum_lines(text: str) -> str:
    """The breakdown's text as one label or value per line."""
    lines = _joined(text)

    # The untitled patient line, above everything else.
    for i, line in enumerate(lines[:6]):
        dob = _PATIENT.match(line)
        if dob and i:
            lines[i - 1:i + 1] = ["Patient Name", lines[i - 1], "Date of Birth", dob.group(1)]
            break

    # Insurance Name: the row under Insurance Information, not the title's.
    if "Insurance Information" in lines:
        head = lines.index("Insurance Information")
        if "Insurance Name" in lines[:head]:
            at = lines.index("Insurance Name")
            del lines[at:at + 2 if lines[at + 1] != "Member Id" else at + 1]

    out: list[str] = []
    in_coverage = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if line == "Coverage Information":
            in_coverage = True
        elif line == "General Benefits":
            in_coverage = False
        line = _HEADERS.get(line, line)
        label = next((x for x in _PLAN_USED if in_coverage and re.fullmatch(rf"{x}( .*)?", line)), None)
        if label:
            # On Plan, then Used: on the label's line or the lines under it.
            amounts = line[len(label):].split()
            while i + 1 < len(lines) and len(amounts) < 2 and _AMOUNT.match(lines[i + 1]):
                i += 1
                amounts.append(lines[i])
            out.append(label)
            out += amounts[:1]
            out += [f"Used: {label}", *amounts[1:2]]
        elif in_coverage and line == "Waiting Period" and i + 1 < len(lines) and re.fullmatch(r"\d+", lines[i + 1]):
            i += 1
            out += [line, "Yes" if int(lines[i]) else "No"]
        else:
            out.append(line)
        i += 1
    return "\n".join(out)
