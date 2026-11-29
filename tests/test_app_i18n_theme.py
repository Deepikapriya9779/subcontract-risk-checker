"""Language and theme switches on the screen, with Streamlit's AppTest.

The AI client is a fake: the first reply is the saved classification, the
second is the Spanish translation. No real API call is made.
"""

import json
import re

import pytest

from src import settings
from tests.conftest import FakeClient
from tests.test_app import FAKE_KEY, all_text, new_app, run_sample_check


@pytest.fixture(autouse=True)
def no_password_in_environment(monkeypatch):
    monkeypatch.delenv("APP_PASSWORD", raising=False)


@pytest.fixture
def client(monkeypatch, fake_reply_text):
    fake = FakeClient([fake_reply_text])
    monkeypatch.setattr(settings, "make_client", lambda key: fake)
    monkeypatch.setenv("RISK_CHECKER_API_KEY", FAKE_KEY)
    return fake


def html_text(at) -> str:
    return "\n".join(h.proto.body for h in at.html)


def quotes(at) -> list[str]:
    return re.findall(r'<blockquote class="rc-quote" lang="en">(.*?)</blockquote>', html_text(at))


def wording(at) -> list[str]:
    return [c.value for c in at.code]


def reasons_in_order(at) -> list[str]:
    report = at.session_state["report"]
    return list(dict.fromkeys(i.why_it_hurts for i in report.flagged + report.unsure if i.why_it_hurts))


def switch_language(at, lang: str):
    at.segmented_control(key="lang").set_value(lang).run()
    assert not at.exception, at.exception
    return at


def test_spanish_changes_labels_but_not_quotes_or_wording(client):
    at = run_sample_check(new_app())
    en_quotes, en_wording = quotes(at), wording(at)
    assert len(en_quotes) == 9 and len(en_wording) == 9
    client.replies.append(json.dumps({"translations": [f"ES: {s}" for s in reasons_in_order(at)]}))

    switch_language(at, "es")
    assert [tab.label for tab in at.tabs] == ["Resumen", "Todos los hallazgos"]
    text = all_text(at)
    assert "**No es asesoría legal.**" in text and "abogado" in text
    assert "RIESGO ALTO" in text and "HIGH RISK" not in text
    assert "Pago si me pagan / pago cuando me paguen" in text  # rule name from rules.yaml name_es
    assert "El texto del contrato y la redacción sugerida se mantienen en inglés" in text
    assert "Traducción automática; no revisada por un traductor." in text
    assert "El informe PDF está en inglés por ahora." in text
    # The exact contract quotes and the fairer wording stay in English, unchanged.
    assert quotes(at) == en_quotes
    assert wording(at) == en_wording
    # The AI's sentences are translated and labelled, and "In general" comes from explanation_es.
    body = html_text(at)
    assert "ES: You only get paid if the owner pays" in body
    assert "Traducción automática" in body
    assert "En general: Usted asume el riesgo" in body
    assert len(client.calls) == 2  # classification + one translation call


def test_translation_is_cached_and_called_once(client):
    at = run_sample_check(new_app())
    client.replies.append(json.dumps({"translations": [f"ES: {s}" for s in reasons_in_order(at)]}))
    switch_language(at, "es")
    switch_language(at, "en")
    assert [tab.label for tab in at.tabs] == ["Overview", "All findings"]
    assert "ES: " not in html_text(at)
    switch_language(at, "es")
    next(p for p in at.pills if p.label == "Gravedad").set_value("high").run()
    assert "Mostrando **5 de 9** hallazgos" in "\n".join(m.value for m in at.markdown)
    assert len(client.calls) == 2


def test_failed_translation_shows_english_and_is_not_retried(client):
    at = run_sample_check(new_app())
    client.replies.append("this is not JSON")
    switch_language(at, "es")
    body = html_text(at)
    assert "You only get paid if the owner pays" in body
    assert "No se pudo traducir; se muestra el original en inglés" in body
    at.run()
    switch_language(at, "en")
    switch_language(at, "es")
    assert len(client.calls) == 2


def test_spanish_before_a_check_translates_the_first_screen(client):
    at = switch_language(new_app().run(), "es")
    text = all_text(at)
    assert "Primero suba un PDF" in text
    assert any(b.label == "Revisar contrato" and b.disabled for b in at.button)
    assert len(client.calls) == 0  # nothing to translate, no call


@pytest.mark.parametrize("choice, menu_item", [("dark", "Dark"), ("light", "Light"), ("system", "System")])
def test_theme_choice_renders_without_errors(client, choice, menu_item):
    at = run_sample_check(new_app())
    at.segmented_control(key="theme_en").set_value(choice).run()
    assert not at.exception
    assert at.session_state["theme_choice"] == choice
    assert len(at.tabs) == 2 and len(at.metric) == 4
    if choice != "system":  # system is applied on the first load already
        assert f'stMainMenuItem-theme-{menu_item}' in html_text(at)
    at.run()  # the switch script is sent once per change, not on every rerun
    assert "stMainMenuItem-theme-" not in html_text(at)


def test_theme_choice_survives_a_language_switch(client):
    at = new_app().run()
    at.segmented_control(key="theme_en").set_value("dark").run()
    switch_language(at, "es")
    assert at.segmented_control(key="theme_es").value == "dark"
    assert "stMainMenuItem-theme-" not in html_text(at)  # no re-apply


def test_no_password_warning_on_screen():
    at = new_app().run()
    assert "APP_PASSWORD" not in all_text(at)
    assert "APP_PASSWORD" not in html_text(at)


def test_credit_line_at_the_bottom_in_both_languages(client):
    at = run_sample_check(new_app())
    credits = [h.proto.body for h in at.html if h.proto.body.startswith("<div class=\"rc-credit\">")]
    assert credits == ['<div class="rc-credit">Engineered by Deepika Priya Kuntilla</div>']
    switch_language(at, "es")
    assert "Desarrollado por Deepika Priya Kuntilla" in html_text(at)


def test_credit_line_on_the_password_screen(monkeypatch):
    monkeypatch.setenv("APP_PASSWORD", "pw")
    at = new_app().run()
    assert "Engineered by Deepika Priya Kuntilla" in html_text(at)
