"""
Jefferson's answers from a carrier's own reading (spec rows with a
`jefferson` key). Each carrier's `_portal_value` passes its reading through
`jefferson_value`, so the audit and the Fill Form get the same answer.

    cob_nondup  "Is Coordination of Benefits Nonduplication": Yes for a
                non-duplication COB, No for any other COB the portal names.
    prep / seat "Are Major Services Paid on Prep" / "Or Seat": from the
                carrier's Prep Date / Seat Date.
    quads_le2   "Restricts to only 2 quads per day?": a same-day cap of 1 or 2
                quadrants is Yes, 3 or more No; no cap stated, no answer.
"""

from __future__ import annotations

import re


def _text(value) -> str:
    text = str(value or "").strip()
    return "" if text in ("—", "-", "None") else text


def jefferson_value(field: dict, value):
    how = field.get("jefferson")
    if not how:
        return value
    text = _text(value)
    if not text:
        return None
    low = text.lower()
    if low in ("yes", "no"):
        # Already Jefferson's answer (a carrier whose readers call each other,
        # DD RI, passes a value through this twice).
        return text.title()
    if how == "cob_nondup":
        return "Yes" if re.search(r"non[\s-]*dup", low) else "No"
    if how == "prep":
        return "Yes" if "prep" in low else "No" if "seat" in low else None
    if how == "seat":
        return "Yes" if "seat" in low else "No" if "prep" in low else None
    if how == "quads_le2":
        m = re.fullmatch(r"(\d+)(?:\s*quads?)?", low)
        return None if not m else "Yes" if int(m.group(1)) <= 2 else "No"
    return value
