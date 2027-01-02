import json
from pathlib import Path

import pytest
from langgraph.graph import END

from tally.workflow import build_graph, route_after_match


@pytest.fixture(autouse=True)
def fake_investigator(monkeypatch):
    monkeypatch.setattr("tally.workflow.investigate", lambda case: "fake answer")
def run_case(case_id: str) -> dict:
    text = Path(f"data/cases/{case_id}.json").read_text(encoding="utf-8")
    return build_graph().invoke({"case": json.loads(text)})


def test_workflow_finds_quantity_problem():
    result = run_case("TAL_006")
    assert result["problems"][0]["type"] == "quantity_mismatch"


def test_workflow_gives_no_warnings_for_known_products():
    assert run_case("TAL_006")["warnings"] == []

def test_problem_goes_to_investigator():
    assert run_case("TAL_006")["explanation"] == "fake answer"


def test_warning_alone_goes_to_investigator():
    state = {"problems": [], "warnings": ["check this"]}
    assert route_after_match(state) == "investigate"


def test_clean_invoice_skips_investigator():
    assert route_after_match({"problems": [], "warnings": []}) == END