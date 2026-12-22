"""
Dentologie's answers from a carrier's own reading (spec rows with a
`dentologie` key). Each carrier's `_portal_value` passes its reading through
`dentologie_value`, so the audit and the Fill Form get the same answer.

    prep_or_seat  "Crowns Pay On": Dentologie's sheet answers it in one
                  cell, "Prep" or "Seat", from the carrier's Prep Date / Seat
                  Date (audit only: the form leaves this C question blank).

(Copied 12/14 from Jefferson's transforms, which also hold Jefferson's own
Yes/No questions.)
"""

from __future__ import annotations


def _text(value) -> str:
    text = str(value or "").strip()
    return "" if text in ("—", "-", "None") else text


def dentologie_value(field: dict, value):
    how = field.get("dentologie")
    if not how:
        return value
    text = _text(value)
    if not text:
        return None
    low = text.lower()
    if how == "prep_or_seat":
        return "Prep" if "prep" in low else "Seat" if "seat" in low else None
    return value
