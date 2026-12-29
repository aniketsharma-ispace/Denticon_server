"""
Smile Partners' DD INS and DD Toolkit Fill Form rules that the other clients
share (user, 12/28). Each client's carriers/<carrier>/prefill.py calls these
with its own form's names. Fill Form only; the audit is unchanged by them.
"""

import re

# ── DD INS: Waiting Periods ──────────────────────────────────────────────────
# The rows besides Basic and Major, each read off a representative code (Smile
# 12/08 and 12/09; on every client since 12/28: every form's Applies To has them).
EXTRA_WAITING_CODES = (
    ("Endo", ("D3310", "D3320", "D3330")),     # root canals
    ("Ortho", ("D8080", "D8090", "D8070")),    # comprehensive ortho
    ("Perio", ("D4341", "D4342", "D4260")),    # scaling / root planing, osseous surgery
    ("O.S", ("D7210", "D7240", "D7140")),      # extractions
)


# ── DD INS: History, Subscriber Age Limit (Marquee and Pearl Street, 12/29) ──
_SERVICE_DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")


def every_service_date(view: dict, spec: list, grid_target, to_date, procedure) -> list[dict]:
    """
    History is every service date the website has, newest first, even one that
    no longer counts against the code's frequency (Smile 12/23, Ops). The
    audit's reading drops those dates, so they are read here from the
    translated export; a code with no date is not returned and stays NH.
    `grid_target`, `to_date` and `procedure` are the client's own readers.
    """
    by_key = {f["key"]: f for f in spec}
    out = []
    for field in spec:
        target = grid_target(field, by_key)
        if not target or target[1] != "history":
            continue
        # ("codefield", "late_date_of_service", code, …): the first code stated.
        procs = (procedure(view, str(code).upper()) for code in field["portal"][2:])
        proc = next((p for p in procs if p), None) or {}
        found = {to_date(d) for d in _SERVICE_DATE.findall(str(proc.get("late_date_of_service") or ""))}
        dates = sorted((d for d in found if d), key=lambda d: (d[6:], d[:5]), reverse=True)   # MM/DD/YYYY
        if dates:
            out.append({"code": target[0], "column": "history", "value": ", ".join(dates),
                        "level": "appointment", "source": field["key"], "label": field["label"],
                        "replace": True})
    return out


def adult_ortho_no_age_limit(raw: dict) -> bool:
    """
    Whether the website covers adult ortho (D8090) and gives it age limits
    "None", as Star reads its Subscriber Age Limit (12/17).
    """
    for entry in (raw.get("tabs") or {}).get("benefits_search") or []:
        if not isinstance(entry, dict) or str(entry.get("code") or "").upper().strip() != "D8090":
            continue
        level = re.match(r"\s*(\d+(?:\.\d+)?)\s*%", str(entry.get("benefit_level") or ""))
        ages = [str(r.get("age_limits") or "").strip().lower()
                for r in entry.get("rows") or [] if isinstance(r, dict)]
        return bool(level) and float(level.group(1)) > 0 and bool(ages) and all(a == "none" for a in ages)
    return False


# ── DD Toolkit ───────────────────────────────────────────────────────────────
# What replaces a missing tooth: complete and partial dentures, implants, pontics.
_TOOTH_REPLACEMENT = frozenset({
    "D5110", "D5120", "D5130", "D5140", "D5211", "D5212", "D5213", "D5214",
    "D5225", "D5226", "D5282", "D5283", "D6010", "D6240", "D6245"})
_NOT_PAID = re.compile(r"not\s*covered|nc|0+(?:\.0+)?\s*%?", re.IGNORECASE)


def no_tooth_replacement(view: dict, values: dict) -> bool:
    """
    Whether "Does Missing Tooth Clause Apply?" is No because the plan pays for
    no tooth replacement. The website prints its "replace a tooth that has been
    missing" sentence only for a plan that does, so the reading leaves the
    clause not stated (12/04). An answer the website does give is kept.
    """
    if any(str(values.get(key) or "").strip() for key in ("missing_tooth", "q_missing_tooth")):
        return False
    procedures = ((view or {}).get("benefit_coverage") or {}).get("procedures") or []
    levels = [str(p.get("benefit_level") or "").strip() for p in procedures
              if isinstance(p, dict) and p.get("procedure_code") in _TOOTH_REPLACEMENT]
    return bool(levels) and all(_NOT_PAID.fullmatch(level) for level in levels)


def shared_perio_frequency(raw: dict, values: dict, frequency) -> list[dict]:
    """
    D4910 · Frequency from D1110, where the Toolkit states none for D4910 and
    its service history for D4910 is exactly D1110's, the website's sign that
    one limit counts both (Pearl Street's 12/16 rule). Any other D4910 keeps
    its own reading. `frequency` is the client's own frequency wording.
    """
    if str(values.get("d4910__freq") or "").strip().lower() not in ("", "frequency not available"):
        return []
    pct = re.match(r"(\d+(?:\.\d+)?)\s*%?$", str(values.get("d4910") or "").strip())
    if not pct or float(pct.group(1)) <= 0:
        return []
    results = ((raw.get("coverages") or {}).get("procedure_code_search") or {}).get("results") or []
    by_code = {r.get("procedureCode"): r for r in results if isinstance(r, dict)}
    perio, prophy = ({d for d in (by_code.get(code) or {}).get("utilization_history") or [] if d}
                     for code in ("D4910", "D1110"))
    if not perio or perio != prophy:
        return []
    donor = frequency(values.get("d1110__freq"))
    if not donor or not re.match(r"\d+X", donor):
        return []
    return [{"code": "D4910", "column": "frequency", "value": donor, "level": "plan", "replace": True,
             "source": "d1110__freq (D4910 history = D1110 history)", "label": "D4910 · Frequency"}]
