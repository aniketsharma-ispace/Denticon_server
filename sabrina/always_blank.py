"""
Cells left blank on every client's Fill Form, whatever the client, the
network or the appointment.

  * D8090 · Age ("Is D8090 Comprehensive orthodontic treatment of the adult
    dentition a covered benefit?"): user 12/23, "for all appts, leave it
    blank". Jefferson sent 99 there (covered, no age stated: 99), and a 99
    already on a form stayed, since the panel never overwrites a value it
    didn't write.

  * Delta Dental INS only: Frequency of D1206, D1208, D1351, D1510 and D1516.
    User 12/24: the website shows no frequency for them. Not sent, but not
    listed under `clear`: a frequency the form already holds stays. A Not
    Covered code keeps NC, which is not a frequency read off the website.

apply(result) drops the D8090 cell from the prefill's grid and lists it under
`clear`, so the panel also empties a value the form already holds (as for
Jefferson Cigna's Is this for Bruxism Only?).
"""

# DD INS is the `delta_dental` carrier folder; DD MO, NJ, RI and the Toolkit
# have their own.
_DD_INS_NO_FREQUENCY = {"D1206", "D1208", "D1351", "D1510", "D1516"}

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
    if result.get("carrier") == "delta_dental":
        grid = [g for g in grid if not (g.get("code") in _DD_INS_NO_FREQUENCY and g.get("column") == "frequency"
                                        and g.get("value") != "NC")]
    result["grid"] = grid
    result["clear"] = clear
    return result
