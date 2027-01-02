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
    """Keep only the product name, without quantity or price."""
    name = re.sub(r"^\d+\s*[x\u00d7]\s+", "", description.strip(), flags=re.IGNORECASE)
    return re.sub(r"\s*@.*$", "", name)