import random
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from generate_pdfs import build_letter_pdf, build_pdf

from tally.models import Case, DeliveredItem, Delivery, Invoice, LineItem, PurchaseOrder
from tally.synthetic import (
    add_duplicate,
    add_price_error,
    add_quantity_error,
    add_total_error,
    remove_po,
)

HOLDOUT_DIR = Path(__file__).parent.parent / "data" / "holdout"
SUPPLIERS = ["Huye Traders", "Rubavu Foods", "Akagera Supplies", "Nyungwe Wholesale"]
PRODUCTS = [
    {"en": "cooking oil, carton", "fr": "huile de cuisson, carton", "price": "32000"},
    {"en": "sugar, bag", "fr": "sucre, sac", "price": "45000"},
    {"en": "beans, bag", "fr": "haricots, sac", "price": "38000"},
    {"en": "salt, carton", "fr": "sel, carton", "price": "9000"},
]
PROBLEMS = ["price", "total", "duplicate", "missing_po", "quantity"] * 3 + ["clean"] * 5


def make_line(description: str, quantity: int, price: Decimal) -> LineItem:
    return LineItem(
        description=description,
        quantity=quantity,
        unit_price=price,
        line_total=quantity * price,
    )


def make_clean_case(number: int, language: str, rng: random.Random) -> Case:
    product = rng.choice(PRODUCTS)
    supplier = rng.choice(SUPPLIERS)
    quantity = rng.randrange(20, 201, 10)
    price = Decimal(product["price"])
    po_number = f"PO-{200 + number}"
    invoice_date = date(2026, 11, 1) + timedelta(days=number)

    return Case(
        case_id=f"HOLD_{number:03}",
        language=language,
        invoice=Invoice(
            supplier_name=supplier,
            invoice_number=f"INV-{2000 + number}",
            invoice_date=invoice_date,
            po_number=po_number,
            currency="RWF",
            line_items=[make_line(product[language], quantity, price)],
            total=quantity * price,
        ),
        expected_exceptions=[],
        purchase_orders=[
            PurchaseOrder(
                po_number=po_number,
                supplier_name=supplier,
                currency="RWF",
                line_items=[make_line(product["en"], quantity, price)],
            )
        ],
        deliveries=[
            Delivery(
                po_number=po_number,
                delivery_date=invoice_date - timedelta(days=2),
                items=[DeliveredItem(description=product["en"], quantity=quantity)],
            )
        ],
    )


def apply_problem(case: Case, problem: str) -> Case:
    if problem == "price":
        return add_price_error(case, Decimal("1500"))
    if problem == "total":
        return add_total_error(case, Decimal("25000"))
    if problem == "duplicate":
        return add_duplicate(case)
    if problem == "missing_po":
        return remove_po(case)
    if problem == "quantity":
        return add_quantity_error(case, 5)

    return case


def main() -> None:
    cases_dir = HOLDOUT_DIR / "cases"
    pdf_dir = HOLDOUT_DIR / "pdfs"
    cases_dir.mkdir(parents=True, exist_ok=True)
    pdf_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(2026)
    counts = Counter()

    for number, problem in enumerate(PROBLEMS, start=1):
        language = "en" if number % 2 == 0 else "fr"
        case = apply_problem(make_clean_case(number, language, rng), problem)
        case.layout = "letter" if number % 4 in (1, 2) else "table"

        json_path = cases_dir / f"{case.case_id}.json"
        json_path.write_text(case.model_dump_json(indent=2), encoding="utf-8")
        build = build_letter_pdf if case.layout == "letter" else build_pdf
        build(case.invoice, case.language, pdf_dir / f"{case.case_id}.pdf")

        found = case.expected_exceptions
        counts[found[0].type.value if found else "clean"] += 1

    for name, count in sorted(counts.items()):
        print(f"{name}: {count}")


if __name__ == "__main__":
    main()
