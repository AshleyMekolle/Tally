import json
from pathlib import Path

from tally.workflow import build_graph


def run_case(case_id: str) -> dict:
    text = Path(f"data/cases/{case_id}.json").read_text(encoding="utf-8")
    return build_graph().invoke({"case": json.loads(text)})


def test_workflow_finds_quantity_problem():
    result = run_case("TAL_006")
    assert result["problems"][0]["type"] == "quantity_mismatch"


def test_workflow_gives_no_warnings_for_known_products():
    assert run_case("TAL_006")["warnings"] == []