"""
DD Toolkit, every client's Fill Form: Age Limit 99 (the form's "no age limit")
where the website says a sealant or a space maintainer has no age limit.

"Sealants are payable for first and second permanent molars with no age
limitation", "Space maintainers are payable with no age or time limitations":
the age readers look for a number, so these cells were left blank (reviews
12/23, D1351 and D1510; user: apply to all clients).

Each client's carriers/delta_toolkit/prefill.py calls cells() with the age
cells its own form has. A stated age is kept, Not Covered is left to the
client's own rule, and a limitation that says nothing about age stays blank.
Fill Form only; the audit is unchanged.
"""

import re

_SERVICE = {"D1351": r"\bsealants?\b", "D1510": r"\bspace\s+maintainers?\b", "D1516": r"\bspace\s+maintainers?\b"}
# "no age limitation(s)", "no age or time limitations", "no age, frequency, or time limitations"
_NO_AGE = r"[^.;]*\bno\s+age\b[^.;]*\blimit"


def cells(raw: dict, values: dict, rows: dict) -> list[dict]:
    """
    form_only items for `rows`: {CDT code: the form's age rows for it}, e.g.
    {"D1351": ("D1351",)}; Chord's form asks the sealant age on two rows.
    """
    results = ((raw.get("coverages") or {}).get("procedure_code_search") or {}).get("results") or []
    by_code = {r.get("procedureCode"): r for r in results if isinstance(r, dict)}
    out = []
    for code, form_rows in rows.items():
        result, key = by_code.get(code) or {}, code.lower()
        stated = [str(s) for name in ("applicable_limitations", "limitations") for s in result.get(name) or []]
        if not any(re.search(_SERVICE[code] + _NO_AGE, s, re.IGNORECASE) for s in stated):
            continue
        pct = str(values.get(key) or result.get("percentCovered") or "").strip()
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*%?", pct)
        if not m or float(m.group(1)) <= 0 or str(values.get(f"{key}__age") or "").strip():
            continue
        out += [{"code": row, "column": "ageLimit", "value": "99", "level": "plan",
                 "source": f"{key}__age (no age limitation stated)", "label": f"{code} · Age Limit"}
                for row in form_rows]
    return out
