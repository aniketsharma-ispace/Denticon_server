"""Delta Dental NJ-specific fields for Sabrina's Fill Form."""

import re


_RELATIONS = (
    (r"\b(?:self|subscriber|employee|member|insured)\b", "Self"),
    (r"\b(?:spouse|husband|wife|domestic\s+partner)\b", "Spouse"),
    (r"\b(?:child|children|son|daughter|dependent|student)\b", "Dependent"),
)


def _relation_to_insured(value: object) -> str | None:
    text = str(value or "").strip()
    return next(
        (option for pattern, option in _RELATIONS if re.search(pattern, text, re.IGNORECASE)),
        None,
    )


def form_only(view: dict, values: dict) -> list[dict]:
    """Fill Relation to Insured only when the NJ portal explicitly states it."""
    patient_info = (values.get("_raw") or {}).get("patient_info") or {}
    relation = _relation_to_insured(patient_info.get("relationship"))
    if not relation:
        return []
    return [{
        "name": "demographic.relationToInsured",
        "value": relation,
        "level": "appointment",
        "source": "patient_info.relationship",
        "label": "Relation to Insured",
    }]
