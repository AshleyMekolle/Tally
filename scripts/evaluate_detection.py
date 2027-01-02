from pathlib import Path

from dotenv import load_dotenv

from tally.evaluation import same_problems
from tally.extractor import extract_invoice
from tally.matching import find_exceptions
from tally.models import Case
from tally.pdf_reader import read_pdf_text

load_dotenv()

paths = sorted(Path("data/cases").glob("*.json"))
correct = 0

for path in paths:
    case = Case.model_validate_json(path.read_text(encoding="utf-8"))
    text = read_pdf_text(Path("data/pdfs") / f"{case.case_id}.pdf")
    invoice = extract_invoice(text)
    found = find_exceptions(
        invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )

    passed = same_problems(found, case.expected_exceptions)
    correct += passed
    print(case.case_id, "PASS" if passed else "FAIL", [p.type.value for p in found])

print(f"Score: {correct} of {len(paths)}")