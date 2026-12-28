"""
Sharing Histories sheet (Smile Partners, 12/02): which codes share history
dates on DD Toolkit, DD MO and DD INS. User decisions 12/02: DD MO follows the
sheet exactly; D1110 <-> D4910 always share on DD MO; the Toolkit keeps its
Bitewings and Fluoride rows; Smile and Star alike.
Synthetic exports, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners.portals import delta_dental as smile_dd
from sabrina.smile_partners.portals import delta_mo as smile_mo
from sabrina.smile_partners.portals import delta_toolkit as smile_tk
from sabrina.star_dental.portals import delta_dental as star_dd
from sabrina.star_dental.portals import delta_mo as star_mo
from sabrina.star_dental.portals import delta_toolkit as star_tk

TK = pytest.mark.parametrize("tk", [smile_tk, star_tk], ids=["smile", "star"])
MO = pytest.mark.parametrize("mo", [smile_mo, star_mo], ids=["smile", "star"])
DD = pytest.mark.parametrize("dd", [smile_dd, star_dd], ids=["smile", "star"])


# ── DD Toolkit ──────────────────────────────────────────────────────────────

def _proc(code, history="", eligible=False):
    return {"procedure_code": code, "late_date_of_service": history,
            "toolkit_eligible_now": eligible, "toolkit_source_limitations": []}


def _routine(code, description, dates=(), eligible="No"):
    return {"procedureCode": code, "description": description,
            "serviceDates": list(dates), "eligibleNow": eligible}


def _by_code(procs):
    return {p["procedure_code"]: p["late_date_of_service"] for p in procs}


@TK
def test_toolkit_fmx_dates_reach_pano_without_a_shared_sentence(tk):
    procs = [_proc("D0210", "02/19/2025"), _proc("D0330", "NH")]
    tk._share_radiograph_history(procs)
    assert _by_code(procs) == {"D0210": "02/19/2025", "D0330": "02/19/2025"}


@TK
def test_toolkit_fmx_and_pano_take_each_others_dates(tk):
    procs = [_proc("D0210", "02/19/2025"), _proc("D0330", "11/19/2026")]
    tk._share_radiograph_history(procs)
    assert _by_code(procs) == {"D0210": "11/19/2026, 02/19/2025",
                               "D0330": "11/19/2026, 02/19/2025"}


@TK
def test_toolkit_eligible_code_stays_nh(tk):
    procs = [_proc("D0210", "02/19/2025"), _proc("D0330", "NH", eligible=True)]
    tk._share_radiograph_history(procs)
    assert _by_code(procs) == {"D0210": "02/19/2025", "D0330": "NH"}


@TK
def test_toolkit_child_cleaning_dates_are_d1110s(tk):
    routine = tk._routine_rows_by_code({"routine_procedures": {"rows": [
        _routine("D1110", "Adult Cleaning", ["03/01/2026"]),
        _routine("D1120", "Child Cleaning", ["09/10/2026"]),
    ]}})
    procs = [_proc("D1110", "03/01/2026")]
    tk._share_cleaning_history(procs, {}, routine)
    assert _by_code(procs) == {"D1110": "09/10/2026, 03/01/2026"}


@TK
def test_toolkit_child_cleaning_alone_fills_d1110(tk):
    routine = tk._routine_rows_by_code({"routine_procedures": {"rows": [
        _routine("D1110", "Adult Cleaning"),
        _routine("D1120", "Child Cleaning", ["09/10/2026"]),
    ]}})
    procs = [_proc("D1110", "NH")]
    tk._share_cleaning_history(procs, {}, routine)
    assert _by_code(procs) == {"D1110": "09/10/2026"}


@TK
def test_toolkit_d1110_eligible_stays_nh(tk):
    routine = tk._routine_rows_by_code({"routine_procedures": {"rows": [
        _routine("D1110", "Adult Cleaning", ["03/01/2026"], eligible="Yes"),
        _routine("D1120", "Child Cleaning", ["09/10/2026"]),
    ]}})
    procs = [_proc("D1110", "NH", eligible=True)]
    tk._share_cleaning_history(procs, {}, routine)
    assert _by_code(procs) == {"D1110": "NH"}


@TK
def test_toolkit_child_cleaning_eligible_gives_nothing(tk):
    routine = tk._routine_rows_by_code({"routine_procedures": {"rows": [
        _routine("D1110", "Adult Cleaning", ["03/01/2026"]),
        _routine("D1120", "Child Cleaning", ["09/10/2026"], eligible="Yes"),
    ]}})
    procs = [_proc("D1110", "03/01/2026")]
    tk._share_cleaning_history(procs, {}, routine)
    assert _by_code(procs) == {"D1110": "03/01/2026"}


@TK
def test_toolkit_exam_row_still_covers_all_three_exams(tk):
    routine = tk._routine_rows_by_code({"routine_procedures": {"rows": [
        _routine("D0120", "Exam", ["05/04/2026"])]}})
    for code in ("D0120", "D0140", "D0150"):
        assert tk._history_for_code(code, {}, routine) == "05/04/2026"


# ── DD MO ───────────────────────────────────────────────────────────────────

def _mo_history(mo, visits, limitation_rows=()):
    groups = mo._mo_shared_history_groups(list(limitation_rows))
    by_code = {}
    for code, when in visits:
        by_code.setdefault(code, []).append(when)

    def history(code):
        return sorted({d for c in groups.get(code, {code}) for d in by_code.get(c, [])})
    return history


@MO
@pytest.mark.parametrize("a,b", [("D0120", "D0150"), ("D0210", "D0330"), ("D1110", "D4910")])
def test_mo_sheet_pairs_share_both_ways(mo, a, b):
    h = _mo_history(mo, [(a, "01/01/2026"), (b, "02/02/2026")])
    assert h(a) == h(b) == ["01/01/2026", "02/02/2026"]


# Smile's D4341 takes D4342's dates since 12/28 (test_smile_ddmo_1228_srp_history.py).
@pytest.mark.parametrize("mo,a,b", [(smile_mo, "D0120", "D0140"), (star_mo, "D0120", "D0140"),
                                    (star_mo, "D4341", "D4342")],
                         ids=["smile-exam", "star-exam", "star-srp"])
def test_mo_other_codes_keep_their_own_dates(mo, a, b):
    h = _mo_history(mo, [(a, "01/01/2026"), (b, "02/02/2026")])
    assert h(a) == ["01/01/2026"] and h(b) == ["02/02/2026"]


@MO
def test_mo_fluoride_codes_share_their_dates(mo):
    # Smile from 12/04, Star from 12/16 (user).
    h = _mo_history(mo, [("D1206", "01/01/2026"), ("D1208", "02/02/2026")])
    assert h("D1206") == h("D1208")
    assert set(h("D1206")) == {"01/01/2026", "02/02/2026"}


@MO
def test_mo_limitation_wording_no_longer_links(mo):
    rows = [{"code": "D0120", "other_limitations": "Frequency shared with D0140"}]
    h = _mo_history(mo, [("D0140", "03/03/2026")], rows)
    assert h("D0120") == []


# ── DD INS ──────────────────────────────────────────────────────────────────

def _dd_entry(code, dates="", also=""):
    return {"code": code, "benefit_level": "100%",
            "rows": [{"description": "x", "limitation": "Benefit is limited to two within a calendar year",
                      "service_date": dates, "limitation_may_also_apply_to": also}]}


def _dd_history(dd, entries, treatment=()):
    norm = dd._normalize_dd_portal({
        "source": "Delta Dental", "primary_patient": {"name": "X"},
        "tabs": {"benefits_search": list(entries),
                 "treatment_history": {"procedures": list(treatment)}}})
    return {p["procedure_code"]: p["late_date_of_service"]
            for p in norm["benefit_coverage"]["procedures"]}


@DD
def test_ddins_limitation_column_still_shares(dd):
    h = _dd_history(dd, [_dd_entry("D0140"), _dd_entry("D0150")],
                    [{"code": "D0120", "rows": [{"service_date": "05/04/2026",
                                                 "limitation_may_also_apply_to": "D0140, D0150"}]}])
    assert h["D0140"] == "05/04/2026" and h["D0150"] == "05/04/2026"


@DD
def test_ddins_bitewing_dates_reach_d0274(dd):
    h = _dd_history(dd, [_dd_entry("D0274"), _dd_entry("D0272", "06/01/2026")],
                    [{"code": "D0270", "rows": [{"service_date": "01/15/2026"}]}])
    assert set(h["D0274"].split(", ")) == {"06/01/2026", "01/15/2026"}


@DD
def test_ddins_child_cleaning_reaches_d1110_one_way(dd):
    h = _dd_history(dd, [_dd_entry("D1110", "03/01/2026"), _dd_entry("D1120", "09/10/2026")])
    assert set(h["D1110"].split(", ")) == {"03/01/2026", "09/10/2026"}
    assert h["D1120"] == "09/10/2026"


@DD
def test_ddins_fluoride_codes_share_both_ways(dd):
    h = _dd_history(dd, [_dd_entry("D1206", "02/02/2026"), _dd_entry("D1208", "08/08/2026")])
    assert set(h["D1206"].split(", ")) == set(h["D1208"].split(", ")) == {"02/02/2026", "08/08/2026"}
