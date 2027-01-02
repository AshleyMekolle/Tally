import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import Command

from tally.workflow import build_graph

load_dotenv()

action, case_id = sys.argv[1], sys.argv[2]
if action not in ("start", "approve", "reject"):
    sys.exit("Use start, approve or reject.")

config = {"configurable": {"thread_id": case_id}}

with PostgresSaver.from_conn_string(os.environ["DATABASE_URL"]) as checkpointer:
    checkpointer.setup()
    graph = build_graph(checkpointer)

    if action == "start":
        path = Path("data/cases") / f"{case_id}.json"
        case = json.loads(path.read_text(encoding="utf-8"))
        case.pop("invoice")
        pdf_path = f"data/pdfs/{case_id}.pdf"
        print(f"Reading {pdf_path}")
        result = graph.invoke({"case": case, "pdf_path": pdf_path}, config)
        print(result.get("explanation") or "No problems found.")
        if "__interrupt__" in result:
            print("PAUSED: waiting for a human.")
    else:
        result = graph.invoke(Command(resume=action), config)
        print("Decision saved:", result["decision"])
        print(result.get("email") or "No email needed.")