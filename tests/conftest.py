"""Shared test setup. Unit tests must never reach the real Claude API."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

FIXTURES = Path(__file__).resolve().parent / "fixtures"

# Settings the app reads from secrets.toml or the environment. Tests start with
# none of them; a test that needs one sets it itself (monkeypatch.setenv or
# AppTest's at.secrets[...]).
APP_SETTINGS = ("RISK_CHECKER_API_KEY", "ANTHROPIC_API_KEY", "APP_PASSWORD", "CLAUDE_MODEL",
                "REQUIRE_PASSWORD", "MAX_CHECKS_PER_SESSION", "MAX_CHECKS_PER_DAY")

try:
    from streamlit.errors import StreamlitSecretNotFoundError
    from streamlit.runtime.secrets import Secrets

    ORIGINAL_SECRETS_PARSE = Secrets._parse  # kept so a test can prove a file would be read
except ImportError:  # streamlit not installed: nothing to isolate
    Secrets = None
    ORIGINAL_SECRETS_PARSE = None


def _parse_without_files(self):
    """Stand-in for Secrets._parse: never read secrets.toml from disk.

    Secrets that a test sets on purpose (AppTest's at.secrets) are kept. A
    real .streamlit/secrets.toml or ~/.streamlit/secrets.toml is ignored, and
    nothing from it is copied into os.environ (Streamlit does that on parse).
    """
    if self._secrets is not None:
        return self._secrets
    raise StreamlitSecretNotFoundError("Secrets files are ignored in tests.", error_id="no-secrets-found")


@pytest.fixture(autouse=True)
def isolated_settings(monkeypatch):
    """Ignore any local secrets.toml and any real keys or password in the environment."""
    for name in APP_SETTINGS:
        monkeypatch.delenv(name, raising=False)
    if Secrets is not None:
        import streamlit as st
        from streamlit.runtime import secrets as secrets_module

        monkeypatch.setattr(Secrets, "_parse", _parse_without_files)
        # A fresh, empty st.secrets, in case something parsed a real file earlier.
        fresh = Secrets()
        monkeypatch.setattr(st, "secrets", fresh)
        monkeypatch.setattr(secrets_module, "secrets_singleton", fresh)


@pytest.fixture(autouse=True)
def fresh_daily_limit():
    """The daily check counter is shared by the whole process; start every test at zero."""
    from src import limits

    limits.DAILY.reset()
    yield
    limits.DAILY.reset()


@pytest.fixture(autouse=True)
def no_real_api(monkeypatch, isolated_settings):
    """Make the real client impossible to build (keys are already removed above)."""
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
