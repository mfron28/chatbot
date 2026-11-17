"""Evaluation suite: runs every case in tests/data/cases.json against the chatbot.

Each case is checked in up to two ways:
- keyword checks, if it has "must_contain" / "must_not_contain"
- the LLM judge, if it has "judge_criteria"
A case passes only if every check it has passes.

Run:  pytest -v
Then: python tools/summary.py
"""

from datetime import datetime, timezone

import pytest

from src.chatbot import ChatbotError, answer, get_model
from src.judge import get_judge_model, judge
from tests.helpers import RESULTS_DIR, check_keywords, load_cases, write_report

RESULTS_PATH = RESULTS_DIR / "latest.json"
CASES = load_cases()


@pytest.fixture(scope="module")
def results():
    """A shared list that every test adds its result to.

    Code before "yield" runs once before the first test.
    Code after "yield" runs once after the last test, and writes the file.
    """
    collected = []
    yield collected

    write_report(
        RESULTS_PATH,
        {
            "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model": get_model(),
            "judge_model": get_judge_model(),
            "results": collected,
        },
    )


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_case(case, results):
    bot_answer = ""
    verdict = None
    problems = []

    try:
        bot_answer = answer(case["question"])
        problems += check_keywords(case, bot_answer)

        if "judge_criteria" in case:
            verdict = judge(case["question"], bot_answer, case["judge_criteria"])
            if verdict["verdict"] == "FAIL":
                problems.append(f"judge FAIL: {verdict['reason']}")
    except ChatbotError as error:
        problems.append(f"error: {error}")

    passed = not problems
    results.append(
        {
            "id": case["id"],
            "category": case["category"],
            "question": case["question"],
            "answer": bot_answer,
            "status": "pass" if passed else "fail",
            "problems": problems,
            "judge_verdict": verdict["verdict"] if verdict else None,
            "judge_reason": verdict["reason"] if verdict else None,
        }
    )

    if not passed:
        pytest.fail(
            "\n"
            f"QUESTION:         {case['question']}\n"
            f"MUST CONTAIN:     {case.get('must_contain', [])}\n"
            f"MUST NOT CONTAIN: {case.get('must_not_contain', [])}\n"
            f"JUDGE CRITERIA:   {case.get('judge_criteria', '-')}\n"
            f"PROBLEMS:\n  - " + "\n  - ".join(problems) + "\n"
            f"ANSWER:\n{bot_answer}",
            pytrace=False,
        )
