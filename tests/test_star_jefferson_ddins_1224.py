"""
Star and Jefferson DD INS after the website change (12/23), found on 12/24:
  1. the website moved "Limitation may also apply to" from a column into a
     "Limitations apply to:D0210, D0330" row under each code's dates, so codes
     no longer shared history and filled NH (Smile's reader got this 12/23).
     Dates outside the code's frequency window stay out: only Smile fills them.
     The row also names codes the plan does not cover: those stay NH. Dates from
     several codes are newest first, as the website lists a code's own.
  2. Jefferson, Ortho Maximum Covered: a lifetime orthodontic maximum wins over
     a calendar maximum listing every treatment type (Smile's 12/08 rule).
  3. Frequency: "within a group contract period", "within a contract year" and,
     on Jefferson, "per calendar year" (Star read it) are the benefit year.
Synthetic exports, no customer data.
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sabrina.jefferson import prefill as jefferson
from sabrina.jefferson.portals import delta_dental as jefferson_dd
from sabrina.star_dental import prefill as star
from sabrina.star_dental.portals import delta_dental as star_dd

EXAMS = "Benefit is limited to two of any oral evaluation procedure within a calendar year"
XRAYS = ("Benefit is limited to either one (D0210) intraoral complete series, or (D0330) "
         "panoramic radiographic image within a 5 year period.")
CLEANINGS = "Benefit is limited to two of any prophylaxis procedures within a calendar year"
BITEWINGS = "Benefit is limited to one of any bitewing x-ray procedure within a calendar year"
NOT_PAYABLE = ("The fee for cleaning and inspection of a removable appliance is not separately "
               "payable when provided in conjunction with a prophylaxis")
ORTHO = "Benefit is based on professional determination"

CALENDAR = "Calendar Individual Maximum Accumulation period for this program (1/1/2026 - 12/31/2026)"
LIFETIME = "Lifetime Individual Maximum"

CLIENTS = pytest.mark.parametrize("client", [star, jefferson], ids=["star", "jefferson"])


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


LAYOUTS = pytest.mark.parametrize("layout", [_old_layout, _new_layout], ids=["column", "row"])


def _maximum(kind, types, amount):
    return {"type": kind, "treatment_types": types, "networks": ["Delta Dental PPO Dentist"],
            "amount": amount, "used": "$0.00", "remaining": amount}


def _export(procs, history=(), maximums=None):
    return {
        "source": "Delta Dental", "timestamp": "2026-12-24T06:37:46.177Z",
        "primary_patient": {"name": "Test Patient", "plan": "Delta Dental PPO",
                            "static_fields": {"Member type": "Subscriber", "Date of birth": "01/01/1980",
                                              "Member ID": "100000000001"}},
        "tabs": {
            "overview": {"maximums": maximums or [_maximum(CALENDAR, ["Diagnostic"], "$1,500.00")]},
            "benefits_search_selected": "ppo", "benefits_search": procs,
            "treatment_history": {"procedures": list(history)}},
        "eligibility": {},
    }


def _hist(client, export):
    cells = [c for c in client.build_prefill(export, "In")["grid"] if c["column"] == "history"]
    return {c["code"]: c["value"] for c in cells}


# ── 1. the "Limitations apply to" row ───────────────────────────────────────

@CLIENTS
@LAYOUTS
def test_exam_dates_reach_the_comprehensive_exam(client, layout):
    h = _hist(client, _export([_proc("D0120", EXAMS, "08/24/2026, 02/23/2026"), _proc("D0150", EXAMS)],
                              [layout("D0120", ["08/24/2026", "02/23/2026"], "D0120, D0150")]))
    assert h["D0150"] == h["D0120"] == "08/24/2026, 02/23/2026"


@CLIENTS
@LAYOUTS
def test_pano_date_reaches_the_fmx(client, layout):
    h = _hist(client, _export([_proc("D0210", XRAYS), _proc("D0330", XRAYS, "09/17/2024")],
                              [layout("D0330", ["09/17/2024"], "D0210, D0330")]))
    assert (h["D0210"], h["D0330"]) == ("09/17/2024", "09/17/2024")


@CLIENTS
@LAYOUTS
def test_cleaning_dates_reach_perio_maintenance(client, layout):
    h = _hist(client, _export([_proc("D1110", CLEANINGS, "08/24/2026"), _proc("D4910", CLEANINGS)],
                              [layout("D1110", ["08/24/2026"], "D1110, D4910")]))
    assert h["D4910"] == "08/24/2026"


@CLIENTS
@LAYOUTS
def test_shared_dates_outside_the_window_stay_out(client, layout):
    h = _hist(client, _export([_proc("D0120", EXAMS, "08/24/2026, 08/08/2025"), _proc("D0150", EXAMS)],
                              [layout("D0120", ["08/24/2026", "08/08/2025"], "D0120, D0150")]))
    assert h["D0150"] == h["D0120"] == "08/24/2026"


@CLIENTS
@pytest.mark.parametrize("layout,none", [(_old_layout, "None apply"), (_new_layout, "None")])
def test_a_code_that_shares_with_none_keeps_its_dates(client, layout, none):
    h = _hist(client, _export([_proc("D0120", EXAMS, "08/24/2026"), _proc("D0150", EXAMS)],
                              [layout("D0120", ["08/24/2026"], none)]))
    assert (h["D0120"], h["D0150"]) == ("08/24/2026", "NH")


@CLIENTS
def test_codes_named_only_in_the_limitation_text_do_not_share(client):
    history = _new_layout("D0210", ["09/17/2024"], "None")
    history["rows"][0]["limitation"] = XRAYS
    h = _hist(client, _export([_proc("D0210", XRAYS, "09/17/2024"), _proc("D0330", XRAYS)], [history]))
    assert h["D0330"] == "NH"


@CLIENTS
def test_d0270_dates_still_reach_d0274(client):
    h = _hist(client, _export([_proc("D0274", BITEWINGS)],
                              [_new_layout("D0270", ["02/23/2026"], "D0270, D0272")]))
    assert h["D0274"] == "02/23/2026"


@CLIENTS
@LAYOUTS
def test_shared_dates_are_newest_first(client, layout):
    h = _hist(client, _export([_proc("D0120", EXAMS, "02/23/2026"), _proc("D0150", EXAMS, "08/24/2026")],
                              [layout("D0120", ["02/23/2026"], "D0120, D0150"),
                               layout("D0150", ["08/24/2026"], "D0120, D0150")]))
    assert h["D0120"] == h["D0150"] == "08/24/2026, 02/23/2026"


def test_a_not_covered_code_in_the_row_stays_nh():
    h = _hist(jefferson, _export([_proc("D1110", CLEANINGS, "08/24/2026"), _proc("D4346", CLEANINGS),
                                  _proc("D9932", NOT_PAYABLE, pct="N/A")],
                                 [_new_layout("D1110", ["08/24/2026"], "D1110, D4346, D9932")]))
    assert (h["D4346"], h["D9932"]) == ("08/24/2026", "NH")


def test_a_not_covered_code_keeps_its_own_dates():
    h = _hist(jefferson, _export([_proc("D9932", NOT_PAYABLE, "08/24/2026", pct="N/A")],
                                 [_new_layout("D9932", ["08/24/2026"], "D1110, D9932")]))
    assert h["D9932"] == "08/24/2026"


@CLIENTS
def test_the_fluoride_pair_shares_even_when_not_covered(client):
    # The Sharing Histories sheet's own pairs do not depend on the website's row.
    h = _hist(client, _export([_proc("D1206", "None", pct="N/A"), _proc("D1208", "None", "07/15/2024", pct="N/A")],
                              [_new_layout("D1208", ["07/15/2024"], "None")]))
    assert h["D1206"] == "07/15/2024"


@pytest.mark.parametrize("portal", [star_dd, jefferson_dd], ids=["star", "jefferson"])
def test_the_audit_reads_the_row_too(portal):
    norm = portal._normalize_dd_portal(_export(
        [_proc("D0210", XRAYS, "09/17/2024"), _proc("D0330", XRAYS)],
        [_new_layout("D0210", ["09/17/2024"], "D0210, D0330")]))
    dates = {p["procedure_code"]: p["late_date_of_service"]
             for p in norm["benefit_coverage"]["procedures"]}
    assert dates["D0330"] == "09/17/2024"


# ── 2. Ortho Maximum Covered ────────────────────────────────────────────────

def _ortho_kind(client, maximums):
    fields = client.build_prefill(_export([_proc("D8080", ORTHO, pct="50%")], maximums=maximums), "In")["fields"]
    return next((f["value"] for f in fields if f["label"] == "Ortho Maximum Covered"), None)


@CLIENTS
def test_a_lifetime_ortho_maximum_wins_over_the_calendar_one(client):
    assert _ortho_kind(client, [_maximum(CALENDAR, ["Diagnostic", "Orthodontics"], "$1,500.00"),
                                _maximum(LIFETIME, ["Orthodontics"], "$1,500.00")]) == "Lifetime"


@CLIENTS
def test_ortho_only_under_the_calendar_maximum_is_yearly(client):
    assert _ortho_kind(client, [_maximum(CALENDAR, ["Diagnostic", "Orthodontics"], "$1,500.00")]) == "Yearly"


# ── 3. the benefit year's other names ───────────────────────────────────────

@pytest.mark.parametrize("portal", [star_dd, jefferson_dd], ids=["star", "jefferson"])
@pytest.mark.parametrize("limitation,frequency", [
    ("Benefit is limited to two problem focused evaluations within a group contract period", "2X1Year"),
    ("Benefit is limited to four of either D4910 or D4346 within a group contract period. Prophylaxis "
     "procedures are a benefit following active periodontal therapy once a 30 day post-operative "
     "period has completed.", "4X1Year"),
    ("Benefit is limited to twice per tooth within a contract year. Recementation of crowns is included in "
     "the fee for the crown when performed by the same dentist within six months of the initial "
     "placement.", "2X1Year"),
    ("Benefit is limited to four quadrants per calendar year. Requires radiographs and periodontal "
     "charting.", "4X1Year"),
    # As before.
    ("Benefit is limited to two within a contract period", "2X1Year"),
    ("Benefit is limited to once per tooth within a 3 contract period for teeth without caries", "1X3Years"),
    ("Benefit is limited to once per quadrant per lifetime", "1XLifetime"),
    ("Benefit is limited to twice per date of service", "2X1Day"),
    ("Benefit is limited to once per tooth within a 6 month period", "1X6Months"),
])
def test_frequency(portal, limitation, frequency):
    assert portal._dd_frequency(limitation) == frequency
