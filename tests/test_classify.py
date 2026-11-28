"""The AI call, tested with a fake client (no real API call)."""

from pathlib import Path

import pytest

from src import classify as cl
from src.extract import extract_clauses
from tests.conftest import FakeClient, fake_response

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def clauses():
    return [c.to_dict() for c in extract_clauses(ROOT / "data" / "sample_subcontract.pdf")]


@pytest.fixture(scope="module")
def rules():
    return cl.load_rules(ROOT / "data" / "rules.yaml")


def test_one_call_with_temperature_0_and_default_model(clauses, rules, fake_reply_text):
    client = FakeClient([fake_reply_text])
    result = cl.classify(clauses, rules, client=client)
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["temperature"] == 0
    assert call["model"] == "claude-sonnet-5-5"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert len(result.findings) == 13
    assert result.temperature == "0"


def test_model_from_env(monkeypatch, clauses, rules, fake_reply_text):
    monkeypatch.setenv("CLAUDE_MODEL", "some-other-model")
    client = FakeClient([fake_reply_text])
    cl.classify(clauses, rules, client=client)
    assert client.calls[0]["model"] == "some-other-model"


def test_all_clauses_sent_but_not_answer_key_hints(clauses, rules, fake_reply_text):
    client = FakeClient([fake_reply_text])
    cl.classify(clauses, rules, client=client)
    msg = client.calls[0]["messages"][0]["content"]
    for c in clauses:
        assert c["section"] in msg
    # Severity, sources and notes stay out of the prompt (notes cite sample sections).
    assert "default_severity" not in msg
    assert "NOT planted" not in msg
    assert "leg.state.nv.us" not in msg


def test_temperature_rejection_retries_without_it(clauses, rules, fake_reply_text):
    import anthropic
    import httpx2

    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.BadRequestError(
        "temperature: non-default values are not supported for this model",
        response=httpx2.Response(400, request=request), body=None,
    )
    client = FakeClient([fake_reply_text], raise_first=err)
    result = cl.classify(clauses, rules, client=client)
    assert len(client.calls) == 2
    assert "temperature" not in client.calls[1]
    assert "rejected" in result.temperature


def test_other_errors_are_not_swallowed(clauses, rules):
    client = FakeClient(["{}"], raise_first=RuntimeError("network down"))
    with pytest.raises(RuntimeError):
        cl.classify(clauses, rules, client=client)
    assert len(client.calls) == 1


@pytest.mark.parametrize("text", ["not json", '{"something": []}', "[]"])
def test_bad_json_raises(clauses, rules, text):
    with pytest.raises(cl.ClassifyError):
        cl.classify(clauses, rules, client=FakeClient([text]))


def test_refusal_and_truncation_raise(clauses, rules, fake_reply_text):
    for stop in ("refusal", "max_tokens"):
        client = FakeClient([fake_reply_text])
        client.messages.create = lambda **kw: fake_response(fake_reply_text, stop_reason=stop)
        with pytest.raises(cl.ClassifyError):
            cl.classify(clauses, rules, client=client)


def test_missing_key_gives_clear_error_without_calling_api(clauses, rules):
    with pytest.raises(cl.ClassifyError, match="neither RISK_CHECKER_API_KEY nor ANTHROPIC_API_KEY is set"):
        cl.classify(clauses, rules)


def test_risk_checker_key_is_read_first(monkeypatch):
    monkeypatch.setenv("RISK_CHECKER_API_KEY", "rc-key")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    assert cl.get_api_key() == "rc-key"


def test_falls_back_to_anthropic_key(monkeypatch):
    monkeypatch.setenv("RISK_CHECKER_API_KEY", "  ")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-key")
    assert cl.get_api_key() == "anthropic-key"


def test_key_is_passed_to_client_but_never_printed(monkeypatch, capsys):
    import anthropic

    seen = {}
    monkeypatch.setattr(anthropic, "Anthropic", lambda api_key: seen.setdefault("key", api_key))
    monkeypatch.setenv("RISK_CHECKER_API_KEY", "secret-rc-key")
    cl.make_client()
    assert seen["key"] == "secret-rc-key"
    out = capsys.readouterr()
    assert "secret-rc-key" not in out.out + out.err
