from tally.products import standard_name, clean_description


def test_french_name_is_translated():
    assert standard_name("riz, sac") == "rice, bag"


def test_english_name_stays_the_same():
    assert standard_name("rice, bag") == "rice, bag"


def test_spaces_and_capitals_are_ignored():
    assert standard_name("  Riz, SAC ") == "rice, bag"

def test_quantity_is_removed_from_description():
    assert clean_description("20 x cooking oil, carton") == "cooking oil, carton"


def test_normal_description_is_not_changed():
    assert clean_description("cooking oil, carton") == "cooking oil, carton"

def test_new_french_products_are_translated():
    assert standard_name("Huile de cuisson, carton") == "cooking oil, carton"
    assert standard_name("haricots, sac") == "beans, bag"
    assert standard_name("sel, carton") == "salt, carton"

def test_price_is_removed_from_description():
    text = "haricots, sac @ 38 000 RWF = 6 840 000 RWF"
    assert clean_description(text) == "haricots, sac"