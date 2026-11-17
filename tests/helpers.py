"""Shared code for the test files: loading cases and keyword checks."""

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = PROJECT_ROOT / "tests" / "data" / "cases.json"
RESULTS_DIR = PROJECT_ROOT / "results"


def load_cases() -> list[dict]:
    with open(CASES_PATH, encoding="utf-8") as file:
        return json.load(file)


def check_keywords(case: dict, bot_answer: str) -> list[str]:
    """Return a list of problems. An empty list means the keyword checks passed."""
    answer_lower = bot_answer.lower()
    problems = []

    for term in case.get("must_contain", []):
        if term.lower() not in answer_lower:
            problems.append(f"missing expected term: {term!r}")

    for term in case.get("must_not_contain", []):
        if term.lower() in answer_lower:
            problems.append(f"contains forbidden term: {term!r}")

    return problems


def write_report(path: Path, report: dict) -> None:
    path.parent.mkdir(exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)
