"""Screen text (English / Spanish), Spanish rule texts and the translation call. No real API."""

import json
import string
from pathlib import Path

import pytest

from src.classify import build_user_message, load_rules
from src.dashboard import summary_sentence
from src.i18n import EN, ES, LANGS, STRINGS, t, tn
from src.translate import TranslateError, translate_to_spanish
from tests.conftest import FakeClient

ROOT = Path(__file__).resolve().parent.parent


def placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}


def test_every_key_exists_in_both_languages():
    assert set(LANGS) == {"en", "es"}
    assert set(EN) == set(ES)


@pytest.mark.parametrize("lang", LANGS)
def test_no_empty_strings(lang):
    empty = [k for k, v in STRINGS[lang].items() if not isinstance(v, str) or not v.strip()]
    assert empty == []


def test_same_placeholders_in_both_languages():
    different = {k for k in EN if placeholders(EN[k]) != placeholders(ES[k])}
    assert different == set()


def test_spanish_wording_asked_for():
    assert t("sev_badge_high", "es") == "RIESGO ALTO"
    assert t("sev_badge_medium", "es") == "RIESGO MEDIO"
    assert t("sev_badge_low", "es") == "RIESGO BAJO"
    assert t("english_kept_note", "es") == ("El texto del contrato y la redacción sugerida se mantienen "
                                            "en inglés porque el contrato está en inglés.")
    assert t("machine_translation", "es") == "Traducción automática"
    assert t("footer_translation", "es") == "Traducción automática; no revisada por un traductor."
    assert "inglés" in t("pdf_english_note", "es")
    assert tn("chart_risky", 1, "es") == "1 cláusula de riesgo"
    assert t("tab_overview", "fr") == "Overview"  # unknown language falls back to English


def test_summary_sentence_in_spanish():
    assert summary_sentence({"high": 5, "medium": 2, "low": 0}, 7, 2, 4, "es") == (
        "7 cláusulas de riesgo encontradas: 5 de riesgo alto, 2 de riesgo medio. "
        "2 cláusulas más son dudosas: que las revise una persona. "
        "Cada cita mostrada coincide con el texto del contrato; "
        "4 hallazgos de la IA fueron rechazados por las comprobaciones.")
    assert summary_sentence({"high": 0, "medium": 0, "low": 0}, 0, 0, 0, "es") == "No se encontraron cláusulas de riesgo."


# ------------------------------------------------------------------ Spanish rule texts in rules.yaml

def test_every_rule_has_spanish_display_texts():
    for rule in load_rules(ROOT / "data" / "rules.yaml"):
        assert rule["name_es"].strip() and rule["explanation_es"].strip(), rule["id"]
        if rule.get("source_label"):
            assert rule["source_label_es"].strip(), rule["id"]


def test_displayed_explanations_are_general_not_tied_to_the_sample():
    """The "In general" texts must suit any contract: no deadlines, amounts or percentages."""
    for rule in load_rules(ROOT / "data" / "rules.yaml"):
        shown_en = rule.get("explanation") or rule["why_it_hurts_the_sub"]
        for text in (shown_en, rule["explanation_es"], rule["name"], rule["name_es"]):
            assert not any(ch.isdigit() for ch in text), (rule["id"], text)


def test_short_claim_notice_explanation_is_deadline_neutral():
    from src.report import _item
    rule = next(r for r in load_rules(ROOT / "data" / "rules.yaml") if r["id"] == "short_claim_notice")
    item = _item({"rule_id": rule["id"], "severity": "high", "status": "flagged", "section": "1",
                  "page": 1, "quote": "q"}, rule)
    assert item.why_it_hurts_general.startswith("On a busy job it is easy to miss a very short deadline "
                                                "of a few hours or days")
    assert "48" not in item.why_it_hurts_general and "48" not in item.why_it_hurts_general_es
    # The text sent to the AI is unchanged.
    assert "48-hour deadline" in rule["why_it_hurts_the_sub"]


def test_spanish_display_texts_are_never_sent_to_the_ai():
    rules = load_rules(ROOT / "data" / "rules.yaml")
    message = build_user_message([{"section": "1.1", "text": "x"}], rules)
    for rule in rules:
        assert rule["name_es"] not in message
        assert rule["explanation_es"].split(".")[0] not in message
    assert "name_es" not in message and "explanation_es" not in message
    assert '"explanation"' not in message and "very short deadline of a few hours" not in message


# ------------------------------------------------------------------ translation call (fake client)

def test_translate_sends_only_unique_sentences_and_keeps_order():
    client = FakeClient([json.dumps({"translations": ["Uno.", "Dos."]})])
    out = translate_to_spanish(["One.", "Two.", "One.", ""], client, model="m")
    assert out == ["Uno.", "Dos.", "Uno.", ""]
    assert len(client.calls) == 1
    sent = json.loads(client.calls[0]["messages"][0]["content"])
    assert sent == {"sentences": ["One.", "Two."]}
    assert client.calls[0]["model"] == "m"


@pytest.mark.parametrize("reply", [
    "not json",
    json.dumps({"translations": ["Solo una."]}),     # wrong count
    json.dumps({"translations": ["", "Dos."]}),       # empty sentence
    json.dumps({"other": []}),
])
def test_translate_rejects_unusable_replies(reply):
    with pytest.raises(TranslateError):
        translate_to_spanish(["One.", "Two."], FakeClient([reply]))


def test_translate_with_nothing_to_translate_makes_no_call():
    client = FakeClient(["unused"])
    assert translate_to_spanish(["", "  "], client) == ["", "  "]
    assert client.calls == []
