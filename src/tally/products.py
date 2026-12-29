PRODUCT_NAMES = {
    "riz, sac": "rice, bag",
    "farine de maïs, sac": "maize flour, bag",
    "thé, boîte": "tea, box",
}


def standard_name(description: str) -> str:
    """Return the standard English name for a product."""

    cleaned = description.strip().lower()

    return PRODUCT_NAMES.get(cleaned, cleaned)
