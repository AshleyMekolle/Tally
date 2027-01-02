from decimal import Decimal
from pathlib import Path

from tally.evaluation import find_differences, same_problems
from tally.models import Case, ExceptionType, ExpectedException

CASE_FILE = Path(__file__).parent.parent / "data" / "cases" / "TAL_002.json"


def load_invoice():
    return Case.model_validate_json(CASE_FILE.read_text(encoding="utf-8")).invoice


def test_same_invoice_has_no_differences():
    assert find_differences(load_invoice(), load_invoice()) == []


def test_finds_the_wrong_field():
    wrong = load_invoice()
    wrong.total = Decimal("1000000")
    assert find_differences(load_invoice(), wrong) == ["total"]

def test_same_problems_ignores_order():
    a = ExpectedException(type=ExceptionType.DUPLICATE_INVOICE, amount_at_risk=5)
    b = ExpectedException(type=ExceptionType.MISSING_PO_REFERENCE)
    assert same_problems([a, b], [b, a])


def test_wrong_amount_is_not_the_same():
    a = ExpectedException(type=ExceptionType.DUPLICATE_INVOICE, amount_at_risk=5)
    b = ExpectedException(type=ExceptionType.DUPLICATE_INVOICE, amount_at_risk=6)
    assert not same_problems([a], [b])