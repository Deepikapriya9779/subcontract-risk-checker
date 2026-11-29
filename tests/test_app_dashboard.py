"""M3 report screen (Overview and All findings tabs) with Streamlit's AppTest.

The AI client is a fake that returns saved replies; no real API call is made.
"""

import json

import pytest

from src import settings
from src.ui_style import md
from tests.conftest import FakeClient
from tests.test_app import FAKE_KEY, all_text, button, new_app, run_sample_check

EMPTY_REPLY = json.dumps({"findings": []})


@pytest.fixture(autouse=True)
def no_password_in_environment(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)


@pytest.fixture
def checked(monkeypatch, fake_reply_text):
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([fake_reply_text]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    return run_sample_check(new_app())


def markdown_text(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def charts(at):
    return at.get("vega_lite_chart") or at.get("arrow_vega_lite_chart")


def html_bodies(at) -> str:
    return "\n".join(h.proto.body for h in at.html)


def test_both_tabs_render_with_real_numbers(checked):
    at = checked
    assert [t.label for t in at.tabs] == ["Overview", "All findings"]
    assert [(m.label, m.value) for m in at.metric][:3] == [
        ("Clauses read", "84"), ("Risky clauses", "7"), ("High risk", "5")]
    assert at.metric[3].label == "Time taken"
    text = all_text(at)
    assert "2 unsure (have a person check) · 4 rejected by the checks" in text
    assert md("7 risky clauses found: 5 high, 2 medium.") in text  # shown as escaped markdown
    assert "Checked in" in text
    # Overview: page strip and severity bar, a findings table with one row per risky clause.
    assert len(charts(at)) == 2
    assert len(at.dataframe) == 1 and len(at.dataframe[0].value) == 7
    assert list(at.dataframe[0].value.columns) == ["Severity", "Rule", "Section", "Page", "Source",
                                                   "Why it hurts you"]
    # All findings: one card per finding (7 flagged + 2 unsure), each with a copyable wording box.
    assert "Showing **9 of 9** findings" in markdown_text(at)
    assert len(at.code) == 9
    assert "Rejected by the checks (4)" in [e.label for e in at.expander]
    assert FAKE_KEY not in text


def test_severity_filter_changes_showing_count(checked):
    at = checked
    severity = next(p for p in at.pills if p.label == "Severity")
    severity.set_value("high").run()
    assert "Showing **5 of 9** findings" in markdown_text(at)
    assert len(at.code) == 5
    next(p for p in at.pills if p.label == "Severity").set_value("low").run()
    assert "Showing **0 of 9** findings" in markdown_text(at)
    assert "No risky clauses match these filters." in all_text(at)


def test_source_and_keyword_filters(checked):
    at = checked
    next(p for p in at.pills if p.label == "Source").set_value("verified").run()
    assert "Showing **2 of 9** findings" in markdown_text(at)
    next(p for p in at.pills if p.label == "Source").set_value("all").run()
    at.text_input[0].input("lien").run()
    assert "Showing **1 of 9** findings" in markdown_text(at)


def test_reviewed_checkbox_counts_progress(checked):
    at = checked
    assert "0 of 9 reviewed" in all_text(at)
    reviewed = [c for c in at.checkbox if c.label == "Reviewed"]
    assert len(reviewed) == 9
    reviewed[0].check().run()
    assert "1 of 9 reviewed" in all_text(at)
    assert not at.exception


def test_motion_only_on_first_render_of_a_report(checked):
    at = checked
    assert "rc-fade-up" in html_bodies(at)
    assert "prefers-reduced-motion" in html_bodies(at)
    next(p for p in at.pills if p.label == "Severity").set_value("high").run()
    assert "rc-fade-up" not in html_bodies(at)  # filtering does not replay the animation
    assert "Not legal advice" in all_text(at)


def test_empty_state_when_nothing_is_flagged(monkeypatch):
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([EMPTY_REPLY]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    at = run_sample_check(new_app())
    text = all_text(at)
    assert "No risky clauses were flagged." in text
    assert md("No risky clauses found.") in text
    assert not charts(at) and len(at.dataframe) == 0  # no empty charts
    assert [m.value for m in at.metric][:3] == ["84", "0", "0"]
    assert "Showing **0 of 0** findings" in markdown_text(at)
    assert len(at.get("download_button")) == 1
    # The notice is still there.
    assert "Not legal advice" in text and "attorney" in text


def test_choosing_sample_again_clears_report_and_tabs(checked):
    at = checked
    button(at, "Use the sample contract").click().run()
    assert len(at.tabs) == 0 and len(at.metric) == 0
