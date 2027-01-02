"""Tests for the API. They use fakes, so they need no Groq and no database."""

import json
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from langgraph.checkpoint.memory import InMemorySaver

from tally.api import app
from tally.models import Invoice
from tally.usage import LimitReached
from tally.workflow import build_graph

SECRET = "gsk_secret_key"


def load_json(case_id: str) -> dict:
    return json.loads(Path(f"data/cases/{case_id}.json").read_text(encoding="utf-8"))


@pytest.fixture
def client(monkeypatch):
    """An API with an empty memory and a fake AI.

    TestClient is used without "with", so the real database start-up never runs.
    """
    app.state.graph = build_graph(InMemorySaver())
    monkeypatch.setattr("tally.workflow.investigate", lambda case: "fake answer")
    use_invoice(monkeypatch, "TAL_006")
    app.state.pool = None
    monkeypatch.setattr("tally.api.take_check", lambda pool, visitor_id: None)
    return TestClient(app)


def use_invoice(monkeypatch, case_id: str) -> None:
    """Make the fake extractor "read" the invoice of this case."""
    invoice = Invoice.model_validate(load_json(case_id)["invoice"])
    monkeypatch.setattr("tally.workflow.extract_invoice", lambda text: invoice)


def break_step(monkeypatch, name: str) -> None:
    def fail(*args):
        raise RuntimeError(f"Groq said no to {SECRET}")

    monkeypatch.setattr(f"tally.workflow.{name}", fail)


def start(client, case_id="TAL_006"):
    return client.post(f"/api/invoices/{case_id}/start")


def decide(client, decision, case_id="TAL_006"):
    return client.post(
        f"/api/invoices/{case_id}/decision", json={"decision": decision}
    )


def get(client, case_id="TAL_006") -> dict:
    return client.get(f"/api/invoices/{case_id}").json()


# ---------- List ----------


def test_list_shows_seven_unprocessed_cases(client):
    rows = client.get("/api/invoices").json()
    assert [row["case_id"] for row in rows] == [f"TAL_00{n}" for n in range(1, 8)]
    for row in rows:
        assert row["status"] == "not_started"
        assert row["supplier_name"] is None
        assert row["total"] is None
        assert row["problems"] == []


def test_list_shows_facts_after_processing(client):
    start(client)
    row = client.get("/api/invoices").json()[5]
    assert row == {
        "case_id": "TAL_006",
        "status": "waiting",
        "supplier_name": "Musanze Grains",
        "invoice_number": "INV-500",
        "total": "1000000",
        "currency": "RWF",
        "problems": [{"type": "quantity_mismatch", "amount_at_risk": "100000"}],
        "warnings": [],
    }


# ---------- Detail ----------


def test_unprocessed_detail_hides_the_answers(client):
    response = client.get("/api/invoices/TAL_006")
    data = response.json()
    assert data["invoice"] is None
    assert data["problems"] == []
    assert data["purchase_orders"][0]["po_number"] == "PO-105"
    assert data["deliveries"][0]["items"][0]["quantity"] == 90
    assert "expected_exceptions" not in response.text
    assert "INV-500" not in response.text


def test_past_invoices_are_returned(client):
    assert get(client, "TAL_005")["past_invoices"][0]["invoice_number"] == "INV-881"


def test_processed_detail_never_returns_expected_exceptions(client):
    assert "expected_exceptions" not in start(client).text


# ---------- PDF ----------


def test_pdf_is_returned(client):
    response = client.get("/api/invoices/TAL_006/pdf")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content == Path("data/pdfs/TAL_006.pdf").read_bytes()


def test_missing_pdf_gives_404(client, monkeypatch, tmp_path):
    monkeypatch.setattr("tally.api.PDFS_DIR", tmp_path)
    assert client.get("/api/invoices/TAL_006/pdf").status_code == 404


# ---------- Start ----------


def test_start_pauses_for_a_human(client):
    response = start(client)
    data = response.json()
    assert response.status_code == 200
    assert data["status"] == "waiting"
    assert data["invoice"]["invoice_number"] == "INV-500"
    assert data["explanation"] == "fake answer"


def test_start_gives_the_workflow_no_invoice(client, monkeypatch):
    """The invoice must come from the PDF, not from the JSON answer."""
    invoice = Invoice.model_validate(load_json("TAL_006")["invoice"])
    invoice.invoice_number = "FROM-PDF"
    texts = []

    def fake_extract(text):
        texts.append(text)
        return invoice

    monkeypatch.setattr("tally.workflow.extract_invoice", fake_extract)
    assert start(client).json()["invoice"]["invoice_number"] == "FROM-PDF"
    assert "INV-500" in texts[0]


def test_invoice_without_problems_is_clean(client, monkeypatch):
    use_invoice(monkeypatch, "TAL_003")
    assert start(client, "TAL_003").json()["status"] == "clean"
    assert start(client, "TAL_003").status_code == 409
    assert decide(client, "approve", "TAL_003").status_code == 409


def test_cannot_start_a_waiting_invoice(client):
    start(client)
    assert start(client).status_code == 409


def test_cannot_start_a_decided_invoice(client):
    start(client)
    decide(client, "approve")
    assert start(client).status_code == 409
    assert get(client)["status"] == "approved"


def test_second_request_is_blocked_while_running(client, monkeypatch):
    invoice = Invoice.model_validate(load_json("TAL_006")["invoice"])
    seen = {}

    def slow_extract(text):
        # We are in the middle of the first start here.
        seen["status"] = get(client)["status"]
        seen["start"] = start(client).status_code
        seen["decision"] = decide(client, "approve").status_code
        return invoice

    monkeypatch.setattr("tally.workflow.extract_invoice", slow_extract)
    client.get("/api/invoices")  # Like the real inbox, get the cookie first.
    assert start(client).json()["status"] == "waiting"
    assert seen == {"status": "running", "start": 409, "decision": 409}


# ---------- Decision ----------


def test_approve(client):
    start(client)
    data = decide(client, "approve").json()
    assert data["status"] == "approved"
    assert data["decision"] == "approve"
    assert data["email"] == ""


def test_reject_returns_an_email_draft(client):
    start(client)
    data = decide(client, "reject").json()
    assert data["status"] == "rejected"
    assert "INV-500" in data["email"]
    assert "100,000" in data["email"]


def test_cannot_decide_before_start(client):
    assert decide(client, "approve").status_code == 409


def test_cannot_decide_twice(client):
    start(client)
    decide(client, "approve")
    assert decide(client, "reject").status_code == 409
    assert get(client)["status"] == "approved"


@pytest.mark.parametrize(
    "body", [{}, {"decision": "maybe"}, {"decision": "approve", "extra": 1}]
)
def test_bad_decision_is_refused(client, body):
    start(client)
    response = client.post("/api/invoices/TAL_006/decision", json=body)
    assert response.status_code == 422
    assert get(client)["status"] == "waiting"


# ---------- Errors ----------


@pytest.mark.parametrize("case_id", ["TAL_999", "tal_006", "..%2Fholdout%2Fx"])
@pytest.mark.parametrize(
    "method, ending",
    [("GET", ""), ("GET", "/pdf"), ("POST", "/start"), ("POST", "/decision")],
)
def test_unknown_case_gives_404(client, case_id, method, ending):
    body = {"decision": "approve"} if ending == "/decision" else None
    url = f"/api/invoices/{case_id}{ending}"
    assert client.request(method, url, json=body).status_code == 404


def test_groq_failure_is_friendly_and_can_be_retried(client, monkeypatch):
    break_step(monkeypatch, "extract_invoice")
    response = start(client)
    assert response.status_code == 502
    assert "try again" in response.json()["detail"]
    assert SECRET not in response.text
    assert "Traceback" not in response.text

    failed = client.get("/api/invoices/TAL_006")
    assert failed.json()["status"] == "failed"
    assert SECRET not in failed.text

    use_invoice(monkeypatch, "TAL_006")
    assert start(client).json()["status"] == "waiting"


def test_retry_does_not_read_the_pdf_again(client, monkeypatch):
    break_step(monkeypatch, "investigate")
    assert start(client).status_code == 502
    assert get(client)["problems"][0]["type"] == "quantity_mismatch"

    # Reading the PDF would now fail, so this only works if that step is skipped.
    break_step(monkeypatch, "extract_invoice")
    monkeypatch.setattr("tally.workflow.investigate", lambda case: "second try")
    assert start(client).json()["explanation"] == "second try"


def test_database_failure_is_friendly(client, monkeypatch):
    def fail(config):
        raise psycopg.OperationalError(f"no connection to {SECRET}")

    monkeypatch.setattr(app.state.graph, "get_state", fail)
    response = client.get("/api/invoices")
    assert response.status_code == 503
    assert SECRET not in response.text


# ---------- Visitors ----------


def test_visitors_have_their_own_cases(client):
    other = TestClient(app)
    start(client)
    decide(client, "approve")
    assert get(client)["status"] == "approved"
    assert get(other)["status"] == "not_started"

    start(other)
    assert decide(other, "reject").json()["status"] == "rejected"
    assert get(client)["status"] == "approved"


def test_visitor_cookie_is_private_and_kept(client):
    response = client.get("/api/invoices")
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert response.headers["cache-control"] == "private, no-store"
    assert "set-cookie" not in client.get("/api/invoices").headers


def test_invalid_visitor_cookie_is_replaced(client):
    response = client.get("/api/invoices", headers={"cookie": "tally_visitor=TAL"})
    assert "tally_visitor=" in response.headers["set-cookie"]


# ---------- Daily limit ----------


def test_limit_stops_the_check_before_the_ai(client, monkeypatch):
    def no_checks_left(pool, visitor_id):
        raise LimitReached

    monkeypatch.setattr("tally.api.take_check", no_checks_left)
    break_step(monkeypatch, "extract_invoice")  # Calling the AI would give a 502.
    response = start(client)
    assert response.status_code == 429
    assert "come back tomorrow" in response.json()["detail"]
    assert get(client)["status"] == "not_started"


def test_only_real_checks_are_counted(client, monkeypatch):
    visitors = []
    monkeypatch.setattr(
        "tally.api.take_check", lambda pool, visitor_id: visitors.append(visitor_id)
    )
    break_step(monkeypatch, "extract_invoice")
    start(client)  # Counted: it failed, but it may have used Groq.
    use_invoice(monkeypatch, "TAL_006")
    start(client)  # Counted: the retry.
    start(client)  # Not counted: it is already waiting.
    decide(client, "approve")  # Not counted: a decision uses no AI.
    assert visitors == [client.cookies["tally_visitor"]] * 2
