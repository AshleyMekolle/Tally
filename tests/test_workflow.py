import json
from pathlib import Path

import pytest
from langgraph.graph import END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from tally.workflow import build_graph, route_after_match
from tally.models import Case


@pytest.fixture(autouse=True)
def fake_investigator(monkeypatch):
    monkeypatch.setattr("tally.workflow.investigate", lambda case: "fake answer")

CONFIG = {"configurable": {"thread_id": "test"}}


def run_case(case_id: str, graph=None) -> dict:
    graph = graph or build_graph(InMemorySaver())
    text = Path(f"data/cases/{case_id}.json").read_text(encoding="utf-8")
    return graph.invoke({"case": json.loads(text)}, CONFIG)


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

def test_workflow_pauses_for_human():
    result = run_case("TAL_006")
    assert "__interrupt__" in result
    assert result["decision"] == ""


def test_workflow_resumes_with_decision():
    graph = build_graph(InMemorySaver())
    run_case("TAL_006", graph)
    result = graph.invoke(Command(resume="reject"), CONFIG)
    assert result["decision"] == "reject"

def decide(answer: str) -> dict:
    graph = build_graph(InMemorySaver())
    run_case("TAL_006", graph)
    return graph.invoke(Command(resume=answer), CONFIG)


def test_reject_drafts_email_with_exact_amount():
    result = decide("reject")
    assert result["case"]["invoice"]["invoice_number"] in result["email"]
    assert "100,000" in result["email"]


def test_approve_writes_no_email():
    assert decide("approve")["email"] == ""

def test_new_run_clears_old_email():
    graph = build_graph(InMemorySaver())
    run_case("TAL_006", graph)
    graph.invoke(Command(resume="reject"), CONFIG)
    run_case("TAL_006", graph)
    result = graph.invoke(Command(resume="approve"), CONFIG)
    assert result["email"] == ""


def test_workflow_reads_invoice_from_pdf(monkeypatch):
    text = Path("data/cases/TAL_006.json").read_text(encoding="utf-8")
    invoice = Case.model_validate_json(text).invoice
    monkeypatch.setattr("tally.workflow.extract_invoice", lambda text: invoice)

    case = json.loads(text)
    case.pop("invoice")
    graph = build_graph(InMemorySaver())
    result = graph.invoke(
        {"case": case, "pdf_path": "data/pdfs/TAL_006.pdf"}, CONFIG
    )
    assert result["problems"][0]["type"] == "quantity_mismatch"