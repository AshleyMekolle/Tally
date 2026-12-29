from decimal import Decimal
from pathlib import Path

import pytest

from tally.models import Case

CASES_DIR = Path(__file__).parent.parent / "data" / "cases"
CASE_FILES = sorted(CASES_DIR.glob("*.json"))

EXPECTED = {
    "TAL_001": [("unit_price_mismatch", Decimal("100000"))],
    "TAL_002": [("total_calculation_mismatch", Decimal("50000"))],
    "TAL_003": [],
    "TAL_004": [("missing_po_reference", None)],
    "TAL_005": [("duplicate_invoice", Decimal("1000000"))],
    "TAL_006": [("quantity_mismatch", Decimal("100000"))],
    "TAL_007": [],
}


def load_case(case_id: str) -> Case:
    path = CASES_DIR / f"{case_id}.json"
    return Case.model_validate_json(path.read_text(encoding="utf-8"))


def test_case_files_exist():
    assert CASE_FILES


@pytest.mark.parametrize("path", CASE_FILES, ids=lambda p: p.stem)
def test_case_is_valid(path):
    case = load_case(path.stem)
    assert case.case_id == path.stem
    assert isinstance(case.invoice.total, Decimal)


def test_duplicate_case_has_matching_past_invoice():
    case = load_case("TAL_005")
    assert len(case.past_invoices) == 1
    assert case.past_invoices[0].invoice_number == case.invoice.invoice_number


def test_quantity_case_has_po_and_delivery():
    case = load_case("TAL_006")
    assert case.purchase_orders[0].line_items[0].quantity == 100
    assert case.deliveries[0].items[0].quantity == 90


@pytest.mark.parametrize("case_id", EXPECTED)
def test_expected_answers(case_id):
    case = load_case(case_id)
    found = [(e.type, e.amount_at_risk) for e in case.expected_exceptions]
    assert found == EXPECTED[case_id]
