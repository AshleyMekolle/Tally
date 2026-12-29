import time
from pathlib import Path

from dotenv import load_dotenv

from tally.evaluation import find_differences
from tally.extractor import extract_invoice
from tally.models import Case
from tally.pdf_reader import read_pdf_text

load_dotenv()

DATA_DIR = Path(__file__).parent.parent / "data"
CASE_FILES = sorted((DATA_DIR / "cases").glob("*.json"))

correct = 0

for path in CASE_FILES:
    case = Case.model_validate_json(path.read_text(encoding="utf-8"))
    text = read_pdf_text(DATA_DIR / "pdfs" / f"{case.case_id}.pdf")

    try:
        actual = extract_invoice(text)
    except Exception as error:
        print(f"{case.case_id}: FAILED ({type(error).__name__})")
        continue

    differences = find_differences(case.invoice, actual)

    if differences == []:
        correct = correct + 1
        print(f"{case.case_id}: OK")
    else:
        print(f"{case.case_id}: {differences}")

    time.sleep(6)

print(f"Correct: {correct} of {len(CASE_FILES)}")
