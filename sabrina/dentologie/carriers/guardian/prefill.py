"""
Guardian's part of the Sabrina Fill Form prefill (Smile Partners).

sabrina/dentologie/prefill.py does the common work (the audit's readers,
the grid, formats) and calls these for what only Guardian's export can answer.
Change Guardian here; other carriers have their own carriers/<carrier>/prefill.py.

Written from the BPO team's QA of Guardian fills (AI Automation QA.xlsx, 11/30:
appointments 222152 and 331957). The audit reads the export as before.
"""

from __future__ import annotations

import re

# The form's option for a covered code whose frequency Guardian does not state.
FREQUENCY_NOT_AVAILABLE = "Frequency not available"


def _export(portal_raw: dict) -> dict | None:
    from .rules import _guardian_export
    try:
        return _guardian_export(portal_raw)
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  AN ANSWER WITH NO BENEFITS IN IT (BPO 11/30, appointment 222152)
# ══════════════════════════════════════════════════════════════════════════════

UNUSABLE_ANSWER = (
    "Guardian's answer for this patient came without its benefits: no service under "
    "Plan Options has a percentage, so no code could be read, and the maximums and met "
    "amounts in that answer cannot be trusted either. Nothing was filled. Reload the "
    "patient on Guardian, check the Plan Options table shows percentages, Crawl again, "
    "then Fill from portal.")


def unusable(portal_raw: dict) -> str | None:
    """
    Refuse an export whose Plan Options carry no coinsurance on any row.

    Guardian sometimes answers with every service listed but no percentage
    and no message (30-Nov-2026: one patient's crawls at 14:16 and 17:54 UTC;
    the crawl at 14:15 had both). Every code then reads Not Determined and the
    form got 33 fields and no benefits. The amounts in such an answer disagreed
    with the full answer a minute earlier (yearly maximum used $0.00 against
    $623.00), so nothing in it is safe to fill.
    """
    export = _export(portal_raw)
    rows = (export or {}).get("plan_options")
    if not isinstance(rows, list) or not rows:
        return None
    if any(isinstance(r, dict) and r.get("coinsurance") for r in rows):
        return None
    return UNUSABLE_ANSWER


# ══════════════════════════════════════════════════════════════════════════════
#  FORM-ONLY FIELDS AND THE FREQUENCY GUARDIAN DOES NOT STATE
# ══════════════════════════════════════════════════════════════════════════════

# Guardian's relation: the live export sends a code ("M" Member, "W" Wife), the
# eligibility printout a word ("Husband"). "S" (spouse or son?) is left alone.
_RELATION = (
    (r"^(?:m|member|self|employee|subscriber|policy\s*holder)$", "Self"),
    (r"^(?:w|h|sp|wife|husband|spouse|domestic\s+partner)$", "Spouse"),
    (r"^(?:c|d|child|son|daughter|dependent|student|stepchild)$", "Dependent"),
)


def _relation(value) -> str | None:
    text = re.sub(r"\s+", " ", str(value or "")).strip().lower()
    return next((option for pattern, option in _RELATION if re.match(pattern, text)), None)


def _says_no_limit(record: dict, code: str) -> bool:
    """Guardian's own words: the code is covered "with no frequency limitation"."""
    from ...portals.guardian import _GUARDIAN_NO_LIMIT_RE
    from ...portals.guardian_pdf import _applies, _evidence_blocks
    messages = record.get("message") if isinstance(record.get("message"), list) else []
    return any(_applies(b, code) and _GUARDIAN_NO_LIMIT_RE.search(b["text"])
               for b in _evidence_blocks(messages))


def _frequency_not_available(values: dict, export: dict) -> list[dict]:
    """
    Frequency "Frequency not available" for a covered code Guardian gives no
    frequency for (BPO 11/30, appointment 331957: "D2980 frequency is updated
    as 'No Frequency' - update it as 'Frequency not available' - applicable to
    all codes when frequency is not available").

    The audit reads two silences as "No Frequency" — a code covered in a
    sentence of its own that names no limit (D0220), and a CDT code search
    answer that names none (D2980, D4260) — and leaves the rest unstated
    (D0140, D4346). On the form all of them are "Frequency not available".
    "No Frequency" stays only where Guardian says "with no frequency
    limitation" (D9110 on some plans). Codes Guardian did not answer at all
    (no percentage: D5899, D6057, a CDT search that failed) stay blank.
    """
    from ...prefill import _not_covered, _pct_number
    from .spec import _SPEC

    records = {str(r.get("code") or "").upper(): r
               for r in (export.get("procedure_codes") or []) if isinstance(r, dict)}
    out = []
    for field in _SPEC:
        if field.get("aspect") != "freq":
            continue
        src = field.get("portal")
        if not (isinstance(src, tuple) and len(src) > 2 and src[0] == "codefield"):
            continue
        code = str(src[2]).upper()
        pct = values.get(field.get("row_key"))
        if pct is None or _not_covered(pct) or _pct_number(pct) in (None, "0"):
            continue
        freq = str(values.get(field["key"]) or "").strip()
        if freq and freq.lower() != "no frequency":
            continue
        if freq and _says_no_limit(records.get(code) or {}, code):
            continue
        out.append({"code": code, "column": "frequency", "value": FREQUENCY_NOT_AVAILABLE,
                    "level": "plan", "replace": True, "source": f"{field['key']} (not stated)",
                    "label": field["label"]})
    return out


def _ortho_maximum_covered(view: dict, values: dict, export: dict) -> str | None:
    """
    Ortho Maximum Covered from Guardian's Plan Allowance "Orthodontic" row on
    the network filled: a lifetime limit above $0 is "Lifetime" (BPO 12/02,
    Leslie Johnson: lifetime "$2000.00", left blank). Nothing otherwise:
    orthodontics Not Covered (the audit's maximum is then 0), or a row with
    no lifetime amount, which the audit's reader leaves without a maximum
    too (a yearly-only orthodontic limit has not been seen on Guardian).
    """
    from ...portals.guardian import _guardian_money, _guardian_on_network
    from ...prefill import _money
    from .rules import _guardian_meta

    ortho_max = _money(values.get("ortho_max") or "")
    if ortho_max is None or float(ortho_max) <= 0:
        return None
    network = _guardian_meta(view).get("network") or "in"
    row = next((r for r in _guardian_on_network(export.get("plan_allowance"), network)
                if "ortho" in str(r.get("coverage") or "").lower()), None)
    if not row:
        return None
    if (_guardian_money(row.get("lifetime_plan_limit")) or 0) > 0:
        return "Lifetime"
    return None


def form_only(view: dict, values: dict) -> list[dict]:
    """
    Relation to Insured, Calendar/Fiscal Year, Ortho Maximum Covered, and
    Frequency not available.
    """
    from ...portals.guardian import _guardian_plan_year_start

    export = _export(values.get("_raw") or {}) or {}
    out = []

    # Relation to Insured — Guardian's relation code ("W" → Spouse). BPO 11/30.
    relation = _relation(export.get("relation_to_member"))
    if relation:
        out.append({"name": "demographic.relationToInsured", "value": relation,
                    "level": "appointment", "source": "relation_to_member",
                    "label": "Relation to Insured"})

    # Calendar / Fiscal — the benefit period ("January 01 - December 31"):
    # a year starting in January is a calendar year. BPO 11/30.
    info = export.get("plan_information") if isinstance(export.get("plan_information"), dict) else {}
    start = _guardian_plan_year_start(info.get("benefit_period"))
    if start:
        out.append({"name": "insuranceDetails.calendarorfiscal",
                    "value": "Calendar" if start == "January" else "Fiscal",
                    "level": "plan", "source": "plan_information.benefit_period",
                    "label": "Calendar/Fiscal Year"})

    covered = _ortho_maximum_covered(view, values, export)
    if covered:
        out.append({"name": "benefitsInfo.orthoMaximumCovered", "value": covered,
                    "level": "appointment", "source": "plan_allowance.Orthodontic",
                    "label": "Ortho Maximum Covered"})

    out += _frequency_not_available(values, export)
    return out


# ══════════════════════════════════════════════════════════════════════════════
#  WHAT THE WEBSITE STATES (Affinity's 12/23 readings, Dentologie 12/24)
# ══════════════════════════════════════════════════════════════════════════════
# User 12/24 (Dentologie; Affinity 12/23): yes/no rows and fields fill from what the website states, as
# Pearl Street since 12/22; the engine reads most of them
# (prefill._website_answers), this carrier's own readings are here. Questions
# go out under the engine's WEBSITE_QUESTIONS keys. A reader error is caught
# here so it never drops the carrier's other extras.

# Guardian's posterior-crown answer falls back to a standard answer the page
# doesn't state (portal._breakdown_for_sheet): not read for the form (Pearl
# Street's 12/22).
FORM_ONLY_SPEC = [
    {"key": "q_crowns_downgraded", "label": "Posterior crowns downgraded", "kind": "yesno",
     "section": "Clauses", "portal": None},
]
