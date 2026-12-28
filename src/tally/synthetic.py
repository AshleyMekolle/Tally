from datetime import timedelta
from decimal import Decimal

from tally.models import Case, ExceptionType, ExpectedException


def add_price_error(case: Case, extra: Decimal) -> Case:
    """Return a copy of the case where the supplier charges too much per unit."""
    bad = case.model_copy(deep=True)
    item = bad.invoice.line_items[0]

    item.unit_price = item.unit_price + extra
    item.line_total = item.quantity * item.unit_price
    bad.invoice.total = item.line_total

    bad.expected_exceptions = [
        ExpectedException(
            type=ExceptionType.UNIT_PRICE_MISMATCH,
            amount_at_risk=extra * item.quantity,
        )
    ]

    return bad


def add_total_error(case: Case, extra: Decimal) -> Case:
    """Return a copy of the case where the invoice total is too high."""
    bad = case.model_copy(deep=True)

    bad.invoice.total = bad.invoice.total + extra
    bad.expected_exceptions = [
        ExpectedException(
            type=ExceptionType.TOTAL_CALCULATION_MISMATCH,
            amount_at_risk=extra,
        )
    ]

    return bad


def add_duplicate(case: Case) -> Case:
    """Return a copy of the case where the same invoice was already received."""
    bad = case.model_copy(deep=True)

    past = bad.invoice.model_copy(deep=True)
    past.invoice_date = past.invoice_date - timedelta(days=7)
    bad.past_invoices = [past]

    bad.expected_exceptions = [
        ExpectedException(
            type=ExceptionType.DUPLICATE_INVOICE,
            amount_at_risk=bad.invoice.total,
        )
    ]

    return bad


def remove_po(case: Case) -> Case:
    """Return a copy of the case where the invoice has no PO number."""
    bad = case.model_copy(deep=True)

    bad.invoice.po_number = None
    bad.expected_exceptions = [
        ExpectedException(
            type=ExceptionType.MISSING_PO_REFERENCE,
            amount_at_risk=None,
        )
    ]

    return bad


def add_quantity_error(case: Case, missing: int) -> Case:
    """Return a copy of the case where fewer items arrived than were invoiced."""
    bad = case.model_copy(deep=True)
    invoice_item = bad.invoice.line_items[0]
    delivered_item = bad.deliveries[0].items[0]

    delivered_item.quantity = delivered_item.quantity - missing
    bad.expected_exceptions = [
        ExpectedException(
            type=ExceptionType.QUANTITY_MISMATCH,
            amount_at_risk=missing * invoice_item.unit_price,
        )
    ]

    return bad
