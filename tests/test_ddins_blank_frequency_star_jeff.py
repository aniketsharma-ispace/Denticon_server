import importlib


def _proc(code):
    return {
        "code": code,
        "benefit_level": "80%",
        "deductible": "Does not apply",
        "applies_to_deductible": "No",
        "applies_to_maximum": "Yes",
        "rows": [{
            "description": code,
            "limitation": "For this program, this procedure has no frequency limitation",
            "service_date": "None",
            "age_limits": "None",
            "pre_approval": "None",
        }],
    }


def _export(codes):
    return {
        "source": "delta_dental",
        "timestamp": "2026-12-24T10:00:00",
        "primary_patient": {
            "name": "Test Patient",
            "plan": "Delta Dental PPO",
            "static_fields": {},
        },
        "tabs": {
            "benefits_search_selected": "ppo",
            "benefits_search": [_proc(code) for code in codes],
        },
        "eligibility": {},
    }


def test_star_dd_ins_target_frequencies_left_blank_and_other_fields_filled():
    codes = ["D1351", "D1510", "D1516", "D1206", "D1208"]
    build = importlib.import_module("sabrina.star_dental.prefill").build_prefill
    grid = build(_export(codes), "In")["grid"]
    cells = {(item["code"], item["column"]): item.get("value") for item in grid}

    for code in ("D1351", "D1516", "D1206", "D1208"):
        assert (code, "frequency") not in cells
        assert cells[(code, "percentage")] == "80%"


def test_jefferson_dd_ins_target_frequencies_left_blank_and_other_fields_filled():
    codes = ["D1351", "D1510", "D1516", "D1206", "D1208"]
    build = importlib.import_module("sabrina.jefferson.prefill").build_prefill
    grid = build(_export(codes), "In")["grid"]
    cells = {(item["code"], item["column"]): item.get("value") for item in grid}

    for code in ("D1351", "D1510", "D1526", "D1206", "D1208"):
        assert (code, "frequency") not in cells
        assert cells[(code, "percentage")] == "80%"
