"""
Reading the portal side of each field, for a MetLife export.

Most fields come straight out of the shared breakdown that `portals/` produces.
The ones here need more than a lookup — a maximum that belongs to another
class, a network status confirmed against the coverage rows, a coordination
rule worded five different ways.

Only a MetLife export reaches this module. MetLife's export is already in the
shape these readers expect, so none of MetLife's own rules (`rules.py`) is
called here yet.
"""

from __future__ import annotations

import re
from datetime import datetime
from .common import _UNLIMITED_MAX
from .rules import _metlife_provider_network
from .vocabulary import (_blank, _coalesce_keys, _norm_network, _num_cob, _num_money,
                         _num_date, _num_pct, _num_yesno)


# MetLife's answer for a code it will not price from the details given — seen
# on D5899 (unspecified prosthodontic procedure) with no benefit level, age
# "0-0" and a $0.00 fee. The team reads it as Not Covered (2026-11-10).
_NO_COVERAGE_INFO_RE = re.compile(r"cannot\s+currently\s+provide\s+coverage\s+information",
                                  re.IGNORECASE)


def _no_coverage_info(proc) -> bool:
    return isinstance(proc, dict) and bool(
        _NO_COVERAGE_INFO_RE.search(str(proc.get("frequency_limit") or "")))


# Plan Provisions › Cleanings and Periodontal Maintenance — "This plan combines
# the frequency limitation for cleanings and periodontal maintenance visits.
# The combined limit is 4".
_COMBINED_LIMIT_RE = re.compile(r"combined\s+limit\s+is\s+(\d+)", re.IGNORECASE)

# The two codes whose history is shared when that limit is above 0
# (team rule, 2026-11-20).
_SHARED_HISTORY_CODES = ("D1110", "D4910")


def _cleaning_perio_combined_limit(portal_raw: dict) -> int | None:
    """The combined cleaning / perio-maintenance limit the plan states, if any."""
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    for prov in (ml.get("provisions") or []):
        if not isinstance(prov, dict):
            continue
        if "cleanings and periodontal maintenance" not in str(prov.get("rule", "")).lower():
            continue
        m = _COMBINED_LIMIT_RE.search(str(prov.get("value", "")))
        if m:
            return int(m.group(1))
    return None


def _shared_history(procs: list, codes: tuple = _SHARED_HISTORY_CODES) -> str | None:
    """
    Every service date the codes (D1110 and D4910 unless told otherwise) carry
    between them, most recent first, or None when none has one (each keeps its
    own "—").
    """
    dates = {}
    for p in procs:
        if not isinstance(p, dict) or str(p.get("procedure_code", "")).upper() not in codes:
            continue
        for raw in re.findall(r"\d{1,2}[/-]\d{1,2}[/-]\d{2,4}", str(p.get("late_date_of_service") or "")):
            norm = _num_date(raw)
            if norm:
                dates.setdefault(norm, raw)
    if not dates:
        return None
    newest_first = sorted(dates, key=lambda d: datetime.strptime(d, "%m/%d/%Y"), reverse=True)
    return ", ".join(dates[d] for d in newest_first)


def _card_unread(card) -> bool:
    """A Maximums card the export has no amounts for ("N/A" throughout)."""
    return isinstance(card, dict) and all(_blank(card.get(k)) for k in ("total", "used", "remaining"))


def _lifetime_unread(lifetime) -> bool:
    """
    The scraper's stand-in for a Lifetime card it did not find (content_metlife.js
    writes 0.0 / 0.0 / 0.0 with no category): no figure the portal printed.
    """
    if not isinstance(lifetime, dict) or not _blank(lifetime.get("category")):
        return False
    return all(str(lifetime.get(k) or "").strip() in ("0", "0.0", "0.00")
               for k in ("total", "used", "remaining"))


# An amount a Maximums & Deductibles card states ("$ 3000.00 total"). The
# scraper's "0.0" stand-in for a plan with no Lifetime card is not one.
_CARD_AMOUNT_RE = re.compile(r"\$\s*\d[\d,]*(?:\.\d+)?")


def _card_has_amount(card) -> bool:
    return isinstance(card, dict) and any(
        _CARD_AMOUNT_RE.search(str(card.get(k) or "")) for k in ("total", "remaining", "used"))


def _no_deductible_plan(ml: dict) -> bool:
    """
    The plan has no deductible on the network the cards were read for:
    Maximums shows no Individual or Family card while another card on the tab
    states an amount (so the cards were read): the Annual one, or the
    orthodontic Lifetime card for a plan with no annual maximum. The
    scraper's 0.0 Lifetime stand-in is no card.

    The Maximums cards decide, not Covered Services' "Deductible Applies"
    flags: MetLife prints "Deductible Applies : Yes" on plans whose cards show
    no deductible. Smile's portal reading (BPO 12/07 and 12/15, appointments
    324361 / 376407), brought to Jefferson 12/16: Jefferson's 12/07 copy
    needed every Covered Services row to say "No", which left the deductible
    and met amounts blank on 31 stored scrapes (25 members).
    """
    fin = ml.get("financials") or {}
    if not (_card_unread(fin.get("deductible_ind")) and _card_unread(fin.get("deductible_fam"))):
        return False
    return any(_card_has_amount(fin.get(k)) for k in ("annual_max", "ortho_lifetime"))


def _financials_for_sheet(portal_raw: dict) -> dict | None:
    """metlife_data with its Maximums cards as the sheet reads them, or None if unchanged."""
    ml = (portal_raw or {}).get("metlife_data")
    if not isinstance(ml, dict) or not isinstance(ml.get("financials"), dict):
        return None
    fin = dict(ml["financials"])
    changed = False
    if _no_deductible_plan(ml):
        zero = {"total": "$ 0.00 total", "used": "$ 0.00 paid to date", "remaining": "$ 0.00 remaining"}
        fin["deductible_ind"], fin["deductible_fam"] = dict(zero), dict(zero)
        changed = True
    if _lifetime_unread(fin.get("ortho_lifetime")) and _ortho_provision_covered(portal_raw) is True:
        fin["ortho_lifetime"] = {"category": "N/A", "total": "N/A", "used": "N/A", "remaining": "N/A"}
        changed = True
    return dict(ml, financials=fin) if changed else None


def _portal_for_sheet(portal_raw: dict, sab_fields: dict) -> dict:
    """
    The portal export as this sheet should read it.

    · A procedure MetLife answers with "We cannot currently provide coverage
      information on the details shared." is read as Not Covered: its frequency
      becomes "Not Covered", which the per-code readers already take as a
      stated 0% benefit.
    · When the plan combines the frequency for cleanings and periodontal
      maintenance with a limit above 0, D1110 and D4910 share one history: each
      code's history is every date either carries. MetLife records a prophy
      only on D1110, so the sheet's D4910 row rightly shows that date too
      (Benjamin R Stanaj: D1110 03/17/26, D4910 "—", sheet D4910 03/17/2026).
      A limit of 0, or no such provision, leaves each code its own history.
    · A plan with no deductible (`_no_deductible_plan`) reads $0 for both
      deductibles, not blank (BPO QA 11/25, appointment 327769: "there are no
      deductibles, it should update 0").
    · When the plan covers orthodontics but the scraper found no Lifetime card,
      its 0.0 stand-in is not read as a $0 ortho maximum and $0 used: both are
      left unstated (BPO QA 11/25, appointments 332163 / 330388).

    Everything else is read as it arrives.
    """
    fin_ml = _financials_for_sheet(portal_raw)
    with_fin = dict(portal_raw, metlife_data=fin_ml) if fin_ml else portal_raw

    bc = (portal_raw or {}).get("benefit_coverage")
    procs = bc.get("procedures") if isinstance(bc, dict) else None
    if not isinstance(procs, list):
        return with_fin

    limit = _cleaning_perio_combined_limit(portal_raw)
    shared = _shared_history(procs) if limit and limit > 0 else None
    if not shared and not any(_no_coverage_info(p) for p in procs):
        return with_fin

    def _for_sheet(p):
        if _no_coverage_info(p):
            p = dict(p, frequency_limit="Not Covered")
        if shared and isinstance(p, dict) and str(p.get("procedure_code", "")).upper() in _SHARED_HISTORY_CODES:
            p = dict(p, late_date_of_service=shared)
        return p

    out = dict(with_fin)
    out["benefit_coverage"] = dict(bc)
    out["benefit_coverage"]["procedures"] = [_for_sheet(p) for p in procs]
    return out


def _breakdown_for_sheet(bd: dict, portal_norm: dict) -> dict:
    """
    The breakdown as this sheet reads it. MetLife's answers are read as the
    New Plan PDF reads them; a sheet-specific answer would go here.

    The shared breakdown fills an amount met it could not read with 0.00. With
    no deductible read either (the Individual / Family card came back "N/A"),
    there is nothing it was met against, so the amount met is unstated too
    (BPO QA 11/30, out-of-network appointments 324069 / 326698 / 325271: the
    scrape had no Maximums cards and the Fill Form wrote 0 met). A plan with
    no deductible already reads $0 for both (`_financials_for_sheet`).
    """
    unread = [paid for total, paid in (("indiv_ded", "indiv_ded_paid"), ("family_ded", "family_ded_paid"))
              if _blank(bd.get(total)) and bd.get(paid) is not None]
    waiting = _metlife_waiting_period(portal_norm)
    if not unread and not waiting:
        return bd
    bd = dict(bd)
    for paid in unread:
        bd[paid] = None
    if waiting:
        bd["waiting_period"], bd["waiting_period_mo"], bd["applies_to"] = waiting
    return bd


# Plan Provisions › Waiting Period, one statement per class: "Basic and
# Preventive Care: No waiting period Major: No waiting period", "Basic and
# Preventive Care: Waiting period Major: No waiting period".
_WAITING_CLAUSE_RE = re.compile(
    r"([A-Za-z][A-Za-z ,&/]*?)\s*:\s*(no\s+waiting\s+period|waiting\s+period(?:\s+of\s+\d+\s+months?)?)",
    re.IGNORECASE)


def _metlife_waiting_period(portal_norm: dict) -> tuple[str, str, str] | None:
    """
    (waiting period, months, applies to) from MetLife's Waiting Period
    provision, read class by class, or None when it states none.

    The shared reader answers No as soon as "no waiting period" appears
    anywhere, so "Basic and Preventive Care: Waiting period Major: No waiting
    period" read No (12 stored scrapes; 12/16 accuracy check). A class whose
    own statement is "Waiting period" has one: Yes, for that class, months as
    stated ("—" when the page gives none).
    """
    ml = (portal_norm or {}).get("metlife_data") or portal_norm or {}
    text = next((str(p.get("value") or "") for p in ml.get("provisions") or []
                 if isinstance(p, dict) and "waiting period" in str(p.get("rule") or "").lower()), "")
    clauses = _WAITING_CLAUSE_RE.findall(text)
    if not clauses:
        return None
    waiting = [(who.strip(), what) for who, what in clauses if not what.lower().startswith("no")]
    if not waiting:
        return "No", "0", "—"
    applies = " & ".join(re.sub(r"\s+care$", "", re.sub(r"\s+and\s+", " & ", who, flags=re.I), flags=re.I)
                         for who, _what in waiting)
    months = next((m.group(1) for _who, what in waiting for m in [re.search(r"(\d+)\s+month", what, re.I)] if m),
                  "—")
    return "Yes", months, applies


# ══════════════════════════════════════════════════════════════════════════════
#  PORTAL SIDE
# ══════════════════════════════════════════════════════════════════════════════

# Relationships under which the patient IS the subscriber.
_SELF_RELATIONS = ("subscriber", "self", "employee", "member", "policyholder", "policy holder")


def _subscriber_unread(portal_raw: dict) -> bool:
    """
    The export carries no subscriber, and the patient is someone else.

    The extension reads the subscriber from the patient dropdown on the portal;
    when it finds no Subscriber entry it records `subscriber_info: null`. The
    breakdown then falls back to the PATIENT's name and date of birth, which
    is right only when the patient is the subscriber. For Sheila Sokolowski
    (Spouse) it showed her own name and DOB against a sheet correctly naming
    Brian Leiter — a critical mismatch made up by the fallback, not the portal.
    """
    sub = (portal_raw or {}).get("subscriber_info")
    if isinstance(sub, dict) and not _blank(sub.get("name")):
        return False
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    rel = str(((ml.get("patient") or {}).get("relationship")) or "").strip().lower()
    # No relationship stated: nothing shows the fallback is wrong, so it stands.
    return bool(rel) and not rel.startswith(_SELF_RELATIONS)


# A Deductibles footnote waiving the deductible for named classes — "No
# deductible applies for Diagnostic & Preventive services".
_NO_DEDUCTIBLE_NOTE_RE = re.compile(r"no\s+deductible\s+applies\s+(?:for|to)\s+(.+)", re.IGNORECASE)


def _deductible_waived_for(portal_raw: dict, word: str) -> bool:
    """
    Whether a Deductibles footnote waives the deductible for a class.

    Read from `metlife_data.deductible_notes` (extension 1.63+). The footnote
    wins over Covered Services: Richard Tinnell's plan showed "Deductible
    Applies : Yes" for Diagnostic and Preventive in Covered Services, on every
    category card and on every procedure row, while the footnote under
    Deductibles said no deductible applies — and the sheet's "No" was right.
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    for note in (ml.get("deductible_notes") or []):
        m = _NO_DEDUCTIBLE_NOTE_RE.search(str(note))
        if m and word in m.group(1).lower():
            return True
    return False


def _portal_ded_prev(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Deductible applies to preventive — a waiving footnote first."""
    if _deductible_waived_for(portal_raw, "prevent"):
        return "No"
    value = bd.get("ded_prev")
    return None if _blank(value) else str(value)


def _portal_ded_diag(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Deductible applies to diagnostic — a waiving footnote first."""
    if _deductible_waived_for(portal_raw, "diagnos"):
        return "No"
    value = bd.get("ded_diag")
    return None if _blank(value) else str(value)


def _portal_subscriber_name(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Subscriber name — unstated rather than the patient's, when not captured."""
    if _subscriber_unread(portal_raw):
        return None
    value = bd.get("subscriber_name")
    return None if _blank(value) else str(value)


def _portal_subscriber_dob(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Subscriber date of birth, under the same guard as the name."""
    if _subscriber_unread(portal_raw):
        return None
    value = bd.get("subscriber_dob")
    return None if _blank(value) else str(value)

def _portal_normalized(portal_raw: dict) -> dict:
    """
    The portal export in the shape the derived readers expect.

    A MetLife export is already in that shape — patient / plan_details /
    financials / covered_services / provisions under `metlife_data` — and
    passes through untouched.
    """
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

    An export from extension v1.38+ states the office's own status — the
    selected provider's network sticker, recorded with the procedures priced
    under it — and that is the answer; see `rules._metlife_provider_network`.
    This call was dropped once by an unrelated commit (8947e09), after which a
    sheet claiming In for an out-of-network office (Stacey M Halaby, provider
    Cary Goldstein) matched, because her plan pays under both networks.

    Older exports do NOT reliably state whether this particular office is in or
    out of network — `provider_info.provider_network_status` was scraped by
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
    """
    stated_by_portal = _metlife_provider_network(portal_raw)
    if stated_by_portal:
        return stated_by_portal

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
        # "This plan does not coordinate benefits.": no COB on the plan, which
        # the form takes as Standard (user 12/30, appointment 397701: "as per
        # website if there is no COB, then Default as Standard").
        if re.search(r"\bdoes\s+not\s+coordinate\b", str(prov.get("value", "")), re.IGNORECASE):
            return "Standard"
        method = _num_cob(prov.get("value"))
        if method:
            return method[1]
        # The provision exists but names no method we recognize — report the
        # raw text rather than silently claiming the portal said nothing.
        return str(prov.get("value", "")).strip() or None

    return None


def _ortho_provision_covered(portal_raw: dict) -> bool | None:
    """
    The plan's own statement under Plan Provisions › Orthodontic Coverage —
    "Orthodontics is covered under this plan" / "… is not covered …".
    """
    ml = (portal_raw or {}).get("metlife_data") or portal_raw or {}
    for prov in (ml.get("provisions") or []):
        if not isinstance(prov, dict):
            continue
        if "orthodontic coverage" not in str(prov.get("rule", "")).lower():
            continue
        text = str(prov.get("value", "")).lower()
        if re.search(r"\bis\s+not\s+covered\b", text):
            return False
        if re.search(r"\bis\s+covered\b", text):
            return True
    return None


def _ortho_is_covered(portal_raw: dict) -> bool | None:
    """
    Whether the portal states orthodontics is covered at all.

    The Orthodontic Coverage provision decides when the portal states one. The
    Covered Services row is only the fallback: it can say "Not Covered" for a
    plan that covers orthodontics — Dasian Southern (dependent, 14) showed
    "Not Covered" there beside "Orthodontics is covered under this plan", an
    Orthodontics lifetime card of $2,000 and a child age limit of 19, and the
    audit reported the maximum as $0.
    """
    stated = _ortho_provision_covered(portal_raw)
    if stated is not None:
        return stated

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
    return _procfield_from_procs(procs, "age_limit", codes)


def _portal_ortho_ded(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Orthodontic deductible, as the breakdown states it."""
    value = bd.get("ortho_ded")
    return None if _blank(value) else str(value)


def _portal_ortho_ded_met(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Amount met against the orthodontic deductible, as the breakdown states it."""
    value = bd.get("ortho_ded_paid")
    return None if _blank(value) else str(value)


def _portal_ortho_max(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Orthodontic lifetime maximum, guarded against another class's figure.

    Two ways a non-zero maximum here can be wrong: the portal's only lifetime
    maximum belongs to a different class (TMJ), or the plan states orthodontics
    is not covered at all — in which case there is no orthodontic maximum to
    report and the sheet's 0 is correct. "Not covered" is read as
    `_ortho_is_covered` decides it: the plan provision first, the Covered
    Services row only when there is no provision.
    """
    other = _lifetime_belongs_elsewhere(portal_raw)
    if other:
        return "0.00"
    if _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max")
    return None if _blank(value) else str(value)


def _portal_ortho_used(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Ortho amount used, under the same guards as the maximum."""
    if _lifetime_belongs_elsewhere(portal_raw) or _ortho_is_covered(portal_raw) is False:
        return "0.00"
    value = bd.get("ortho_max_paid")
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


def _portal_major_paid_on(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    Whether major services are paid on the prep or the seat date.

    Taken from the breakdown's prep/seat answers where the portal states them.
    """
    if _num_yesno(bd.get("or_seat")) == "YES":
        return "Seat Date"
    if _num_yesno(bd.get("major_on_prep")) == "YES":
        return "Prep Date"
    return None


# MetLife states neither of the next two; both follow the team's convention for
# MetLife sheets (2026-11-10).
_PERIO_AFTER_SRP = "Next Day or Based on Patient Need"


def _perio_after_srp_accepted(text) -> bool:
    s = " ".join(re.sub(r"[^a-z]+", " ", str(text or "").lower()).split())
    return "next day" in s or "patient need" in s


def _portal_perio_after_srp(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    When the first perio maintenance is allowed after SRP: either "Next day"
    or "Based on patient need" is correct. A sheet giving either one is answered
    in its own words, so it matches without a containment note; anything else
    is compared against both, and a blank sheet is flagged.
    """
    if not _blank(sab_raw) and _perio_after_srp_accepted(sab_raw):
        return str(sab_raw).strip()
    return _PERIO_AFTER_SRP


def _portal_d4341_quads(bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """
    D4341 number of quadrants — the figure Sabrina prints in D4341's Age Limit
    column. MetLife states no count, so it is 4 when D4341 is covered (a
    benefit above 0%) and left blank when it is not covered or not reported.
    """
    pct = _num_pct(_pct_from_procs(bd.get("procs") or {}, ("D4341",)))
    return "4" if pct is not None and pct > 0 else None


# Portal values that must be computed rather than read from one breakdown key.
# All three share the (breakdown, raw_portal) signature so `_portal_value` can
# call them uniformly, even where one of the two arguments isn't needed.
_DERIVED = {
    "_ded_prev": _portal_ded_prev,
    "_ded_diag": _portal_ded_diag,
    "_subscriber_name": _portal_subscriber_name,
    "_subscriber_dob": _portal_subscriber_dob,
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
}


def _portal_value(field: dict, bd: dict, portal_raw: dict, sab_raw=None) -> str | None:
    """Resolve one spec'd field's value on the portal side."""
    src = field.get("portal")
    if src is None:
        return None
    if isinstance(src, tuple) and src and src[0] == "code":
        return _pct_from_procs(bd.get("procs", {}), src[1:])
    if isinstance(src, tuple) and src and src[0] == "codefield":
        return _procfield_from_procs(bd.get("procs", {}), src[1], src[2:])
    if isinstance(src, str) and src in _DERIVED:
        return _DERIVED[src](bd, portal_raw, sab_raw)
    val = bd.get(src) if isinstance(src, str) else None
    return None if _blank(val) else str(val)


# ── Jefferson (12/07) ────────────────────────────────────────────────────────
# Rows Jefferson asks as a Yes/No of this carrier's own reading (spec key
# `jefferson`, e.g. Prep / Seat from the paid-on reading) get it here, so the
# audit and the Fill Form both see Jefferson's answer.
from ...transforms import jefferson_value as _jefferson_value  # noqa: E402

_portal_value_smile = _portal_value


def _portal_value(field: dict, *args, **kwargs):
    return _jefferson_value(field, _portal_value_smile(field, *args, **kwargs))
