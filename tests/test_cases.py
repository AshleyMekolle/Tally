from decimal import Decimal
from pathlib import Path

import pytest

from tally.models import Case

CASES_DIR = Path(__file__).parent.parent / "data" / "cases"
CASE_FILES = sorted(CASES_DIR.glob("*.json"))


def test_case_files_exist():
    assert CASE_FILES


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_case_is_valid(path):
    case = Case.model_validate_json(path.read_text(encoding="utf-8"))
    assert case.case_id == path.stem
    assert isinstance(case.invoice.total, Decimal)

def test_duplicate_case_has_matching_past_invoice():
    path = CASES_DIR / "TAL_005.json"
    case = Case.model_validate_json(path.read_text(encoding="utf-8"))
    assert len(case.past_invoices) == 1
    assert case.past_invoices[0].invoice_number == case.invoice.invoice_number

def test_quantity_case_has_po_and_delivery():
    path = CASES_DIR / "TAL_006.json"
    case = Case.model_validate_json(path.read_text(encoding="utf-8"))
    assert case.purchase_orders[0].line_items[0].quantity == 100
    assert case.deliveries[0].items[0].quantity == 90