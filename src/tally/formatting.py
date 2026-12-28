from decimal import Decimal


def format_money(amount: Decimal, currency: str, language: str) -> str:
    formatted_amount = f"{amount:,}"

    if language == "fr":
        formatted_amount = formatted_amount.replace(",", " ")

    return f"{formatted_amount} {currency}"
