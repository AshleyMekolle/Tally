"""The web API for Tally. Run it with: uvicorn tally.api:app"""

import json
import logging
import os
import re
import secrets
from contextlib import asynccontextmanager, contextmanager
from enum import StrEnum
from pathlib import Path
from threading import Lock
from typing import Literal

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, ConfigDict

from tally.models import Delivery, ExpectedException, Invoice, PurchaseOrder
from tally.usage import LimitReached, create_usage_table, take_check
from tally.workflow import build_graph

ROOT = Path(__file__).resolve().parents[2]
CASES_DIR = ROOT / "data" / "cases"
PDFS_DIR = ROOT / "data" / "pdfs"

VISITOR_COOKIE = "tally_visitor"
THIRTY_DAYS = 60 * 60 * 24 * 30

logger = logging.getLogger("uvicorn.error")


# ---------- What the API sends and receives ----------


class Status(StrEnum):
    NOT_STARTED = "not_started"
    RUNNING = "running"
    WAITING = "waiting"
    CLEAN = "clean"
    APPROVED = "approved"
    REJECTED = "rejected"
    FAILED = "failed"


class InvoiceSummary(BaseModel):
    """One row of the inbox."""

    case_id: str
    status: Status
    supplier_name: str | None = None
    invoice_number: str | None = None
    total: str | None = None
    currency: str | None = None
    problems: list[ExpectedException] = []
    warnings: list[str] = []


class InvoiceDetail(BaseModel):
    """Everything the review screen needs."""

    case_id: str
    status: Status
    invoice: Invoice | None
    problems: list[ExpectedException]
    warnings: list[str]
    explanation: str
    purchase_orders: list[PurchaseOrder]
    deliveries: list[Delivery]
    past_invoices: list[Invoice]
    decision: str
    email: str


class DecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]


# ---------- Start-up ----------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Open the database when the server starts and close it when it stops."""
    load_dotenv(ROOT / ".env")
    with ConnectionPool(
        os.environ["DATABASE_URL"],
        min_size=1,
        max_size=5,
        # Hosted databases close quiet connections, so test each one before use.
        check=ConnectionPool.check_connection,
        # PostgresSaver needs autocommit (so setup() really saves its tables)
        # and dict_row (because it reads columns by name).
        kwargs={"autocommit": True, "row_factory": dict_row, "prepare_threshold": 0},
    ) as pool:
        pool.wait(timeout=10)
        checkpointer = PostgresSaver(pool)
        checkpointer.setup()
        create_usage_table(pool)
        app.state.pool = pool
        app.state.graph = build_graph(checkpointer)
        yield


app = FastAPI(title="Tally", lifespan=lifespan)


@app.middleware("http")
async def remember_visitor(request: Request, call_next):
    """Give each browser a secret random ID, so it only sees its own progress."""
    visitor_id = request.cookies.get(VISITOR_COOKIE, "")
    is_new = not re.fullmatch(r"[0-9a-f]{32}", visitor_id)
    if is_new:
        visitor_id = secrets.token_hex(16)
    request.state.visitor_id = visitor_id

    response = await call_next(request)
    # Answers are personal, so nothing between us and the browser may store them.
    response.headers["Cache-Control"] = "private, no-store"
    if is_new:
        response.set_cookie(
            VISITOR_COOKIE,
            visitor_id,
            max_age=THIRTY_DAYS,
            httponly=True,  # JavaScript can't read it.
            samesite="lax",  # Other websites can't use it to send a decision.
            secure="RENDER" in os.environ,  # HTTPS only when hosted on Render.
        )
    return response


@app.exception_handler(psycopg.Error)
def database_error(request: Request, error: psycopg.Error) -> JSONResponse:
    """Hide database details from the browser. They only go to the server log."""
    logger.error("Database error", exc_info=error)
    return JSONResponse(
        status_code=503,
        content={"detail": "Tally can't reach its database. Please try again soon."},
    )


# ---------- Helpers ----------

# Threads being worked on right now. This lives in memory, so run one server process.
running: set[str] = set()
running_lock = Lock()


@contextmanager
def claim(thread_id: str):
    """Let only one request at a time work on a visitor's case."""
    with running_lock:
        if thread_id in running:
            raise HTTPException(409, "Tally is already working on this invoice.")
        running.add(thread_id)
    try:
        yield
    finally:
        with running_lock:
            running.discard(thread_id)


def list_case_ids() -> list[str]:
    return sorted(path.stem for path in CASES_DIR.glob("*.json"))


def check_case_id(case_id: str) -> None:
    """Only accept IDs from the inbox, so nobody can ask for another file."""
    if case_id not in list_case_ids():
        raise HTTPException(404, "Invoice not found.")


def load_case(case_id: str) -> dict:
    """Load a case without its invoice, so Tally has to read the PDF."""
    path = CASES_DIR / f"{case_id}.json"
    case = json.loads(path.read_text(encoding="utf-8"))
    case.pop("invoice")
    return case


def get_thread_id(request: Request, case_id: str) -> str:
    """Name the saved state after the visitor and the case, to keep them apart."""
    return f"{request.state.visitor_id}_{case_id}"


def get_snapshot(thread_id: str):
    return app.state.graph.get_state({"configurable": {"thread_id": thread_id}})


def get_saved_status(snapshot) -> Status:
    """Work out the status from the state LangGraph saved."""
    if snapshot.created_at is None:
        return Status.NOT_STARTED
    if snapshot.interrupts:
        return Status.WAITING
    if snapshot.next:  # There are steps left, but it is not waiting for a human.
        return Status.FAILED
    if snapshot.values.get("decision") == "approve":
        return Status.APPROVED
    if snapshot.values.get("decision") == "reject":
        return Status.REJECTED
    return Status.CLEAN


def read_detail(thread_id: str, case_id: str) -> InvoiceDetail:
    """Build the full answer for one invoice from its saved state."""
    is_running = thread_id in running
    snapshot = get_snapshot(thread_id)
    values = snapshot.values
    case = values.get("case") or load_case(case_id)

    return InvoiceDetail(
        case_id=case_id,
        status=Status.RUNNING if is_running else get_saved_status(snapshot),
        invoice=case.get("invoice"),
        problems=values.get("problems", []),
        warnings=values.get("warnings", []),
        explanation=values.get("explanation", ""),
        purchase_orders=case.get("purchase_orders", []),
        deliveries=case.get("deliveries", []),
        past_invoices=case.get("past_invoices", []),
        decision=values.get("decision", ""),
        email=values.get("email", ""),
    )


def run_graph(thread_id: str, graph_input) -> None:
    """Run the workflow and turn any failure into a friendly message."""
    try:
        config = {"configurable": {"thread_id": thread_id}}
        app.state.graph.invoke(graph_input, config)
    except psycopg.Error:
        raise  # Handled by database_error above.
    except Exception:
        logger.exception("The workflow failed")
        raise HTTPException(
            502,
            "Tally could not finish this invoice. The AI service may be busy "
            "or over its free limit. Please wait a little and try again.",
        ) from None


# ---------- Endpoints ----------


@app.get("/api/invoices")
def list_invoices(request: Request) -> list[InvoiceSummary]:
    summaries = []
    for case_id in list_case_ids():
        detail = read_detail(get_thread_id(request, case_id), case_id)
        summary = InvoiceSummary(
            case_id=case_id,
            status=detail.status,
            problems=detail.problems,
            warnings=detail.warnings,
        )
        if detail.invoice:
            summary.supplier_name = detail.invoice.supplier_name
            summary.invoice_number = detail.invoice.invoice_number
            summary.total = str(detail.invoice.total)
            summary.currency = detail.invoice.currency
        summaries.append(summary)
    return summaries


@app.get("/api/invoices/{case_id}")
def get_invoice(request: Request, case_id: str) -> InvoiceDetail:
    check_case_id(case_id)
    return read_detail(get_thread_id(request, case_id), case_id)


@app.get("/api/invoices/{case_id}/pdf")
def get_pdf(case_id: str) -> FileResponse:
    check_case_id(case_id)
    path = PDFS_DIR / f"{case_id}.pdf"
    if not path.is_file():
        raise HTTPException(404, "The PDF for this invoice is missing.")
    return FileResponse(path, media_type="application/pdf")


@app.post("/api/invoices/{case_id}/start")
def start_invoice(request: Request, case_id: str) -> InvoiceDetail:
    check_case_id(case_id)
    thread_id = get_thread_id(request, case_id)
    with claim(thread_id):
        status = get_saved_status(get_snapshot(thread_id))

        if status == Status.NOT_STARTED:
            pdf_path = str(PDFS_DIR / f"{case_id}.pdf")
            graph_input = {"case": load_case(case_id), "pdf_path": pdf_path}
        elif status == Status.FAILED:
            graph_input = None  # None means: continue from the step that failed.
        else:
            raise HTTPException(409, f"This invoice was already checked ({status}).")

        try:
            take_check(app.state.pool, request.state.visitor_id)
        except LimitReached:
            raise HTTPException(
                429, "Today's free checks are used up. Please come back tomorrow."
            ) from None

        run_graph(thread_id, graph_input)
    return read_detail(thread_id, case_id)


@app.post("/api/invoices/{case_id}/decision")
def decide_invoice(
    request: Request, case_id: str, body: DecisionBody
) -> InvoiceDetail:
    check_case_id(case_id)
    thread_id = get_thread_id(request, case_id)
    with claim(thread_id):
        if get_saved_status(get_snapshot(thread_id)) != Status.WAITING:
            raise HTTPException(409, "This invoice is not waiting for a decision.")

        run_graph(thread_id, Command(resume=body.decision))
    return read_detail(thread_id, case_id)
