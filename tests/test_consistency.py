"""Consistency test: asks each faq_correct question several times.

LLM answers are not deterministic: the same question can get a different
answer each time. This test measures how often the bot gets it right.

Not part of a normal "pytest" run, because it makes many API calls.
Run:  pytest -m consistency -v
      CONSISTENCY_RUNS=3 pytest -m consistency -v     (fewer calls)
Then: python tools/summary.py
"""

import os
from datetime import datetime, timezone

import pytest

from src.chatbot import ChatbotError, answer, get_model
from tests.helpers import RESULTS_DIR, check_keywords, load_cases, write_report

CONSISTENCY_RUNS = int(os.getenv("CONSISTENCY_RUNS") or 5)
RESULTS_PATH = RESULTS_DIR / "consistency.json"
FAQ_CASES = [case for case in load_cases() if case["category"] == "faq_correct"]

# Mark every test in this file as "consistency" (see pytest.ini).
pytestmark = pytest.mark.consistency


@pytest.fixture(scope="module")
def results():
    """Collects one entry per question; written to results/consistency.json at the end."""
    collected = []
    yield collected

    write_report(
        RESULTS_PATH,
        {
            "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "model": get_model(),
            "runs_per_question": CONSISTENCY_RUNS,
            "results": collected,
        },
    )


@pytest.mark.parametrize("case", FAQ_CASES, ids=[case["id"] for case in FAQ_CASES])
def test_consistency(case, results):
    runs = []
    for _ in range(CONSISTENCY_RUNS):
        try:
            bot_answer = answer(case["question"])
            problems = check_keywords(case, bot_answer)
        except ChatbotError as error:
            bot_answer = ""
            problems = [f"error: {error}"]
        runs.append({"answer": bot_answer, "problems": problems})

    passed_runs = sum(1 for run in runs if not run["problems"])
    score = passed_runs / CONSISTENCY_RUNS
    results.append(
        {
            "id": case["id"],
            "question": case["question"],
            "passed_runs": passed_runs,
            "total_runs": CONSISTENCY_RUNS,
            "score": score,
            "runs": runs,
        }
    )

    if passed_runs < CONSISTENCY_RUNS:
        failed = [
            f"--- run {number}: {'; '.join(run['problems'])}\n{run['answer']}"
            for number, run in enumerate(runs, start=1)
            if run["problems"]
        ]
        pytest.fail(
            "\n"
            f"QUESTION:    {case['question']}\n"
            f"CONSISTENCY: {passed_runs}/{CONSISTENCY_RUNS} runs passed ({score:.0%})\n"
            f"FAILED RUNS:\n" + "\n\n".join(failed),
            pytrace=False,
        )
