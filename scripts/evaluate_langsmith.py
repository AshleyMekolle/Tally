import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from langsmith import Client

from tally.evaluation import same_problems
from tally.extractor import extract_invoice
from tally.matching import find_exceptions
from tally.models import Case, ExpectedException, Invoice
from tally.pdf_reader import read_pdf_text

load_dotenv()

FOLDERS = {"known": Path("data"), "holdout": Path("data/holdout")}

if len(sys.argv) != 2 or sys.argv[1] not in FOLDERS:
    sys.exit("Use known or holdout.")

name = sys.argv[1]
folder = FOLDERS[name]
dataset_name = f"tally-{name}-invoices"


def load_examples() -> list[dict]:
    """Split each case into what Tally sees and the correct answers."""
    examples = []
    for path in sorted((folder / "cases").glob("*.json")):
        case = json.loads(path.read_text(encoding="utf-8"))
        answers = {
            "invoice": case.pop("invoice"),
            "problems": case.pop("expected_exceptions"),
        }
        pdf_path = (folder / "pdfs" / f"{path.stem}.pdf").as_posix()
        examples.append(
            {"inputs": {"case": case, "pdf_path": pdf_path}, "outputs": answers}
        )
    return examples


def run_tally(inputs: dict) -> dict:
    """Read one PDF and find its problems."""
    time.sleep(10)
    invoice = extract_invoice(read_pdf_text(Path(inputs["pdf_path"])))
    case = Case.model_validate(
        {
            **inputs["case"],
            "invoice": invoice.model_dump(mode="json"),
            "expected_exceptions": [],
        }
    )
    found = find_exceptions(
        case.invoice, case.purchase_orders, case.deliveries, case.past_invoices
    )
    return {
        "invoice": invoice.model_dump(mode="json"),
        "problems": [problem.model_dump(mode="json") for problem in found],
    }


def correct_invoice(outputs: dict, reference_outputs: dict) -> bool:
    """Was the PDF read correctly?"""
    found = Invoice.model_validate(outputs["invoice"])
    return found == Invoice.model_validate(reference_outputs["invoice"])


def correct_problems(outputs: dict, reference_outputs: dict) -> bool:
    """Were the right problems found, with the right amounts?"""
    found = [ExpectedException.model_validate(p) for p in outputs["problems"]]
    expected = [
        ExpectedException.model_validate(p) for p in reference_outputs["problems"]
    ]
    return same_problems(found, expected)


client = Client()

if not client.has_dataset(dataset_name=dataset_name):
    dataset = client.create_dataset(dataset_name=dataset_name)
    client.create_examples(dataset_id=dataset.id, examples=load_examples())

client.evaluate(
    run_tally,
    data=dataset_name,
    evaluators=[correct_invoice, correct_problems],
    experiment_prefix=f"{name}-invoices",
)