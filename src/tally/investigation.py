from langchain.tools import tool

from tally.models import Delivery, Invoice


def describe_deliveries(po_number: str, deliveries: list[Delivery]) -> str:
    """Return a short text listing what was delivered for a PO."""
    lines = []
    for delivery in deliveries:
        if delivery.po_number == po_number:
            for item in delivery.items:
                lines.append(f"{item.quantity} x {item.description}")

    if not lines:
        return f"No deliveries found for {po_number}."

    return "\n".join(lines)

def describe_past_invoices(po_number: str, past_invoices: list[Invoice]) -> str:
    """Return a short text listing what was already billed for a PO."""
    lines = []
    for past in past_invoices:
        if past.po_number == po_number:
            for item in past.line_items:
                lines.append(
                    f"{past.invoice_number}: {item.quantity} x {item.description}"
                )

    if not lines:
        return f"No past invoices found for {po_number}."

    return "\n".join(lines)

def build_tools(deliveries: list[Delivery], past_invoices: list[Invoice]) -> list:
    """Create the tools the investigator can use for one case."""

    @tool
    def get_deliveries(po_number: str) -> str:
        """Look up what was delivered for a purchase order number."""
        return describe_deliveries(po_number, deliveries)

    @tool
    def get_past_invoices(po_number: str) -> str:
        """Look up what was already billed for a purchase order number."""
        return describe_past_invoices(po_number, past_invoices)

    return [get_deliveries, get_past_invoices]