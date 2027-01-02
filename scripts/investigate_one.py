import sys
from pathlib import Path

from dotenv import load_dotenv

from tally.investigator import investigate
from tally.models import Case

load_dotenv()

path = Path("data/cases") / f"{sys.argv[1]}.json"
case = Case.model_validate_json(path.read_text(encoding="utf-8"))
print(investigate(case))