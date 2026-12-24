"""
Reading the sheet.

The PDF is a flattened two-column grid, so a field is found by its label rather
than by position: the label's words are matched across the extracted text and
the value is whatever follows it, up to the next label.
"""

from __future__ import annotations

import re
from contextvars import ContextVar
from shared.pdf_extractor import _extract_text
from .spec import _SPEC
from .common import _DEBUG, log
from .vocabulary import _HISTORY_NONE, _num_date, _num_pct


# ══════════════════════════════════════════════════════════════════════════════
#  LABEL MATCHING
# ══════════════════════════════════════════════════════════════════════════════

def _norm_label(s: str) -> str:
    """
    Canonical form of a label for matching: lowercase, punctuation and the
    decorative $ / # / (…) markers dropped, whitespace collapsed.

        "Yearly Max($)"                  → "yearly max"
        "Orthodontics Deductible Amount$" → "orthodontics deductible amount"
        "Does Missing Tooth Clause Apply?"→ "does missing tooth clause apply"
    """
    s = (s or "").replace(" ", " ")
    s = re.sub(r"[$#()\[\]:?.,*]", " ", s.lower())
    s = s.replace("’", "'").replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip()


# Every label and alias in the spec is included here so a value hunt never
# swallows the next field's label as if it were this field's value.
_ALL_LABELS: set[str] = set()
for _f in _SPEC:
    if _f.get("derived"):
        continue          # read from a row's cells, never from a label
    _ALL_LABELS.add(_norm_label(_f["label"]))
    for _a in _f.get("aliases", ()):
        _ALL_LABELS.add(_norm_label(_a))


_OTHER_SHEET_LABELS = {_norm_label(s) for s in (
    # Demographics / office block
    "Office Name", "Provider Name", "Preferred Provider Name", "Chair Provider Name",
    "Provider Speciality", "Provider Specialty", "Appointment Date",
    "Relation to Subscriber", "SSN#", "Patient ID",
    # Insurance block
    "Insurance Plan Name", "Fee Schedule", "Insurance Phone",
    "Eligibility Term Date", "Patient Term Date", "Eligibility Notes",
    "PPO / Indemnity / HMO Plan?",
    # Coverage block
    "Applies To", "Period", "Ortho Maximum Covered", "Ortho Payment Timing",
    "Are Major Services Paid on Prep or Seat date?", "Pre-Authorize over",
    # Dentologie's Coverage block: rows after Pre-Authorize over, left blank.
    "Payment Timing", "Amount or Percent Paid on Initial Install",
    "Dependent Age Limit",
    # Benefit Details question rows that this audit does not compare
    "When Is First Perio Maintenance Allowed After SRP ?",
    # Section + table headers
    "Demographics", "Office Information", "Patient/Subscriber Information",
    "Insurance Information", "Coverage", "Benefit Details", "Benefit Name",
    "Frequency", "Percentage", "Age Limit", "History", "Insurance Plan Breakdown",
    # Jefferson's table header wraps "Age" / "Limit" onto lines of their own.
    "Age", "Limit",
    "Verification Date",
)}


# Section words and column headers from Sabrina sheet variants, kept as
# boundaries without treating them as values.
_NON_VALUES = _ALL_LABELS | _OTHER_SHEET_LABELS | {
    "patient information", "subscriber information", "benefits",
    "general benefit details", "plan information", "eligibility", "maximums",
    "deductibles", "orthodontics", "exams", "diagnostic", "preventive",
    "preventative", "basic restorative", "major restorative", "endodontics",
    "periodontics", "prosthodontics", "implant", "oral surgery", "adjunctive",
    "notes", "code", "description", "coverage %", "sabrina",
}


# NOTE: "yes"/"no" are deliberately NOT listed — they are the legitimate value
# of every Y/N field on the sheet, not headers.

# Every label on the sheet, compared or not — the set that stops a value.
# Indexed by first word so scanning a line for "does a label start here?" only
# tests the handful of plausible candidates.
_STOP_LABELS = _ALL_LABELS | _OTHER_SHEET_LABELS


# A label whose "#" is all that sets it apart from an ordinary word: "Group #"
# normalizes to "group" and "SSN#" to "ssn". Matched without its "#", "Group #"
# took the value "Group Management Services, Inc." for a label, and the sheet's
# Group Name read blank (Ty Keenum, 11/10). Such a label matches only where the
# "#" is printed.
_spec_printed = [_f["label"] for _f in _SPEC if not _f.get("derived")] + [
    _a for _f in _SPEC if not _f.get("derived") for _a in _f.get("aliases", ())]
_HASH_ONLY_LABELS = {
    _norm_label(_p) for _p in _spec_printed + ["SSN#"]
    if "#" in _p and len(_norm_label(_p).split()) == 1
} - {_norm_label(_p) for _p in _spec_printed if "#" not in _p}


_LABELS_BY_FIRST: dict[str, list[str]] = {}
for _lbl in _STOP_LABELS:
    if _lbl:
        _LABELS_BY_FIRST.setdefault(_lbl.split()[0], []).append(_lbl)


_SEP_RE = re.compile(r"^\s*[:\-–—=>|]+\s*")


_TRIM = " \t:-–—=|"


# A Benefit Details "Frequency" cell — "2X1Year", "1X12Months", "1XLifetime",
# "No Frequency", "NC", "Pre-D". These sit between a CDT label and its
# Percentage cell and must be stepped over when the field being read is a
# coverage percentage.
_FREQ_RE = re.compile(
    r"^(?:\d+\s*x\s*\d*\s*(?:year|month|lifetime|day|week|visit|provider)s?"
    r"|no\s+frequency|frequency\s+not\s+available|nc|n/c"
    r"|pre[\s-]?d(?:etermination)?)$",
    re.IGNORECASE,
)

_FREQ_RE_TOOLKIT = re.compile(
    r"^(?:\d+\s*x\s*\d*\s*(?:year|month|lifetime|day|week|visit|provider)s?"
    r"|no\s+frequency|frequency\s+not\s+available|nc|n/c|pre[\s-]?d(?:etermination)?)$",
    re.IGNORECASE,
)

_CDT_ROW_RE = re.compile(r"^\s*(D\d{4})(?:\s+.*)?$", re.IGNORECASE)

_TOOLKIT_PARSE: ContextVar[bool] = ContextVar("sabrina_toolkit_parse", default=False)


def _freq_match(text: str):
    return (_FREQ_RE_TOOLKIT if _TOOLKIT_PARSE.get() else _FREQ_RE).match(text)


# Cell text Sabrina wraps mid-phrase that is neither a label nor a frequency,
# e.g. "Not Available In" / "Web" under "Are Posterior Crowns Downgraded?".
_WRAPPED_PHRASES = {"not available in web"}


def _split_lines(text: str) -> list[str]:
    """PDF text → trimmed, non-empty lines (order preserved)."""
    out = []
    for raw in (text or "").replace(" ", " ").splitlines():
        line = re.sub(r"[ \t]+", " ", raw).strip()
        if line:
            out.append(line)
    return out


def _reflow_wrapped(lines: list[str]) -> list[str]:
    """
    Re-join text the PDF extractor split in the middle of a cell.

    Sabrina's table cells wrap, so one cell can arrive as two lines:

        D0220 PAs / "No" / "Frequency" / 100%      ← "No Frequency" wrapped
        Benefit Name / Frequency / ... / "Age" / "Limit"

    A fragment is identified by the fact that joining it to its predecessor
    produces something already known — one of the sheet's labels, or a
    Frequency phrase. Without this, the stray fragment "Frequency" collides
    with the table's own "Frequency" column header and is read as the next
    label, which ends the value hunt and leaves the whole row blank.

    Only a first piece that is NOT itself a complete label may absorb a
    follower, so two genuinely separate labels are never fused.
    """
    out = list(lines)
    for _ in range(3):                      # a cell can wrap more than once
        merged: list[str] = []
        i = 0
        changed = False
        while i < len(out):
            joined = None
            if _norm_label(out[i]) not in _STOP_LABELS:
                for take in (3, 2):         # longest wrap first
                    if i + take > len(out):
                        continue
                    cand = " ".join(out[i:i + take])
                    if (_norm_label(cand) in _STOP_LABELS or _norm_label(cand) in _WRAPPED_PHRASES
                            or _freq_match(cand.strip())):
                        joined = (cand, take)
                        break
            if joined:
                merged.append(joined[0])
                i += joined[1]
                changed = True
            else:
                merged.append(out[i])
                i += 1
        out = merged
        if not changed:
            break
    return out


# Page furniture that sits directly after the last table row.
_BOILERPLATE_RE = re.compile(
    r"^\s*(?:©|\(c\))|all rights reserved|verification date", re.IGNORECASE)


def _looks_like_value(candidate: str) -> bool:
    """A string is usable as a value unless it is a label, header or boilerplate."""
    if _BOILERPLATE_RE.search(candidate):
        return False
    n = _norm_label(candidate)
    return bool(n) and n not in _NON_VALUES


def _label_span(words: list[str], i: int, target: str) -> int:
    """
    How many words at `words[i:]` the label `target` occupies — 0 if it doesn't
    start there.

    Matched LONGEST-first so decoration that normalizes away ("$", "$:", "#")
    is consumed as part of the printed label; otherwise
    "Orthodontics Deductible Met Amount $: $0.00" would yield "$: $0.00".
    """
    n_target_words = len(target.split())
    max_take = min(len(words) - i, n_target_words + 3)
    for take in range(max_take, 0, -1):
        printed = " ".join(words[i:i + take])
        if _norm_label(printed) == target:
            if target in _HASH_ONLY_LABELS and "#" not in printed:
                continue
            return take
    return 0


def _any_label_at(words: list[str], i: int) -> bool:
    """Whether ANY known label begins at words[i] — the stop signal for a value."""
    if re.fullmatch(r"D\d{4}", words[i], re.IGNORECASE):
        return True
    norm = _norm_label(words[i])
    if not norm:
        return False
    if i == 0 and _freq_match(" ".join(words).strip()):
        return False
    for lbl in _LABELS_BY_FIRST.get(norm.split()[0], ()):
        if _label_span(words, i, lbl):
            return True
    return False


def _inside_known_label(words: list[str], position: int, target: str) -> bool:
    """Prevent a short field label from matching inside a longer printed label."""
    for start in range(position):
        first = _norm_label(words[start]).split()
        if not first:
            continue
        for label in _LABELS_BY_FIRST.get(first[0], ()):
            if label == target:
                continue
            span = _label_span(words, start, label)
            if span and position < start + span:
                return True
    return False


def _is_section_title(lines: list[str], i: int) -> bool:
    """
    Whether line i is a Benefit Details section title ("Dentures", "Crowns"):
    Sabrina prints the table's column headers right under it, starting with
    "Frequency". Jefferson names a row like its section ("Dentures"), so the
    title must never be read as the row.
    """
    return i + 1 < len(lines) and _norm_label(lines[i + 1]) == "frequency"


def _label_hit(lines: list[str], field: dict, i: int, p: int, span: int) -> bool:
    """
    Whether a label found at words[p] of line i is this field's row.
    `line_start` fields (Jefferson's "Fillings", "Dentures", "Coverage": words
    that also sit inside other labels or headers) must open their line, and
    never on a section title.
    """
    if not span:
        return False
    if field.get("line_start"):
        return p == 0 and not _is_section_title(lines, i)
    return True


def _refine_inline(kind: str, inline: str) -> str | None:
    """
    Validate an inline (same-line) value against the kind of cell expected.

    Returns None when the text clearly isn't that cell — a percentage field
    sitting next to a Frequency cell, or leftover label wording — so the caller
    falls through to the following lines instead of storing something wrong.
    """
    if kind != "pct":
        return inline
    # Whole string first, so multi-word statements survive intact ("Not Covered"
    # is a stated 0% benefit; splitting it into words loses that).
    if not _freq_match(inline) and _num_pct(inline) is not None:
        return inline
    # Otherwise this is a flattened row carrying several cells at once — take
    # the first token that reads as a percentage, stepping over Frequency cells.
    for token in inline.split():
        if _freq_match(token):
            continue
        if _num_pct(token) is not None:
            return token
    return None


def _pct_cell(s: str) -> bool:
    """
    A Percentage cell: Dentologie's sheet prints "100%", "80%", or "0" for not
    covered. A bare number above 0 is an Age Limit ("Sealants D1351 /
    1X36Months / 16 / NH") and a date is History, never a percentage.
    """
    s = (s or "").strip()
    return _num_pct(s) is not None and ("%" in s or s in ("0", "0.0", "0.00"))


def _pick_cell(kind: str, cands: list[tuple[int, str]]) -> tuple[int, str] | None:
    """
    Choose this field's value from the cells that follow its label.

    A Benefit Details row is printed one cell per line with empty cells left
    out, so a coverage percentage can be preceded by a Frequency cell and
    followed by Age Limit and History cells:

        D0120 Periodic Exam / 2X1Year / 100% / 01/28/2026
        D3310 Endodontics   / 80%
        D5899 Prosth Removable / NC / 0

    A percentage field therefore steps over Frequency cells and takes the first
    cell that actually reads as a percentage. Multi-line free text (an address
    wrapped across lines) is joined instead. Everything else takes the first cell.
    """
    if not cands:
        return None

    if kind == "pct":
        for m, cand in cands:
            if _freq_match(cand):
                continue                      # Frequency column — not the percentage
            if _pct_cell(cand):
                return m, cand
        return None

    if kind in ("address", "text"):
        # Sabrina wraps long values ("P O BOX 981282 , , EL PASO," / "TX - 79998")
        # across lines; a stop-label already ended the candidate list.
        joined = " ".join(c for _, c in cands).strip()
        return (cands[-1][0], joined) if joined else None

    return cands[0]


def _classify_row_cells(cells: list[str]) -> dict[str, str | None]:
    """
    Split one Benefit Details row's cells into its columns.

    Empty cells are omitted by the extractor, so position alone cannot say which
    column a cell belongs to — each is identified by its shape instead, in
    column order:

        Frequency   before the percentage, matching the frequency vocabulary
        Percentage  the first cell that reads as a percentage
        Age Limit   a bare 1-3 digit number after the percentage
        History     a date, or "NH", after the percentage

    A cell after the percentage that is none of these (the Coverage column, page
    furniture) is ignored rather than guessed at.
    """
    freq = pct = age = hist = None
    for cell in cells:
        s = cell.strip()
        if pct is None and hist is None and age is None:
            if freq is None and _freq_match(s):
                freq = s
                continue
            if _pct_cell(s):
                pct = s
                continue
            # No Percentage on the row (Dentologie's Periodic Exam: Frequency,
            # then History): the cell is the next column's.
            if not (_num_date(s) is not None or s.lower() in _HISTORY_NONE
                    or re.fullmatch(r"\d{1,3}", s)):
                continue
        if hist is None and (_num_date(s) is not None or s.lower() in _HISTORY_NONE):
            hist = s
        elif hist is not None and re.search(r"[;,]$", hist) and _num_date(s) is not None:
            # A History cell listing several dates wraps one date per line,
            # each but the last ending in Sabrina's ";" — "08/31/2026;" /
            # "04/20/2026". Keep every date, not only the first.
            hist = f"{hist} {s}"
        elif age is None and (
            re.fullmatch(r"\d{1,3}", s)
            or (_TOOLKIT_PARSE.get() and s.upper() == "NC")
        ):
            age = s.upper() if s.upper() == "NC" else s
    return {"frequency": freq, "percentage": pct, "age_limit": age, "history": hist}


def _benefit_details_bounds(lines: list[str]) -> tuple[int, int] | None:
    start = next(
        (i + 1 for i, line in enumerate(lines)
         if _norm_label(line) in {"benefit details", "general benefit details"}),
        None,
    )
    if start is None:
        return None

    section_headers = {
        "demographics", "office information", "patient subscriber information",
        "insurance information", "insurance plan breakdown",
        "verification date", "plan information", "eligibility", "maximums",
        "deductibles", "orthodontics", "benefits",
    }
    end = next(
        (i for i in range(start, len(lines))
         if _norm_label(lines[i]) in section_headers),
        len(lines),
    )
    return start, end


def _capture_benefit_rows(lines: list[str]) -> dict[str, dict]:
    """
    Read the Frequency / Age Limit / History cells for every CDT row.

    Runs as its own pass: the percentage is already resolved by the main field
    loop, and re-finding each label here keeps that verified path untouched.
    """
    rows: dict[str, dict] = {}
    for field in _SPEC:
        if field.get("derived") or field.get("portal_only") or field["section"] != "Coverage by CDT Code":
            continue
        targets = sorted(
            [_norm_label(field["label"])] +
            [_norm_label(a) for a in field.get("aliases", ())],
            key=lambda t: -len(t.split()))

        at = None
        start = _anchor_line(lines, field["after"]) if field.get("after") else 0
        for target in targets:
            for i in range(start, len(lines)):
                words = lines[i].split()
                if any(_label_hit(lines, field, i, p, _label_span(words, p, target))
                       for p in range(len(words))):
                    at = i
                    break
            if at is not None:
                break
        if at is None:
            continue

        cells = []
        for m in range(at + 1, min(at + 8, len(lines))):
            if _any_label_at(lines[m].split(), 0) or not _looks_like_value(lines[m]):
                break
            cells.append(lines[m])
        rows[field["key"]] = _classify_row_cells(cells)

    bounds = _benefit_details_bounds(lines)
    if bounds is None:
        return rows
    benefit_start, benefit_end = bounds
    for i in range(benefit_start, benefit_end):
        line = lines[i]
        match = _CDT_ROW_RE.match(line)
        if not match:
            continue
        code = match.group(1).upper()
        key = code.lower()
        if rows.get(key, {}).get("percentage") is not None:
            continue

        cells = []
        for candidate in lines[i + 1:i + 9]:
            if (_CDT_ROW_RE.match(candidate)
                    or _any_label_at(candidate.split(), 0)
                    or not _looks_like_value(candidate)):
                break
            cells.append(candidate)
        columns = _classify_row_cells(cells)
        if any(columns.values()):
            rows[key] = {
                column: columns[column] or (rows.get(key) or {}).get(column)
                for column in ("frequency", "percentage", "age_limit", "history")
            }
    return rows


def _anchor_line(lines: list[str], anchor: str) -> int:
    """First line on which the anchor label appears (at any column)."""
    norm = _norm_label(anchor)
    for i, line in enumerate(lines):
        words = line.split()
        for p in range(len(words)):
            if _label_span(words, p, norm):
                return i
    return 0


def _find_value(lines: list[str], field: dict, cursor: dict[int, int]
                ) -> tuple[str | None, int | None]:
    """
    Locate one field's value on the sheet.

    A label on a form PDF is followed by its value either on the SAME line — the
    grid row flattened by the text extractor, possibly with further columns
    after it — or on the NEXT line (label printed above its value). Both are
    tried, in that order.

    Matching is done at WORD level, not line level, because one flattened line
    routinely carries several fields:

        Individual Deductible($) $50.00 Paid to Date($) $50.00

    `cursor` remembers how far into each line has already been claimed, so the
    second field on a line still finds its own value and no value is read twice.
    `after` anchors a label that appears repeatedly ("Date of Birth",
    "Paid to Date($)") to the first occurrence following its section anchor.
    """
    # Longest label first: where one label is a prefix of another the more
    # specific wins, so "D0150 Diagnostic Exam Comp" is not matched as
    # "D0150 Diagnostic Exam" with a leftover "Comp" read as the value.
    targets = [_norm_label(field["label"])]
    targets += [_norm_label(a) for a in field.get("aliases", ())]
    targets.sort(key=lambda t: -len(t.split()))

    start_line = _anchor_line(lines, field["after"]) if field.get("after") else 0
    blank_at: int | None = None

    for target in targets:
        for i in range(start_line, len(lines)):
            words = lines[i].split()
            for p in range(cursor.get(i, 0), len(words)):
                span = _label_span(words, p, target)
                if not _label_hit(lines, field, i, p, span) or _inside_known_label(words, p, target):
                    continue

                # (a) value on the label's own line, up to the next label
                j = p + span
                k = j
                while k < len(words) and not _any_label_at(words, k):
                    k += 1
                inline = _SEP_RE.sub("", " ".join(words[j:k])).strip(_TRIM)
                if inline and _looks_like_value(inline):
                    refined = _refine_inline(field["kind"], inline)
                    if refined is not None:
                        cursor[i] = k
                        return refined, i
                    # Not the cell we're after (e.g. a Frequency cell, or label
                    # text the label pattern didn't cover) → try the next lines.

                # The label is used up either way — don't rematch it.
                cursor[i] = j

                # (b) value on the following line(s) — label-above-value layout,
                # which is how Sabrina prints both the demographics blocks and
                # the Benefit Details table (one cell per line, empty cells
                # omitted entirely).
                cands: list[tuple[int, str]] = []
                for m in range(i + 1, min(i + 8, len(lines))):
                    if cursor.get(m):
                        continue
                    cand = _SEP_RE.sub("", lines[m]).strip(_TRIM)
                    if not cand:
                        continue
                    if not _looks_like_value(cand) or _any_label_at(lines[m].split(), 0):
                        break          # next label reached — no more cells for this field
                    cands.append((m, cand))

                picked = _pick_cell(field["kind"], cands)
                if picked is not None:
                    m, value = picked
                    for idx, _ in cands:
                        cursor[idx] = len(lines[idx].split())   # consume skipped cells too
                        if idx == m:
                            break
                    return value, m

                blank_at = i
                break
            else:
                continue
            break  # label found on line i; stop scanning further lines
        if blank_at is not None:
            # The label is on the sheet with its cell left blank: an alias must
            # not go on to claim another field's line (Jefferson's blank
            # "Amount used to date ($)" took the deductible's "Paid to Date ($)").
            break

    return None, blank_at


# ══════════════════════════════════════════════════════════════════════════════
#  SABRINA PDF DETECTION
# ══════════════════════════════════════════════════════════════════════════════

# Labels that are distinctive to the Sabrina breakdown sheet. Generic dental
# words are deliberately excluded — they appear on carrier PDFs too.
_MARKERS = [
    "oon benefits",
    "starting month of plan year",
    "deductible applies to preventative",
    "deductible applies to diagnostic",
    "is there a waiting period",
    "does missing tooth clause apply",
    "preventative included in yearly max",
    "orthodontics deductible met amount",
    "orthodontics used amount",
    "coordination of benefits",
    "patient eff date",
    "member id",
    "payor id",
    "ortho maximum",
    "yearly max",
]


_MIN_MARKERS = 4


def is_sabrina_pdf(text: str) -> bool:
    """
    True when the PDF text looks like a Sabrina patient-breakdown export.

    Deliberately label-based rather than branding-based: the export does not
    reliably print the word "Sabrina", but its field sheet is unmistakable.
    """
    return sabrina_marker_count(text) >= _MIN_MARKERS


def sabrina_marker_count(text: str) -> int:
    """How many Sabrina marker labels the text contains (for diagnostics)."""
    flat = _norm_label(" ".join(_split_lines(text)))
    return sum(1 for m in _MARKERS if m in flat)


# ══════════════════════════════════════════════════════════════════════════════
#  PARSE: SABRINA PDF → {field key: raw string}
# ══════════════════════════════════════════════════════════════════════════════

def parse_sabrina_text(text: str, toolkit: bool = False) -> dict:
    """Pull every spec'd field out of already-extracted Sabrina PDF text."""
    token = _TOOLKIT_PARSE.set(toolkit)
    try:
        return _parse_sabrina_lines(text, toolkit)
    finally:
        _TOOLKIT_PARSE.reset(token)


def _parse_sabrina_lines(text: str, toolkit: bool) -> dict:
    # Dentologie's OON assignment question, wrapped by the PDF over three lines.
    text = re.sub(r"Will There Be Assignment Of[ \t]*\r?\n[ \t]*Benefits For Out Of Network[ \t]*\r?\n"
                  r"[ \t]*Benefits\?", "Will There Be Assignment Of Benefits For Out Of Network Benefits?",
                  text or "", flags=re.IGNORECASE)
    # Dentologie's "Starting Month of Plan Year" label, wrapped by the PDF ("Starting Month of Plan" / "Year").
    text = re.sub(r"Starting Month of Plan[ \t]*\r?\n[ \t]*Year\b", "Starting Month of Plan Year", text or "",
                  flags=re.IGNORECASE)
    # "Frequency not available" wrapped by the PDF ("Frequency not" / "available").
    text = re.sub(r"Frequency not[ \t]*\r?\n[ \t]*available", "Frequency not available", text or "",
                  flags=re.IGNORECASE)
    # A History date split over two lines by the PDF ("05/28/202" / "6").
    text = re.sub(r"(\b\d{1,2}/\d{1,2}/\d{3})[ \t]*\r?\n[ \t]*(\d)\b", r"\1\2", text or "")
    lines = _reflow_wrapped(_split_lines(text))

    values: dict[str, str | None] = {}
    cursor: dict[int, int] = {}     # line index → words already claimed
    missing_labels: list[str] = []

    for field in _SPEC:
        if field.get("derived") or field.get("portal_only"):
            continue                     # filled in from the row pass below
        value, idx = _find_value(lines, field, cursor)
        values[field["key"]] = value
        if idx is None:
            missing_labels.append(field["label"])

    # Frequency / Age Limit / History for each CDT row.
    benefit_rows = _capture_benefit_rows(lines)
    benefit_bounds = _benefit_details_bounds(lines)
    for row_key, columns in benefit_rows.items():
        values.setdefault(row_key, columns["percentage"])
        values[f"{row_key}__freq"] = columns["frequency"]
        values[f"{row_key}__age"] = columns["age_limit"]
        values[f"{row_key}__hist"] = columns["history"]
    for field in _SPEC:
        if field.get("derived"):
            values.setdefault(field["key"], None)

    if _DEBUG and missing_labels:
        log.warning("Sabrina labels not found in PDF (%d): %s",
                    len(missing_labels), ", ".join(missing_labels))

    return {
        "fields": values,
        "benefit_rows": benefit_rows,
        "benefit_labels": {
            match.group(1).lower(): line
            for line in (lines[benefit_bounds[0]:benefit_bounds[1]]
                         if benefit_bounds else [])
            if (match := _CDT_ROW_RE.match(line))
        },
        "labels_not_found": missing_labels,
        "line_count": len(lines),
        "toolkit_parse": toolkit,
        # Not audited, but they decide how History is read: the portal is held
        # to the day the sheet describes (DD MO's 11/10 + 11/11 team rule,
        # applied to DD NJ 12/02).
        "verification_date": _sheet_date(_VERIFICATION_DATE_RE, text),
        "appointment_date": _sheet_date(_APPOINTMENT_DATE_RE, text),
    }


# "Verification Date: 11/12/2026 22:33:15" (footer) and the "Appointment Date"
# cell ("11/17/2026 09:30 AM").
_VERIFICATION_DATE_RE = re.compile(
    r"verification\s+date\s*:?\s*(\d{1,2}/\d{1,2}/\d{2,4})", re.IGNORECASE)
_APPOINTMENT_DATE_RE = re.compile(
    r"appointment\s+date\s*:?\s*(\d{1,2}/\d{1,2}/\d{2,4})", re.IGNORECASE)


def _sheet_date(pattern: re.Pattern, text: str) -> str | None:
    """The first date the pattern finds in the sheet's text, as printed."""
    m = pattern.search(text or "")
    return m.group(1) if m else None


def parse_sabrina_pdf(pdf_bytes: bytes) -> dict:
    """Read a Sabrina PDF and return its parsed fields (+ the raw text)."""
    text = _extract_text(pdf_bytes)

    if len(text.strip()) < 100:
        raise ValueError(
            "This PDF has no readable text layer (it appears to be scanned or "
            "image-based), so it can't be parsed. Re-download the breakdown "
            "from Sabrina as a text PDF rather than a scan."
        )

    parsed = parse_sabrina_text(text)
    parsed["text"] = text
    parsed["marker_count"] = sabrina_marker_count(text)
    return parsed