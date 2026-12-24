"""
Beacon Dental (Sabrina ClientID 15) — fields read for delta_dental_nj.

Generated 12/23/2026 from:
  * the "Beacon Dental" tab of the All Clients Excel, the live form (Mad's
    console list of 12/23) and Beacon's own breakdown, an Excel worksheet (Mad's
    sample of 12/23): which codes, and which columns each has. The tab's D4263
    and D4266 are on neither the form nor the worksheet, so they are left out;
    D9612 and D7922 are on both but not in the tab;
  * the top section of Henritze's copy of Smile's 10-carrier layer, read as that
    copy reads this carrier.
_SPEC is what the worksheet prints, so what the audit compares (read by
sheet/excel.py). _FORM_SPEC is read for the Fill Form only. Each row reads only
its own code.
Every confirmative (C) question stays blank but Missing Tooth (Mad 12/21).
"""

from __future__ import annotations


_SPEC: list[dict] = [
    {"key": "patient_name", "label": "Patient's Name", "kind": "name", "section": "Patient / Subscriber", "portal": "patient_name"},
    {"key": "patient_dob", "label": "DOB", "kind": "date", "section": "Patient / Subscriber", "portal": "patient_dob", "after": "Patient Name"},
    {"key": "member_id", "label": "ID or SS #", "kind": "id", "section": "Patient / Subscriber", "portal": "member_id", "aliases": ["Member ID", "Member Id #", "Subscriber ID", "Member/Subscriber ID"]},
    {"key": "subscriber_name", "label": "Subscriber's Name", "kind": "name", "section": "Patient / Subscriber", "portal": "subscriber_name"},
    {"key": "subscriber_dob", "label": "Subscriber DOB", "kind": "date", "section": "Patient / Subscriber", "portal": "subscriber_dob", "after": "Subscriber Name"},
    {"key": "ins_name", "label": "INS CO", "kind": "carrier", "section": "Insurance", "portal": "ins_name", "aliases": ["Insurance Carrier", "Carrier Name"]},
    {"key": "group_number", "label": "Group #", "kind": "id", "section": "Insurance", "portal": "group_number", "aliases": ["Group #", "Group No", "Group Num"]},
    {"key": "ins_address", "label": "Claim Address", "kind": "address", "section": "Insurance", "portal": "ins_address", "aliases": ["Carrier Address", "Claims Address"]},
    {"key": "payor_id", "label": "Payor ID", "kind": "id", "section": "Insurance", "portal": "payor_id", "aliases": ["Payer ID", "Payor Id", "Payer Id"]},
    {"key": "in_network", "label": "In network?", "after": "Payor ID", "line_start": True, "kind": "network", "section": "Insurance", "portal": "_in_network", "aliases": ["In-Network", "In Network?", "IN OR OON", "Participating"]},
    {"key": "eff_date", "label": "Effective Date", "kind": "date", "section": "Insurance", "portal": "eff_date", "aliases": ["Patient Effective Date", "Eff Date", "Effective Date"]},
    {"key": "plan_year_start", "label": "Benefit Year", "kind": "month", "section": "Insurance", "portal": "plan_year_start", "aliases": ["Starting Month of Plan", "Plan Year Start"]},
    {"key": "yearly_max", "label": "BENEFIT MAX", "kind": "money", "section": "Maximums & Deductibles", "portal": "yearly_max", "aliases": ["Annual Maximum", "Yearly Max", "Yearly Maximum"]},
    {"key": "yearly_max_paid", "label": "BENEFIT MAX - Used", "kind": "money", "section": "Maximums & Deductibles", "portal": "_yearly_max_paid", "after": "Yearly Maximum", "aliases": ["Paid to Date", "Used to Date", "Amount Used"]},
    {"key": "indiv_ded", "label": "Individual Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded", "aliases": ["Individual Deductible"]},
    {"key": "indiv_ded_paid", "label": "Individual Deductible - Met", "kind": "money", "section": "Maximums & Deductibles", "portal": "indiv_ded_paid", "after": "Individual Deductible", "aliases": ["Paid to Date", "Deductible Met"]},
    {"key": "family_ded", "label": "Family Deductible", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded", "aliases": ["Family Deductible($)"]},
    {"key": "family_ded_paid", "label": "Family Deductible - Met", "kind": "money", "section": "Maximums & Deductibles", "portal": "family_ded_paid", "after": "Family Deductible", "aliases": ["Paid to Date($)", "Deductible Met"]},
    {"key": "waiting_period", "label": "Is there a Waiting Period or Pre-Existing Clause?", "kind": "yesno", "section": "Plan Provisions", "portal": "waiting_period", "aliases": ["Waiting Period", "Is there a Waiting Period?"]},
    {"key": "ortho_max", "label": "Ortho Max", "kind": "money", "section": "Orthodontics", "portal": "_ortho_max", "aliases": ["Ortho Lifetime Maximum $", "Ortho Maximum"]},
    {"key": "ortho_max_paid", "label": "Ortho Max - Met", "after": "Ortho Lifetime Maximum $", "kind": "money", "section": "Orthodontics", "portal": "_ortho_used", "aliases": ["Ortho Used", "Orthodontics Used Amount"]},
    {"key": "missing_tooth", "label": "Missing Tooth (If yes, explain)", "kind": "yesno", "section": "Clauses", "portal": "_missing_tooth", "aliases": ["Does_Missing_Tooth_Clause_Apply", "Does Missing tooth Clause apply?", "Missing Tooth Clause"]},
    {"key": "d0140", "label": "D0140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0140")},
    {"key": "d0330", "label": "D0330", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0330")},
    {"key": "d0367", "label": "D0367", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0367")},
    {"key": "d0380", "label": "D0380", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D0380")},
    {"key": "d9222", "label": "D9222", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9222")},
    {"key": "d9223", "label": "D9223", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9223")},
    {"key": "d7251", "label": "D7251", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7251")},
    {"key": "d7140", "label": "D7140", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7140")},
    {"key": "d7210", "label": "D7210", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7210")},
    {"key": "d7220", "label": "D7220", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7220")},
    {"key": "d7230", "label": "D7230", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7230")},
    {"key": "d7240", "label": "D7240", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7240")},
    {"key": "d7241", "label": "D7241", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7241")},
    {"key": "d7953", "label": "D7953", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7953")},
    {"key": "d6104", "label": "D6104", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6104")},
    {"key": "d7510", "label": "D7510", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7510")},
    {"key": "d7310", "label": "D7310", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7310")},
    {"key": "d7921", "label": "D7921", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7921")},
    {"key": "d6010", "label": "D6010", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D6010")},
    {"key": "d7250", "label": "D7250", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7250")},
    {"key": "d7280", "label": "D7280", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7280")},
    {"key": "d7283", "label": "D7283", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7283")},
    {"key": "d7952", "label": "D7952", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7952")},
    {"key": "d7956", "label": "D7956", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7956")},
    {"key": "d9612", "label": "D9612", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D9612")},
    {"key": "d7922", "label": "D7922", "kind": "pct", "section": "Coverage by CDT Code", "portal": ("code", "D7922")},
]


_BENEFIT_ASPECTS = (
    ("freq", "Frequency", "frequency", "frequency_limit"),
    ("age",  "Age Limit", "agelimit",  "age_limit"),
    ("hist", "History",   "history",   "late_date_of_service"),
)

_ASPECT_SECTION = "Coverage by CDT Code"

# Which codes carry each column: on the worksheet a
# Frequency column on the treatment rows, and CNS / PANO Limit and Last CNS /
# PAN for D0140 / D0330; that of D0367 and D0380 is typed over
# their Procedure cell. No row has an Age Limit.
_FREQUENCY_CODES = {"D0140", "D0330", "D0367", "D0380", "D9222", "D9223", "D7251", "D7140", "D7210", "D7220", "D7230", "D7240", "D7241", "D7953", "D6104", "D7510", "D7310", "D7921", "D6010", "D7250", "D7280", "D7283", "D7952", "D7956", "D9612", "D7922"}

_AGE_LIMIT_CODES: set[str] = set()

_HISTORY_CODES = {"D0140", "D0330"}


def _aspect_applies(aspect: str, code: str) -> bool:
    if aspect == "age":
        return code in _AGE_LIMIT_CODES
    if aspect == "hist":
        return code in _HISTORY_CODES
    return code in _FREQUENCY_CODES


def _build_aspect_spec() -> list[dict]:
    out = []
    for field in _SPEC:
        if field["section"] != "Coverage by CDT Code":
            continue
        src = field.get("portal")
        if not (isinstance(src, tuple) and src and src[0] == "code"):
            continue
        codes = src[1:]
        primary = codes[0].upper()
        for suffix, title, kind, portal_field in _BENEFIT_ASPECTS:
            if not _aspect_applies(suffix, primary):
                continue
            source = ("codefield", portal_field) + codes
            label = f'{field["label"]} · {title}'
            out.append({
                "key":     f'{field["key"]}__{suffix}',
                "label":   label,
                "kind":    kind,
                "section": _ASPECT_SECTION,
                "portal":  source,
                "derived": True,
                "row_key": field["key"],
                "aspect":  suffix,
                "group":   field["key"],
                "group_label": field["label"],
            })
    return out


_SPEC += _build_aspect_spec()


# Read for the Fill Form only: the worksheet doesn't print these.
_FORM_SPEC: list[dict] = [
    {"key": "relation_to_subscriber", "label": "Relation to Subscriber", "kind": "text", "section": "Patient / Subscriber", "portal": "relationship"},
    {"key": "group_name", "label": "Group Name", "kind": "text", "section": "Insurance", "portal": "group_name", "aliases": ["Employer Group", "Employer Name"]},
    {"key": "eligibility_term_date", "label": "Eligibility Term Date", "kind": "date", "section": "Insurance", "portal": "term_date", "aliases": ["Patient Term Date"]},
    {"key": "eligibility_notes", "label": "Eligibility Notes", "kind": "text", "section": "Insurance", "portal": "elig_notes", "omit_from_audit": True},
    {"key": "plan_category", "label": "PPO / Indemnity / HMO Plan?", "kind": "text", "section": "Insurance", "portal": "plan_type", "omit_from_audit": True},
    {"key": "applies_to", "label": "Applies To", "kind": "text", "section": "Insurance", "portal": "applies_to", "omit_from_audit": True},
    {"key": "ded_prev", "label": "Deductible Applies to Preventative", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_prev", "aliases": ["Deductible Applies to Preventive"]},
    {"key": "ded_diag", "label": "Deductible Applies to Diagnostic", "kind": "yesno", "section": "Maximums & Deductibles", "portal": "_ded_diag"},
    {"key": "cob", "label": "Coordination of Benefits", "kind": "cob", "section": "Plan Provisions", "portal": "_cob", "aliases": ["Coordination of Benefits"]},
    {"key": "ortho_ded_paid", "label": "Paid to Date", "after": "Ortho Deductible Amount", "kind": "money", "section": "Orthodontics", "portal": "_ortho_ded_met", "aliases": ["Ortho Deductible Met", "Orthodontics Deductible Met Amount"]},
]


CORE_FIELD_KEYS = tuple(f["key"] for f in _SPEC if not f.get("derived"))


def core_fields(fields: dict) -> dict:
    """Only the values read from a label of their own."""
    return {k: v for k, v in (fields or {}).items() if k in set(CORE_FIELD_KEYS)}


# Fields that drive a claim's financial outcome, surfaced first in the UI.
_CRITICAL_KEYS = {
    "member_id", "group_number", "payor_id", "patient_dob", "subscriber_dob",
    "yearly_max", "yearly_max_paid", "indiv_ded", "indiv_ded_paid",
    "family_ded", "ortho_max", "ortho_max_paid", "in_network", "eff_date",
    "d0140", "d7140", "d6010",
}
