"""Step 2 (AI): ask Claude which clauses match a rule in rules.yaml.

One API call per contract. The AI's job is kept small: for each risky clause
it returns the section, rule_id, an exact quote, a one-sentence reason and a
confidence. Everything that can be checked by code (is the quote real, is the
rule real, what is the severity, which page) is done in src/verify.py.

Only the rule fields needed to recognise a clause are sent (id, name,
plain_meaning, why_it_hurts_the_sub, signals). Severity, sources and notes are
not sent: severity must come from rules.yaml, and the notes mention the sample
contract's section numbers, which would leak the answer key.

Settings (environment variables):
  RISK_CHECKER_API_KEY  the API key; read first (never printed)
  ANTHROPIC_API_KEY     used when RISK_CHECKER_API_KEY is not set (never printed)
  CLAUDE_MODEL          model name, default claude-sonnet-5-5
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

DEFAULT_MODEL = "claude-sonnet-5-5"
API_KEY_ENV_VARS = ("RISK_CHECKER_API_KEY", "ANTHROPIC_API_KEY")  # first one set wins
MAX_TOKENS = 16000
CONFIDENCE_LEVELS = ["high", "medium", "low"]
RULE_FIELDS_FOR_AI = ("id", "name", "plain_meaning", "why_it_hurts_the_sub", "signals")

SYSTEM_PROMPT = """\
You review construction subcontracts for a SUBCONTRACTOR before it signs.
You will get a list of risk rules and the contract split into clauses, each
with its section label.

For each clause that actually creates the risk a rule describes, return one
finding. A clause that matches two rules gives two findings. Clauses that match
no rule must not be returned. Do not flag a clause only because it shares words
with a rule's signals: a routine deadline, a fair payment term or a scheduling
detail is not a risk. Judge what the clause does to the subcontractor.

For each finding:
- section: the clause's section label exactly as given.
- rule_id: the id of the matching rule, exactly as given.
- quote: copy, character for character, one continuous passage from that
  clause's text that shows the risk (usually one sentence). No ellipses, no
  paraphrase, no added or changed words.
- reason: one plain-English sentence a non-lawyer can understand, saying why
  this clause is risky for the subcontractor.
- confidence: "high", "medium" or "low". Use "low" when you are unsure the
  clause really matches the rule.

Reply with JSON only."""


def output_schema(rule_ids: list[str]) -> dict:
    return {
        "type": "object",
        "properties": {
            "findings": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "section": {"type": "string"},
                        "rule_id": {"type": "string", "enum": rule_ids},
                        "quote": {"type": "string"},
                        "reason": {"type": "string"},
                        "confidence": {"type": "string", "enum": CONFIDENCE_LEVELS},
                    },
                    "required": ["section", "rule_id", "quote", "reason", "confidence"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["findings"],
        "additionalProperties": False,
    }


class ClassifyError(RuntimeError):
    """The AI call failed or returned something that is not usable JSON."""


@dataclass
class ClassifyResult:
    findings: list[dict]
    model_requested: str
    model_served: str | None
    temperature: str  # what happened with temperature 0, for the report
    stop_reason: str | None
    usage: dict = field(default_factory=dict)
    raw_text: str = ""


def load_rules(rules_path: str | Path) -> list[dict]:
    with open(rules_path, encoding="utf-8") as f:
        return yaml.safe_load(f)["rules"]


def build_user_message(clauses: list[dict], rules: list[dict]) -> str:
    rules_for_ai = [{k: r[k] for k in RULE_FIELDS_FOR_AI if k in r} for r in rules]
    clauses_for_ai = [{"section": c["section"], "text": c["text"]} for c in clauses]
    return (
        "<rules>\n" + json.dumps(rules_for_ai, indent=1, ensure_ascii=False) + "\n</rules>\n\n"
        "<contract_clauses>\n" + json.dumps(clauses_for_ai, indent=1, ensure_ascii=False)
        + "\n</contract_clauses>\n\n"
        "Find the clauses that match a rule and return the findings as JSON."
    )


def get_api_key() -> str:
    """Return the API key from the first variable in API_KEY_ENV_VARS that is set.

    The key itself is never printed or put in an error message.
    """
    for name in API_KEY_ENV_VARS:
        key = os.environ.get(name, "").strip()
        if key:
            return key
    raise ClassifyError("No API key: neither RISK_CHECKER_API_KEY nor ANTHROPIC_API_KEY is set.")


def make_client():
    """Create the real API client. Raises ClassifyError if no key is set."""
    key = get_api_key()
    import anthropic  # imported here so unit tests never need it

    return anthropic.Anthropic(api_key=key)


def _is_temperature_rejection(exc: Exception) -> bool:
    try:
        import anthropic
    except ImportError:  # pragma: no cover
        return False
    if not isinstance(exc, anthropic.BadRequestError):
        return False
    msg = str(exc).lower()
    return "temperature" in msg or "sampling" in msg


def classify(clauses: list[dict], rules: list[dict], client=None, model: str | None = None) -> ClassifyResult:
    """Send all clauses and rules to Claude in one call and return its findings.

    `client` is anything with a `.messages.create(**kwargs)` method; unit
    tests pass a fake one so no real API call is made.
    """
    model = model or os.environ.get("CLAUDE_MODEL") or DEFAULT_MODEL
    if client is None:
        client = make_client()

    params = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "system": SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": build_user_message(clauses, rules)}],
        "output_config": {
            "format": {"type": "json_schema", "schema": output_schema([r["id"] for r in rules])}
        },
    }

    # Temperature 0 was requested. Newer models (including claude-sonnet-5-5)
    # reject any non-default temperature with a 400; in that case the request
    # is sent once more without it, and the report says so.
    temperature_note = "0"
    try:
        response = client.messages.create(temperature=0, **params)
    except Exception as exc:  # noqa: BLE001 - re-raised unless it is the temperature 400
        if not _is_temperature_rejection(exc):
            raise
        temperature_note = "0 rejected by this model; sent without temperature"
        response = client.messages.create(**params)

    stop_reason = getattr(response, "stop_reason", None)
    if stop_reason == "refusal":
        details = getattr(response, "stop_details", None)
        raise ClassifyError(f"The model declined the request (refusal): {details}")
    if stop_reason == "max_tokens":
        raise ClassifyError(f"The reply was cut off at max_tokens={MAX_TOKENS}; JSON is incomplete.")

    text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ClassifyError(f"The reply was not valid JSON: {exc}") from exc
    if not isinstance(data, dict) or not isinstance(data.get("findings"), list):
        raise ClassifyError('The reply JSON has no "findings" list.')

    usage = getattr(response, "usage", None)
    usage_dict = {}
    if usage is not None:
        for k in ("input_tokens", "output_tokens"):
            if getattr(usage, k, None) is not None:
                usage_dict[k] = getattr(usage, k)

    return ClassifyResult(
        findings=data["findings"],
        model_requested=model,
        model_served=getattr(response, "model", None),
        temperature=temperature_note,
        stop_reason=stop_reason,
        usage=usage_dict,
        raw_text=text,
    )
