from tally.products import standard_name


def test_french_name_is_translated():
    assert standard_name("riz, sac") == "rice, bag"


def test_english_name_stays_the_same():
    assert standard_name("rice, bag") == "rice, bag"


def test_spaces_and_capitals_are_ignored():
    assert standard_name("  Riz, SAC ") == "rice, bag"
