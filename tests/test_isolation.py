"""The test suite ignores a developer's real secrets.toml and real keys in the environment.

Without the autouse `isolated_settings` fixture in conftest.py, a real
.streamlit/secrets.toml (or ~/.streamlit/secrets.toml) would win over the
tests' own settings, and tests such as test_missing_api_key_is_explained would
fail on a laptop that has one. No real API call is made here.
"""

import os
import subprocess
import sys
from pathlib import Path

import streamlit.config as st_config
from streamlit.runtime.secrets import Secrets

from tests.conftest import APP_SETTINGS, ORIGINAL_SECRETS_PARSE
from tests.test_app import all_text, button, new_app

ROOT = Path(__file__).resolve().parent.parent
FILE_KEY = "sk-ant-from-a-local-secrets-file-NOT-REAL"
FILE_PASSWORD = "password-from-a-local-secrets-file"


def write_secrets(folder: Path) -> Path:
    path = folder / ".streamlit" / "secrets.toml"
    path.parent.mkdir(parents=True)
    path.write_text(f'RISK_CHECKER_API_KEY = "{FILE_KEY}"\nAPP_PASSWORD = "{FILE_PASSWORD}"\n', encoding="utf-8")
    return path


def test_a_local_secrets_file_is_ignored(tmp_path, monkeypatch):
    secrets_file = write_secrets(tmp_path)
    real_get_option = st_config.get_option
    monkeypatch.setattr(st_config, "get_option",
                        lambda key: [str(secrets_file)] if key == "secrets.files" else real_get_option(key))

    # The setup is real: Streamlit's own loader would read the key and password from that file...
    probe = Secrets()
    try:
        loaded = ORIGINAL_SECRETS_PARSE(probe)
        assert loaded["RISK_CHECKER_API_KEY"] == FILE_KEY and loaded["APP_PASSWORD"] == FILE_PASSWORD
    finally:
        probe._reset()  # also removes what Streamlit copied into os.environ
    assert "RISK_CHECKER_API_KEY" not in os.environ

    # ...but the app under test sees neither: no password gate, and "no API key".
    at = new_app().run()
    assert not at.exception
    assert not any(t.label == "Password" for t in at.text_input)
    button(at, "Use the sample contract").click().run()
    button(at, "Check contract").click().run()
    text = all_text(at)
    assert "No API key is set" in text
    assert FILE_KEY not in text and len(at.get("download_button")) == 0
    for name in APP_SETTINGS:
        assert name not in os.environ


def test_suite_passes_with_a_real_looking_secrets_file_and_env_keys(tmp_path):
    """The two tests that failed on a laptop with a real secrets.toml, run in a fresh process.

    pytest runs from a folder that has .streamlit/secrets.toml with a key (Streamlit reads
    the project secrets file relative to the working directory, as on a laptop), and with
    keys and a password in the environment. The repository itself is not touched.
    """
    write_secrets(tmp_path)  # tmp_path/.streamlit/secrets.toml
    env = {
        **os.environ,
        "RISK_CHECKER_API_KEY": "sk-ant-from-the-environment-NOT-REAL",
        "ANTHROPIC_API_KEY": "sk-ant-also-from-the-environment-NOT-REAL",
        "APP_PASSWORD": "password-from-the-environment",
    }
    tests = [f"{ROOT / 'tests' / 'test_app.py'}::{name}" for name in (
        "test_missing_api_key_is_explained",
        "test_api_error_never_shows_the_key",
        "test_first_screen_without_password_shows_notice_but_no_warning",
    )]
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(ROOT), *tests],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=300,
    )
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-3000:]
    assert "3 passed" in result.stdout
