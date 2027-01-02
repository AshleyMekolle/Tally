from langchain.agents import create_agent
from langchain_groq import ChatGroq

from tally.investigation import build_tools
from tally.matching import find_exceptions, find_warnings
from tally.models import Case

SYSTEM_PROMPT = """You investigate supplier invoice problems for a finance team.
Python has already found the problems. Do not recalculate the amounts.

Before you answer, if the invoice has a PO number:
1. Call get_deliveries to see what was delivered.
2. Call get_past_invoices to see what was already billed.
3. Call get_purchase_order to see what was ordered and the agreed prices.

Rules:
- Only state facts from the invoice, the problems, the warnings, or the tool results.
- Never say you checked something unless you called a tool for it.
- A delivery shows what arrived. A purchase order shows what was ordered.
- If there is a warning, tell the human which product to check.
- If you cannot find the cause, say so.
- Answer in at most 3 short sentences.
- Do not approve or reject the invoice."""


def investigate(case: Case) -> str:
    """Explain the problems found on one invoice."""
    problems = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    warnings = find_warnings(case.invoice, case.purchase_orders)
    if not problems and not warnings:
        return "No problems found."

    agent = create_agent(
        model=ChatGroq(model="openai/gpt-oss-20b", temperature=0),
        tools=build_tools(case.deliveries, case.past_invoices, case.purchase_orders),
        system_prompt=SYSTEM_PROMPT,
    )

    problem_text = "\n".join(problem.model_dump_json() for problem in problems)
    message = f"Invoice:\n{case.invoice.model_dump_json()}\n\nProblems:\n{problem_text}"
    if warnings:
        message += "\n\nWarnings:\n" + "\n".join(warnings)

    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 10},
    )
    return result["messages"][-1].content