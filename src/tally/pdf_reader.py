from pathlib import Path

from pypdf import PdfReader


def read_pdf_text(path: Path) -> str:
    """Return all the text in a PDF."""
    reader = PdfReader(path)

    pages = []
    for page in reader.pages:
        pages.append(page.extract_text())

    return "\n".join(pages)
