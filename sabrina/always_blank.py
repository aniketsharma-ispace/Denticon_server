"""
Cells left blank on every client's Fill Form, whatever the carrier, the
network or the appointment.

  * D8090 · Age ("Is D8090 Comprehensive orthodontic treatment of the adult
    dentition a covered benefit?"): user 12/23, "for all appts, leave it
    blank". Jefferson sent 99 there (covered, no age stated: 99), and a 99
    already on a form stayed, since the panel never overwrites a value it
    didn't write.

apply(result) drops the cell from the prefill's grid and lists it under
`clear`, so the panel also empties a value the form already holds (as for
Jefferson Cigna's Is this for Bruxism Only?).
"""

ALWAYS_BLANK_CELLS = {
    ("D8090", "ageLimit"): "Is D8090 Comprehensive orthodontic treatment of the adult dentition a covered benefit? · Age",
}
_DEFAULT_LABELS = ["Is D8090*", "*D8090", "D8090*", "*8090"]


def apply(result: dict) -> dict:
    """The prefill without the always-blank cells, which go to `clear`."""
    grid = result.get("grid") or []
    clear = list(result.get("clear") or [])
    for (code, column), label in ALWAYS_BLANK_CELLS.items():
        same_row = [g for g in grid if g.get("code") == code]
        dropped = [g for g in same_row if g.get("column") == column]
        grid = [g for g in grid if not (g.get("code") == code and g.get("column") == column)]
        # The row's own labels / aliases when the client sends any (its form names it so).
        row = (dropped or same_row or [{}])[0]
        item = {"code": code, "column": column, "value": "", "clear": True, "level": "plan",
                "label": label, "source": "always blank (user 12/23, every client)",
                "form_labels": row.get("form_labels") or list(_DEFAULT_LABELS)}
        if row.get("aliases"):
            item["aliases"] = row["aliases"]
        clear.append(item)
    result["grid"] = grid
    result["clear"] = clear
    return result
