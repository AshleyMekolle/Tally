from pathlib import Path

from tally.pdf_reader import read_pdf_text

PDF_DIR = Path(__file__).parent.parent / "data" / "pdfs"


def test_reads_english_invoice():
    text = read_pdf_text(PDF_DIR / "TAL_001.pdf")
    assert "INV-901" in text
    assert "1,100,000 RWF" in text


def test_reads_french_invoice():
    text = read_pdf_text(PDF_DIR / "TAL_003.pdf")
    assert "FACTURE" in text
    assert "1 000 000 RWF" in text
