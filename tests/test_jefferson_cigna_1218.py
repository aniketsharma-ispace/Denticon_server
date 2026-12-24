"""
Jefferson's Fill Form on Cigna, 12/18: Star's Cigna BPO fixes (UAT 506642,
Prod 567542) on the rows Jefferson's form has, and Jefferson's own BPO list
of Yes/No questions left blank. Synthetic exports only.
"""

import os
import sys
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
warnings.filterwarnings("ignore")

from sabrina.jefferson.prefill import build_prefill  # noqa: E402

FAILED = []


def check(label, got, want):
    ok = got == want
    print(f"  [{'ok' if ok else 'FAIL'}] {label}" + ("" if ok else f"\n      got:  {got!r}\n      want: {want!r}"))
    if not ok:
        FAILED.append(label)


_src = open(os.path.join(HERE, "test_sabrina.py"), encoding="utf-8").read()
_ns = {}
exec(_src[_src.index("def _cigna_proc"):_src.index("_CG = _cigna_payload()")], _ns)
proc = _ns["_cigna_proc"]


def payload(age="None", d9944=True, pre="$200", family=None, d2391_alt=None, d2740=True):
    p = _ns["_cigna_payload"]()
    p["procedures"]["results"] += [proc("D0274", True, "0%", "Once Per 12 Consecutive Months"),
                                   proc("D4355", True, "20%", "Once Per Life time")]
    if d9944 is not None:
        p["procedures"]["results"].append(proc("D9944", d9944, "50%" if d9944 else ""))
    if d2391_alt is not None:
        r = proc("D2391", True, "20%", "Once Per 24 Consecutive Months")
        if d2391_alt:
            r["alternate_benefit"] = True
            r["benefit_status"] = "Covered - Alternate benefit may apply"
        p["procedures"]["results"].append(r)
    p["procedures"]["results"].append(proc("D2740", d2740, "50%" if d2740 else "",
                                           "Once Per 60 Consecutive Months" if d2740 else ""))
    for code in ("D0140", "D0351", "D4381", "D4910", "D8040", "D8080", "D8090", "D3310", "D4266", "D7140",
                 "D6104", "D7953", "D5211", "D5110"):
        p["procedures"]["results"].append(proc(code, True, "20%", "Once Per 12 Consecutive Months"))
    p["age_limits"] = [] if age is None else [{"network": "TOTAL", "type": "Ortho Age Limitation **", "age": age}]
    if pre:
        p["notes"]["predetermination_amount"] = pre
    if family:
        p["financials"]["maximum_records"].append(
            {"desc": "Family Calendar Year Maximum", "amount": family[0], "met": family[1], "covers": "FAM",
             "networkId": "P0010", "networkName": "TOTAL", "classCode": "1,2,3", "classDesc": ""})
    return p


def read(p):
    r = build_prefill(p, "In")
    fields = {f["name"]: f.get("value") for f in r["fields"]}
    questions = {q["question"]: q.get("value") for q in r.get("questions", [])}
    grid = {(g["code"], g["column"]): g.get("value") for g in r["grid"]}
    return fields, questions, grid


print("Frequencies stay in months")
f, q, g = read(payload())
check("D0274 1X12Months", g.get(("D0274", "frequency")), "1X12Months")
check("D4355 Once Per Life time -> 1XLifetime", g.get(("D4355", "frequency")), "1XLifetime")

print("Pre-authorize over, family max")
check("Pre-Authorize Over 200", f.get("insuranceDetails.preAuthRequiredAmount"), "200")
check("Family Max 0", f.get("insuranceDetails.familyMaxAmount"), "0")
check("Family Max Used 0", f.get("benefitsInfo.familyMaxUsed"), "0")
f, q, g = read(payload(pre="", family=("$6,000.00", "$450.00")))
check("Family Max from FAM", f.get("insuranceDetails.familyMaxAmount"), "6000")
check("Family Max Used from FAM", f.get("benefitsInfo.familyMaxUsed"), "450")
check("no predetermination: blank", f.get("insuranceDetails.preAuthRequiredAmount"), None)

print("Ortho age rows")
# "19": Subscriber blank, not 0, since this plan covers ortho (D8080 / D8090; BPO 12/22).
# The Subscriber row's Yes/No (Adult Ortho Coverage) is blank since BPO 12/24.
for age, want in (("None", ("99", "99", None)), ("NAL", ("99", "99", None)), ("19", ("19", None, None)),
                  (None, (None, None, None))):
    f, q, g = read(payload(age=age))
    got = (g.get(("DependentAgeLimit?", "ageLimit")), g.get(("SubscriberAgeLimit?", "ageLimit")),
           g.get(("SubscriberAgeLimit?", "covered")))
    check(f"ortho age {age!r}: Dependent / Subscriber / Subscriber Yes-No", got, want)

print("Jefferson BPO 12/18: left blank")
f, q, g = read(payload())
for name in ("DoesitshareFreqwithRoutineExams?", "Pre-MolarsCovered?", "IsArestinCoveredSameDayasD4910?",
             "IsArestinCoveredSameDayasSRPs?", "IsD9310CoveredtheSameDayAsOtherService",
             "IsD2740(AllCeramic/PorcelainCrown)DowngradedToD2791(BaseMetalCrown)orsimilar?",
             "Ceramic/PorcelainCrownsCovered?", "Ceramic/PorcelainCrownsdowngraded?",
             "DoPartialDenturessharefrequencywithDentures?", "D4910_Shared_Freq_Prophy",
             "AreCompositeFillingsCoveredonPosteriorTeeth?"):  # no D2391 looked up
    check(f"{name} blank", name in q, False)
for cell in (("D0351", "percentage"),):
    check(f"{cell} blank", cell in g, False)
# Filled 12/23 (appt 433150), blank again since BPO 12/24 (appt 457849: no requirement).
check("12/24: Endo / Perio / Oral Surgery covered, Adult Ortho Coverage blank",
      [q.get(n) for n in ("IsEndodonticTreatmentaCoveredBenefit?", "IsPeriodonticTreatmentaCoveredBenefit?",
                          "IsOralSurgeryaCoveredBenefit?", "AdultOrthoCoverage")], [None, None, None, None])
check("12/24: D8040 / D8080 / D8090 Yes/No blank",
      [g.get((c, "covered")) for c in ("D8040", "D8080", "D8090")], [None, None, None])
check("IND DIAGNOSTIC? No (Diagnostic not under the deductible)", f.get("insuranceDetails.individualDeductibleAppliesDiag"), "No")
check("D4910 % still filled", g.get(("D4910", "percentage")), "80%")
# D4910's Yes/No: filled 12/22, blank since BPO 12/24. Bruxism Only: blank since 12/23.
check("D4910 covered blank (BPO 12/24)", g.get(("D4910", "covered")), None)
check("Is this for Bruxism Only? blank (user 12/23)", q.get("IsthisforBruxismOnly?"), None)
check("Prep still answered when D2740 covered", q.get("AreMajorServicesPaidonPrep?") is not None, True)
f, q, g = read(payload(d2740=False))
check("D2740 NC: Prep blank", "AreMajorServicesPaidonPrep?" in q, False)
check("D2740 NC: Seat blank", "-or-Seat?" in q, False)

print("Posterior composites from D2391")
f, q, g = read(payload(d2391_alt=True))
check("alt: Covered on Posterior Teeth? No", q.get("AreCompositeFillingsCoveredonPosteriorTeeth?"), "No")
check("alt: Bicuspids Yes", q.get("Composite/WhitefillingsdowngradedtoAmalgamonBicuspids"), "Yes")
check("alt: Molars Yes", q.get("Composite/WhitefillingsdowngradedtoAmalgamonMolars"), "Yes")
f, q, g = read(payload(d2391_alt=False))
check("no alt: Covered on Posterior Teeth? Yes", q.get("AreCompositeFillingsCoveredonPosteriorTeeth?"), "Yes")
check("no alt: Bicuspids No", q.get("Composite/WhitefillingsdowngradedtoAmalgamonBicuspids"), "No")
check("no alt: Molars No", q.get("Composite/WhitefillingsdowngradedtoAmalgamonMolars"), "No")

print("Missing Tooth and Ortho Maximum Covered (12/18 fill)")
p = payload()
p["notes"]["missing_tooth"] = "Applies"
p["financials"]["maximum_records"].append(
    {"desc": "Individual Lifetime Maximum", "amount": "$1,500.00", "met": "$0.00", "covers": "IND",
     "networkId": "P0010", "networkName": "TOTAL", "classCode": "4", "classDesc": "Orthodontics",
     "planPeriodCode": "LFT"})
f, q, g = read(p)
check("Missing Tooth Yes by its input name", f.get("insuranceDetails.missingTooth"), "Yes")
check("Ortho Maximum Covered Lifetime (by name, 12/22)", f.get("benefitsInfo.orthoMaximumCovered"),
      "Lifetime")

print("Age Limit: D1354 / D4341 / D4921 / D2991 / D6010 (user 12/18)")
p = _ns["_cigna_payload"]()
r1354 = proc("D1354", True, "0%", "Twice Per 12 Consecutive Months")
r1354["age_limitation"] = "Exclude after age 18"
p["procedures"]["results"] += [r1354, proc("D4341", True, "20%", "Not Applicable"),
                               proc("D4921", False, "", "No benefits for this service"),
                               proc("D2991", True, "20%", "Once Per 36 Consecutive Months"),
                               dict(proc("D6010", False), benefit_status="Benefit lookup failed")]
f, q, g = read(p)
check("D1354 covered, age stated: 18", g.get(("D1354", "ageLimit")), "18")
check("D4341 covered, no age: 99", g.get(("D4341", "ageLimit")), "99")
check("D2991 covered, no age: 99", g.get(("D2991", "ageLimit")), "99")
check("D4921 Not Covered: blank", ("D4921", "ageLimit") in g, False)
check("D6010 failed lookup: blank", ("D6010", "ageLimit") in g, False)

print("Out-of-Network: D1351 / D1206 / D1208 % from D0120 (user 12/18, as Star)")
p = _ns["_cigna_payload"]()
p["procedures"]["results"] = [r for r in p["procedures"]["results"]
                              if r.get("procedure_code") not in ("D0120", "D1351", "D1206", "D1208")]
p["procedures"]["results"] += [proc("D0120", True, "20%", "Twice Per Calendar Year"),
                               proc("D1351", False, "", "No benefits for this service"),
                               proc("D1206", False, "", "No benefits for this service"),
                               proc("D1208", False, "", "No benefits for this service")]
p["coinsurance"] = [{"category": "Diagnostic and Preventive", "class_code": "1", "network": "OONET",
                     "network_id": "OONET", "patient_pays": "0%"}]
f, q, g = read(p)
check("D1351 / D1206 / D1208 % = D0120's (80%), not blank",
      [g.get((c, "percentage")) for c in ("D0120", "D1351", "D1206", "D1208")], ["80%"] * 4)

print("\nFAILED: " + ", ".join(FAILED) if FAILED else "\nall passed")
sys.exit(1 if FAILED else 0)
