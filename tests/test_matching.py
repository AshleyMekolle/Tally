from decimal import Decimal
from pathlib import Path

from tally.matching import check_total, check_missing_po, check_duplicate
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
    result = check_missing_po(load_case("TAL_004").invoice)
    assert result.type == "missing_po_reference"
    assert result.amount_at_risk is None


def test_present_po_is_fine():
    assert check_missing_po(load_case("TAL_003").invoice) is None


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
