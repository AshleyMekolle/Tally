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
