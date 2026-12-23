"""
Reading the portal side of each field, for a Delta Dental export.

Most fields come straight out of the shared breakdown that `portals/` produces.
The ones here need more than a lookup — a maximum that belongs to another
class, a network status confirmed against the coverage rows, a clause answer
Delta only states inside a limitation.

Only a Delta Dental export reaches this module, so the only carrier rules it
calls are Delta Dental's own, in `rules.py`.
"""

from __future__ import annotations

import re
from .common import _UNLIMITED_MAX
from .vocabulary import (_blank, _coalesce_keys, _norm_network, _num_cob, _num_money,
                         _num_yesno)
from .rules import (_dd_code_override, _dd_d0150_per_provider, _dd_downgraded, _dd_export,
                    _dd_major_paid_on, _dd_member_id, _dd_network_export,
                    _dd_ortho_age_limit, _dd_perio_after_srp,
                    _dd_selected_network, _dd_shares_frequency)


def _portal_for_sheet(portal_raw: dict, sab_fields: dict, fee_schedule=None) -> dict:
    """
    The portal export as this sheet should read it.

    Delta Dental's export carries the Benefits Search answers for the plan's
    own network, a Premier dentist and a non-Delta dentist side by side; the
    sheet's In Network field and fee schedule decide which one is audited.
    """
    return _dd_network_export(portal_raw, (sab_fields or {}).get("in_network"), fee_schedule)


def _breakdown_for_sheet(bd: dict, portal_norm: dict) -> dict:
    """
    The breakdown as this sheet reads it. Delta Dental's answers are read as
    the New Plan PDF reads them; a sheet-specific answer would go here.
    """
    return bd


# ══════════════════════════════════════════════════════════════════════════════
#  PORTAL SIDE
# ══════════════════════════════════════════════════════════════════════════════

def _portal_normalized(portal_raw: dict) -> dict:
    """
    The portal export in the shape the derived readers expect.

    Delta Dental's export carries its own layout, which `portals/delta_dental.py`
    translates into the standard contract — patient / plan_details /
    financials / covered_services / provisions under `metlife_data`. The readers
    below look for exactly that, so they run against the translation rather than
    the raw export; without this every derived field reads "not on portal" no
    matter what the portal actually said.
    """
    from ...portals.delta_dental import _is_dd_portal, _normalize_dd_portal

    # The export may arrive bare or wrapped by the extension.
    candidates = [portal_raw]
    if isinstance(portal_raw, dict):
        for key in ("cigna_data", "aetna_data", "portal_data"):
            inner = portal_raw.get(key)
            if isinstance(inner, dict):
                candidates.append(inner)

    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        try:
            normalized = _normalize_dd_portal(candidate) if _is_dd_portal(candidate) else None
            if normalized is not None:
                # A few answers live in carrier-specific corners of the export
                # that the shared contract has no room for, so keep the
                # original reachable rather than re-deriving it.
                normalized.setdefault("_raw_export", candidate)
                return normalized
        except Exception:      # a malformed export must not sink the audit
            continue
    return portal_raw or {}


def _portal_breakdown(portal_raw: dict) -> dict:
    """
    Normalize the insurance portal export (or parsed carrier PDF) into the
    client's standard breakdown dict via `breakdown._extract`.

    Denticon is intentionally empty — this flow has no Denticon data — and the
    LLM interpreter is skipped because every audited field is a hard portal
    fact.
    """
    from ...breakdown import _extract as _extract_breakdown

    payload = dict(portal_raw or {})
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

    The frequency field is exempt from the blank vocabulary: Cigna writes
    "Not Applicable" to mean a procedure carries no frequency limit, which is a
    real statement, while everywhere else that phrase means "nothing here".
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
        # A frequency of "Not Applicable" and a service date of "—" are both
        # statements, though either reads as a blank anywhere else.
        if field in ("frequency_limit", "late_date_of_service") or not _blank(text):
            return text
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
    The network type, confirmed against what the plan actually pays under.

    The portal does NOT reliably state whether this particular office is in or
    out of network — `provider_info.provider_network_status` is scraped by
    matching the first element whose text is exactly "IN-NETWORK" or
    "OUT-OF-NETWORK", and the plan-details page renders both of those as
    coverage-panel headings, so it reads "In-Network" for every patient. It is
    deliberately not used here.

    What the portal does state is the benefit under each network, per category.
    So the check is whether the network the sheet claims is one this plan pays
    under: a sheet saying "Out" against a plan that pays out of network agrees,
    and a sheet saying "Out" against a plan that only pays in network does not.
    Where the plan pays under both — the common case — either claim is valid and
    this correctly reports agreement.

    An export whose network the user chose in the extension's pop-up states it
    outright: Out of Network is "Out", PPO or Premier is "In".
    """
    selected = _dd_selected_network(portal_raw)
    if selected:
        return "Out" if selected == "oon" else "In"

    pays_in, pays_out, stated = _network_coverage(portal_raw)

    if stated:
        claimed = _norm_network(sab_raw)
        if claimed == "OUT":
            return "Out" if pays_out else ("In" if pays_in else None)
        if claimed == "IN":
            return "In" if pays_in else ("Out" if pays_out else None)
        # The sheet says nothing — report whichever network the plan pays under.
        if pays_in:
            return "In"
        if pays_out:
            return "Out"
        return None

    # No coverage table. A named network arrangement (PPO / Premier / HMO) still
    # shows the plan operates in network; nothing else here settles it.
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
    """
    Coordination-of-benefits method as stated in the portal's provisions.
    """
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

    # No COB row on Plan Provisions: Delta Dental's default, Standard (Smile's
    # 12/11 rule; every client since 12/16, user). Audit and Fill Form. A tab
    # that was never read says nothing.
    if ((portal_raw or {}).get("_dd_meta") or {}).get("plan_provisions_read"):
        return "Standard"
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
        return "not covered" not in cells
    return None


def _lifetime_belongs_elsewhere(portal_raw: dict) -> str | None:
    """
    The class a non-orthodontic lifetime maximum belongs to, if any.

    MetLife's Lifetime card has a Category selector, and on some plans the only
    lifetime maximum is TMJ — a separate class that this audit does not cover.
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
    Orthodontic age limit.
    """
    procs = bd.get("procs", {})
    codes = ("D8080", "D8090", "D8010")
    value = _procfield_from_procs(procs, "age_limit", codes)
    # Delta Dental: orthodontics the plan does not cover is age 0 (or blank).
    handled, corrected = _dd_code_override(value, portal_raw, codes, "age_limit", sab_raw)
    return corrected if handled else value


def _portal_ortho_ded(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Only fill an orthodontic deductible explicitly listed by the portal."""
    meta = (portal_raw or {}).get("_dd_meta") or {}
    if not (meta.get("ortho_deductible") or {}).get("total"):
        return None
    value = bd.get("ortho_ded")
    return None if _blank(value) else str(value)


def _portal_ortho_ded_met(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Only fill an amount met when the portal explicitly lists an ortho deductible."""
    meta = (portal_raw or {}).get("_dd_meta") or {}
    if not (meta.get("ortho_deductible") or {}).get("total"):
        return None
    value = bd.get("ortho_ded_paid")
    return None if _blank(value) else str(value)


def _ortho_codes_not_covered(bd: dict) -> bool:
    """
    D8080 / D8090, as far as the export states them, are all Not Covered: the
    network searched pays no orthodontics (12/15, appt 376906: ortho for PPO
    dentists only, an out-of-network export).
    """
    procs = bd.get("procs") or {}
    stated = [procs[c] for c in ("D8080", "D8090") if isinstance(procs.get(c), dict)]
    return bool(stated) and all(re.search(r"not\s*covered", str(p.get("benefit_level") or ""), re.IGNORECASE)
                                for p in stated)


def _portal_ortho_max(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Orthodontic lifetime maximum, guarded against another class's figure.

    Two ways a non-zero maximum here can be wrong: the portal's only lifetime
    maximum belongs to a different class (TMJ), or the plan states orthodontics
    is not covered at all — in which case there is no orthodontic maximum to
    report and the sheet's 0 is correct.
    """
    other = _lifetime_belongs_elsewhere(portal_raw)
    if other:
        return "0.00"
    if _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max")
    # No orthodontic maximum for the network searched, whose ortho codes are
    # Not Covered: 0, as Smile's and Jefferson's fills (12/15, appt 376906).
    if _blank(value) and _ortho_codes_not_covered(bd):
        return "0.00"
    return None if _blank(value) else str(value)


def _portal_ortho_used(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Ortho amount used, under the same guards as the maximum."""
    if _lifetime_belongs_elsewhere(portal_raw) or _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max_paid")
    if _blank(value) and _blank(bd.get("ortho_max")) and _ortho_codes_not_covered(bd):
        return "0.00"
    return None if _blank(value) else str(value)


def _portal_prev_in_max(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether preventive services count toward the yearly maximum.

    The portal states it as the category list printed under the Annual maximum —
    "for Diagnostic, Preventive, Restorative, Endodontics, Prosthodontics, Oral
    Surgery, Adjunctive, Implant Services". Preventive appearing in that list
    means it draws down the maximum.

    Captured by the extension as financials.annual_max.applies_to; exports made
    before that was added simply have nothing here, and the row stays unstated
    rather than guessed at.
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    financials = ml.get("financials") or {}
    annual = financials.get("annual_max") or {}
    # Marker 2 on D1110's card ("Amount does not apply to maximum") answers it
    # first: marker → No, none → Yes (BPO guideline 12/12). Only for a plan
    # with a yearly maximum; one without is No (Fill Form, 12/11).
    marker = ((portal_raw or {}).get("_dd_meta") or {}).get("prev_in_max_marker")
    if marker in ("Yes", "No") and isinstance(annual, dict) and not _blank(annual.get("total")):
        return marker
    # The scraper records the Annual card's category line — "for Diagnostic,
    # Preventive, Restorative, …" — as `description`; older builds used
    # `applies_to`, so both are accepted.
    applies = (_coalesce_keys(annual, "applies_to", "description")
               if isinstance(annual, dict) else None)
    if _blank(applies):
        return None
    text = str(applies).lower()
    return "Yes" if ("preventive" in text or "preventative" in text) else "No"


def _portal_oon_benefits(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether the plan pays anything out of network.

    Read from the per-category `covered_services` rows, which carry an
    `out_of_network` benefit alongside the in-network one:

        {"category": "PREVENTIVE",
         "in_network":     "100% Deductible Applies : No",
         "out_of_network": "100% Deductible Applies : No"}

    Any category paying more than 0% out of network means the plan has OON
    benefits. Only when no category states an OON benefit at all do we fall
    back to the provision text — and an in-network fee schedule is never taken
    to imply OON coverage.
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


def _portal_eff_date(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Patient effective date, as the breakdown states it."""
    value = bd.get("eff_date")
    return None if _blank(value) else str(value)


def _portal_dep_age_limit(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    The plan's dependent age limit. The breakdown writes "NAL" both when the
    plan has no limit and when the export never mentions one, so it is read as
    unstated rather than as "no limit" — either reading could invent a verdict.
    """
    value = bd.get("dep_age_limit")
    if _blank(value) or str(value).strip().upper() == "NAL":
        return None
    return str(value)


def _portal_major_paid_on(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether major services are paid on the prep or the seat date.

    Delta Dental: "Seat Date" where D2740 is covered, otherwise blank.
    Otherwise taken from the breakdown's prep/seat answers where the portal
    states them.
    """
    if _dd_export(portal_raw):
        return _dd_major_paid_on(portal_raw)
    if _num_yesno(bd.get("or_seat")) == "YES":
        return "Seat Date"
    if _num_yesno(bd.get("major_on_prep")) == "YES":
        return "Prep Date"
    return None


def _portal_perio_after_srp(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    When the first perio maintenance is allowed after SRP.

    Delta Dental: the post-operative period D4910's limitation names.
    """
    if _dd_export(portal_raw):
        return _dd_perio_after_srp(portal_raw)
    return None


def _portal_d4341_quads(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    D4341 number of quadrants — the figure Sabrina prints in D4341's Age Limit
    column: the breakdown's count when it is a number ("Pre-D" and dashes are
    not).
    """
    value = str(bd.get("d4341_number_of_quads") or "").strip()
    return value if value.isdigit() else None


def _portal_member_id(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """The patient's or the subscriber's member ID, whichever the sheet records."""
    return _dd_member_id(bd, portal_raw, sab_raw)


def _portal_d0150_per_provider(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """D0150's per-provider limit, from its limitation."""
    return _dd_d0150_per_provider(portal_raw)


def _portal_ortho_subscriber_age(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Orthodontic age ceiling for an adult."""
    return _dd_ortho_age_limit(portal_raw, adult=True, sab_raw=sab_raw)


def _portal_ortho_dependent_age(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Orthodontic age ceiling for a child."""
    return _dd_ortho_age_limit(portal_raw, adult=False, sab_raw=sab_raw)


# Portal values that must be computed rather than read from one breakdown key.
# All three share the (breakdown, raw_portal) signature so `_portal_value` can
# call them uniformly, even where one of the two arguments isn't needed.
_DERIVED = {
    "_cob": _portal_cob,
    "_ortho_max": _portal_ortho_max,
    "_ortho_ded": _portal_ortho_ded,
    "_ortho_age": _portal_ortho_age,
    "_ortho_ded_met": _portal_ortho_ded_met,
    "_ortho_used": _portal_ortho_used,
    "_prev_in_max": _portal_prev_in_max,
    "_in_network": _portal_in_network,
    "_oon_benefits": _portal_oon_benefits,
    "_yearly_max_paid": _portal_yearly_max_paid,
    "_major_paid_on": _portal_major_paid_on,
    "_eff_date": _portal_eff_date,
    "_perio_after_srp": _portal_perio_after_srp,
    "_d4341_quads": _portal_d4341_quads,
    "_dep_age_limit": _portal_dep_age_limit,
    "_member_id": _portal_member_id,
    "_d0150_per_provider": _portal_d0150_per_provider,
    "_ortho_subscriber_age": _portal_ortho_subscriber_age,
    "_ortho_dependent_age": _portal_ortho_dependent_age,
}


def _first_stated(procs: dict, codes: tuple[str, ...]) -> dict | None:
    """The first of `codes` the portal reports."""
    return next((procs[c.upper()] for c in codes if (procs or {}).get(c.upper())), None)


def _portal_value(field: dict, bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Resolve one spec'd field's value on the portal side."""
    src = field.get("portal")
    if src is None:
        return None
    procs = bd.get("procs", {})
    if isinstance(src, tuple) and src and src[0] == "code":
        if _dd_downgraded(_first_stated(procs, src[1:])):
            return "Not Covered"
        return _pct_from_procs(procs, src[1:])
    if isinstance(src, tuple) and src and src[0] == "codefield":
        if src[1] == "frequency_limit" and _dd_downgraded(_first_stated(procs, src[2:])):
            return "NC"
        value = _procfield_from_procs(procs, src[1], src[2:])
        handled, corrected = _dd_code_override(value, portal_raw, src[2:], src[1], sab_raw)
        return corrected if handled else value
    if src == "_share_frequency":
        return _dd_shares_frequency(portal_raw, *field["shares"])
    if isinstance(src, str) and src in _DERIVED:
        return _DERIVED[src](bd, portal_raw, sab_raw)
    val = bd.get(src) if isinstance(src, str) else None
    return None if _blank(val) else str(val)


# ── 12/23: fixed-dollar (table of allowance) plans, every client ────────────
# "Benefits for this plan are fixed dollar amounts per dental procedure. The
# benefit amounts are listed in the table of allowance ..." (Basis of Payment):
# the code rows' benefit level is then a dollar allowance ("$0.00" when the
# website doesn't print it), not a percentage. It was read as 0%, so every code
# went Not Covered / NC. On such a plan a dollar level states no percentage:
# blank, and the frequency is read from the code's limitation. Same reading as
# Affinity's (382630c); user 12/23: fix it for every client.
_FIXED_DOLLAR_RE = re.compile(r"fixed\s+dollar\s+amounts?", re.IGNORECASE)
_DOLLAR_LEVEL_RE = re.compile(r"^\$\s*[\d,]+(?:\.\d+)?$")


def _fixed_dollar_plan(portal_raw) -> bool:
    # The engine hands the normalized view, which keeps the export under
    # _raw_export.
    raw = (portal_raw or {}).get("_raw_export") or portal_raw or {}
    tab = ((raw if isinstance(raw, dict) else {}).get("tabs") or {}).get("plan_provisions") or []
    rows = tab.get("rows") if isinstance(tab, dict) else tab
    return any(isinstance(r, dict) and "basis of payment" in str(r.get("provision_name") or "").lower()
               and _FIXED_DOLLAR_RE.search(str(r.get("description") or "")) for r in rows or [])


# The plan's class percentages are read off these codes' levels.
_CLASS_CODES = {"pct_prev": "D0120", "pct_basic": "D2160", "pct_major": "D2740",
                "pct_prev_class": "D0120", "pct_basic_class": "D2160", "pct_major_class": "D2740"}

_DERIVED["_fixed_dollar"] = lambda bd, portal_raw, sab_raw=None: "Yes" if _fixed_dollar_plan(portal_raw) else None

_portal_value_before_fixed_dollar = _portal_value


def _portal_value(field: dict, *args, **kwargs):
    value = _portal_value_before_fixed_dollar(field, *args, **kwargs)
    if value is None:
        return value
    src = field.get("portal")
    bd = args[0] if args else kwargs.get("bd") or {}
    portal_raw = args[1] if len(args) > 1 else kwargs.get("portal_raw")
    if isinstance(src, tuple) and src and src[0] == "code":
        level = str(value).strip()
    elif field.get("key") in _CLASS_CODES:
        level = str(((bd or {}).get("procs") or {}).get(_CLASS_CODES[field["key"]], {}).get("benefit_level") or "")
    else:
        return value
    if _DOLLAR_LEVEL_RE.match(level.strip()) and _fixed_dollar_plan(portal_raw):
        return None
    return value
