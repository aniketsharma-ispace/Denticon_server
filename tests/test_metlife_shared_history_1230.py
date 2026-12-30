"""MetLife history sharing follows explicit plan relationships for each client."""

import copy
import os
import sys
from importlib import import_module

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

CLIENTS = (
    "jefferson", "riccobene", "eastern", "pearl_street", "marquee", "willis",
    "affinity", "chord", "park_dental", "dentologie", "henritze", "beacon", "plum",
)
FAILED = []


def check(label, got, want):
    if got != want:
        FAILED.append(label)
        print(f"  [FAIL] {label}\n      got: {got!r}\n      want: {want!r}")
    else:
        print(f"  [ok] {label}")


def proc(code, date="—", frequency="2 TIMES IN 1 CALENDAR YEAR", footnote=""):
    return {
        "procedure_code": code,
        "description": code,
        "frequency_limit": frequency,
        "benefit_level": "80%",
        "deductible": "NO",
        "age_limit": "0-99",
        "late_date_of_service": date,
        "footnote": footnote,
    }


def raw_export(procedures, provisions=()):
    return {
        "metlife_data": {"provisions": list(provisions)},
        "benefit_coverage": {"procedures": copy.deepcopy(procedures)},
    }


def procedures_after(client, export):
    reader = import_module(f"sabrina.{client}.carriers.metlife.prefill")
    result = reader.prefill_export(copy.deepcopy(export))
    return {p["procedure_code"]: p for p in result["benefit_coverage"]["procedures"]}


def combined_limit(limit):
    return {
        "rule": "Cleanings and Periodontal Maintenance",
        "value": "This plan combines the frequency limitation for cleanings and periodontal "
                 f"maintenance visits. The combined limit is {limit}",
    }


for client in CLIENTS:
    codes = [proc("D1110", "09/25/2026"), proc("D4910")]
    positive = procedures_after(client, raw_export(codes, [combined_limit(4)]))
    zero = procedures_after(client, raw_export(codes, [combined_limit(0)]))
    missing = procedures_after(client, raw_export(codes))
    check(f"{client}: positive cleaning/perio combined limit shares D1110 history",
          positive["D4910"]["late_date_of_service"], "09/25/2026")
    check(f"{client}: zero cleaning/perio combined limit keeps D4910 history separate",
          zero["D4910"]["late_date_of_service"], "—")
    check(f"{client}: missing combined limit does not assume sharing",
          missing["D4910"]["late_date_of_service"], "—")

    exams = [
        proc("D0140", footnote="Limited oral exams share frequency with comprehensive oral exams."),
        proc("D0150", "06/26/2026"),
    ]
    shared_exams = procedures_after(client, raw_export(exams))
    check(f"{client}: explicit limited/comprehensive exam sharing pools history",
          shared_exams["D0140"]["late_date_of_service"], "06/26/2026")

    explicit_group = [
        proc("D0210", footnote="D0210 and D0330 share frequency."),
        proc("D0330", "03/20/2026"),
    ]
    shared_group = procedures_after(client, raw_export(explicit_group))
    check(f"{client}: other explicit code groups share history",
          shared_group["D0210"]["late_date_of_service"], "03/20/2026")

    separate_group = [
        proc("D0210", footnote="D0210 and D0330 do not share frequency."),
        proc("D0330", "03/20/2026"),
    ]
    separate = procedures_after(client, raw_export(separate_group))
    check(f"{client}: explicit non-sharing keeps code histories separate",
          separate["D0210"]["late_date_of_service"], "—")

    same_limit_only = [
        proc("D0210", frequency="1 TIME IN 60 MONTHS"),
        proc("D0330", "03/20/2026", frequency="1 TIME IN 60 MONTHS"),
    ]
    unchanged = procedures_after(client, raw_export(same_limit_only))
    check(f"{client}: equal limits alone do not merge history",
          unchanged["D0210"]["late_date_of_service"], "—")

print()
print("all passed" if not FAILED else f"{len(FAILED)} failed")
sys.exit(1 if FAILED else 0)
