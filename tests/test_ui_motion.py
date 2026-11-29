"""UI motion: reduced-motion support and first-render-only scripts. No real API call."""

import re

import pytest

from src import settings
from src.ui_style import base_css, motion_css, report_script, skeleton_html
from tests.conftest import FakeClient
from tests.test_app import FAKE_KEY, all_text, new_app, run_sample_check


@pytest.fixture(autouse=True)
def no_password_in_environment(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)


@pytest.fixture
def checked(monkeypatch, fake_reply_text):
    monkeypatch.setattr(settings, "make_client", lambda key: FakeClient([fake_reply_text]))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    return run_sample_check(new_app())


def html_bodies(at) -> str:
    return "\n".join(h.proto.body for h in at.html)


# ------------------------------------------------------------------ CSS

def test_motion_css_has_a_reduced_motion_block():
    css = base_css()
    reduce = re.search(r"@media \(prefers-reduced-motion: reduce\) \{(.*?)\n\}", css, re.S)
    assert reduce, "no prefers-reduced-motion: reduce block"
    assert "animation: none !important" in reduce.group(1)
    assert "transition: none !important" in reduce.group(1)
    # Every animation in the always-on CSS sits inside the no-preference block.
    motion = css.split("@media (prefers-reduced-motion: no-preference) {", 1)
    assert len(motion) == 2
    before = motion[0]
    assert "@keyframes" not in before and "animation:" not in before
    # The first-render reveal is wrapped the same way.
    assert motion_css([["rc_head"]]).startswith("<style>@media (prefers-reduced-motion: no-preference)")


def test_running_indicator_is_no_longer_hidden():
    assert "stStatusWidget" not in base_css()


def test_motion_timings_stay_short():
    css = base_css() + motion_css([[("rc_head", 0), ("rc_ov_table", 420)]])
    for ms in re.findall(r"animation: [\w-]+ (\d+)ms", css):
        assert 150 <= int(ms) <= 400, ms
    for ms in re.findall(r"(\d+)ms ease-out", css):
        assert int(ms) <= 400, ms


def test_reveal_accepts_explicit_delays():
    css = motion_css([[("rc_head", 0), ("rc_kpi_0", 80), ("rc_ov_table", 420)]])
    assert ".st-key-rc_kpi_0 { animation: rc-fade-up 260ms var(--rc-ease) 80ms backwards; }" in css
    assert ".st-key-rc_ov_table { animation: rc-fade-up 260ms var(--rc-ease) 420ms backwards; }" in css


def test_copied_note_follows_the_language():
    assert '--rc-copied-text: "Copiado"' in base_css("Copiado")
    assert '--rc-copied-text: "Copied"' in base_css()


def test_skeleton_has_three_hidden_cards():
    html = skeleton_html(3)
    assert html.count('class="rc-skel-card"') == 3 and 'aria-hidden="true"' in html


def test_report_script_counts_to_the_exact_values():
    js = report_script(["84", "7", "5", "12,3 s"])
    assert '"values": ["84", "7", "5", "12,3 s"]' in js
    assert "scrollIntoView" in js and '"smooth"' in js
    assert "prefers-reduced-motion: reduce" in js  # jumps instead of gliding, no count-up


# ------------------------------------------------------------------ app

def test_auto_scroll_only_on_first_render_of_a_report(checked):
    at = checked
    assert html_bodies(at).count("scrollIntoView") == 1
    # Reruns: a filter, a tab-independent checkbox, the language switch and the theme switch.
    next(p for p in at.pills if p.label == "Severity").set_value("high").run()
    assert "scrollIntoView" not in html_bodies(at)
    next(c for c in at.checkbox if c.label == "Reviewed").check().run()
    assert "scrollIntoView" not in html_bodies(at)
    at.segmented_control(key="theme_en").set_value("dark").run()
    assert "scrollIntoView" not in html_bodies(at)
    assert "rc-fade-up" not in html_bodies(at)
    assert "Not legal advice" in all_text(at)
    assert not at.exception


def test_auto_scroll_again_for_a_new_report(checked):
    at = checked
    next(p for p in at.pills if p.label == "Severity").set_value("high").run()
    assert "scrollIntoView" not in html_bodies(at)
    next(b for b in at.button if b.label == "Check contract").click().run()
    assert html_bodies(at).count("scrollIntoView") == 1


def test_skeletons_are_gone_once_results_render(checked):
    at = checked
    assert 'class="rc-skel-card"' not in html_bodies(at)
    assert len(at.tabs) == 2
