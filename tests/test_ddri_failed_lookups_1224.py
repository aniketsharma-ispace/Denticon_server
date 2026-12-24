"""
DD RI exports whose code lookups all failed (user 12/24, every client).

Every code lookup NOT COVERED / LOOKUP UNAVAILABLE while the export's own
benefit table pays: the fill reads the export without its code lookups, so no
code gets 0% / NC from the failed lookups and no "... a Covered Benefit?"
answer is No from them; the panel gets a "Left for you" line asking for a new
scrape. A plan with one covered code, or whose benefit table pays nothing,
fills as before. Synthetic exports only (no patient data).

Run: venv/Scripts/python.exe tests/test_ddri_failed_lookups_1224.py
"""
import copy
import importlib
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
warnings.filterwarnings("ignore")

CLIENTS = ["smile_partners", "star_dental", "jefferson", "riccobene", "eastern", "marquee",
           "pearl_street", "willis", "affinity", "chord", "dentologie", "park_dental",
           "henritze", "plum", "beacon"]

CODES = ["D0120", "D0140", "D0150", "D0210", "D0220", "D0274", "D0330", "D1110", "D1120",
         "D1206", "D1208", "D1351", "D2160", "D2391", "D2740", "D2950", "D3310", "D3330",
         "D4341", "D4342", "D4355", "D4910", "D5110", "D6010", "D7140", "D7210", "D8080", "D8090"]


def export(statuses=None, paying=True):
    pct = "100%" if paying else "Not covered"
    mid = "60%" if paying else "Not covered"
    procedures = []
    for i, code in enumerate(CODES):
        status = (statuses or {}).get(code, "LOOKUP UNAVAILABLE" if i % 10 == 9 else "NOT COVERED")
        covered = status == "COVERED"
        procedures.append({
            "procedure_code": code, "description": "Test service" if covered else "N/A",
            "coverage_status": status, "coverage_percentage": "100%" if covered else "N/A",
            "deductible_applies": "No" if covered else "N/A", "waiting_period": "N/A",
            "alternate_benefit": "N/A", "frequency": "Once per calendar year" if covered else "NC",
            "age_limit": "N/A", "history": []})
    return {
        "patient": {"name": "Test Patient", "subscriber_name": "Test Patient", "member_id": "0000000001",
                    "dob": "01/01/1990", "relationship": "Subscriber"},
        "plan_details": {"insurance_name": "Delta Dental of Rhode Island", "employer_group": "TEST GROUP",
                         "group_number": "1234 - 0001", "effective_date": "01/01/2026",
                         "termination_date": "12/31/2026", "network_status": "Delta Dental PPO",
                         "in_network": "Yes", "coverage_type": "Subscriber Only", "plan_type": "National Coverage",
                         "calendar_year": "Calendar Year", "major_services_paid_on": "Seat Date",
                         "orthodontic_age_limit": "99", "posterior_composite_downgrade": "No"},
        "financials": {
            "maximums": [{"category": "Annual Maximum", "total": "$1,500.00", "used": "$0.00", "remaining": "$1,500.00"}],
            "deductibles": [{"category": "Individual Deductible", "total": "$50.00", "used": "$0.00", "remaining": "$50.00"}]},
        "benefit_categories": [
            {"category": "DIAGNOSTIC", "services": [
                {"procedure": "Oral exam", "covered_at": pct, "waiting_period": "None",
                 "frequency_limitations": "Twice per calendar year", "deductible_applies": "No"},
                {"procedure": "Bitewing x-rays", "covered_at": pct, "waiting_period": "None",
                 "frequency_limitations": "Once per calendar year", "deductible_applies": "No"}]},
            {"category": "PREVENTIVE", "services": [
                {"procedure": "Cleanings", "covered_at": pct, "waiting_period": "None",
                 "frequency_limitations": "Twice per calendar year", "deductible_applies": "No"}]},
            {"category": "BASIC", "services": [
                {"procedure": "Root canal therapy", "covered_at": pct, "waiting_period": "None",
                 "frequency_limitations": "", "deductible_applies": "Yes"},
                {"procedure": "Root planing and scaling", "covered_at": mid, "waiting_period": "None",
                 "frequency_limitations": "Once per quadrant every 24 months", "deductible_applies": "Yes"}]},
            {"category": "MAJOR", "services": [
                {"procedure": "Crowns", "covered_at": mid, "waiting_period": "None",
                 "frequency_limitations": "Once every 60 months", "deductible_applies": "Yes"}]}],
        "missing_tooth_clause": "No",
        "dependent_age_limit": "26",
        "benefit_coverage": {"procedures": procedures},
        "ddri_data": True,
    }


FAILED = export()
ONE_COVERED = export({"D1110": "COVERED"})
NOT_PAYING = export(paying=False)
WRAPPED = {"portal_data": copy.deepcopy(FAILED)}

results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("  [ok]  " if ok else "  [FAIL] ") + name + ("" if ok else f"  -> {detail}"))


def bad_cells(out):
    """Cells / answers the failed lookups would have produced."""
    bad = [f'{g["code"]}.{g["column"]}={g["value"]}' for g in out["grid"]
           if (g["column"] == "percentage" and str(g["value"]).strip() in ("0", "0%"))
           or (g["column"] == "frequency" and str(g["value"]).strip() == "NC")]
    bad += [f'{q["question"]}={q["value"]}' for q in out["questions"]
            if q.get("value") == "No" and str(q.get("source") or "").startswith("coverage")]
    return bad


for client in CLIENTS:
    m = importlib.import_module(f"sabrina.{client}.prefill")
    print(f"== {client}")
    for label, raw in (("failed lookups", FAILED), ("failed lookups, wrapped in portal_data", WRAPPED)):
        try:
            out = m.build_prefill(copy.deepcopy(raw), "In")
        except Exception as e:  # a guard must never sink the fill
            check(f"{label}: fills", False, repr(e)[:160])
            continue
        check(f"{label}: guard on, panel asked for a new scrape",
              out.get("ddri_lookups_failed") is True and m.DDRI_LOOKUPS_FAILED in (out.get("left_for_user") or []),
              (out.get("ddri_lookups_failed"), (out.get("left_for_user") or [])[:1]))
        check(f"{label}: no 0% / NC / Covered No from the failed lookups", not bad_cells(out), bad_cells(out)[:6])
    raw = copy.deepcopy(FAILED)
    m.build_prefill(raw, "In")
    check("the export itself is not changed", raw == FAILED)
    for label, raw in (("one covered code", ONE_COVERED), ("benefit table pays nothing", NOT_PAYING)):
        try:
            out = m.build_prefill(copy.deepcopy(raw), "In")
        except Exception as e:
            check(f"{label}: fills", False, repr(e)[:160])
            continue
        check(f"{label}: guard off", "ddri_lookups_failed" not in out
              and m.DDRI_LOOKUPS_FAILED not in (out.get("left_for_user") or []))
    # Guard off: the result is exactly what the unguarded fill gives.
    plain = m._build_prefill_before_ddri_guard(copy.deepcopy(ONE_COVERED), "In")
    check("guard off: same result as before the guard", m.build_prefill(copy.deepcopy(ONE_COVERED), "In") == plain)

failed = results.count(False)
print(f"\n{len(results)} checks: {len(results) - failed} passed, {failed} failed")
print("all passed" if not failed else f"{failed} failed")
sys.exit(1 if failed else 0)
