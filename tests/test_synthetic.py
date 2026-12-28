from decimal import Decimal
from pathlib import Path

from tally.models import Case
from tally.synthetic import add_price_error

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
