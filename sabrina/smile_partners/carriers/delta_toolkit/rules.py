"""
The Delta Dental Office Toolkit's own rules.

Everything here reads something only the Toolkit export, or the Delta
printout attached to a Sabrina sheet, states. `portal.py` and `audit.py`
call these; the generic field readers stay there. RULES.md lists the rules.
"""

from __future__ import annotations

import re
from .vocabulary import (
    _blank, _names_differ_only_in_spacing, _norm_id, _norm_name, _norm_network, _num_agelimit, _num_date,
)


def _toolkit_eligibility(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Map Toolkit selected-member eligibility to the sheet's yes/no form."""
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    patient = ((portal_raw.get("metlife_data") or {}).get("patient") or {})
    raw = str(patient.get("eligibility") or "").strip().lower()
    if raw in {"active", "eligible", "yes", "y"}:
        return "Yes"
    if raw in {"inactive", "terminated", "ineligible", "no", "n"}:
        return "No"
    return None


def _toolkit_meta_value(portal_raw: dict, key: str) -> str | None:
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    meta = portal_raw.get("_toolkit_meta")
    if not isinstance(meta, dict):
        return None
    value = meta.get(key)
    return None if _blank(value) else str(value)


def _toolkit_major_payment_timing(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    return _toolkit_meta_value(portal_raw, "major_payment_timing")


def _toolkit_relationship(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Map Toolkit relationship wording to the Sabrina sheet wording."""
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    patient = ((portal_raw.get("metlife_data") or {}).get("patient") or {})
    raw = str(patient.get("relationship") or "").strip()
    if not raw:
        return None
    # Sabrina uses "Self" for the subscriber/patient relationship.
    if raw.lower() == "subscriber":
        return "Self"
    return raw


def _pdf_eligibility(text: str) -> str | None:
    m = re.search(r"Currently\s+Eligible\s*:\s*(Yes|No)\b", text or "", re.IGNORECASE)
    return m.group(1).title() if m else None


def _pdf_delta_patient_name(text: str) -> str | None:
    """
    Patient name as printed on the Delta benefit page embedded in the Sabrina PDF.

    The sheet's own Patient Name is often the short form the office knows
    ("Jane Doe"), while the Delta page carries the name on the plan
    ("Jane Marie Doe"). The Delta page labels it with a colon, which the
    sheet's own layout never does.
    """
    for m in re.finditer(r"Patient\s+Name\s*:[ \t]*([^\n]+)", text or "", re.IGNORECASE):
        name = re.split(r"\s+Client\b", m.group(1), maxsplit=1, flags=re.IGNORECASE)[0].strip()
        if name:
            return name
    return None


def _pdf_relationship(text: str) -> str | None:
    m = re.search(
        r"Relation(?:ship)?\s+to\s+Subscriber\s*:?\s*(Self|Subscriber|Spouse|Dependent|Child)\b",
        text or "",
        re.IGNORECASE,
    )
    if not m:
        m = re.search(r"Relationship\s*:\s*(Self|Subscriber|Spouse|Dependent)\b", text or "", re.IGNORECASE)
    if not m:
        return None
    raw = m.group(1).title()
    if raw.lower() == "subscriber":
        return "Self"
    return "Dependent" if raw.lower() == "child" else raw


def _pdf_major_payment_timing(text: str) -> str | None:
    m = re.search(
        r"Are\s+Major\s+Services\s+Paid\s+on\s+Prep\s+or\s+Seat\s+date\?\s*(Prep\s+Date|Seat\s+Date)",
        text or "",
        re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", m.group(1)).title() if m else None


def _pdf_ortho_coverage(text: str) -> str | None:
    m = re.search(r"Ortho\s+Coverage\s+(\d+(?:\.\d+)?%)", text or "", re.IGNORECASE)
    return m.group(1) if m else None




_PREMIER_NETWORK = "Premier Dentist"
_OUT_OF_NETWORK = "Nonparticipating Dentist"


# Which benefits a Delta Fee Schedule carries, from the office's fee schedule
# table (11/04 review):
#   Premier benefits: "#4 MI - DD Prem Reg6", "MI Delta Premier Region 6",
#                     "MI Delta Premier Perio", "#199 MI - DD Prem Perio"
#   PPO benefits:     "#3 MI - DD LITE Pr Reg6", "MI Delta Premier Lite Region 6",
#                     "MI Delta Premier Lite Perio", "#99 MI Delta Premier Lite Region 4",
#                     "#203 MI - DD PremLT Perio"
# A Premier Lite schedule names Premier too, so Lite is checked first. A bare
# "Pr" is not Premier.
_PREMIER_FEE_SCHEDULE_RE = re.compile(r"\bprem(?:ier)?\b", re.IGNORECASE)
_PREMIER_LITE_FEE_SCHEDULE_RE = re.compile(r"\blite\b|\bprem(?:ier)?\s*(?:lite|lt)\b", re.IGNORECASE)


def _fee_schedule_is_premier(fee_schedule: str) -> bool:
    """Whether a sheet's Fee Schedule carries the Premier Dentist benefits:
    it names Premier and is not a Premier Lite schedule (those carry PPO's)."""
    return bool(_PREMIER_FEE_SCHEDULE_RE.search(fee_schedule)
                and not _PREMIER_LITE_FEE_SCHEDULE_RE.search(fee_schedule))


def _toolkit_benefit_network(fields: dict) -> tuple[str | None, str, str]:
    """
    The Delta network whose benefits the sheet records, why, and any
    contradiction on the sheet itself (11/02, 11/03 and 11/04 reviews).

    1. A Premier Fee Schedule: the Toolkit's Premier Dentist figures
       (Timothy Zorn: 90/80/60 against PPO 100/90/70), even when In Network
       says Out. Such a sheet contradicts itself, so the conflict is returned.
       A Premier Lite schedule is not a Premier one: it carries the PPO
       figures (Anna Tucker: 90% against Premier 70%).
    2. In Network "Out", or a UCR fee schedule (the office's own fees, as an
       out-of-network office bills): the Nonparticipating Dentist figures. A
       UCR fee schedule on a sheet that says In is a conflict too.
    3. Anything else: PPO Dentist, as before (None).
    """
    # Local import: the adapter imports this package, so a module-level import
    # would be circular.
    from ...portals.delta_toolkit import _network_from_fee_schedule

    fee_schedule = str(fields.get("fee_schedule") or "").strip()
    in_network = _norm_network(fields.get("in_network"))
    if _fee_schedule_is_premier(fee_schedule):
        conflict = ("the sheet says In Network: Out, but its Fee Schedule names Premier"
                    if in_network == "OUT" else "")
        return _PREMIER_NETWORK, f"sheet Fee Schedule: {fee_schedule}", conflict
    ucr = _network_from_fee_schedule(fee_schedule) == "Out"
    if in_network == "OUT" or ucr:
        reasons = (["sheet In Network: Out"] if in_network == "OUT" else []) + (
            [f"sheet Fee Schedule: {fee_schedule}"] if ucr else [])
        conflict = ("the sheet says In Network: In, but its Fee Schedule is UCR"
                    if ucr and in_network == "IN" else "")
        return _OUT_OF_NETWORK, ", ".join(reasons), conflict
    return None, "", ""


def _same_text_ignoring_spaces(a, b) -> bool:
    """The same letters and digits once spaces and punctuation are ignored:
    "Smith Hosp itality , LLC" vs "Smith Hospitality, LLC" [11/16, as Star]."""
    left = re.sub(r"[^A-Z0-9]", "", str(a or "").upper())
    right = re.sub(r"[^A-Z0-9]", "", str(b or "").upper())
    return bool(left) and left == right


def _one_letter_apart(a: str, b: str) -> bool:
    """One letter added, dropped, changed, or two neighbours swapped."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diffs = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diffs) == 1 or (
            len(diffs) == 2 and diffs[1] == diffs[0] + 1
            and a[diffs[0]] == b[diffs[1]] and a[diffs[1]] == b[diffs[0]])
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return any(long_[:i] + long_[i + 1:] == short for i in range(len(long_)))


def _sheet_name_has_one_typo(sab_name, tool_name) -> bool:
    """
    The sheet's name words are the portal's, except one word of 4+ letters
    spelled one letter off a portal word of 4+ letters [11/30]: the sheet's
    "Ahkia HOUIE" for the plan's "AHKIRA N HOUIE". At least one word must be
    exact, so a first name alone, or two misspelled words, still fail.
    """
    rest = list(tool_name)
    typos = exact = 0
    for word in sab_name:
        if word in rest:
            rest.remove(word)
            exact += 1
            continue
        near = next((w for w in rest if len(w) >= 4 and len(word) >= 4
                     and _one_letter_apart(word, w)), None)
        if near is None:
            return False
        rest.remove(near)
        typos += 1
    return typos == 1 and exact >= 1


def _toolkit_identity_gate(sabrina_parsed: dict, portal_norm: dict) -> tuple[bool, list[str]]:
    """Validate identity/network before any Toolkit benefit comparison."""
    issues: list[str] = []
    fields = sabrina_parsed.get("fields", {})
    subscriber = portal_norm.get("patient_info") or portal_norm.get("subscriber_info") or {}

    sab_name = _norm_name(fields.get("patient_name"))
    tool_name = _norm_name(subscriber.get("name"))
    name_ok = bool(sab_name and tool_name and (
        sab_name == tool_name
        # "Lynette LaPointe" vs "LYNETTE LA POINTE" (11/10): the same letters.
        or _names_differ_only_in_spacing(sab_name, tool_name)))
    if not name_ok and sab_name and tool_name:
        # The sheet may hold a short form ("Jane Doe") of the name the plan
        # has on file ("Jane Marie Doe"). Accept it only when the Delta
        # benefit page inside the same PDF prints exactly the portal's name AND
        # the sheet's name is contained in it — so a different person still fails.
        # [11/30] A sheet name one letter off ("Ahkia HOUIE" for "AHKIRA N
        # HOUIE") passes too; the Patient Name row still flags it.
        delta_name = _norm_name(_pdf_delta_patient_name(sabrina_parsed.get("text", "")))
        name_ok = bool(
            delta_name
            and delta_name == tool_name
            and (set(sab_name) <= set(tool_name)
                 or _sheet_name_has_one_typo(sab_name, tool_name))
        )
    if not name_ok:
        issues.append(f"patient name mismatch ({fields.get('patient_name')!r} vs {subscriber.get('name')!r})")

    sab_dob = _num_date(fields.get("patient_dob"))
    tool_dob = _num_date(subscriber.get("dob"))
    if not sab_dob or not tool_dob or sab_dob != tool_dob:
        issues.append(f"DOB mismatch ({fields.get('patient_dob')!r} vs {subscriber.get('dob')!r})")

    sab_elig = _pdf_eligibility(sabrina_parsed.get("text", ""))
    tool_elig = _toolkit_eligibility({}, portal_norm)
    if not sab_elig or not tool_elig or sab_elig.lower() != tool_elig.lower():
        issues.append(f"eligibility mismatch ({sab_elig!r} vs {tool_elig!r})")

    sab_group = _norm_id(fields.get("group_number"))
    tool_group = _norm_id(subscriber.get("group_number"))
    if not sab_group or not tool_group or sab_group != tool_group:
        issues.append(f"group/client mismatch ({fields.get('group_number')!r} vs {subscriber.get('group_number')!r})")

    tool_network = str(((portal_norm.get("metlife_data") or {}).get("plan_details") or {}).get("network") or "").strip()
    normalized_network = re.sub(r"\s+", " ", tool_network).casefold()
    meta = portal_norm.get("_toolkit_meta") or {}
    if meta.get("export_network"):
        # Extension 1.53+ exports the one network picked before the crawl: it
        # must be the network the sheet records (Premier fee schedule → Premier
        # Dentist, In Network Out / UCR → Nonparticipating Dentist). Ty Keenum
        # (11/10): a Premier sheet with a Premier export. Star 11/09.
        expected = str(meta.get("requested_benefit_network") or "PPO Dentist")
        if normalized_network != re.sub(r"\s+", " ", expected).casefold():
            issues.append(
                f"Toolkit network mismatch ({tool_network!r}); the sheet records {expected} "
                f"benefits, so re-export choosing {expected}")
    elif normalized_network != "ppo dentist":
        # An older export keeps PPO Dentist as its own figures and every other
        # network under `out_of_network`.
        issues.append(f"Toolkit network mismatch ({tool_network!r}); expected PPO Dentist")

    return not issues, issues


_SRP_SENTENCE_RE = re.compile(
    r"\bD4341\b|scaling\s+and\s+root\s+plan(?:ing|ning)|root\s+plan(?:ing|ning)\s+and\s+scaling",
    re.IGNORECASE,
)


def _strings_in(node):
    stack = [node]
    index = 0
    while index < len(stack):
        item = stack[index]
        index += 1
        if isinstance(item, str):
            yield item
        elif isinstance(item, dict):
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)


def _toolkit_raw_section(portal_raw: dict, *path: str):
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    node = portal_raw.get("_raw_export")
    for step in path:
        if not isinstance(node, dict):
            return None
        node = node.get(step)
    return node


def _toolkit_srp_quads_per_day(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Extract an explicit per-day quadrant cap from D4341's own Toolkit record.

    A frequency such as "once in 24 months per area" is not a per-day cap and
    must not be reinterpreted as one. Return a value only when D4341's source
    limitation explicitly states a same-day/day quadrant count.
    """
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    raw_result = None
    results = _toolkit_raw_section(portal_raw, "coverages", "procedure_code_search", "results")
    if isinstance(results, list):
        raw_result = next((
            row for row in results
            if isinstance(row, dict) and str(row.get("procedureCode") or "").upper() == "D4341"
        ), None)

    sentences: list[str] = []
    if isinstance(raw_result, dict):
        for item in raw_result.get("limitations") or []:
            if not isinstance(item, dict):
                continue
            sentences.extend(str(s) for s in (item.get("exclusionsAndLimitations") or []) if s)
    proc = (bd.get("procs") or {}).get("D4341") or {}
    for sentence in proc.get("toolkit_source_limitations") or []:
        if sentence and sentence not in sentences:
            sentences.append(str(sentence))
    export = portal_raw.get("_raw_export") if isinstance(portal_raw, dict) else None
    for text in _strings_in(export):
        for sentence in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", text)):
            if _SRP_SENTENCE_RE.search(sentence) and sentence not in sentences:
                sentences.append(sentence)

    word_counts = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
    caps: set[str] = set()
    for sentence in sentences:
        low = sentence.casefold()
        if not re.search(r"\bquadrants?\b", low):
            continue
        if not re.search(r"same\s+date|per\s+day|per\s+date|same\s+day|date\s+of\s+service", low):
            continue
        match = re.search(
            r"(?:limited\s+to|maximum(?:\s+of)?|no\s+more\s+than|up\s+to)\s+"
            r"(one|two|three|four|five|\d+)\s+quadrants?\b",
            low,
        )
        if not match:
            continue
        raw_count = match.group(1)
        count = int(raw_count) if raw_count.isdigit() else word_counts.get(raw_count)
        if count is not None:
            caps.add(str(count))
    if caps:
        return next(iter(caps)) if len(caps) == 1 else None
    # 11/12 review (Max Entrekin): with no stated cap, the sheet's quadrant count
    # defaults to 2 when the Toolkit shows D4341 covered, and is left blank when
    # it is not covered (or D4341 was not looked up).
    return "2" if _toolkit_d4341_covered(bd) else None


def _toolkit_d4341_not_covered(bd: dict) -> bool:
    proc = (bd.get("procs") or {}).get("D4341") or {}
    return (str(proc.get("benefit_level") or "").strip().lower() in ("not covered", "0%", "0")
            or str(proc.get("toolkit_status") or "").strip().upper() == "NOT COVERED")


def _toolkit_d4341_covered(bd: dict) -> bool:
    proc = (bd.get("procs") or {}).get("D4341") or {}
    return bool(str(proc.get("benefit_level") or "").strip()) and not _toolkit_d4341_not_covered(bd)


_POST_OP_RE = re.compile(r"(\d+)[\s-]*day\s+post[\s-]*operative\s+period", re.IGNORECASE)
_PERIO_RE = re.compile(r"\bperiodontal\b|\bperio\b|\bD4910\b", re.IGNORECASE)


def _toolkit_perio_after_srp(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    "When Is First Perio Maintenance Allowed After SRP?"

    Only a post-operative period stated in one of D4910's own limitation
    sentences that names periodontal treatment counts. Anything else leaves the
    portal side blank: nothing is inferred from the sheet or from other codes.
    """
    if not isinstance(portal_raw, dict) or not portal_raw.get("_toolkit"):
        return None
    proc = (bd.get("procs") or {}).get("D4910") or {}
    for sentence in proc.get("toolkit_source_limitations") or []:
        text = str(sentence or "")
        match = _POST_OP_RE.search(text)
        if match and _PERIO_RE.search(text):
            return f"{match.group(1)} Days"
    return None


# How the sheet writes the age of a code that is not covered at all.
_NO_BENEFIT_AGES = {"0", "00", "nc", "n/c", "not covered", "not a covered benefit"}


def _toolkit_not_covered_age(bd: dict, code: str, sab_raw=None) -> str | None:
    """
    The age limit of a code the Toolkit itself reports Not Covered.

    Such a code states no age, and the sheet writes its age as 0 (or NC) or
    leaves it blank. Read it as "Not Covered", as the code's frequency already
    is, so the pair is compared — but only when the sheet states something; a
    blank sheet is left with nothing to compare.
    """
    proc = (bd.get("procs") or {}).get(code) or {}
    not_covered = (str(proc.get("benefit_level") or "").strip().lower() == "not covered"
                   or str(proc.get("toolkit_status") or "").strip().upper() == "NOT COVERED")
    return "Not Covered" if not_covered and not _blank(sab_raw) else None


def _toolkit_not_covered_age_agrees(sab_raw) -> tuple[bool | None, str]:
    """Whether the sheet's age agrees with a code the Toolkit does not cover."""
    if str(sab_raw or "").strip().casefold() in _NO_BENEFIT_AGES:
        return True, "both sides state no benefit for this procedure"
    age = _num_agelimit(sab_raw)
    if age is not None and age > 0:
        return False, "the sheet gives an age limit for a code the Toolkit does not cover"
    return None, "the Toolkit says the procedure is not covered; an age limit does not apply"
