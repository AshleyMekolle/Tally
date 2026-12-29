from decimal import Decimal
from pathlib import Path

from tally.evaluation import find_differences
from tally.models import Case

CASE_FILE = Path(__file__).parent.parent / "data" / "cases" / "TAL_002.json"


def load_invoice():
    return Case.model_validate_json(CASE_FILE.read_text(encoding="utf-8")).invoice


def test_same_invoice_has_no_differences():
    assert find_differences(load_invoice(), load_invoice()) == []


def test_finds_the_wrong_field():
    wrong = load_invoice()
    wrong.total = Decimal("1000000")
    assert find_differences(load_invoice(), wrong) == ["total"]
