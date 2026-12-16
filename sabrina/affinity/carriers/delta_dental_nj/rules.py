"""
Delta Dental of New Jersey, as this sheet needs it.

The NJ export is recognized and translated by `portals/delta_dental_nj.py`. What is
here is the sheet-specific part, and it is deliberately small:

  * The NJ portal states one network's benefits and never says whether this
    office is in that network, so the sheet's In Network field cannot be
    checked against it.
  * A code the portal states is Not Covered carries no age, which the sheet
    writes as 0 / NC or leaves blank; the pair is read as "no benefit".
  * D4341's quadrant count is the number the translation derived from the
    code's own description, and only a number counts.
  * The extension asks the portal about a fixed list of CDT codes. A row whose
    code was never asked, or was asked and answered with nothing to read, is
    not a disagreement and is reported as such.
"""

from __future__ import annotations

from .vocabulary import _blank, _num_agelimit


_NJ_SOURCE = "delta dental nj"


def _nj_candidates(portal_raw):
    """The export itself plus anything the extension may have wrapped it in."""
    if not isinstance(portal_raw, dict):
        return []
    found = [portal_raw]
    for key in ("delta_dental_nj_data", "nj_data", "portal_data", "_raw_export"):
        inner = portal_raw.get(key)
        if isinstance(inner, dict):
            found.append(inner)
    return found


def _is_nj_normalized(portal_raw) -> bool:
    """Whether this is the NJ translation (`portals/delta_dental_nj.py`)."""
    return bool(isinstance(portal_raw, dict) and portal_raw.get("_nj"))


def _nj_meta(portal_raw) -> dict:
    meta = portal_raw.get("_nj_meta") if isinstance(portal_raw, dict) else None
    return meta if isinstance(meta, dict) else {}


def _nj_in_network_unverifiable(portal_raw) -> bool:
    """
    True for an NJ export: the portal prints the plan's benefits but never says
    whether this office is in the network they were read under.
    """
    if _is_nj_normalized(portal_raw):
        return True
    return any(str(c.get("_source_insurer", "")).lower() == _NJ_SOURCE
               or str(c.get("state_code", "")).upper() == "NJ"
               for c in _nj_candidates(portal_raw))


def _nj_requested_codes(portal_raw) -> set[str]:
    """Every CDT code the extension looked up for this export."""
    return {str(c).upper() for c in (_nj_meta(portal_raw).get("requested_codes") or [])}


def _nj_unread_codes(portal_raw) -> set[str]:
    """Codes the portal answered with nothing to read (not found, invalid, …)."""
    return {str(c).upper() for c in (_nj_meta(portal_raw).get("unread_codes") or [])}


def _nj_row_code(field: dict, procs: dict) -> str | None:
    """
    The CDT code a row was read from: its own code, or for a row with a
    fallback, the first of its codes the portal returned.
    """
    src = field.get("portal")
    if not (isinstance(src, tuple) and src and src[0] in ("code", "codefield")):
        return None
    codes = [str(c).upper() for c in (src[1:] if src[0] == "code" else src[2:])]
    if field.get("code_fallback"):
        for code in codes:
            if code in procs:
                return code
    return codes[0] if codes else None


# ── Not Covered ────────────────────────────────────────────────────────────

# How the sheet writes the age of a code that is not covered at all.
_NO_BENEFIT_AGES = {"0", "00", "nc", "n/c", "not covered", "not a covered benefit"}


def _nj_is_not_covered(proc: dict) -> bool:
    return str((proc or {}).get("benefit_level") or "").strip().lower() in ("not covered", "0%", "0")


def _nj_not_covered_age(bd: dict, code: str, sab_raw=None) -> str | None:
    """
    The age limit of a code the NJ portal itself reports Not Covered.

    Such a code states no age, and the sheet writes its age as 0 (or NC) or
    leaves it blank. Read it as "Not Covered", as the code's frequency already
    is, so the pair is compared — but only when the sheet states something; a
    blank sheet is left with nothing to compare.
    """
    proc = (bd.get("procs") or {}).get(code) or {}
    return "Not Covered" if _nj_is_not_covered(proc) and not _blank(sab_raw) else None


def _nj_not_covered_age_agrees(sab_raw) -> tuple[bool | None, str]:
    """Whether the sheet's age agrees with a code the NJ portal does not cover."""
    if str(sab_raw or "").strip().casefold() in _NO_BENEFIT_AGES:
        return True, "both sides state no benefit for this procedure"
    age = _num_agelimit(sab_raw)
    if age is not None and age > 0:
        return False, "the sheet gives an age limit for a code the portal does not cover"
    return None, "the portal says the procedure is not covered; an age limit does not apply"


# ── D4341 ──────────────────────────────────────────────────────────────────

def _nj_d4341_not_covered(bd: dict) -> bool:
    return _nj_is_not_covered((bd.get("procs") or {}).get("D4341"))


def _nj_d4341_quads(bd: dict) -> str | None:
    """
    D4341 number of quadrants — the figure Sabrina prints in D4341's Age Limit
    column: the breakdown's count when it is a number ("Pre-D" and dashes are
    not).
    """
    value = str(bd.get("d4341_number_of_quads") or "").strip()
    return value if value.isdigit() else None

# ── Share-frequency questions (Jefferson 12/08) ─────────────────────────────
# Star's reading of the same portal (star_dental/carriers/delta_dental_nj/
# rules.py), which Jefferson's DD NJ test asked for: "D4910 shared freq with
# Prophy?" Yes, as the portal lists D4910 with D1110 under one limit.
# "Similar Procedures: - D0120-D0180, D9310, D9450" (a code's lookup) and
# "Similar procedures performed impact frequency limitations - D0210,D0330"
# (an Eligible Benefits row): the codes drawing on one frequency limit.
import re  # noqa: E402

_NJ_SIMILAR_RE = re.compile(
    r"similar\s+procedures(?:\s+performed\s+impact\s+(?:the\s+)?frequency\s+limit(?:ation)?s?)?"
    r"[\s:\-–—]*((?:D\d{4}(?:\s*[-–]\s*D\d{4})?\s*(?:[,/&]|and)?\s*)+)",
    re.IGNORECASE)


def _nj_code_list(text: str) -> set[str]:
    """'D0120-D0180, D9310' → every code it names, a range by its number."""
    codes = set()
    for m in re.finditer(r"D(\d{4})(?:\s*[-–]\s*D(\d{4}))?", str(text or ""), re.IGNORECASE):
        low = int(m.group(1))
        high = int(m.group(2)) if m.group(2) else low
        if high < low or high - low > 200:
            high = low
        codes.update(f"D{n:04d}" for n in range(low, high + 1))
    return codes


def _nj_similar_lists(portal_raw: dict) -> list[set[str]]:
    """Every list of codes the portal states as sharing a frequency limit."""
    lists = []
    texts = [str(row.get("services_and_usage") or "")
             for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or [] if isinstance(row, dict)]
    raw = (portal_raw or {}).get("_raw_export") if isinstance(portal_raw, dict) else None
    for proc in ((raw if isinstance(raw, dict) else {}).get("procedure_lookup") or []):
        if isinstance(proc, dict):
            texts.extend(str(v) for v in (proc.get("variations") or []))
    for text in texts:
        for m in _NJ_SIMILAR_RE.finditer(text):
            found = _nj_code_list(m.group(1))
            if found:
                lists.append(found)
    return lists


def _nj_shares_frequency(portal_raw: dict, pays, code_a: str, code_b: str) -> str | None:
    """
    Whether two codes draw on one frequency limit, as the portal states it:
    both named in one "Similar Procedures" list → Yes; each named in lists
    that never name the other → No. A code the plan does not pay for
    (`pays(code)` False), or one no list names, settles nothing.
    """
    if not (pays(code_a) and pays(code_b)):
        return None
    lists = _nj_similar_lists(portal_raw)
    if any(code_a in group and code_b in group for group in lists):
        return "Yes"
    if any(code_a in group for group in lists) and any(code_b in group for group in lists):
        return "No"
    return None
