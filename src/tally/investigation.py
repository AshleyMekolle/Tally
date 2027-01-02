from tally.models import Delivery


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