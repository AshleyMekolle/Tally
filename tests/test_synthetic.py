from decimal import Decimal
from pathlib import Path

from tally.models import Case
from tally.synthetic import (
    add_duplicate,
    add_price_error,
    add_quantity_error,
    add_total_error,
    remove_po,
)

CLEAN_CASE = Path(__file__).parent.parent / "data" / "cases" / "TAL_003.json"


def load_clean_case() -> Case:
    return Case.model_validate_json(CLEAN_CASE.read_text(encoding="utf-8"))


def test_price_error_changes_invoice_and_answer():
    bad = add_price_error(load_clean_case(), Decimal("2000"))

    assert bad.invoice.line_items[0].unit_price == Decimal("22000")
    assert bad.invoice.total == Decimal("1100000")
    assert bad.expected_exceptions[0].type == "unit_price_mismatch"
    assert bad.expected_exceptions[0].amount_at_risk == Decimal("100000")


def test_original_case_is_not_changed():
    clean = load_clean_case()
    add_price_error(clean, Decimal("2000"))
    assert clean.invoice.total == Decimal("1000000")


def test_total_error_changes_only_the_total():
    bad = add_total_error(load_clean_case(), Decimal("50000"))

    assert bad.invoice.total == Decimal("1050000")
    assert bad.invoice.line_items[0].line_total == Decimal("1000000")
    assert bad.expected_exceptions[0].type == "total_calculation_mismatch"
    assert bad.expected_exceptions[0].amount_at_risk == Decimal("50000")


def test_duplicate_adds_an_earlier_invoice():
    bad = add_duplicate(load_clean_case())

    assert bad.past_invoices[0].invoice_number == bad.invoice.invoice_number
    assert bad.past_invoices[0].invoice_date < bad.invoice.invoice_date
    assert bad.expected_exceptions[0].type == "duplicate_invoice"


def test_remove_po():
    bad = remove_po(load_clean_case())

    assert bad.invoice.po_number is None
    assert bad.expected_exceptions[0].type == "missing_po_reference"
    assert bad.expected_exceptions[0].amount_at_risk is None


def test_quantity_error_changes_only_the_delivery():
    bad = add_quantity_error(load_clean_case(), 5)

    assert bad.deliveries[0].items[0].quantity == 45
    assert bad.invoice.line_items[0].quantity == 50
    assert bad.expected_exceptions[0].type == "quantity_mismatch"
    assert bad.expected_exceptions[0].amount_at_risk == Decimal("100000")
