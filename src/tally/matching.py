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


def check_duplicate(
    invoice: Invoice, past_invoices: list[Invoice]
) -> ExpectedException | None:
    """Return an exception if this invoice was already received."""
    for past in past_invoices:
        same_supplier = past.supplier_name == invoice.supplier_name
        same_number = past.invoice_number == invoice.invoice_number

        if same_supplier and same_number:
            return ExpectedException(
                type=ExceptionType.DUPLICATE_INVOICE, amount_at_risk=invoice.total
            )

    return None
