from langchain_groq import ChatGroq

from tally.models import Invoice
from tally.products import clean_description

SYSTEM_PROMPT = """You read supplier invoices in English and French.
Fill in the invoice fields using only the text you are given.

Rules:
- Write amounts as plain numbers. "1 000 000 RWF" and "1,000,000 RWF" both mean 1000000.
- If the numbers do not add up, copy them exactly as printed. Never correct or recalculate them.
- If the PO number is not on the invoice, set po_number to null. Never guess or invent one.
- Dates are written day first. "05/11/2026" means 5 November 2026.
"""


def extract_invoice(text: str) -> Invoice:
    """Ask the LLM to turn invoice text into an Invoice."""
    model = ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    structured_model = model.with_structured_output(
        Invoice, method="json_schema", strict=True
    )

    invoice = structured_model.invoke(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ]
    )
    for item in invoice.line_items:
        item.description = clean_description(item.description)

    return invoice
