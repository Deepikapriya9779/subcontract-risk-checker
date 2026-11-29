"""M3 screen, driven with Streamlit's AppTest. The AI client is a fake; no real API call."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src import settings
from tests.conftest import FakeClient

APP = str(Path(__file__).resolve().parent.parent / "app.py")
FAKE_KEY = "sk-test-DO-NOT-SHOW-123"
TEXT_ELEMENTS = ("title", "markdown", "caption", "error", "warning", "info", "success", "code",
                 "subheader", "text", "header")


@pytest.fixture(autouse=True)
def no_password_in_environment(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)


def new_app() -> AppTest:
    return AppTest.from_file(APP, default_timeout=60)


def all_text(at: AppTest) -> str:
    parts = []
    for kind in TEXT_ELEMENTS:
        parts += [str(e.value) for e in at.get(kind)]
    parts += [str(e.label) for e in at.get("expander")]
    return "\n".join(parts)


def button(at: AppTest, label: str):
    return next(b for b in at.button if b.label == label)


def run_sample_check(at: AppTest) -> AppTest:
    at.run()
    button(at, "Use the sample contract").click().run()
    button(at, "Check contract").click().run()
    assert not at.exception, at.exception
    return at


# ------------------------------------------------------------------ first screen and password gate

def test_first_screen_without_password_shows_notice_but_no_warning():
    at = new_app().run()
    assert not at.exception
    assert at.title[0].value == "Subcontract Risk Checker"
    text = all_text(at)
    assert "Not legal advice" in text and "attorney" in text
    # The no-password warning goes to the server console only, not the screen.
    assert "No APP_PASSWORD is set" not in text
    assert button(at, "Check contract").disabled  # nothing chosen yet


def test_password_from_secrets_blocks_everything_until_correct():
    at = new_app()
    at.secrets["APP_PASSWORD"] = "open sesame"
    at.run()
    labels = [b.label for b in at.button]
    assert "Check contract" not in labels and "Use the sample contract" not in labels
    assert len(at.text_input) == 1 and at.text_input[0].label == "Password"
    assert "No APP_PASSWORD is set" not in all_text(at)

    at.text_input[0].input("wrong")
    at.button[0].click().run()  # form submit button
    assert "That password is not right." in all_text(at)
    assert "Check contract" not in [b.label for b in at.button]

    at.text_input[0].input("open sesame")
    at.button[0].click().run()
    assert not at.exception
    assert "Check contract" in [b.label for b in at.button]
    assert len(at.text_input) == 0


def test_password_from_environment(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "env-pw")
    at = new_app().run()
    assert at.text_input[0].label == "Password"
    assert "Check contract" not in [b.label for b in at.button]


# ------------------------------------------------------------------ checking the sample with the fake AI

def test_sample_check_shows_ranked_report(monkeypatch, fake_reply_text):
    client = FakeClient([fake_reply_text])
    monkeypatch.setattr(settings, "make_client", lambda key: client)
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)

    at = run_sample_check(new_app())
    assert len(client.calls) == 1
    text = all_text(at)
    assert "Selected: **Sample subcontract \\(invented example\\)**" in text
    assert "84 clauses read, 7 flagged, 2 unsure, 4 rejected by the checks" in text
    assert "Time taken:" in text
    assert "Unsure: have a person check" in text
    assert "few or no numbered sections" not in text
    # Severity is written in words, high before medium.
    assert text.index("HIGH RISK") < text.index("MEDIUM RISK")
    md = "\n".join(m.value for m in at.markdown)
    assert md.index("Section 5\\.3") < md.index("Section C\\-2") < md.index("Section 5\\.5") \
        < md.index("Unsure: have a person check") < md.index("Section 6\\.5")
    assert "Industry practice; no Nevada statute" in text
    assert "Verified\\: checked against the official NRS text\\." in text
    assert "Industry practice; no Nevada statute found for commercial projects" in text
    assert "project owner checked" not in text and "quote check" not in text
    assert "[Read the statute](https://www.leg.state.nv.us/NRS/" in text
    assert any("Contractor shall pay Subcontractor the approved amount" in c.value for c in at.code)
    assert "4 AI findings rejected by the checks" in text
    assert len(at.get("download_button")) == 1
    assert FAKE_KEY not in text


def test_choosing_sample_again_clears_old_report(monkeypatch, fake_reply_text):
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([fake_reply_text]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())
    assert "7 flagged" in all_text(at)
    button(at, "Use the sample contract").click().run()
    assert "7 flagged" not in all_text(at)


def test_missing_api_key_is_explained(monkeypatch):
    at = run_sample_check(new_app())
    assert "No API key is set" in all_text(at)
    assert len(at.get("download_button")) == 0


def test_api_error_never_shows_the_key(monkeypatch, fake_reply_text, caplog):
    client = FakeClient([fake_reply_text], raise_first=RuntimeError(f"auth failed for {FAKE_KEY}"))
    monkeypatch.setattr(settings, "make_client", lambda key: client)
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())
    text = all_text(at)
    # The screen gets a plain sentence, not the raw exception; the log gets the details, key removed.
    assert "Something went wrong while talking to the AI. Please try again. Details are in the server log." in text
    assert "RuntimeError" not in text and "auth failed" not in text
    assert FAKE_KEY not in text
    assert "auth failed for [hidden]" in caplog.text
    assert FAKE_KEY not in caplog.text
