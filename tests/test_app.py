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

def test_first_screen_without_password_shows_notice_and_warning():
    at = new_app().run()
    assert not at.exception
    assert at.title[0].value == "Subcontract Risk Checker"
    text = all_text(at)
    assert "Not legal advice" in text and "attorney" in text
    assert "No APP_PASSWORD is set" in text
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


def test_api_error_never_shows_the_key(monkeypatch, fake_reply_text):
    client = FakeClient([fake_reply_text], raise_first=RuntimeError(f"auth failed for {FAKE_KEY}"))
    monkeypatch.setattr(settings, "make_client", lambda key: client)
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())
    text = all_text(at)
    assert "The check failed (RuntimeError): auth failed for [hidden]" in text
    assert FAKE_KEY not in text


# ------------------------------------------------------------------ M3 UI: Dashboard and Full report tabs

def tab_text(tab) -> str:
    parts = []
    for kind in TEXT_ELEMENTS:
        parts += [str(e.value) for e in tab.get(kind)]
    parts += [str(e.label) for e in tab.get("expander")]
    return "\n".join(parts)


def charts_in(node) -> list:
    return node.get("vega_lite_chart")


def test_report_has_dashboard_then_full_report_tab(monkeypatch, fake_reply_text):
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([fake_reply_text]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())

    assert [t.label for t in at.tabs] == ["[01] DASHBOARD", "[02] FULL REPORT"]
    dashboard, full = at.tabs

    # Dashboard: KPI tiles, three charts, the ranked table and the pointer to the full report.
    dash = tab_text(dashboard)
    for label in ("Clauses read", "Flagged", "High", "Medium", "Low", "Unsure",
                  "Rejected by the checks", "Time taken"):
        assert f"{label}</span>" in dash, label
    assert '<span class="rc-value">84</span>' in dash
    assert len(charts_in(dashboard)) == 3
    assert "Nevada statute, not yet verified" in dash and "Industry practice; no Nevada statute" in dash
    assert dash.count("<tr>") == 1 + 7  # header row + one row per flagged clause
    assert dash.index("HIGH RISK") < dash.index("MEDIUM RISK")
    assert "See Full report for the exact wording and fairer wording." in dash
    assert "Contractor shall pay Subcontractor" not in dash  # wording lives in the full report
    assert FAKE_KEY not in dash

    # Full report: the cards, the unsure group and the rejected list, no charts.
    report_text = tab_text(full)
    assert len(charts_in(full)) == 0
    assert "Unsure: have a person check" in report_text
    assert "Section 5\\.3" in report_text and "Section 6\\.5" in report_text
    assert any("Contractor shall pay Subcontractor the approved amount" in c.value for c in full.code)
    assert "4 AI findings rejected by the checks" in report_text

    # The notice, summary line and PDF download stay above the tabs.
    assert "Not legal advice" in all_text(at)
    assert len(at.get("download_button")) == 1


def test_dashboard_empty_state_when_nothing_is_flagged(monkeypatch):
    empty_reply = '{"findings": []}'
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([empty_reply]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())

    dashboard, full = at.tabs
    assert len(charts_in(at)) == 0  # no empty charts anywhere
    dash = tab_text(dashboard)
    assert "Nothing flagged" in dash
    assert "That does not mean the contract is safe." in dash
    assert "<table" not in dash
    assert "That does not mean the contract is safe." in tab_text(full)
