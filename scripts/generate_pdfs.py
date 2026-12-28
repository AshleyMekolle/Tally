from pathlib import Path

from fpdf import FPDF

from tally.models import Case, Invoice

ROOT = Path(__file__).parent.parent
CASES_DIR = ROOT / "data" / "cases"
PDF_DIR = ROOT / "data" / "pdfs"


def write_line(pdf: FPDF, text: str) -> None:
    pdf.cell(0, 8, text, new_x="LMARGIN", new_y="NEXT")


def build_pdf(invoice: Invoice, output_path: Path) -> None:
    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", size=18)
    write_line(pdf, "INVOICE")

    pdf.set_font("Helvetica", size=11)
    write_line(pdf, invoice.supplier_name)
    write_line(pdf, f"Invoice number: {invoice.invoice_number}")
    write_line(pdf, f"Date: {invoice.invoice_date}")
    if invoice.po_number:
        write_line(pdf, f"PO number: {invoice.po_number}")
    pdf.ln(6)

    with pdf.table() as table:
        header = table.row()
        for title in ("Description", "Quantity", "Unit price", "Line total"):
            header.cell(title)
        for item in invoice.line_items:
            row = table.row()
            row.cell(item.description)
            row.cell(str(item.quantity))
            row.cell(f"{item.unit_price:,}")
            row.cell(f"{item.line_total:,}")
    pdf.ln(6)

    write_line(pdf, f"Total: {invoice.total:,} {invoice.currency}")

    pdf.output(str(output_path))


def main() -> None:
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(CASES_DIR.glob("*.json")):
        case = Case.model_validate_json(path.read_text(encoding="utf-8"))
        output_path = PDF_DIR / f"{case.case_id}.pdf"
        build_pdf(case.invoice, output_path)
        print(f"Created {output_path.name}")


if __name__ == "__main__":
    main()