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