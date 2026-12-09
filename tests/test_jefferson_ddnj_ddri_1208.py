"""
Jefferson's Fill Form on DD NJ and DD RI: the fields the 12/08 UAT tests
found blank although the portal states them.

Synthetic exports only (the NJ / RI fixtures of test_sabrina_prefill.py and
test_ddri_sabrina.py, reshaped as the real exports were); no patient data.

  * DD NJ: the header's "Plan Maximum … $696.50 used - $2,000.00 max" read as
    the yearly maximum when the annual maximum line is empty (the scraper put
    it after the ortho maximum).
  * Form rows the "Jefferson Dental" tab lacks: D6057, D6190, D7310, D8220,
    D8680 %, and Frequency on D6010 / D6056 / D6057 / D6190.
  * Ortho age with no ceiling ("Age 2 and Over", "From age 2") → NAL on
    Subscriber / Dependent Age Limit?, Subscriber only when D8090 is paid; NJ's
    Dependent row is the ortho age, not "Dependent eligibility: Through age 26".
  * Arestin same-day questions No when D4381 is not covered (NJ, RI).
  * NJ share questions from the portal's "Similar Procedures" lists.
  * The panel's label fallbacks: the code first ("D0220 and D0230 (PAs)"),
    "D4910 shared freq with Prophy?", "ORTHODONTICS A COVERED BENEFIT?".
"""

import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from sabrina.jefferson.prefill import _form_labels, _row_age, build_prefill  # noqa: E402
from sabrina.jefferson.portals.delta_dental_nj import _nj_age_limit, _nj_ortho_age, _nj_split_maximums  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


def grid(r):
    return {(g["code"], g["column"]): g["value"] for g in r["grid"]}


def qs(r):
    return {q["question"]: q["value"] for q in r["questions"]}


def fields(r):
    return {f["name"]: f["value"] for f in r["fields"]}


_src = open(os.path.join(HERE, "test_sabrina_prefill.py"), encoding="utf-8").read()
_ns = {}
_at = _src.index("def _nj_export")
exec(_src[_at:_src.index("\n\n\n", _at)], _ns)
import test_ddri_sabrina as _ri  # noqa: E402


def _look(code, pays, freq="N/A", variations=()):
    return {"code": code, "plan_pays": pays, "coverage_type": "Covered", "frequency": freq,
            "treatment_history": "N/A; Related", "variations": list(variations)}


def nj_export():
    e = _ns["_nj_export"]()
    pi = e["patient_info"]
    # The 12/08 header: the annual maximum line empty, its figures after the ortho maximum.
    pi["individual_annual_maximum"] = "- Delta Dental PPO:"
    pi["orthodontic_maximum"] = ("$0.00 used - $3,000.00 max 0% used - 100% max Plan Maximum - Delta Dental "
                                 "PPO: $696.50 used - $2,000.00 max 35% used - 65% max Unique Maximum (Call "
                                 "Customer Service): $171.00 used - Unlimited max 0% used - 100% max")
    exam = "Similar Procedures: - D0120-D0180, D9310, D9450"
    clean = "Similar Procedures: - D1110-D1120, D1201, D1205, D4346, D4910"
    from_two = "Age limitations: - From age 2"
    e["procedure_lookup"] = [p for p in e["procedure_lookup"] if p["code"] != "D0120"] + [
        _look("D0120", "100%", "2x Per Benefit Period", [exam]),
        _look("D0140", "100%", "2x Per Benefit Period", [exam]),
        _look("D1110", "100%", "4x Per Benefit Period", [clean]),
        _look("D4910", "90%", "4x Per Benefit Period", [clean]),
        _look("D6010", "50%", "1x Per 5 Years", ["Age limitations: - From age 19"]),
        _look("D6056", "50%", "1x Per 5 Years -", ["Age limitations: - From age 19"]),
        _look("D6057", "50%", "N/A", ["Age limitations: - From age 19"]),
        {"code": "D6190", "status": "Not covered under plan"},
        _look("D7310", "90%", "N/A", ["Age limitations: - From age 3"]),
        _look("D8080", "50%", "N/A", [from_two]),
        _look("D8090", "50%", "N/A", [from_two]),
        _look("D8220", "100%", "1x Per Lifetime"),
        {"code": "D8680", "status": "Not covered under plan"},
    ]
    # D6010 / D6057 take the selected network's Implants %, as on the real export.
    e["eligible_benefits_all_networks"].append(
        {"benefit_class": "Implants", "networks": {"ppo": "50%", "premier": "50%", "out_of_network": "50%"}})
    e["eligible_benefits"][0]["rows"][0]["services_and_usage"] = "Age limit: Age 2 and Over\nLifetime:"
    return e


print("── DD NJ: the header's maximums ──")
_annual, _ortho = _nj_split_maximums("- Delta Dental PPO:", nj_export()["patient_info"]["orthodontic_maximum"])
check("Plan Maximum after the ortho maximum is the yearly maximum; the ortho maximum keeps its own",
      (_annual.strip().startswith("$696.50 used - $2,000.00 max"), _ortho.strip()),
      (True, "$0.00 used - $3,000.00 max 0% used - 100% max"))
check("a stated annual maximum is left alone",
      _nj_split_maximums("$0.00 used - $2,000.00 max", "$0.00 used - $2,000.00 max"),
      ("$0.00 used - $2,000.00 max", "$0.00 used - $2,000.00 max"))
r = build_prefill(nj_export(), "")
f = fields(r)
check("Yearly Max 2000, used 696.50, ortho maximum 3000",
      (f.get("insuranceDetails.yearlyMaxAmount"), f.get("benefitsInfo.yearlyMaxUsed"),
       f.get("benefitsInfo.orthoMaximumAmount")), ("2000", "696.50", "3000"))

print("── DD NJ: ortho age ──")
check("ortho age: a lowest age is no limit, a highest age is the limit",
      [_nj_ortho_age(t) for t in ("Age limit: Age 2 and Over", "Dependents through age 19", "Age limit: None",
                                  "Under the age of 19", "From age 2 to 18", "N/A")],
      ["99", "19", "99", "19", "18", ""])
check("a code's age: 'From age 2' is no limit, 'Up to age 14' is 14",
      [_nj_age_limit("Age limitations: - From age 2"), _nj_age_limit("Age limitations: - Up to age 14")],
      ["99", "14"])
g = grid(r)
check("Subscriber / Dependent Age Limit? NAL (not the 26 of dependent eligibility); D8090 age 99",
      (g.get(("SubscriberAgeLimit?", "ageLimit")), g.get(("DependentAgeLimit?", "ageLimit")),
       g.get(("D8090", "ageLimit"))), ("NAL", "NAL", "99"))
_child = nj_export()
_child["eligible_benefits"][0]["rows"][0]["services_and_usage"] = "Age limit: Dependents through age 18"
for p in _child["procedure_lookup"]:
    if p["code"] in ("D8080", "D8090"):
        p["variations"] = ["Age limitations: - Up to age 18"]
gc = grid(build_prefill(_child, ""))
check("a stated ceiling: Dependent 18, Subscriber not stated",
      (gc.get(("DependentAgeLimit?", "ageLimit")), gc.get(("SubscriberAgeLimit?", "ageLimit"))), ("18", None))
_noadult = nj_export()
_noadult["procedure_lookup"] = [p for p in _noadult["procedure_lookup"] if p["code"] != "D8090"] + [
    {"code": "D8090", "status": "Not covered under plan"}]
check("no limit but adult ortho (D8090) not covered: Subscriber not stated",
      grid(build_prefill(_noadult, "")).get(("SubscriberAgeLimit?", "ageLimit")), None)

print("── DD NJ: rows the Excel tab lacks ──")
check("D6010 / D6056 Frequency 1X5Year; D6057 50% (its own lookup states no frequency)",
      [g.get(c) for c in (("D6010", "frequency"), ("D6056", "frequency"), ("D6057", "percentage"),
                          ("D6057", "frequency"), ("D6010", "percentage"))],
      ["1X5Year", "1X5Year", "50%", "Frequency not available", "50%"])
check("D6190 NC 0, D7310 90%, D8220 100%, D8680 0",
      [g.get(c) for c in (("D6190", "frequency"), ("D6190", "percentage"), ("D7310", "percentage"),
                          ("D8220", "percentage"), ("D8680", "percentage"))], ["NC", "0", "90%", "100%", "0"])

print("── DD NJ: questions ──")
q = qs(r)
check("D4910 shared freq with Prophy? Yes; D0140 shares with routine exams Yes (one Similar Procedures list)",
      (q.get("D4910_Shared_Freq_Prophy"), q.get("DoesitshareFreqwithRoutineExams?")), ("Yes", "Yes"))
_apart = nj_export()
for p in _apart["procedure_lookup"]:
    if p["code"] == "D0140":
        p["variations"] = ["Similar Procedures: - D0140, D0160, D0170, D9310, D9450"]
    if p["code"] == "D0120":
        p["variations"] = ["Similar Procedures: - D0120, D0145, D0150, D0180"]
check("D0120 and D0140 in separate lists → No", qs(build_prefill(_apart, "")).get("DoesitshareFreqwithRoutineExams?"),
      "No")
_nolist = nj_export()
for p in _nolist["procedure_lookup"]:
    p["variations"] = [v for v in p.get("variations") or [] if "imilar" not in v]
check("no list names them → not stated", qs(build_prefill(_nolist, "")).get("D4910_Shared_Freq_Prophy"), None)
check("Arestin same day as SRPs / D4910: No, D4381 not covered",
      (q.get("IsArestinCoveredSameDayasSRPs?"), q.get("IsArestinCoveredSameDayasD4910?")), ("No", "No"))
_arestin = nj_export()
_arestin["procedure_lookup"] = [p for p in _arestin["procedure_lookup"] if p["code"] != "D4381"] + [
    _look("D4381", "80%")]
check("a covered D4381 says nothing about the same day",
      qs(build_prefill(_arestin, "")).get("IsArestinCoveredSameDayasSRPs?"), None)

print("── DD RI ──")


def ri_export():
    e = copy.deepcopy(_ri._portal())
    procs = e["benefit_coverage"]["procedures"]
    procs[:] = [p for p in procs if p.get("procedure_code") not in ("D4381", "D8090")]
    row = lambda code, status, pct, freq="N/A": {"procedure_code": code, "coverage_status": status,
                                                 "coverage_percentage": pct, "frequency": freq,
                                                 "waiting_period": "None", "history": []}
    procs += [row("D4381", "NOT COVERED", "0%", "NC"), row("D8090", "COVERED", "50 %"),
              row("D6010", "COVERED", "60 %"), row("D6057", "COVERED", "60 %"),
              row("D6190", "NOT COVERED", "N/A", "NC"), row("D7310", "COVERED", "80 %"),
              row("D8680", "COVERED", "50 %")]
    return e


rr = build_prefill(ri_export(), "In")
gr, qr = grid(rr), qs(rr)
check("DD RI: D6057 60%, D7310 80%, D8680 50%, D6190 NC 0",
      [gr.get(c) for c in (("D6057", "percentage"), ("D7310", "percentage"), ("D8680", "percentage"),
                           ("D6190", "frequency"), ("D6190", "percentage"))], ["60%", "80%", "50%", "NC", "0"])
check("DD RI: covered, no frequency stated → Frequency not available (D6010, D6057), as its other codes",
      [gr.get(("D6010", "frequency")), gr.get(("D6057", "frequency"))],
      ["Frequency not available", "Frequency not available"])
check("DD RI: no ortho age stated (99), D8090 paid → Subscriber / Dependent NAL",
      (gr.get(("SubscriberAgeLimit?", "ageLimit")), gr.get(("DependentAgeLimit?", "ageLimit"))), ("NAL", "NAL"))
check("DD RI: Arestin same-day questions No (D4381 not covered)",
      (qr.get("IsArestinCoveredSameDayasSRPs?"), qr.get("IsArestinCoveredSameDayasD4910?")), ("No", "No"))
check("DD RI: no share questions (the export lists no shared codes)",
      (qr.get("D4910_Shared_Freq_Prophy"), qr.get("DoesitshareFreqwithRoutineExams?")), (None, None))

print("── Labels the panel tries ──")
check("Subscriber / Dependent rows: 99, 999, no limit → NAL; an age as it is",
      [_row_age(v) for v in ("99", "999", "No age limit", "18", "NAL")], ["NAL", "NAL", "NAL", "18", "NAL"])
check("a code's row: its form label, then the code last, first, or as the bare number",
      _form_labels({"code": "D0220", "column": "percentage"}), ["PAs-D0220 and D0230", "*D0220", "D0220*", "*0220"])
check("an Oral Surgery row named only by its code is also found by 'D7140 – …'",
      _form_labels({"code": "D7140", "column": "percentage"}), ["*D7140", "D7140*", "*7140"])
check("D4910 shared freq with Prophy? found by the form's wording",
      "D4910 shared freq*" in _form_labels({"question": "D4910_Shared_Freq_Prophy"}), True)
check("covered-benefit questions also found without 'Is' (ORTHODONTICS A COVERED BENEFIT?)",
      next(x["form_labels"] for x in r["questions"] if x["question"] == "IsOrthodonticsaCoveredBenefit?"),
      ["Is Orthodontics a Covered Benefit?*", "*Orthodontics a Covered Benefit*"])
check("D6190 / D6104 also tried by the bare number as an input name (Star's 'Implant 6190')",
      [x.get("aliases") for x in r["grid"] if (x["code"], x["column"]) == ("D6190", "percentage")],
      [["6190", "Implant6190"]])

print()
print("all passed" if not FAILED else f"{len(FAILED)} FAILED")
sys.exit(1 if FAILED else 0)
