from tally.models import ExceptionType, ExpectedException, Invoice


def check_total(invoice: Invoice) -> ExpectedException | None:
    """Return an exception if the printed total is wrong, or None if it is fine."""
    correct_total = sum(item.line_total for item in invoice.line_items)

    if invoice.total == correct_total:
        return None
    return ExpectedException(
        type=ExceptionType.TOTAL_CALCULATION_MISMATCH,
        amount_at_risk=invoice.total - correct_total,
    )


def check_missing_po(invoice: Invoice) -> ExpectedException | None:
    """Return an exception if the invoice has no PO number, or None if it has one."""

    if invoice.po_number is not None:
        return None
    return ExpectedException(type=ExceptionType.MISSING_PO_REFERENCE)
