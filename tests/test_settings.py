"""M3 settings and password gate logic (no Streamlit, no API)."""

import pytest

from src import settings as s


class RaisingSecrets:
    """Like st.secrets when no secrets.toml exists: every read raises."""

    def get(self, name, default=None):
        raise FileNotFoundError("no secrets file")


def test_secrets_win_over_environment():
    assert s.read_setting("APP_PASSWORD", {"APP_PASSWORD": "from-secrets"}, {"APP_PASSWORD": "env"}) == "from-secrets"


def test_environment_used_when_secret_missing_blank_or_unreadable():
    env = {"APP_PASSWORD": "from-env"}
    assert s.read_setting("APP_PASSWORD", {}, env) == "from-env"
    assert s.read_setting("APP_PASSWORD", {"APP_PASSWORD": "   "}, env) == "from-env"
    assert s.read_setting("APP_PASSWORD", RaisingSecrets(), env) == "from-env"
    assert s.read_setting("APP_PASSWORD", None, env) == "from-env"


def test_unset_or_blank_is_none():
    assert s.read_setting("APP_PASSWORD", {}, {}) is None
    assert s.read_setting("APP_PASSWORD", None, {"APP_PASSWORD": "  "}) is None
    assert s.get_password(RaisingSecrets(), {}) is None


def test_api_key_lookup_order():
    assert s.get_api_key({}, {"RISK_CHECKER_API_KEY": "a", "ANTHROPIC_API_KEY": "b"}) == "a"
    assert s.get_api_key({}, {"ANTHROPIC_API_KEY": "b"}) == "b"
    assert s.get_api_key({"RISK_CHECKER_API_KEY": "sec"}, {"RISK_CHECKER_API_KEY": "env"}) == "sec"
    assert s.get_api_key(None, {}) is None


def test_gate_open_without_password():
    assert s.gate_state(None, unlocked=False) == s.GATE_OPEN_NO_PASSWORD
    assert s.gate_state("", unlocked=False) == s.GATE_OPEN_NO_PASSWORD


def test_gate_locked_until_unlocked():
    assert s.gate_state("pw", unlocked=False) == s.GATE_LOCKED
    assert s.gate_state("pw", unlocked=True) == s.GATE_UNLOCKED


@pytest.mark.parametrize("entered,ok", [
    ("correct horse", True),
    ("correct hors", False),
    ("Correct horse", False),
    ("correct horse ", False),
    ("", False),
    (None, False),
])
def test_password_matches(entered, ok):
    assert s.password_matches(entered, "correct horse") is ok


def test_password_matches_non_ascii():
    assert s.password_matches("pässwörd", "pässwörd")
    assert not s.password_matches("passwort", "pässwörd")


def test_scrub_hides_secrets():
    assert s.scrub("bad key sk-123 again sk-123", "sk-123", None) == "bad key [hidden] again [hidden]"
    assert s.scrub("nothing", None, "") == "nothing"


def test_real_client_is_blocked_in_tests():
    with pytest.raises(AssertionError, match="must not create a real Anthropic client"):
        s.make_client("dummy")
