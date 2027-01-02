import re

PRODUCT_NAMES = {
    "riz, sac": "rice, bag",
    "farine de maïs, sac": "maize flour, bag",
    "thé, boîte": "tea, box",
    "huile de cuisson, carton": "cooking oil, carton",
    "haricots, sac": "beans, bag",
    "sel, carton": "salt, carton",
}


def standard_name(description: str) -> str:
    """Return the standard English name for a product."""

    cleaned = description.strip().lower()

    return PRODUCT_NAMES.get(cleaned, cleaned)

def clean_description(description: str) -> str:
    """Remove a quantity at the start, such as '20 x '."""
    return re.sub(r"^\d+\s*[x×]\s+", "", description.strip(), flags=re.IGNORECASE)