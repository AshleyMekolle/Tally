from langchain.agents import create_agent
from langchain_groq import ChatGroq

from tally.investigation import build_tools
from tally.matching import find_exceptions
from tally.models import Case

SYSTEM_PROMPT = """You investigate supplier invoice problems for a finance team.
Python has already found the problems. Do not recalculate the amounts.
Always use the tools to look up the facts before you answer.
Only state facts from the invoice, the problems, or the tools.
If you cannot find the cause, say so.
Answer in at most 3 short sentences. Do not approve or reject the invoice."""


def investigate(case: Case) -> str:
    """Explain the problems found on one invoice."""
    problems = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    if not problems:
        return "No problems found."

    agent = create_agent(
        model=ChatGroq(model="openai/gpt-oss-20b", temperature=0),
        tools=build_tools(case.deliveries, case.past_invoices),
        system_prompt=SYSTEM_PROMPT,
    )

    problem_text = "\n".join(problem.model_dump_json() for problem in problems)
    message = f"Invoice:\n{case.invoice.model_dump_json()}\n\nProblems:\n{problem_text}"

    result = agent.invoke(
        {"messages": [{"role": "user", "content": message}]},
        config={"recursion_limit": 10},
    )
    return result["messages"][-1].content