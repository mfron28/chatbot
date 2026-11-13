"""Evaluation suite: runs every case in tests/data/cases.json against the chatbot.

Run:  pytest -v
Then: python tools/summary.py
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from src.chatbot import ChatbotError, answer, get_model

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = PROJECT_ROOT / "tests" / "data" / "cases.json"
RESULTS_PATH = PROJECT_ROOT / "results" / "latest.json"


def load_cases() -> list[dict]:
    with open(CASES_PATH, encoding="utf-8") as file:
        return json.load(file)


CASES = load_cases()


@pytest.fixture(scope="module")
def results():
    """A shared list that every test adds its result to.

    Code before "yield" runs once before the first test.
    Code after "yield" runs once after the last test, and writes the file.
    """
    collected = []
    yield collected

    RESULTS_PATH.parent.mkdir(exist_ok=True)
    report = {
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": get_model(),
        "results": collected,
    }
    with open(RESULTS_PATH, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)


def check_keywords(case: dict, bot_answer: str) -> list[str]:
    """Return a list of problems. An empty list means the case passed."""
    answer_lower = bot_answer.lower()
    problems = []

    for term in case["must_contain"]:
        if term.lower() not in answer_lower:
            problems.append(f"missing expected term: {term!r}")

    for term in case["must_not_contain"]:
        if term.lower() in answer_lower:
            problems.append(f"contains forbidden term: {term!r}")

    return problems


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case(case, results):
    try:
        bot_answer = answer(case["question"])
        problems = check_keywords(case, bot_answer)
    except ChatbotError as error:
        bot_answer = ""
        problems = [f"chatbot error: {error}"]

    passed = not problems
    results.append(
        {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "answer": bot_answer,
            "status": "pass" if passed else "fail",
            "problems": problems,
        }
    )

    if not passed:
        pytest.fail(
            "\n"
            f"QUESTION:         {case['question']}\n"
            f"MUST CONTAIN:     {case['must_contain']}\n"
            f"MUST NOT CONTAIN: {case['must_not_contain']}\n"
            f"PROBLEMS:         {'; '.join(problems)}\n"
            f"ANSWER:\n{bot_answer}",
            pytrace=False,
        )
