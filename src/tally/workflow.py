from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from tally.matching import find_exceptions, find_warnings
from tally.models import Case


class TallyState(TypedDict, total=False):
    case: dict
    problems: list[dict]
    warnings: list[str]


def match(state: TallyState) -> dict:
    """Run the Python checks on the invoice."""
    case = Case.model_validate(state["case"])
    problems = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    return {
        "problems": [problem.model_dump(mode="json") for problem in problems],
        "warnings": find_warnings(case.invoice, case.purchase_orders),
    }


def build_graph():
    """Connect the steps of the Tally workflow."""
    graph = StateGraph(TallyState)
    graph.add_node("match", match)
    graph.add_edge(START, "match")
    graph.add_edge("match", END)
    return graph.compile()