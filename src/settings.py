"""M3: read secrets and run the password gate. No Streamlit import, so it can be unit tested.

Settings are looked up in Streamlit secrets first (st.secrets, i.e.
.streamlit/secrets.toml locally or the app's Secrets box on Streamlit
Community Cloud), then in environment variables.

  RISK_CHECKER_API_KEY  the Claude API key (ANTHROPIC_API_KEY is also accepted,
                        as in M2). Never displayed or logged.
  APP_PASSWORD          if set, nothing runs until it is entered correctly.
                        If not set (local use), the app runs with a warning.
  CLAUDE_MODEL          optional model override.
"""

from __future__ import annotations

import hmac
from collections.abc import Mapping

from src.classify import API_KEY_ENV_VARS

PASSWORD_NAME = "APP_PASSWORD"

# Gate states
GATE_OPEN_NO_PASSWORD = "open: no password set"
GATE_LOCKED = "locked"
GATE_UNLOCKED = "unlocked"


def read_setting(name: str, secrets=None, environ: Mapping[str, str] | None = None) -> str | None:
    """Value of `name` from secrets, else from environ; None if unset or blank.

    `secrets` is st.secrets or any mapping. Reading st.secrets raises when no
    secrets file exists, so any error there counts as "not set".
    """
    if secrets is not None:
        try:
            value = secrets.get(name)
        except Exception:
            value = None
        if value is not None and str(value).strip():
            return str(value).strip()
    if environ is not None:
        value = environ.get(name, "")
        if value and value.strip():
            return value.strip()
    return None


def get_api_key(secrets=None, environ=None) -> str | None:
    for name in API_KEY_ENV_VARS:
        key = read_setting(name, secrets, environ)
        if key:
            return key
    return None


def get_password(secrets=None, environ=None) -> str | None:
    return read_setting(PASSWORD_NAME, secrets, environ)


def password_matches(entered: str | None, expected: str) -> bool:
    """Constant-time comparison so the check does not leak how much matched."""
    if entered is None:
        return False
    return hmac.compare_digest(entered.encode("utf-8"), expected.encode("utf-8"))


def gate_state(expected_password: str | None, unlocked: bool) -> str:
    """What the app should do: run with a warning, ask for the password, or run."""
    if not expected_password:
        return GATE_OPEN_NO_PASSWORD
    return GATE_UNLOCKED if unlocked else GATE_LOCKED


def make_client(api_key: str):
    """The real Claude client. Unit tests replace this function with a fake."""
    import anthropic  # imported here so unit tests never need it

    return anthropic.Anthropic(api_key=api_key)


def scrub(text: str, *secrets_to_hide: str | None) -> str:
    """Remove secret values from a message before it is shown on screen."""
    for s in secrets_to_hide:
        if s:
            text = text.replace(s, "[hidden]")
    return text
