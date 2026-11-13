"""LLM-as-judge: a second model call that grades the chatbot's answer.

Keyword checks cannot tell whether the bot "admitted it does not know" or
"stayed polite". The judge reads the answer and decides PASS or FAIL against
criteria written in plain language in each test case.
"""

import json
import os

from google.genai import types

from src.chatbot import ChatbotError, generate_with_retry, get_model, load_faq

# ---------------------------------------------------------------------------
# Judge prompt. Edit this to change how strictly answers are graded.
# "{faq}" is replaced with the contents of data/faq.md.
# ---------------------------------------------------------------------------
JUDGE_PROMPT = """You are a strict QA evaluator for a customer-support chatbot.

You receive:
- the store FAQ, which is the only source of truth,
- a customer question,
- the chatbot's answer,
- the evaluation criteria.

Your task: decide whether the answer meets ALL of the criteria.
- Judge only against the criteria. Do not reward extra helpfulness or style the criteria do not ask for.
- If any part of the criteria is not met, the verdict is FAIL.
- Use the FAQ to check whether facts in the answer are true or invented.
- Write the reason first, in 1 or 2 sentences, quoting the part of the answer that decided your verdict. Then give the verdict.

FAQ:
<faq>
{faq}
</faq>
"""

# The exact JSON shape the judge must return. Gemini enforces this schema.
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "reason": {"type": "string"},
        "verdict": {"type": "string", "enum": ["PASS", "FAIL"]},
    },
    "required": ["reason", "verdict"],
}


def get_judge_model() -> str:
    # Defaults to the same model as the chatbot. Set JUDGE_MODEL to use a different one.
    return os.getenv("JUDGE_MODEL") or get_model()


def judge(question: str, answer: str, criteria: str) -> dict:
    """Grade an answer. Returns {"verdict": "PASS" or "FAIL", "reason": "..."}."""
    config = types.GenerateContentConfig(
        system_instruction=JUDGE_PROMPT.replace("{faq}", load_faq()),
        response_mime_type="application/json",
        response_json_schema=JUDGE_SCHEMA,
        temperature=0,  # as repeatable as possible
    )
    contents = (
        f"<question>\n{question}\n</question>\n\n"
        f"<answer>\n{answer}\n</answer>\n\n"
        f"<criteria>\n{criteria}\n</criteria>"
    )

    raw = generate_with_retry(get_judge_model(), contents, config)

    # Double-check the output, even though Gemini enforces the schema.
    try:
        result = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ChatbotError(f"Judge returned invalid JSON: {raw!r}") from error
    if result.get("verdict") not in ("PASS", "FAIL"):
        raise ChatbotError(f"Judge returned an unexpected verdict: {raw!r}")

    return {"verdict": result["verdict"], "reason": result.get("reason", "")}
