"""
Star Dental, Aetna: Subscriber / Dependent Age Limit? on the Orthodontics tab
come from the D8080 row's Maximum Age (Mad 12/23). Synthetic exports only.

Run: python tests/test_star_aetna_ortho_age_1223.py  (or pytest)
"""

import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

from sabrina.star_dental.prefill import build_prefill  # noqa: E402


def row(code, age="N/A", pct="50% / 50%", message="DEDUCTIBLE DOES NOT APPLY"):
    return {"procedure_code": code, "age_limit": age, "percentage_copay": pct, "message": message,
            "frequency": "N/A", "history": "N/A", "shares_frequency_with": "", "source": "in_and_out"}


def export(in_rows, out_rows=None):
    def network(rows):
        return {"maximums": [], "deductibles": [], "co_insurance": [],
                "service_level_benefits": [row("D0120", pct="0% / 100%")] + rows}
    return {
        "source": "ClaimConnect - Extended Plan Benefits",
        "patient": {"name": "TEST PATIENT", "member_id_or_ssn": "W000111222", "date_of_birth": "02/03/1990"},
        "payer": {"name": "Aetna Dental Plans", "coverage": "Employee",
                  "plan_type": "Preferred Provider Organization (PPO)"},
        "coverage_details": {"payer": "Aetna Dental Plans"},
        # The plan's own dependent age, which must not reach the ortho rows.
        "plan_level_remarks": ["COMMERCIAL,CHLD TO 26 OR 26 IF FT STUDENT,Standard COB"],
        "in_network": network(in_rows),
        "out_of_network": network(in_rows if out_rows is None else out_rows),
    }


def ages(raw, network="In"):
    """(Dependent, Subscriber): every value sent for each cell."""
    grid = build_prefill(raw, network)["grid"]
    return tuple([g["value"] for g in grid if (g["code"], g["column"]) == (code, "ageLimit")]
                 for code in ("DependentAgeLimit?", "SubscriberAgeLimit?"))


def test_99_fills_both():
    raw = export([row("D8080", "Maximum Age: 99")])
    assert ages(raw) == ages(raw, "Out") == (["99"], ["99"])


def test_any_other_age_fills_dependent_only():
    for age in ("18", "19", "26"):
        assert ages(export([row("D8080", f"Maximum Age: {age}")])) == ([age], [])


def test_only_d8080_is_read():
    assert ages(export([row("D8080", "Maximum Age: 19"), row("D8090", "Maximum Age: 99")])) == (["19"], [])
    assert ages(export([row("D8090", "Maximum Age: 99")])) == ([], [])


def test_no_ortho_age_leaves_both_blank():
    assert ages(export([row("D8080")])) == ([], [])
    assert ages(export([row("D8080", pct="", message="Not Covered")])) == ([], [])
    assert ages(export([])) == ([], [])


def test_picked_network_and_second_d8080_row():
    raw = export([row("D8080", "Maximum Age: 99")], [row("D8080"), row("D8080", "Maximum Age: 19")])
    assert ages(raw, "In") == (["99"], ["99"])
    assert ages(raw, "Out") == (["19"], [])


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
