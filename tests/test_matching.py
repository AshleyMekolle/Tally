from decimal import Decimal
from pathlib import Path

from tally.matching import check_total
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
