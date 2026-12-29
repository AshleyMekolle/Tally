from pathlib import Path

from fpdf import FPDF

from tally.formatting import format_money
from tally.models import Case, Invoice

ROOT = Path(__file__).parent.parent
CASES_DIR = ROOT / "data" / "cases"
PDF_DIR = ROOT / "data" / "pdfs"

LABELS = {
    "en": {
        "title": "INVOICE",
        "number": "Invoice number",
        "date": "Date",
        "po": "PO number",
        "columns": ("Description", "Quantity", "Unit price", "Line total"),
        "total": "Total",
    },
    "fr": {
        "title": "FACTURE",
        "number": "Numéro de facture",
        "date": "Date",
        "po": "Bon de commande",
        "columns": ("Désignation", "Quantité", "Prix unitaire", "Montant"),
        "total": "Total à payer",
    },
}

LETTER_LABELS = {
    "en": {
        "number": "Bill no.",
        "date": "Issued on",
        "po": "Your order",
        "total": "Amount due",
    },
    "fr": {
        "number": "Facture n°",
        "date": "Émise le",
        "po": "Votre commande",
        "total": "Net à payer",
    },
}


def build_letter_pdf(invoice: Invoice, language: str, output_path: Path) -> None:
    labels = LETTER_LABELS[language]
    currency = invoice.currency

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)

    write_line(pdf, f"{labels['date']} {invoice.invoice_date:%d/%m/%Y}")
    write_line(pdf, f"{labels['number']} {invoice.invoice_number}")
    if invoice.po_number:
        write_line(pdf, f"{labels['po']} {invoice.po_number}")
    pdf.ln(6)

    for item in invoice.line_items:
        price = format_money(item.unit_price, currency, language)
        line_total = format_money(item.line_total, currency, language)
        write_line(
            pdf, f"{item.quantity} x {item.description} @ {price} = {line_total}"
        )

    pdf.ln(6)
    write_line(
        pdf, f"{labels['total']} {format_money(invoice.total, currency, language)}"
    )
    write_line(pdf, invoice.supplier_name)

    pdf.output(str(output_path))


def write_line(pdf: FPDF, text: str) -> None:
    pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")


def build_pdf(invoice: Invoice, language: str, output_path: Path) -> None:
    labels = LABELS[language]
    currency = invoice.currency

    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", size=18)
    write_line(pdf, labels["title"])

    pdf.set_font("Helvetica", size=11)
    write_line(pdf, invoice.supplier_name)
    write_line(pdf, f"{labels['number']}: {invoice.invoice_number}")
    write_line(pdf, f"{labels['date']}: {invoice.invoice_date}")
    if invoice.po_number:
        write_line(pdf, f"{labels['po']}: {invoice.po_number}")
    pdf.ln(6)

    with pdf.table() as table:
        header = table.row()
        for title in labels["columns"]:
            header.cell(title)
        for item in invoice.line_items:
            row = table.row()
            row.cell(item.description)
            row.cell(str(item.quantity))
            row.cell(format_money(item.unit_price, currency, language))
            row.cell(format_money(item.line_total, currency, language))
    pdf.ln(6)

    total = format_money(invoice.total, currency, language)
    write_line(pdf, f"{labels['total']}: {total}")

    pdf.output(str(output_path))


def main() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(CASES_DIR.glob("*.json")):
        case = Case.model_validate_json(path.read_text(encoding="utf-8"))
        output_path = PDF_DIR / f"{case.case_id}.pdf"
        build = build_letter_pdf if case.layout == "letter" else build_pdf
        build(case.invoice, case.language, output_path)
        print(f"Created {output_path.name}")


if __name__ == "__main__":
    main()
