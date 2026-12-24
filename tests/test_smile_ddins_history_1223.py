"""
Smile Partners DD INS history (12/23). Two things filled NH where the website
has service dates:
  1. the Fill Form dropped dates outside the code's frequency window (an audit
     rule). Ops 12/23: History is captured even when it does not hit the
     frequency limitation. The audit keeps its window.
  2. the website moved "Limitation may also apply to" from a column into a
     "Limitations apply to:D0210, D0330" row under each code's dates, so codes
     no longer shared history. Audit and Fill Form.
Smile only (user 12/23): the other clients keep both as they were.
Synthetic exports, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.smile_partners import prefill as smile
from sabrina.smile_partners.carriers.delta_dental.rules import _dd_history_in_window
from sabrina.smile_partners.portals import delta_dental as smile_dd
from sabrina.star_dental import prefill as star

EXAMS = "Benefit is limited to two of any oral evaluation procedure within a calendar year"
LIMITED = "Benefit is limited to two problem focused evaluations within a calendar year"
XRAYS = ("Benefit is limited to either one (D0210) intraoral complete series, or (D0330) "
         "panoramic radiographic image within a 3 year period.")
BITEWINGS = "Benefit is limited to one of any bitewing x-ray procedure within a calendar year"
SRP = "Benefit is limited to once per quadrant within a 24 month period"


def _proc(code, limitation, dates="None", pct="100%"):
    return {"code": code, "benefit_level": pct, "deductible": "Does not apply",
            "applies_to_deductible": "No", "applies_to_maximum": "Yes",
            "rows": [{"description": code, "limitation": limitation, "service_date": dates,
                      "age_limits": "None", "pre_approval": "None"}]}


def _new_layout(code, dates, also):
    """One Treatment History code as exported since 12/23: the codes in a footer row."""
    footer = f"Limitations apply to:{also}"
    keys = ("description", "limitation", "utilization", "service_date",
            "tooth_code", "tooth_description", "tooth_surface")
    rows = [dict.fromkeys(keys, "None") | {"description": code, "service_date": d} for d in dates]
    return {"code": code, "rows": rows + [dict.fromkeys(keys, footer)]}


def _old_layout(code, dates, also):
    """The same code as exported until 12/22: the codes in a column of every row."""
    return {"code": code, "rows": [{"description": code, "limitation_may_also_apply_to": also,
                                    "service_date": d} for d in dates]}


def _export(procs, history=()):
    return {
        "source": "Delta Dental", "timestamp": "2026-12-23T06:37:46.177Z",
        "primary_patient": {"name": "Test Patient", "plan": "Delta Dental PPO",
                            "static_fields": {"Member type": "Subscriber", "Date of birth": "01/01/1980",
                                              "Member ID": "100000000001"}},
        "tabs": {
            "overview": {"maximums": [{
                "type": "Calendar Individual Maximum Accumulation period for this program "
                        "(1/1/2026 - 12/31/2026)",
                "treatment_types": ["Diagnostic"], "networks": ["Delta Dental PPO Dentist"],
                "amount": "$1,500.00", "used": "$0.00", "remaining": "$1,500.00"}]},
            "benefits_search_selected": "ppo", "benefits_search": procs,
            "treatment_history": {"procedures": list(history)}},
        "eligibility": {},
    }


def _hist(mod, export):
    cells = [c for c in mod.build_prefill(export, "In")["grid"] if c["column"] == "history"]
    assert len({c["code"] for c in cells}) == len(cells), "one History cell per code"
    return {c["code"]: c["value"] for c in cells}


# ── 1. every date, whatever the frequency ───────────────────────────────────

def test_dates_before_this_benefit_year_are_filled():
    h = _hist(smile, _export([_proc("D0140", LIMITED, "09/22/2025, 04/18/2024")]))
    assert h["D0140"] == "09/22/2025, 04/18/2024"


def test_dates_inside_and_outside_the_window_are_all_filled():
    h = _hist(smile, _export([_proc("D0120", EXAMS, "04/22/2026, 01/20/2026, 06/30/2025")]))
    assert h["D0120"] == "04/22/2026, 01/20/2026, 06/30/2025"


def test_month_window_does_not_drop_dates():
    h = _hist(smile, _export([_proc("D4341", SRP, "09/16/2024")]))
    assert h["D4341"] == "09/16/2024"


def test_no_date_on_the_website_is_still_nh():
    h = _hist(smile, _export([_proc("D0140", LIMITED), _proc("D0120", EXAMS, "04/22/2026")]))
    assert h["D0140"] == "NH"


def test_the_cell_stays_at_appointment_level():
    p = smile.build_prefill(_export([_proc("D0140", LIMITED, "09/22/2025")]), "In")
    cell = next(c for c in p["grid"] if (c["code"], c["column"]) == ("D0140", "history"))
    assert cell["level"] == "appointment"


def test_the_audit_keeps_its_window():
    norm = smile_dd._normalize_dd_portal(_export([_proc("D0140", LIMITED, "09/22/2025")]))
    assert _dd_history_in_window("09/22/2025", norm, ("D0140",), "NH") == (True, "—")


def test_star_keeps_the_window():
    h = _hist(star, _export([_proc("D0140", LIMITED, "09/22/2025, 04/18/2024")]))
    assert h["D0140"] == "NH"


# ── 2. the "Limitations apply to" row ───────────────────────────────────────

LAYOUTS = pytest.mark.parametrize("layout", [_old_layout, _new_layout], ids=["column", "row"])


@LAYOUTS
def test_fmx_date_reaches_the_pano(layout):
    h = _hist(smile, _export([_proc("D0210", XRAYS, "09/03/2024"), _proc("D0330", XRAYS)],
                             [layout("D0210", ["09/03/2024"], "D0210, D0330")]))
    assert (h["D0210"], h["D0330"]) == ("09/03/2024", "09/03/2024")


@LAYOUTS
def test_shared_dates_are_newest_first(layout):
    h = _hist(smile, _export(
        [_proc("D0120", EXAMS, "04/22/2026, 06/30/2025"), _proc("D0150", EXAMS, "09/03/2024")],
        [layout("D0120", ["04/22/2026, 06/30/2025"], "D0120, D0150"),
         layout("D0150", ["09/03/2024"], "D0120, D0150")]))
    assert h["D0120"] == h["D0150"] == "04/22/2026, 06/30/2025, 09/03/2024"


@LAYOUTS
def test_every_dated_row_of_a_code_is_shared(layout):
    h = _hist(smile, _export([_proc("D4341", SRP), _proc("D4342", SRP, "09/16/2024, 09/03/2024")],
                             [layout("D4342", ["09/16/2024", "09/03/2024"], "D4341, D4342")]))
    assert h["D4341"] == "09/16/2024, 09/03/2024"


@pytest.mark.parametrize("layout,none", [(_old_layout, "None apply"), (_new_layout, "None")])
def test_a_code_that_shares_with_none_keeps_its_dates(layout, none):
    h = _hist(smile, _export([_proc("D0140", LIMITED, "09/22/2025"), _proc("D0120", EXAMS)],
                             [layout("D0140", ["09/22/2025"], none)]))
    assert (h["D0140"], h["D0120"]) == ("09/22/2025", "NH")


def test_codes_named_only_in_the_limitation_text_do_not_share():
    # Only the "Limitations apply to" row links codes, not a limitation naming one.
    history = _new_layout("D0210", ["09/03/2024"], "None")
    history["rows"][0]["limitation"] = XRAYS
    h = _hist(smile, _export([_proc("D0210", XRAYS, "09/03/2024"), _proc("D0330", XRAYS)], [history]))
    assert h["D0330"] == "NH"


def test_d0270_dates_still_reach_d0274():
    h = _hist(smile, _export([_proc("D0274", BITEWINGS)],
                             [_new_layout("D0270", ["09/22/2025", "04/18/2024"], "D0270, D0272")]))
    assert h["D0274"] == "09/22/2025, 04/18/2024"


def test_the_audit_reads_the_row_too():
    norm = smile_dd._normalize_dd_portal(_export(
        [_proc("D0210", XRAYS, "09/03/2024"), _proc("D0330", XRAYS)],
        [_new_layout("D0210", ["09/03/2024"], "D0210, D0330")]))
    dates = {p["procedure_code"]: p["late_date_of_service"]
             for p in norm["benefit_coverage"]["procedures"]}
    assert dates["D0330"] == "09/03/2024"
