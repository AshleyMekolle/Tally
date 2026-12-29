from pathlib import Path

from dotenv import load_dotenv

from tally.extractor import extract_invoice
from tally.pdf_reader import read_pdf_text

load_dotenv()

PDF_DIR = Path(__file__).parent.parent / "data" / "pdfs"

text = read_pdf_text(PDF_DIR / "TAL_002.pdf")
invoice = extract_invoice(text)
print(invoice.model_dump_json(indent=2))
