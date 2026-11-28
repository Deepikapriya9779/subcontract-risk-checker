"""Shared test setup. Unit tests must never reach the real Claude API."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(autouse=True)
def no_real_api(monkeypatch):
    """Remove the API key and make the real client impossible to build."""
    monkeypatch.delenv("RISK_CHECKER_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("CLAUDE_MODEL", raising=False)
    try:
        import anthropic
    except ImportError:
        return

    def _blocked(*args, **kwargs):
        raise AssertionError("unit tests must not create a real Anthropic client")

    monkeypatch.setattr(anthropic, "Anthropic", _blocked)


def fake_response(text: str, stop_reason: str = "end_turn", model: str = "fake-model"):
    return SimpleNamespace(
        content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=text)],
        stop_reason=stop_reason,
        stop_details=None,
        model=model,
        usage=SimpleNamespace(input_tokens=100, output_tokens=50),
    )


class FakeClient:
    """Stands in for anthropic.Anthropic. Returns saved replies in order (the last repeats)."""

    def __init__(self, replies, raise_first=None):
        self.replies = list(replies)
        self.calls = []
        self.raise_first = raise_first
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self.raise_first is not None:
            exc, self.raise_first = self.raise_first, None
            raise exc
        text = self.replies[min(len(self.calls) - 1, len(self.replies) - 1)]
        return fake_response(text)


@pytest.fixture
def fake_reply_text():
    return (FIXTURES / "fake_ai_response.json").read_text(encoding="utf-8")


@pytest.fixture
def fake_findings(fake_reply_text):
    return json.loads(fake_reply_text)["findings"]
