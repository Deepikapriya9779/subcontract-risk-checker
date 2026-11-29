"""M3: read secrets and run the password gate. No Streamlit import, so it can be unit tested.

Settings are looked up in Streamlit secrets first (st.secrets, i.e.
.streamlit/secrets.toml locally or the app's Secrets box on Streamlit
Community Cloud), then in environment variables.

  RISK_CHECKER_API_KEY  the Claude API key (ANTHROPIC_API_KEY is also accepted,
                        as in M2). Never displayed or logged.
  APP_PASSWORD          if set, nothing runs until it is entered correctly.
                        If not set (local use), the app runs with a warning.
  REQUIRE_PASSWORD      "true" makes a missing APP_PASSWORD an error: the app
                        shows a "not set up" message and runs nothing. It is
                        on automatically on Streamlit Community Cloud (so a
                        forgotten password can never leave the deployed app
                        open) and off on your own computer. "false" turns it off.
  CLAUDE_MODEL          optional model override.
  MAX_CHECKS_PER_SESSION, MAX_CHECKS_PER_DAY   optional limits (src/limits.py).
"""

from __future__ import annotations

import hmac
import ntpath
import os
import posixpath
import re
from collections.abc import Mapping
from pathlib import Path

from src.classify import API_KEY_ENV_VARS

PASSWORD_NAME = "APP_PASSWORD"
REQUIRE_PASSWORD_NAME = "REQUIRE_PASSWORD"

# Streamlit Community Cloud checks the repository out under this folder.
CLOUD_APP_ROOT = "/mount/src/"

# Real API calls: a stalled call must not keep the screen spinning for long.
# (The SDK default is 10 minutes per try and 2 retries, i.e. up to ~30 minutes.)
API_TIMEOUT_SECONDS = 180
API_MAX_RETRIES = 1

# Gate states
GATE_OPEN_NO_PASSWORD = "open: no password set"
GATE_LOCKED = "locked"
GATE_UNLOCKED = "unlocked"
GATE_NOT_SET_UP = "blocked: a password is required but none is set"

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}
# Anything that looks like an Anthropic key, even a partial one in an error message.
_KEY_LIKE = re.compile(r"sk-ant-[A-Za-z0-9_\-]{4,}")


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


def _posix_form(app_path: str | Path) -> str:
    """The path as a POSIX string, the same on every platform.

    Backslashes become "/", a Windows drive ("C:") is dropped and "." / ".."
    are collapsed as text. Path.resolve() is not used for this: on Windows it
    puts the current drive in front ("/mount/src/app.py" -> "C:\\mount\\src\\app.py"),
    which is why the Cloud check used to fail there. A relative path is made
    absolute first (app.py passes an already-resolved path, so on Linux the
    result is the same as before).
    """
    raw = str(app_path)
    if not (raw.startswith(("/", "\\")) or ntpath.splitdrive(raw)[0]):
        raw = os.path.abspath(raw)
    _drive, rest = ntpath.splitdrive(raw.replace("\\", "/"))
    return posixpath.normpath(rest or "/")


def running_on_streamlit_cloud(app_path: str | Path) -> bool:
    return _posix_form(app_path).startswith(CLOUD_APP_ROOT)


def password_required(secrets=None, environ=None, app_path: str | Path | None = None) -> bool:
    """REQUIRE_PASSWORD if set to a yes/no value; otherwise True only on Streamlit Community Cloud."""
    value = (read_setting(REQUIRE_PASSWORD_NAME, secrets, environ) or "").lower()
    if value in _TRUE:
        return True
    if value in _FALSE:
        return False
    return app_path is not None and running_on_streamlit_cloud(app_path)


def password_matches(entered: str | None, expected: str) -> bool:
    """Constant-time comparison so the check does not leak how much matched."""
    if entered is None:
        return False
    return hmac.compare_digest(entered.encode("utf-8"), expected.encode("utf-8"))


def gate_state(expected_password: str | None, unlocked: bool, required: bool = False) -> str:
    """What the app should do: run with a warning, refuse to run, ask for the password, or run."""
    if not expected_password:
        return GATE_NOT_SET_UP if required else GATE_OPEN_NO_PASSWORD
    return GATE_UNLOCKED if unlocked else GATE_LOCKED


def make_client(api_key: str):
    """The real Claude client, with a short timeout. Unit tests replace this function with a fake."""
    import anthropic  # imported here so unit tests never need it

    return anthropic.Anthropic(api_key=api_key, timeout=API_TIMEOUT_SECONDS, max_retries=API_MAX_RETRIES)


def scrub(text: str, *secrets_to_hide: str | None) -> str:
    """Remove secret values (and anything shaped like an Anthropic key) from a message."""
    for s in secrets_to_hide:
        if s:
            text = text.replace(s, "[hidden]")
    return _KEY_LIKE.sub("[hidden]", text)


# What went wrong with an API call, in words the screen can explain (see i18n "err_api_*").
API_ERROR_KINDS = ("timeout", "connection", "rate_limit", "overloaded", "auth", "credit", "model", "other")


def api_error_kind(exc: BaseException) -> str:
    """Sort an exception from the Claude client into one of API_ERROR_KINDS."""
    try:
        import anthropic
    except ImportError:  # pragma: no cover - anthropic is in requirements.txt
        return "other"
    if isinstance(exc, anthropic.APITimeoutError):
        return "timeout"
    if isinstance(exc, anthropic.APIConnectionError):
        return "connection"
    if isinstance(exc, anthropic.RateLimitError):
        return "rate_limit"
    if isinstance(exc, (anthropic.AuthenticationError, anthropic.PermissionDeniedError)):
        return "auth"
    if isinstance(exc, anthropic.NotFoundError):
        return "model"
    if isinstance(exc, anthropic.APIStatusError):
        if getattr(exc, "status_code", 0) in (500, 502, 503, 504, 529):
            return "overloaded"
        if "credit" in str(exc).lower() or "billing" in str(exc).lower():
            return "credit"
    return "other"
