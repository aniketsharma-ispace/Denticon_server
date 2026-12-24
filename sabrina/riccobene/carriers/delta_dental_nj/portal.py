"""
Reading the portal side of each field, for a Delta Dental NJ export.

Most fields come straight out of the shared breakdown that `portals/` produces.
The ones here need more than a lookup — a maximum that belongs to another
class, a network status the portal cannot state, a coordination rule worded
five different ways.

Only an NJ export reaches this module, so the only carrier rules it calls are
NJ's own, in `rules.py`.
"""

from __future__ import annotations

import re
from .common import _UNLIMITED_MAX
from .vocabulary import _blank, _coalesce_keys, _norm_network, _num_cob, _num_money, _num_yesno
from .rules import (
    _nj_candidates,
    _nj_d4341_quads,
    _nj_in_network_unverifiable,
    _nj_meta,
    _nj_not_covered_age,
    _nj_shares_frequency,
)


# ══════════════════════════════════════════════════════════════════════════════
#  PORTAL SIDE
# ══════════════════════════════════════════════════════════════════════════════

def _portal_normalized(portal_raw: dict) -> dict:
    """
    The portal export in the shape the derived readers expect.

    The NJ export carries its own layout, which `portals/delta_dental_nj.py`
    translates into the standard contract — patient / plan_details /
    financials / covered_services / provisions under `metlife_data`. The readers
    below look for exactly that, so they run against the translation rather than
    the raw export; without this every derived field reads "not on portal" no
    matter what the portal actually said.
    """
    from ...portals.delta_dental_nj import _is_dd_nj_portal, _normalize_dd_nj_portal

    # The export may arrive bare or wrapped by the extension.
    for candidate in _nj_candidates(portal_raw):
        try:
            normalized = _normalize_dd_nj_portal(candidate) if _is_dd_nj_portal(candidate) else None
            if normalized is not None:
                # A few answers live in corners of the export that the shared
                # contract has no room for, so keep the original reachable
                # rather than re-deriving it.
                normalized.setdefault("_raw_export", candidate)
                return normalized
        except Exception:      # a malformed export must not sink the audit
            continue
    return portal_raw or {}


def _portal_breakdown(portal_raw: dict) -> dict:
    """
    Normalize the insurance portal export into the client's standard breakdown
    dict via `breakdown._extract`.

    Denticon is intentionally empty — this flow has no Denticon data — and the
    LLM interpreter is skipped because every audited field is a hard portal
    fact.
    """
    from ...breakdown import _extract as _extract_breakdown

    payload = _portal_normalized(portal_raw)
    payload = dict(payload) if isinstance(payload, dict) else {}
    payload["_skip_llm"] = True
    return _extract_breakdown(payload, {})


def _pct_from_procs(procs: dict, codes: tuple[str, ...]) -> str | None:
    """Coverage % for the first CDT code the portal actually reports."""
    for code in codes:
        proc = (procs or {}).get(code.upper())
        if not proc:
            continue
        level = proc.get("benefit_level") or proc.get("coverage") or proc.get("plan_pays")
        if not _blank(level):
            return str(level)
        # An explicit "not covered" frequency IS a stated 0% benefit.
        if "not covered" in str(proc.get("frequency_limit", "")).lower():
            return "0%"
    return None


def _procfield_from_procs(procs: dict, field: str, codes: tuple[str, ...]) -> str | None:
    """
    A named field off the first CDT code the portal actually reports.

    The frequency and service-date fields are exempt from the blank vocabulary:
    a frequency of "No Frequency" and a service date of "—" are both
    statements, though either reads as a blank anywhere else.
    """
    for code in codes:
        proc = (procs or {}).get(code.upper())
        if not proc:
            continue
        value = proc.get(field)
        if value is None:
            continue
        text = str(value).strip()
        if not text:
            continue
        if field in ("frequency_limit", "late_date_of_service") or not _blank(text):
            return text
    return None


def _eligible_table_value(portal_raw: dict, code: str, field: str) -> str | None:
    """Read a code-mapped value from the NJ Eligible Benefits table."""
    for row in _nj_meta(portal_raw).get("eligible_benefit_rows", []):
        if not isinstance(row, dict):
            continue
        if str(code).upper() not in {
                str(value).upper() for value in (row.get("codes") or [])}:
            continue
        value = row.get(field)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None


def _network_coverage(portal_raw: dict) -> tuple[bool, bool, bool]:
    """(pays in network, pays out of network, stated at all) per the coverage rows."""
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    pays_in = pays_out = stated = False
    services = ml.get("covered_services")
    if isinstance(services, list):
        for row in services:
            if not isinstance(row, dict):
                continue
            in_net = _coalesce_keys(row, "in_network", "in_net", "par")
            out_net = _coalesce_keys(row, "out_of_network", "out_network", "oon",
                                     "outofnetwork", "non_par")
            if not _blank(in_net) or not _blank(out_net):
                stated = True
            if _network_pays(in_net):
                pays_in = True
            if _network_pays(out_net):
                pays_out = True
    return pays_in, pays_out, stated


def _portal_in_network(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    The network selected for the Delta Dental NJ scrape.

    Otherwise:

    What the portal does state is the benefit under each network, per category.
    So the check is whether the network the sheet claims is one this plan pays
    under: a sheet saying "Out" against a plan that pays out of network agrees,
    and a sheet saying "Out" against a plan that only pays in network does not.
    """
    if _nj_in_network_unverifiable(portal_raw):
        network = str(_nj_meta(portal_raw).get("selected_network") or "").lower()
        if network in ("ppo", "premier"):
            return "In"
        if network in ("out_of_network", "out of network", "oon"):
            return "Out"
        return None

    pays_in, pays_out, stated = _network_coverage(portal_raw)

    if stated:
        claimed = _norm_network(sab_raw)
        if claimed == "OUT":
            return "Out" if pays_out else ("In" if pays_in else None)
        if claimed == "IN":
            return "In" if pays_in else ("Out" if pays_out else None)
        if pays_in:
            return "In"
        if pays_out:
            return "Out"
        return None

    for cand in (bd.get("network_status"), bd.get("fee_schedule"), bd.get("plan_type")):
        verdict = _norm_network(cand)
        if verdict:
            return "In" if verdict == "IN" else "Out"
    return None


def _network_pays(value) -> bool:
    """Whether a coverage cell states a benefit above 0% for that network."""
    if _blank(value):
        return False
    text = str(value).lower()
    if "not covered" in text or "no coverage" in text:
        return False
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
    return bool(m) and float(m.group(1)) > 0


def _portal_yearly_max_paid(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Amount applied to the yearly max. Portals report the REMAINING balance, so
    paid-to-date = total − remaining.
    """
    total = _num_money(bd.get("yearly_max"))
    remaining = _num_money(bd.get("yearly_rem"))
    if total is None or remaining is None:
        return None
    if total >= _UNLIMITED_MAX:      # unlimited max → "used" is not derivable
        return None
    return f"{max(total - remaining, 0.0):.2f}"


def _portal_cob(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Coordination-of-benefits method as stated in the portal's provisions."""
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    for prov in (ml.get("provisions") or []):
        if not isinstance(prov, dict):
            continue
        if "coordination of benefits" not in str(prov.get("rule", "")).lower():
            continue
        method = _num_cob(prov.get("value"))
        if method:
            return method[1]
        # The provision exists but names no method we recognize — report the
        # raw text rather than silently claiming the portal said nothing.
        return str(prov.get("value", "")).strip() or None
    return None


def _ortho_is_covered(portal_raw: dict) -> bool | None:
    """Whether the portal states orthodontics is covered at all."""
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    for row in (ml.get("covered_services") or []):
        if not isinstance(row, dict):
            continue
        if "ORTHODONT" not in str(row.get("category", "")).upper():
            continue
        cells = " ".join(str(row.get(k, "")) for k in
                         ("in_network", "out_of_network", "out_network")).lower()
        if not cells.strip():
            return None
        percents = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*%", cells)]
        if percents:
            return max(percents) > 0
        return "not covered" not in cells
    return None


def _lifetime_belongs_elsewhere(portal_raw: dict) -> str | None:
    """
    The class a non-orthodontic lifetime maximum belongs to, if any.

    On some plans the only lifetime maximum is another class (TMJ) that this
    audit does not cover.
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    lifetime = (ml.get("financials") or {}).get("ortho_lifetime")
    if not isinstance(lifetime, dict):
        return None
    category = lifetime.get("category")
    if _blank(category):
        return None
    text = str(category).strip()
    return None if re.search(r"orthodont|^ortho\b", text, re.IGNORECASE) else text


def _portal_ortho_age(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Orthodontic age limit: the plan's own, where the Eligible Benefits tab
    states one, otherwise whatever the orthodontic code rows state.
    """
    plan_age = _nj_meta(portal_raw).get("ortho_age")
    if not _blank(plan_age):
        return str(plan_age)
    procs = bd.get("procs", {})
    return _procfield_from_procs(procs, "age_limit", ("D8080", "D8090", "D8010"))


def _general_ortho_deductible(portal_raw: dict) -> tuple[str, str] | None:
    """
    The NJ portal lists no orthodontic deductible amount. Where the Eligible
    Benefits Orthodontics row states "Deductible: No" and pays above 0%, no
    deductible applies to orthodontics: $0, $0 met (Star's reading, 12/09;
    Riccobene DD NJ fill report, 12/15). A row saying Yes, or none, states no
    amount: nothing stands in.
    """
    for row in _nj_meta(portal_raw).get("eligible_benefit_rows") or []:
        if not isinstance(row, dict) or not re.search(r"orthodont", str(row.get("benefit_class") or ""), re.I):
            continue
        pays = re.search(r"(\d+(?:\.\d+)?)\s*%", str(row.get("plan_pays") or ""))
        if pays and float(pays.group(1)) > 0 and str(row.get("deductible") or "").strip().lower() == "no":
            return "0.00", "0.00"
        return None
    return None


def _portal_ortho_ded(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Orthodontic deductible, as the breakdown states it (else see _general_ortho_deductible)."""
    value = bd.get("ortho_ded")
    if not _blank(value):
        return str(value)
    general = _general_ortho_deductible(portal_raw)
    return general[0] if general else None


def _portal_ortho_ded_met(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Amount met against the orthodontic deductible, as the breakdown states it."""
    value = bd.get("ortho_ded_paid")
    if not _blank(value):
        return str(value)
    general = _general_ortho_deductible(portal_raw)
    return general[1] if general else None


def _portal_ortho_max(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Orthodontic lifetime maximum, guarded against another class's figure.

    Two ways a non-zero maximum here can be wrong: the portal's only lifetime
    maximum belongs to a different class (TMJ), or the plan states orthodontics
    is not covered at all — in which case there is no orthodontic maximum to
    report and the sheet's 0 is correct.
    """
    if _lifetime_belongs_elsewhere(portal_raw):
        return "0.00"
    if _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max")
    return None if _blank(value) else str(value)


def _portal_ortho_maximum_covered(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    maximum = _portal_ortho_max(bd, portal_raw)
    amount = _num_money(maximum)
    return "Lifetime" if amount is not None and amount > 0 else None


_PAID_ON_RE = re.compile(
    r"paid\s+upon\s+(?:the\s+)?(completion|seat|preparation|prep)\s+date|"
    r"benefit\s+determination\s+based\s+on\s+the\s+(completion|seat|preparation|prep)\s+date",
    re.IGNORECASE)


def _stated_paid_on(portal_raw: dict) -> str | None:
    """
    Prep or Seat where the portal states it (Star's reading, 12/09; Riccobene
    DD NJ fill report, 12/15): a lookup's "This Service paid upon Completion
    Date" (D2740's first) or the plan note "the plan will make a benefit
    determination based on the completion date of service". Completion (seat)
    date → Seat Date, preparation date → Prep Date.
    """
    raw = (portal_raw or {}).get("_raw_export") if isinstance(portal_raw, dict) else None
    raw = raw if isinstance(raw, dict) else {}
    lookups = [r for r in raw.get("procedure_lookup") or [] if isinstance(r, dict)]
    lookups.sort(key=lambda r: str(r.get("code") or "").upper() != "D2740")
    texts = [" ".join(str(v) for v in r.get("variations") or []) for r in lookups]
    texts += [str(note) for note in raw.get("procedure_notes") or []]
    for text in texts:
        m = _PAID_ON_RE.search(text)
        if m:
            word = (m.group(1) or m.group(2)).lower()
            return "Seat Date" if word in ("completion", "seat") else "Prep Date"
    return None


def _portal_major_paid_on(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    if _num_yesno(bd.get("or_seat")) == "YES":
        return "Seat Date"
    if _num_yesno(bd.get("major_on_prep")) == "YES":
        return "Prep Date"
    return _stated_paid_on(portal_raw)     # not stated: blank (Smile defaulted Seat Date)


def _portal_ortho_used(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Ortho amount used, under the same guards as the maximum."""
    if _lifetime_belongs_elsewhere(portal_raw):
        return None     # Riccobene: no ortho maximum stated → blank (Smile: 0.00)
    if _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max_paid")
    return None if _blank(value) else str(value)


def _portal_prev_in_max(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether preventive services count toward the yearly maximum.

    The portal states it as the category list printed under the Annual maximum.
    Preventive appearing in that list means it draws down the maximum. When the
    NJ portal does not provide that list, use the requested default of Yes.
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    financials = ml.get("financials") or {}
    annual = financials.get("annual_max") or {}
    applies = (_coalesce_keys(annual, "applies_to", "description")
               if isinstance(annual, dict) else None)
    annual_text = str(applies or "").lower()
    evidence = [annual_text]
    evidence.extend(
        str(row.get("services_and_usage") or "")
        for row in _nj_meta(portal_raw).get("eligible_benefit_rows", [])
        if isinstance(row, dict)
    )
    text = " ".join(evidence).lower()
    if re.search(
        r"prevent(?:ive|ative).{0,80}(?:not\s+included|excluded|does\s+not\s+count)",
        text,
    ) or re.search(
        r"(?:not\s+included|excluded|does\s+not\s+count).{0,80}"
        r"prevent(?:ive|ative)",
        text,
    ):
        return "No"
    if re.search(
        r"prevent(?:ive|ative).{0,80}(?:included|counts?\s+toward|applies\s+to)"
        r".{0,40}(?:annual|yearly)\s+max",
        text,
    ) or re.search(
        r"(?:annual|yearly)\s+max.{0,80}prevent(?:ive|ative)",
        text,
    ):
        return "Yes"
    if ("preventive" in annual_text or "preventative" in annual_text
            or ("all" in annual_text and "except" in annual_text
                and "prevent" not in annual_text)):
        return "Yes"
    return "Yes"


def _portal_oon_benefits(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether the plan pays anything out of network.

    Read from the per-category `covered_services` rows, which carry an
    `out_of_network` benefit alongside the in-network one. Any category paying
    more than 0% out of network means the plan has OON benefits. Only when no
    category states an OON benefit at all do we fall back to the provision
    text. The NJ export states no out-of-network benefit, so this normally
    reads "not on portal".
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}

    services = ml.get("covered_services")
    if isinstance(services, list) and services:
        stated = pays = False
        for row in services:
            if not isinstance(row, dict):
                continue
            raw = _coalesce_keys(row, "out_of_network", "out_network", "oon",
                                 "outofnetwork", "non_par")
            if _blank(raw):
                continue
            stated = True
            text = str(raw).lower()
            if "not covered" in text or "no coverage" in text:
                continue
            m = re.search(r"(\d+(?:\.\d+)?)\s*%", text)
            if m and float(m.group(1)) > 0:
                pays = True
                break
        if stated:
            return "Yes" if pays else "No"

    blobs = []
    for prov in (ml.get("provisions") or []):
        blobs.append(" ".join(str(v) for v in prov.values()) if isinstance(prov, dict) else str(prov))
    flat = " ".join(blobs).lower()
    if not flat:
        return None
    if "no out-of-network" in flat or "no out of network" in flat:
        return "No"
    if "out-of-network" in flat or "out of network" in flat:
        return "Yes"
    return None


def _portal_missing_tooth(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Whether the NJ plan note says a missing-tooth exclusion applies."""
    value = _nj_meta(portal_raw).get("missing_tooth_clause")
    return str(value) if value in ("Yes", "No") else None


def _portal_dep_age_limit(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    The header's "Dependent eligibility: Through age 26" → 26 (12/02, first
    real export). The shared reading looks for a provision the NJ portal never
    prints and said NAL (no limit) instead; it is kept only when the header
    states no age.
    """
    stated = re.search(r"\bage\s+(\d{1,3})\b",
                       str(_nj_meta(portal_raw).get("dependent_eligibility") or ""), re.IGNORECASE)
    if stated:
        return "NAL" if stated.group(1) in ("99", "999") else stated.group(1)
    value = bd.get("dep_age_limit")
    return None if _blank(value) else str(value)


def _portal_ded_prev(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Deductible answer mapped from the Comprehensive and Periodic Exams row."""
    value = _nj_meta(portal_raw).get("ded_applies_preventative")
    return str(value) if value in ("Yes", "No") else None


def _portal_ded_diag(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Diagnostic deductible answer, following the mapped comprehensive exam row."""
    value = _nj_meta(portal_raw).get("ded_applies_diagnostic")
    return str(value) if value in ("Yes", "No") else None


def _portal_perio_after_srp(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    When the first perio maintenance is allowed after SRP, only if the table
    explicitly states an interval. If the NJ portal does not state it, return
    the requested default wording.
    """
    rows = _nj_meta(portal_raw).get("eligible_benefit_rows", [])
    for row in rows:
        if not isinstance(row, dict):
            continue
        text = str(row.get("services_and_usage") or "")
        if not re.search(r"after.{0,40}(?:SRP|scaling|root\s+plane)", text,
                         re.IGNORECASE):
            continue
        interval = re.search(
            r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
            r"\s*(days?|weeks?|months?)\b",
            text,
            re.IGNORECASE,
        )
        if interval:
            return interval.group(0)
    return "Not available on website"


def _portal_d4341_quads(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Read D4341 quadrants from its procedure result or mapped benefits row."""
    value = _nj_d4341_quads(bd)
    if value:
        return value

    number_words = r"(?:\d+|one|two|three|four|five|six|seven|eight)"
    for row in _nj_meta(portal_raw).get("eligible_benefit_rows", []):
        if not isinstance(row, dict) or "D4341" not in {
                str(code).upper() for code in (row.get("codes") or [])}:
            continue
        text = str(row.get("services_and_usage") or "")
        match = re.search(
            rf"\b({number_words})\s+(?:full\s+)?quads?\s+"
            r"(?:are\s+)?allowed\s+per\s+day\b"
            rf"|\b({number_words})\s+(?:full\s+)?quadrants?\s+"
            r"(?:are\s+)?(?:allowed\s+)?(?:per|each)\s+day\b",
            text,
            re.IGNORECASE,
        )
        if match:
            amount = next(group for group in match.groups() if group)
            numbers = {"one": "1", "two": "2", "three": "3", "four": "4",
                       "five": "5", "six": "6", "seven": "7", "eight": "8"}
            return numbers.get(amount.lower(), amount)
    return None


# ── Jefferson (12/08): rows the DD NJ test found blank though the portal states them ──

def _code_pays(bd: dict, code: str) -> bool | None:
    """True for a code paid above 0%, False for one stated Not Covered / 0%, None when not stated."""
    pct = _pct_from_procs(bd.get("procs", {}), (code,))
    if pct is None:
        return None
    return _network_pays(pct)


def _portal_subscriber_age(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Subscriber Age Limit?: no limit (99) when the plan's orthodontic age has
    no ceiling ("Age limit: Age 2 and Over") and adult orthodontics (D8090) is
    paid. Otherwise the portal says nothing about the subscriber.
    """
    age = str(_portal_ortho_age(bd, portal_raw) or "").strip()
    if age in ("99", "999") and _code_pays(bd, "D8090"):
        return "99"
    return None


def _portal_arestin_same_day(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    "Is Arestin Covered Same Day as SRPs?" / "… as D4910?": No when the plan
    doesn't cover Arestin (D4381) on any day ("D4381 not covered under plan").
    A covered D4381's same-day rule is not stated.
    """
    return "No" if _code_pays(bd, "D4381") is False else None


def _shares(code_a: str, code_b: str):
    def reader(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
        return _nj_shares_frequency(portal_raw, lambda c: bool(_code_pays(bd, c)), code_a, code_b)
    return reader


# Portal values that must be computed rather than read from one breakdown key.
# All share the (breakdown, raw_portal, sheet value) signature so
# `_portal_value` can call them uniformly, even where an argument isn't needed.
_DERIVED = {
    "_subscriber_age": _portal_subscriber_age,
    "_arestin_same_day": _portal_arestin_same_day,
    "_shares_d0120_d0140": _shares("D0120", "D0140"),
    "_shares_d1110_d4910": _shares("D1110", "D4910"),
    # Riccobene DD NJ fill report (12/15): both in one "Similar Procedures" list.
    "_shares_d0140_d0160": _shares("D0140", "D0160"),
    "_shares_d0210_d0330": _shares("D0210", "D0330"),
    "_cob": _portal_cob,
    "_ortho_max": _portal_ortho_max,
    "_ortho_ded": _portal_ortho_ded,
    "_ortho_age": _portal_ortho_age,
    "_ortho_ded_met": _portal_ortho_ded_met,
    "_ortho_used": _portal_ortho_used,
    "_ortho_maximum_covered": _portal_ortho_maximum_covered,
    "_prev_in_max": _portal_prev_in_max,
    "_in_network": _portal_in_network,
    "_oon_benefits": _portal_oon_benefits,
    "_missing_tooth": _portal_missing_tooth,
    "_dep_age_limit": _portal_dep_age_limit,
    "_ded_prev": _portal_ded_prev,
    "_ded_diag": _portal_ded_diag,
    "_yearly_max_paid": _portal_yearly_max_paid,
    "_major_paid_on": _portal_major_paid_on,
    "_perio_after_srp": _portal_perio_after_srp,
    "_d4341_quads": _portal_d4341_quads,
}


def _portal_value(field: dict, bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Resolve one spec'd field's value on the portal side."""
    src = field.get("portal")
    if src is None:
        return None
    # NJ comparison is exact CDT-to-CDT, unless the spec row opts in to its
    # fallback code (the D1510/D1516 space maintainer row).
    exact = not field.get("code_fallback")
    if isinstance(src, tuple) and src and src[0] == "code":
        codes = src[1:]
        if exact:
            codes = codes[:1]
        return _pct_from_procs(bd.get("procs", {}), codes)
    if isinstance(src, tuple) and src and src[0] == "codefield":
        codes = src[2:]
        if exact:
            codes = codes[:1]
        value = _procfield_from_procs(bd.get("procs", {}), src[1], codes)
        if value is None and src[1] in ("frequency_limit", "deductible"):
            value = _eligible_table_value(portal_raw, str(codes[0]).upper(), src[1])
        if value is None and src[1] == "frequency_limit":
            proc = (bd.get("procs") or {}).get(str(codes[0]).upper())
            benefit = (proc or {}).get("benefit_level") or (proc or {}).get("coverage")
            if proc and not _blank(benefit):
                value = "Frequency not available"
        if value is None and exact and src[1] == "age_limit":
            value = _nj_not_covered_age(bd, str(codes[0]).upper(), sab_raw)
        return value
    if isinstance(src, str) and src in _DERIVED:
        return _DERIVED[src](bd, portal_raw, sab_raw)
    val = bd.get(src) if isinstance(src, str) else None
    return None if _blank(val) else str(val)


# ── Jefferson (12/07) ────────────────────────────────────────────────────────
# Rows Jefferson asks as a Yes/No of this carrier's own reading (spec key
# `jefferson`, e.g. Prep / Seat from the paid-on reading) get it here, so the
# audit and the Fill Form both see Jefferson's answer.
from ...transforms import riccobene_value as _riccobene_value  # noqa: E402

_portal_value_smile = _portal_value


def _portal_value(field: dict, *args, **kwargs):
    return _riccobene_value(field, _portal_value_smile(field, *args, **kwargs))
