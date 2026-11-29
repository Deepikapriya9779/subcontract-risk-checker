"""M3 Spanish screen: translate the AI's "why it hurts you" sentences in ONE call.

This is a separate call from the classification (src/classify.py), whose
prompt is not changed. It is made only when the user switches the screen to
Spanish, and the app caches the result for the report, so it runs at most
once per report. If it fails, the screen shows the English sentences.

Only the AI's one-sentence reasons are sent; never the contract quotes or the
suggested wording (those stay in English on purpose). No Streamlit import.
"""

from __future__ import annotations

import json

from src.classify import DEFAULT_MODEL

MAX_TOKENS = 4000

SYSTEM_PROMPT = """\
You translate short plain-English sentences for a construction subcontractor
into clear, neutral Spanish (as used in the United States). Keep the meaning
exact and the tone plain. Keep section numbers, statute citations (such as
NRS 624.628), numbers, percentages and amounts unchanged. Translate every
sentence; do not add, drop, merge or explain sentences.

Reply with JSON only: {"translations": [...]} with exactly one Spanish
sentence per input sentence, in the same order."""

OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {"translations": {"type": "array", "items": {"type": "string"}}},
    "required": ["translations"],
    "additionalProperties": False,
}


class TranslateError(RuntimeError):
    """The translation call failed or returned something unusable."""


def translate_to_spanish(sentences: list[str], client, model: str | None = None) -> list[str]:
    """Spanish versions of `sentences`, same order. Raises TranslateError on any problem.

    `client` is anything with `.messages.create(**kwargs)`; tests pass a fake.
    """
    unique = list(dict.fromkeys(s.strip() for s in sentences if s and s.strip()))
    if not unique:
        return list(sentences)
    response = client.messages.create(
        model=model or DEFAULT_MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": json.dumps({"sentences": unique}, ensure_ascii=False)}],
        output_config={"format": {"type": "json_schema", "schema": OUTPUT_SCHEMA}},
    )
    stop_reason = getattr(response, "stop_reason", None)
    if stop_reason in ("refusal", "max_tokens"):
        raise TranslateError(f"The translation stopped early ({stop_reason}).")
    text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
    try:
        out = json.loads(text)["translations"]
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        raise TranslateError("The translation reply was not the expected JSON.") from exc
    if (not isinstance(out, list) or len(out) != len(unique)
            or not all(isinstance(x, str) and x.strip() for x in out)):
        raise TranslateError("The translation reply did not have one sentence per input.")
    lookup = dict(zip(unique, (x.strip() for x in out)))
    return [lookup.get((s or "").strip(), s) for s in sentences]
