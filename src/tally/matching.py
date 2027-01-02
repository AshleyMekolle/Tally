from decimal import Decimal

from tally.models import (
    Delivery,
    ExceptionType,
    ExpectedException,
    Invoice,
    PurchaseOrder,
)
from tally.products import standard_name


def check_total(invoice: Invoice) -> ExpectedException | None:
    """Return an exception if the printed total is wrong, or None if it is fine."""
    correct_total = sum(item.line_total for item in invoice.line_items)

    if invoice.total == correct_total:
        return None

    return ExpectedException(
        type=ExceptionType.TOTAL_CALCULATION_MISMATCH,
        amount_at_risk=invoice.total - correct_total,
    )


def check_missing_po(
    invoice: Invoice, purchase_orders: list[PurchaseOrder]
) -> ExpectedException | None:
    """Return an exception if the PO number is missing or does not exist."""
    known_numbers = [po.po_number for po in purchase_orders]

    if invoice.po_number in known_numbers:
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
                type=ExceptionType.DUPLICATE_INVOICE,
                amount_at_risk=invoice.total,
            )

    return None


def check_unit_price(invoice: Invoice, po: PurchaseOrder) -> ExpectedException | None:
    """Return an exception if we are charged more per unit than the PO says."""
    agreed_prices = {
        standard_name(item.description): item.unit_price for item in po.line_items
    }
    overcharge = Decimal("0")

    for item in invoice.line_items:
        agreed = agreed_prices.get(standard_name(item.description))
        if agreed is not None and item.unit_price > agreed:
            extra = (item.unit_price - agreed) * item.quantity
            overcharge = overcharge + extra

    if overcharge == 0:
        return None

    return ExpectedException(
        type=ExceptionType.UNIT_PRICE_MISMATCH,
        amount_at_risk=overcharge,
    )


def check_quantity(
    invoice: Invoice,
    deliveries: list[Delivery],
    past_invoices: list[Invoice] | None = None,
) -> ExpectedException | None:
    """Return an exception if we are charged for more than was delivered."""
    delivered = {}
    for delivery in deliveries:
        if delivery.po_number == invoice.po_number:
            for item in delivery.items:
                name = standard_name(item.description)
                delivered[name] = delivered.get(name, 0) + item.quantity

    billed = {}
    for past in past_invoices or []:
        same_po = past.po_number == invoice.po_number
        same_number = past.invoice_number == invoice.invoice_number
        if same_po and not same_number:
            for item in past.line_items:
                name = standard_name(item.description)
                billed[name] = billed.get(name, 0) + item.quantity

    undelivered_cost = Decimal("0")

    for item in invoice.line_items:
        name = standard_name(item.description)
        left = max(delivered.get(name, 0) - billed.get(name, 0), 0)
        if item.quantity > left:
            undelivered_cost += (item.quantity - left) * item.unit_price
        billed[name] = billed.get(name, 0) + item.quantity

    if undelivered_cost == 0:
        return None

    return ExpectedException(
        type=ExceptionType.QUANTITY_MISMATCH,
        amount_at_risk=undelivered_cost,
    )

def find_unmatched_products(invoice: Invoice, po: PurchaseOrder) -> list[str]:
    """Return invoice products that are not on the purchase order."""
    known = {standard_name(item.description) for item in po.line_items}

    return [item.description for item in invoice.line_items if standard_name(item.description) not in known]

def find_exceptions(
    invoice: Invoice,
    purchase_orders: list[PurchaseOrder],
    deliveries: list[Delivery],
    past_invoices: list[Invoice],
) -> list[ExpectedException]:
    """Run every check and return the problems found."""
    results = [
        check_total(invoice),
        check_missing_po(invoice, purchase_orders),
        check_duplicate(invoice, past_invoices),
    ]

    for po in purchase_orders:
            if po.po_number == invoice.po_number:
                unmatched = find_unmatched_products(invoice, po)
                matched_items = [
                    item
                    for item in invoice.line_items
                    if item.description not in unmatched
                ]
                matched = invoice.model_copy(update={"line_items": matched_items})

                results.append(check_unit_price(invoice, po))
                results.append(check_quantity(matched, deliveries, past_invoices))

    return [result for result in results if result is not None]


def find_warnings(invoice: Invoice, purchase_orders: list[PurchaseOrder]) -> list[str]:
    """Return messages about products a human needs to check."""
    warnings = []
    for po in purchase_orders:
        if po.po_number == invoice.po_number:
            for name in find_unmatched_products(invoice, po):
                warnings.append(f"Could not match '{name}' to {po.po_number}.")

    return warnings