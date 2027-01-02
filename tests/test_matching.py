from decimal import Decimal
from pathlib import Path

import pytest

from tally.matching import (
    check_duplicate,
    check_missing_po,
    check_quantity,
    check_total,
    check_unit_price,
    find_exceptions,
    find_unmatched_products,
    find_warnings,
)

from tally.investigation import (
    describe_deliveries,
    describe_past_invoices,
    build_tools,
    describe_purchase_order,
    )

from tally.models import Case

CASES_DIR = Path(__file__).parent.parent / "data" / "cases"


def load_case(case_id: str) -> Case:
    path = CASES_DIR / f"{case_id}.json"
    return Case.model_validate_json(path.read_text(encoding="utf-8"))


def test_wrong_total_is_caught():
    result = check_total(load_case("TAL_002").invoice)
    assert result.type == "total_calculation_mismatch"
    assert result.amount_at_risk == Decimal("50000")


def test_correct_total_is_fine():
    assert check_total(load_case("TAL_003").invoice) is None


def test_missing_po_is_caught():
    case = load_case("TAL_004")
    result = check_missing_po(case.invoice, case.purchase_orders)
    assert result.type == "missing_po_reference"
    assert result.amount_at_risk is None


def test_present_po_is_fine():
    case = load_case("TAL_003")
    assert check_missing_po(case.invoice, case.purchase_orders) is None


def test_duplicate_is_caught():
    case = load_case("TAL_005")
    result = check_duplicate(case.invoice, case.past_invoices)
    assert result.type == "duplicate_invoice"
    assert result.amount_at_risk == Decimal("1000000")


def test_no_past_invoices_is_fine():
    case = load_case("TAL_003")
    assert check_duplicate(case.invoice, case.past_invoices) is None


def test_same_number_from_another_supplier_is_fine():
    case = load_case("TAL_005")
    case.past_invoices[0].supplier_name = "Another Supplier"
    assert check_duplicate(case.invoice, case.past_invoices) is None


def test_wrong_price_is_caught():
    case = load_case("TAL_001")
    result = check_unit_price(case.invoice, case.purchase_orders[0])
    assert result.type == "unit_price_mismatch"
    assert result.amount_at_risk == Decimal("100000")


def test_correct_french_prices_are_fine():
    case = load_case("TAL_007")
    assert check_unit_price(case.invoice, case.purchase_orders[0]) is None


def test_missing_delivery_is_caught():
    case = load_case("TAL_006")
    result = check_quantity(case.invoice, case.deliveries)
    assert result.type == "quantity_mismatch"
    assert result.amount_at_risk == Decimal("100000")


def test_full_delivery_is_fine():
    case = load_case("TAL_007")
    assert check_quantity(case.invoice, case.deliveries) is None

def test_unknown_po_is_caught():
    case = load_case("TAL_003")
    invoice = case.invoice.model_copy(update={"po_number": "PO-999"})
    assert check_missing_po(invoice, case.purchase_orders) is not None

def test_billing_more_than_delivered_over_time_is_caught():
    case = load_case("TAL_005")
    earlier = case.invoice.model_copy(update={"invoice_number": "INV-880"})
    found = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, [earlier]
    )
    assert len(found) == 1
    assert found[0].type.value == "quantity_mismatch"
    assert found[0].amount_at_risk == case.invoice.total

def test_describe_deliveries_shows_quantity():
    case = load_case("TAL_006")
    text = describe_deliveries(case.invoice.po_number, case.deliveries)
    assert "90" in text


def test_describe_deliveries_says_when_nothing_found():
    assert "No deliveries found" in describe_deliveries("PO-999", [])

def test_describe_past_invoices_shows_number_and_quantity():
    invoice = load_case("TAL_005").invoice
    text = describe_past_invoices(invoice.po_number, [invoice])
    assert "INV-881: 50" in text


def test_describe_past_invoices_says_when_nothing_found():
    assert "No past invoices found" in describe_past_invoices("PO-999", [])

def test_delivery_tool_returns_quantity():
    case = load_case("TAL_006")
    tools = build_tools(case.deliveries, case.past_invoices, case.purchase_orders)
    text = tools[0].invoke({"po_number": case.invoice.po_number})
    assert "90" in text

def test_describe_purchase_order_shows_agreed_price():
    case = load_case("TAL_006")
    text = describe_purchase_order(case.invoice.po_number, case.purchase_orders)
    assert str(case.purchase_orders[0].line_items[0].unit_price) in text

def test_describe_purchase_order_ignores_other_pos():
    case = load_case("TAL_006")
    text = describe_purchase_order("PO-999", case.purchase_orders)
    assert "No purchase order found" in text

def test_describe_purchase_order_says_when_nothing_found():
    assert "No purchase order found" in describe_purchase_order("PO-999", [])

def test_known_products_are_matched():
    case = load_case("TAL_001")
    assert find_unmatched_products(case.invoice, case.purchase_orders[0]) == []


def test_unknown_product_is_reported():
    case = load_case("TAL_001")
    item = case.invoice.line_items[0].model_copy(
        update={"description": "mystery product"}
    )
    invoice = case.invoice.model_copy(update={"line_items": [item]})
    found = find_unmatched_products(invoice, case.purchase_orders[0])
    assert found == ["mystery product"]

def test_unmatched_product_gives_warning_not_false_alarm():
    case = load_case("TAL_001")
    item = case.invoice.line_items[0].model_copy(
        update={"description": "mystery product"}
    )
    invoice = case.invoice.model_copy(update={"line_items": [item]})
    found = find_exceptions(
        invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    assert found == []
    assert len(find_warnings(invoice, case.purchase_orders)) == 1


def test_matched_products_give_no_warning():
    case = load_case("TAL_001")
    assert find_warnings(case.invoice, case.purchase_orders) == []

@pytest.mark.parametrize("number", range(1, 8))
def test_all_known_cases(number):
    case = load_case(f"TAL_{number:03}")
    found = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    assert found == case.expected_exceptions


