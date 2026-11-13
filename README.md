# Support Bot Evals

A small customer-support chatbot for a demo online store (clothes, home items, bags, and creams),
plus an automated evaluation suite that tests it for correctness,
hallucinations, adversarial attacks, consistency, and regressions.

The chatbot is the subject. The evaluation suite is the deliverable.

Stack: Python, pytest, Google Gemini API (free tier).

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then paste your Gemini API key into .env
```

## Run the tests

```bash
pytest
```

More documentation will be added as the project grows (see PLAN.md).
