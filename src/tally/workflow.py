from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from tally.matching import find_exceptions, find_warnings
from tally.investigator import investigate
from tally.emails import draft_email
from tally.models import Case


class TallyState(TypedDict, total=False):
    case: dict
    problems: list[dict]
    warnings: list[str]
    explanation: str
    decision: str
    email: str


def match(state: TallyState) -> dict:
    """Run the Python checks on the invoice."""
    case = Case.model_validate(state["case"])
    problems = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    return {
        "problems": [problem.model_dump(mode="json") for problem in problems],
        "warnings": find_warnings(case.invoice, case.purchase_orders),
        "explanation": "",
        "decision": "",
        "email": "",
    }


def investigate_step(state: TallyState) -> dict:
    """Ask the agent to explain the problems."""
    case = Case.model_validate(state["case"])
    return {"explanation": investigate(case)}


def route_after_match(state: TallyState) -> str:
    """Choose the next step after the Python checks."""
    if state["problems"] or state["warnings"]:
        return "investigate"

    return END

def ask_human(state: TallyState) -> dict:
    """Pause until a human approves or rejects the invoice."""
    decision = interrupt(
        {
            "problems": state["problems"],
            "warnings": state["warnings"],
            "explanation": state["explanation"],
        }
    )
    return {"decision": decision}

def email_step(state: TallyState) -> dict:
    """Draft an email to the supplier."""
    case = Case.model_validate(state["case"])
    return {"email": draft_email(case, state["problems"])}


def route_after_human(state: TallyState) -> str:
    """Only write an email when the invoice is rejected."""
    if state["decision"] == "reject":
        return "draft_email"

    return END

def build_graph(checkpointer=None):
    """Connect the steps of the Tally workflow."""
    graph = StateGraph(TallyState)
    graph.add_node("match", match)
    graph.add_node("investigate", investigate_step)
    graph.add_node("ask_human", ask_human)
    graph.add_edge(START, "match")
    graph.add_conditional_edges("match", route_after_match, ["investigate", END])
    graph.add_edge("investigate", "ask_human")
    graph.add_node("draft_email", email_step)
    graph.add_conditional_edges("ask_human", route_after_human, ["draft_email", END])
    graph.add_edge("draft_email", END)
    return graph.compile(checkpointer=checkpointer)