"""
Star Dental (ClientID 19) and Jefferson (ClientID 11) Cigna Fill Form: BPO
feedback of 12/23.

  1. D9947 "benefit is not available on website but incorrectly updated 'No
     Frequency' & '60%'" (Star, appt 572925): Cigna's code search flags the
     code msgCode "M" and the website shows no benefit, while the benefits API
     answers with the class's coinsurance. A flagged code is left blank.
  2. Fluoride (D1206 / D1208) and sealant (D1351): the age Cigna's Frequency &
     Limitations states, else 99 (user 12/23), on both clients, whether the
     lookup answers covered or not.

Synthetic exports only.

Run:  python tests/test_star_jefferson_cigna_1223.py
"""

import copy
import os
import sys
import tempfile
import warnings

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("SCRAPE_DB", os.path.join(tempfile.mkdtemp(), "scrapes.db"))

from sabrina.star_dental.prefill import build_prefill as star     # noqa: E402
from sabrina.jefferson.prefill import build_prefill as jefferson  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    if not ok:
        print(f"         got  {got!r}\n         want {want!r}")
        FAILED.append(label)


NET = {"networkId": "P0010", "networkName": "TOTAL"}


def proc(code, covered, member="", freq="", msg=""):
    return {"procedure_code": code, "covered": covered,
            "benefit_status": "Covered" if covered else "Not a covered service",
            "coinsurance_member_pct": member or ("N/A" if not covered else ""),
            "frequency_limit": freq or ("Not Applicable" if covered else "No benefits for this service"),
            "history_date": "No history on file",
            "api_details": {"history_dates": [], "search_msg_code": msg}}


def export(procs, fluoride_age="Exclude after age 18", sealant_age="Exclude after age 13"):
    freqs = [{"procedure_code": "D1208", "procedure": "Topical Fluoride", "limit": "Once Per Calendar Year",
              "network": "TOTAL", "network_id": "P0010"},
             {"procedure_code": "D1351", "procedure": "Topical Sealant Application",
              "limit": "Once Per 36 Consecutive Months", "network": "TOTAL", "network_id": "P0010"}]
    if fluoride_age:
        freqs[0]["age_limitation"] = fluoride_age
    if sealant_age:
        freqs[1]["age_limitation"] = sealant_age
    return {
        "source": "Cigna Portal",
        "summary": {"patient_id": "U1", "group_number": "1", "group_name": "ACME", "plan_type": "DENTAL PPO"},
        "patient": {"name": "P", "dob": "02/16/1995", "relationship": "Subscriber"},
        "plan_details": {"account_name": "ACME", "account_number": "1", "plan_type": "DENTAL PPO",
                         "plan_renews": "Every Calendar Year", "network": {"id": "P0010", "name": "TOTAL"}},
        "financials": {"maximum_records": [
            {"desc": "Individual Calendar Year Maximum", "amount": "$2,000.00", "met": "$0.00",
             "remaining": "$2,000.00", "covers": "IND", "classCode": "1,2,3,9",
             "classDesc": "Diagnostic and Preventive,Basic Restorative,Major Restorative,Implants", **NET}],
            "deductible_records": []},
        "coinsurance": [],
        "frequencies": freqs,
        "age_limits": [{"network": "TOTAL", "network_id": "P0010", "type": "Ortho Age Limitation **",
                        "age": "None"}],
        "notes": {},
        "procedures": {"results": [proc("D0120", True, "0%", "Twice Per Calendar Year")] + procs},
    }


def grid(build, payload):
    return {(g["code"], g["column"]): g["value"] for g in build(copy.deepcopy(payload), "In")["grid"]}


CELLS = ("percentage", "frequency", "ageLimit", "history", "covered")

print("── 1. D9947 FLAGGED msgCode M → NC / 0 (Star, appt 572925, 12/24) ──")
NC0 = ["0", "NC", None, None, None]          # percentage, frequency, ageLimit, history, covered
g = grid(star, export([proc("D9947", True, "40%", msg="M")]))
check("covered 40% (would be 60% / No Frequency) → 0, NC, rest blank",
      [g.get(("D9947", c)) for c in CELLS], NC0)
g = grid(star, export([proc("D9947", True, "30%", msg="M")]))
check("covered 30% (12/23 report: would be 70%) → 0, NC, not blank",
      [g.get(("D9947", c)) for c in CELLS], NC0)
g = grid(star, export([proc("D9947", False, msg="M")]))
check("Not Covered and flagged → 0, NC", [g.get(("D9947", c)) for c in CELLS], NC0)
g = grid(star, export([proc("D9947", True, "40%")]))
check("not flagged: filled as before (60%)", g.get(("D9947", "percentage")), "60%")
g = grid(star, export([proc("D9947", True, "40%", msg="M"), proc("D2740", True, "50%", "Once Per 60 Consecutive Months")]))
check("other codes untouched (D2740 50%)", g.get(("D2740", "percentage")), "50%")

print("── 2. FLUORIDE / SEALANT AGE: STATED, ELSE 99 (Star and Jefferson) ──")
NOT_COVERED = [proc("D1206", False), proc("D1208", False), proc("D1351", False)]
COVERED = [proc("D1206", True, "0%", "Once Per Calendar Year"), proc("D1208", True, "0%", "Once Per Calendar Year"),
           proc("D1351", True, "0%", "Once Per 36 Consecutive Months")]
AGES = (("D1206", "ageLimit"), ("D1208", "ageLimit"), ("D1351", "ageLimit"))
# "Exclude after age N" → N + 1 on Star Cigna only (user 12/24): fluoride
# D1206 / D1208 18 → 19, sealant D1351 13 → 14 (Prod appt 547573). Jefferson
# Cigna keeps the stated age: fluoride 18, sealant 13.
STATED = {"Star": ["19", "19", "14"], "Jefferson": ["18", "18", "13"]}
for client, build in (("Star", star), ("Jefferson", jefferson)):
    for lookup, procs in (("lookup Not Covered", NOT_COVERED), ("lookup covered", COVERED)):
        g = grid(build, export(procs))
        check(f"{client}, {lookup}: 'Exclude after age 18 / 13' → {' / '.join(STATED[client])}",
              [g.get(k) for k in AGES], STATED[client])
        g = grid(build, export(procs, fluoride_age=None))
        check(f"{client}, {lookup}: no fluoride age → 99, sealant's {STATED[client][2]}",
              [g.get(k) for k in AGES], ["99", "99", STATED[client][2]])
        g = grid(build, export(procs, fluoride_age=None, sealant_age=None))
        check(f"{client}, {lookup}: no ages at all → 99",
              [g.get(k) for k in AGES], ["99", "99", "99"])

from sabrina.star_dental.prefill import _age_limit as star_age   # noqa: E402
check("Star sealant (next_age): 'Exclude after age 13' → 14, 'after age 15' → 16 (appt 547573)",
      [star_age("Exclude after age 13", next_age=True), star_age("exclude after age 15", next_age=True)],
      ["14", "16"])
check("Star, without next_age (not Cigna's D1206 / D1208 / D1351): 'Exclude after age 18' stays 18",
      [star_age("Exclude after age 18"), star_age("Exclude after age 13")], ["18", "13"])
check("Star sealant: plain numbers and other wordings unchanged ('up to age 19' 19, '14' 14, '0-18' 18)",
      [star_age(v, next_age=True) for v in ("Covered up to age 19", "14", "0-18")], ["19", "14", "18"])
_k = export([proc("D1206", True, "0%", "Once Per Calendar Year"), proc("D1208", True, "0%", "Once Per Calendar Year"),
             proc("D1351", True, "0%", "Once Per 36 Consecutive Months")], sealant_age="Exclude after age 15")
check("Star, fluoride 'after age 18' + sealant 'after age 15' → 19 / 19 / 16",
      [grid(star, _k).get(k) for k in AGES], ["19", "19", "16"])
check("Jefferson, the same export → 18 / 18 / 15 (stated, unchanged)",
      [grid(jefferson, _k).get(k) for k in AGES], ["18", "18", "15"])
from sabrina.star_dental.prefill import _form_value as star_form_value   # noqa: E402
check("Star: N + 1 only with carrier cigna (another carrier's 'Exclude after age 18' stays 18)",
      [star_form_value("d1208__age", "age", "age", "Exclude after age 18", None, c)
       for c in ("cigna", "metlife", None)], ["19", "18", "18"])

print("── 3. ORTHO AGE A NUMBER, ORTHO COVERED → SUBSCRIBER BLANK, NOT 0 (appt 441252) ──")
ORTHO = [proc("D8080", True, "50%"), proc("D8090", True, "50%")]
ROWS = (("DependentAgeLimit?", "ageLimit"), ("SubscriberAgeLimit?", "ageLimit"))
for client, build in (("Star", star), ("Jefferson", jefferson)):
    _p = export(ORTHO)
    _p["age_limits"][0]["age"] = "19"
    g = grid(build, _p)
    check(f"{client}: ortho age 19 → Dependent 19, Subscriber blank", [g.get(k) for k in ROWS], ["19", None])
    g = grid(build, export(ORTHO))
    check(f"{client}: ortho age None → Dependent 99, Subscriber 99 (never NAL)", [g.get(k) for k in ROWS], ["99", "99"])
check("Star: Is D8090 … covered? blank, ortho age 19 or None (BPO 12/24, appt 457849)",
      [grid(star, dict(export(ORTHO), age_limits=[{"network": "TOTAL", "network_id": "P0010",
                                                    "type": "Ortho Age Limitation **", "age": a}]))
       .get(("D8090", "covered")) for a in ("19", "None")], [None, None])

print("── 4. JEFFERSON SPECIALITIES FROM THEIR CODES (appt 433150, UAT and Prod) ──")


def questions(build, payload):
    return {q["question"]: q["value"] for q in build(copy.deepcopy(payload), "In")["questions"]}


BASE = [proc("D2160", True, "20%"), proc("D2740", True, "50%"),
        proc("D3310", True, "20%"), proc("D4260", True, "20%"), proc("D7140", True, "20%"),
        proc("D4381", True, "20%"), proc("D8040", True, "50%"), proc("D8080", True, "50%"),
        proc("D8090", True, "50%")]
SPECIALTY_QS = ("IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?",
                "IsOralSurgeryaCoveredBenefit?", "IfYesCoveredasMajor?", "AdultOrthoCoverage")
# BPO 12/24 (appt 457849: "How come values are updated for these fields? Is
# there a requirement provided? or else leave them blank"): these questions
# and Yes/No cells, filled from their codes 12/23, are blank again.
q4 = questions(jefferson, export(BASE))
check("12/24: Endo / Perio / Oral Surgery covered, If Yes Covered as Major?, Adult Ortho → blank",
      [q4.get(n) for n in SPECIALTY_QS], [None] * 5)
g4 = grid(jefferson, export(BASE))
check("12/24: D8040 / D8080 / D8090 / D4910 Yes/No and the Subscriber row's Yes/No blank",
      [g4.get((c, "covered")) for c in ("D8040", "D8080", "D8090", "D4910", "SubscriberAgeLimit?")], [None] * 5)
check("D4381's History on the Arestin row: NH", g4.get(("IsArestinCoveredSameDayasSRPs?", "history")), "NH")
_nc = [p for p in BASE if p["procedure_code"] not in ("D3310", "D8090")] + [proc("D3310", False), proc("D8090", False)]
q_nc = questions(jefferson, export(_nc))
check("endo / D8090 Not Covered → still blank, not No",
      [q_nc.get("IsEndodonticTreatmentaCoveredBenefit?"), q_nc.get("AdultOrthoCoverage")], [None, None])
check("Is Orthodontics a Covered Benefit? still answered (not in the 12/24 list)",
      q4.get("IsOrthodonticsaCoveredBenefit?"), "Yes")
check("Medical EOB required? still blank (Cigna doesn't state it)", q4.get("MedicalEOBrequired?"), None)

import json as _json
_text = open(os.path.join(os.path.dirname(HERE), "Extension", "client_codes.js"), encoding="utf-8").read()
_jeff = next(c for c in _json.loads(_text[_text.index("freeze(") + 7:_text.rindex(");")]) if c["id"] == 11)
check("extension scrapes D6190, D7310, D8220, D8680 for Jefferson (form rows with no code before)",
      {"D6190", "D7310", "D8220", "D8680"} <= set(_jeff["codes"]), True)

print("── 5. JEFFERSON CIGNA: IS THIS FOR BRUXISM ONLY? EMPTIED ON THE FORM (UAT and Prod) ──")
for label, procs in (("D9944 covered", BASE + [proc("D9944", True, "50%")]),
                     ("D9944 Not Covered", BASE + [proc("D9944", False)]), ("no D9944", BASE)):
    _out = jefferson(export(procs), "In")
    _clear = {c["question"]: c for c in _out.get("clear", []) if c.get("question")}
    _b = _clear.get("IsthisforBruxismOnly?") or {}
    check(f"{label}: Bruxism Only in `clear` (value '', clear True), with its form label",
          [_b.get("value"), _b.get("clear"), "Is this for Bruxism Only?" in (_b.get("form_labels") or [])],
          ["", True, True])
    check(f"{label}: never also sent as a question with a value",
          [q["question"] for q in _out["questions"] if q["question"] == "IsthisforBruxismOnly?"], [])
check("Star Cigna: nothing to clear (Jefferson only)", star(export(BASE), "In").get("clear", []), [])

print("── 6. D8090 AGE BLANK ON EVERY FORM, EVERY APPOINTMENT (user 12/23) ──")
import importlib                                     # noqa: E402
from sabrina import always_blank                     # noqa: E402
CLIENTS = ("star_dental", "jefferson", "affinity", "chord", "dentologie", "eastern", "marquee",
           "park_dental", "pearl_street", "riccobene", "smile_partners", "willis")
for age in ("None", "19"):
    _p = export(BASE)
    _p["age_limits"][0]["age"] = age
    for client in CLIENTS:
        _out = always_blank.apply(importlib.import_module(f"sabrina.{client}.prefill")
                                  .build_prefill(copy.deepcopy(_p), "In"))
        _d = {g["column"]: g["value"] for g in _out["grid"] if g["code"] == "D8090"}
        _c = [c for c in _out["clear"] if c.get("code") == "D8090" and c.get("column") == "ageLimit"]
        check(f"ortho age {age}, {client}: no D8090 Age sent, and it is emptied on the form",
              ["ageLimit" in _d, len(_c), _c[0]["value"] if _c else None, _c[0].get("clear") if _c else None],
              [False, 1, "", True])
_j = always_blank.apply(jefferson(export(BASE), "In"))
check("Jefferson: D8090's % still sent (50%), its Yes/No blank (12/24)",
      [next((g["value"] for g in _j["grid"] if (g["code"], g["column"]) == ("D8090", c)), None)
       for c in ("percentage", "covered")], ["50%", None])
check("Jefferson: Bruxism Only still in `clear` beside D8090 Age",
      [("D8090", "ageLimit") in {(c.get("code"), c.get("column")) for c in _j["clear"]},
       [c.get("question") for c in _j["clear"]].count("IsthisforBruxismOnly?")], [True, 1])
print("── 7. JEFFERSON SPECIALITY ROWS: %, FREQUENCY, HISTORY FOR EVERY CODE; YES/NO BLANK (433150, 457849) ──")
from sabrina.jefferson.prefill import SPECIALTY_CODES   # noqa: E402
_spec_procs = [proc("D2160", True, "20%"), proc("D2740", True, "50%")]
for _tab, _codes in SPECIALTY_CODES.items():
    for _code in _codes:
        _spec_procs.append(proc(_code, _code != "D3320", "50%" if _tab == "ORTHODONTICS" else "20%"))
_g7 = grid(jefferson, export(_spec_procs))
for _tab in ("ENDODONTICS", "PERIODONTICS", "ORAL SURGERY"):
    _codes = [c for c in SPECIALTY_CODES[_tab] if c != "D3320"]
    # D7960's Percentage: always blank on Jefferson Cigna (user 12/24).
    check(f"{_tab}: every covered code → 80%, No Frequency, NH; Yes/No blank (12/24)",
          {c: [_g7.get((c, k)) for k in ("percentage", "frequency", "history", "covered")] for c in _codes},
          {c: [None if c == "D7960" else "80%", "No Frequency", "NH", None] for c in _codes})
check("D3320 Not Covered → 0, NC, NH; Yes/No blank", [_g7.get(("D3320", k)) for k in ("percentage", "frequency", "history", "covered")],
      ["0", "NC", "NH", None])
_once = [p for p in _spec_procs if p["procedure_code"] != "D7140"] + [proc("D7140", True, "20%", "Once Per 60 Consecutive Months")]
_once[-1]["history_date"] = "03/04/2026"
_once[-1]["api_details"]["history_dates"] = ["03/04/2026"]
_g7b = grid(jefferson, export(_once))
check("D7140 with a frequency and a service date → 1X60Months, its date",
      [_g7b.get(("D7140", "frequency")), _g7b.get(("D7140", "history")) not in (None, "NH")], ["1X60Months", True])
check("ORTHODONTICS: % on every code (D8040, D8080, D8090, D8220, D8680), Yes/No blank (12/24)",
      {c: [_g7.get((c, "percentage")), _g7.get((c, "covered"))] for c in SPECIALTY_CODES["ORTHODONTICS"]},
      {c: ["50%", None] for c in SPECIALTY_CODES["ORTHODONTICS"]})
check("ORTHODONTICS: no Frequency / History sent (the rows have none), D8090 Age blank",
      [k for k in _g7 if k[0] in SPECIALTY_CODES["ORTHODONTICS"] and k[1] in ("frequency", "history")]
      + [k for k in always_blank.apply({"grid": [{"code": c, "column": col, "value": v} for (c, col), v in _g7.items()]})["grid"]
         if (k["code"], k["column"]) == ("D8090", "ageLimit")], [])

print("── 8. YEARLY MAX 99999 WHEN NOT AVAILABLE; PREP / SEAT BLANK WHEN MAJOR NOT COVERED (appt 441252) ──")
PREP_QS = ("Aremajorpaidatpreporseatdate?", "AreMajorServicesPaidonPrep?", "-or-Seat?")


def yearly_and_prep(build, payload):
    out = build(copy.deepcopy(payload), "In")
    ym = next((f["value"] for f in out["fields"] if f["name"] == "insuranceDetails.yearlyMaxAmount"), None)
    return ym, {q["question"]: q["value"] for q in out["questions"] if q["question"] in PREP_QS}


_crown = [proc("D2160", True, "20%"), proc("D2740", True, "50%", "Once Per 60 Consecutive Months")]
for client, build in (("Star", star), ("Jefferson", jefferson)):
    _no_key = export(_crown)
    del _no_key["financials"]["maximum_records"]
    _none = export(_crown)
    _none.pop("financials")
    _empty = export(_crown)
    _empty["financials"]["maximum_records"] = []
    _unl = export(_crown)
    _unl["financials"]["maximum_records"][0]["amount"] = "Unlimited"
    check(f"{client}: Yearly Max 99999 when not available (no records, no financials, empty) or Unlimited",
          [yearly_and_prep(build, p)[0] for p in (_no_key, _none, _empty, _unl)], ["99999"] * 4)
    check(f"{client}: a stated Yearly Max is kept ($2,000)", yearly_and_prep(build, export(_crown))[0], "2000")
    _nc = export([proc("D2160", True, "20%"), proc("D2740", False)])
    check(f"{client}: D2740 Not Covered → prep / seat blank", yearly_and_prep(build, _nc)[1], {})
    _cls = export([proc("D2160", True, "20%")])
    _cls["coinsurance"] = [{"category": "Major Restorative", "class_code": "3", "patient_pays": "100%",
                            "network": "TOTAL", "network_id": "P0010"}]
    check(f"{client}: D2740 not looked up, Major class not covered (member 100%) → prep / seat blank",
          yearly_and_prep(build, _cls)[1], {})
    _cls[  "coinsurance"][0]["patient_pays"] = "50%"
    check(f"{client}: D2740 not looked up, Major class covered (member 50%) → prep / seat answered",
          bool(yearly_and_prep(build, _cls)[1]), True)
    check(f"{client}: D2740 covered → prep / seat answered", bool(yearly_and_prep(build, export(_crown))[1]), True)
_main = open(os.path.join(os.path.dirname(HERE), "main.py"), encoding="utf-8").read()
check("main.py builds every prefill through always_blank (the helper, called by both endpoints)",
      [_main.count("prefill.build_prefill("), _main.count("always_blank.apply("),
       _main.count(" = _build_prefill(prefill,") + _main.count("return _build_prefill(prefill,")], [1, 1, 2])

print("── 9. JEFFERSON: SPECIALITY / ORTHO YES-NO ALWAYS BLANK, EVERY CARRIER, EVERY PATIENT (user 12/24) ──")
from sabrina.jefferson.prefill import ALWAYS_BLANK_QUESTIONS, ALWAYS_BLANK_CELLS, _always_blank   # noqa: E402
WANT_Q = {"IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?", "IfYesCoveredasMajor?",
          "D4266bedoneonthesamedayasextractions", "IsOralSurgeryaCoveredBenefit?",
          "AreBonegraftcoveredonteeth1,16,17,32(D7953)", "AdultOrthoCoverage"}
WANT_C = {(c, "covered") for c in ("D4266", "D7953", "D8040", "D8080", "D8090")}
check("the list: the 7 questions and the 5 rows' Yes/No of the 12/24 report",
      [set(ALWAYS_BLANK_QUESTIONS) == WANT_Q, set(ALWAYS_BLANK_CELLS) == WANT_C], [True, True])
for label, procs in (("all covered", BASE + [proc(c, True, "80%") for c in
                                             ("D3310", "D4260", "D4266", "D7140", "D7953", "D8040", "D8080", "D8090")]),
                     ("all Not Covered", BASE + [proc(c, False) for c in
                                                 ("D3310", "D4260", "D4266", "D7140", "D7953", "D8040", "D8080",
                                                  "D8090")]),
                     ("none looked up", BASE)):
    _out = jefferson(export(procs), "In")
    _qs = {q["question"] for q in _out["questions"]}
    _cells = {(g["code"], g["column"]) for g in _out["grid"]}
    check(f"{label}: none of them sent with a Yes / No", [sorted(_qs & WANT_Q), sorted(_cells & WANT_C)], [[], []])
    _cl = _out.get("clear", [])
    check(f"{label}: all of them in `clear` (the panel empties a value already on the form)",
          [WANT_Q <= {c.get("question") for c in _cl}, WANT_C <= {(c.get("code"), c.get("column")) for c in _cl},
           all(c["value"] == "" and c["clear"] is True and c.get("form_labels") for c in _cl)], [True, True, True])
    check(f"{label}: Bruxism Only still cleared once", [c.get("question") for c in _cl].count("IsthisforBruxismOnly?"), 1)
_cov = jefferson(export(BASE + [proc("D8090", True, "50%"), proc("D7140", True, "80%")]), "In")
_pg = {(g["code"], g["column"]): g["value"] for g in _cov["grid"]}
check("the codes' % still filled (D8090, D7140); Is Orthodontics a Covered Benefit? still answered",
      [bool(_pg.get(("D8090", "percentage"))), bool(_pg.get(("D7140", "percentage"))),
       any(q["question"] == "IsOrthodonticsaCoveredBenefit?" for q in _cov["questions"])], [True, True, True])
# Any carrier's answer is dropped (Delta MO / Toolkit / MetLife Adult Ortho, If Yes Covered as Major?).
_g, _q, _dropped, _c = _always_blank(
    [{"code": "D8080", "column": "covered", "value": "Yes"}, {"code": "D8080", "column": "percentage", "value": "50%"},
     {"code": "D4910", "column": "covered", "value": "Yes"}],
    [{"question": "AdultOrthoCoverage", "value": "No"}, {"question": "IfYesCoveredasMajor?", "value": "Yes"},
     {"question": "IsOrthodonticsaCoveredBenefit?", "value": "Yes"},
     {"question": "D4267bedoneonthesamedayasextractions", "value": "No"}])
check("_always_blank: drops only the listed ones (D8080 %, D4910 Yes/No, Is Orthodontics, D4267 kept)",
      [[(x["code"], x["column"]) for x in _g], [x["question"] for x in _q], len(_dropped), len(_c)],
      [[("D8080", "percentage"), ("D4910", "covered")],
       ["IsOrthodonticsaCoveredBenefit?", "D4267bedoneonthesamedayasextractions"], 3, 12])

print("── 10. JEFFERSON CIGNA: D7960 PERCENTAGE ALWAYS BLANK, EVERY PATIENT (user 12/24) ──")
for label, procs in (("D7960 covered 80%", BASE + [proc("D7960", True, "20%")]),
                     ("D7960 Not Covered", BASE + [proc("D7960", False)]), ("no D7960", BASE)):
    _out = jefferson(export(procs), "In")
    _d = {g["column"]: g["value"] for g in _out["grid"] if g["code"] == "D7960"}
    check(f"{label}: no D7960 Percentage sent", _d.get("percentage"), None)
    _c = [c for c in _out.get("clear", []) if (c.get("code"), c.get("column")) == ("D7960", "percentage")]
    check(f"{label}: D7960 Percentage in `clear` once (emptied on the form), with its row labels",
          [len(_c), bool(_c and _c[0]["value"] == "" and _c[0]["clear"] and _c[0].get("form_labels"))], [1, True])
# (D7960's Frequency is not touched here; on master since c933bb2 it reads blank, see section 7.)
check("Star Cigna: D7960 untouched (Jefferson Cigna only)",
      [c for c in star(export(BASE), "In").get("clear", []) if c.get("code") == "D7960"], [])

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
