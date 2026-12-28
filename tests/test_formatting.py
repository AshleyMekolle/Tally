from decimal import Decimal

from tally.formatting import format_money


def test_english_uses_commas():
    assert format_money(Decimal("1100000"), "RWF", "en") == "1,100,000 RWF"


def test_french_uses_spaces():
    assert format_money(Decimal("1100000"), "RWF", "fr") == "1 100 000 RWF"
