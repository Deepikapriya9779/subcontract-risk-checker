"""Checking AI findings with code (no AI)."""

from pathlib import Path

import pytest

from src.classify import load_rules
from src.extract import extract_clauses
from src.verify import STATUS_FLAGGED, STATUS_UNSURE, verify

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def clauses():
    return extract_clauses(ROOT / "data" / "sample_subcontract.pdf")


@pytest.fixture(scope="module")
def rules():
    return load_rules(ROOT / "data" / "rules.yaml")


@pytest.fixture
def result(fake_findings, clauses, rules):
    return verify(fake_findings, clauses, rules)


def accepted_by(result, section, rule_id):
    return [f for f in result.accepted if f["section"] == section and f["rule_id"] == rule_id]


def reasons(result):
    return [(r["finding"].get("section"), r["finding"].get("rule_id"), r["reason"]) for r in result.rejected]


def test_made_up_quote_is_rejected(result):
    assert not accepted_by(result, "10.2", "short_claim_notice")
    assert any(sec == "10.2" and "word for word" in why for sec, _, why in reasons(result))


def test_made_up_quote_rejected_even_if_section_and_rule_are_right(clauses, rules):
    fake = [{"section": "5.5", "rule_id": "retainage", "confidence": "high", "reason": "x",
             "quote": "Contractor will withhold retainage of twenty percent (20%) from each progress payment"}]
    r = verify(fake, clauses, rules)
    assert r.accepted == [] and len(r.rejected) == 1


def test_quote_from_another_section_is_rejected(clauses, rules):
    # Real text from 5.5, but claimed to be in 5.3.
    fake = [{"section": "5.3", "rule_id": "retainage", "confidence": "high", "reason": "x",
             "quote": "Contractor will withhold retainage of ten percent (10%) from each progress payment"}]
    assert verify(fake, clauses, rules).accepted == []


def test_unknown_rule_and_unknown_section_rejected(result):
    rs = reasons(result)
    assert any(rule == "late_payment_penalty" and "not in rules.yaml" in why for _, rule, why in rs)
    assert any(sec == "9.9" and "not a section" in why for sec, _, why in rs)


def test_duplicate_rejected(result):
    assert len(accepted_by(result, "5.3", "pay_if_paid")) == 1
    assert any("duplicate" in why for _, _, why in reasons(result))


def test_every_rejection_has_a_reason(result):
    assert len(result.rejected) == 4
    assert all(r["reason"] for r in result.rejected)


def test_very_short_quote_rejected(clauses, rules):
    fake = [{"section": "5.3", "rule_id": "pay_if_paid", "confidence": "high", "reason": "x", "quote": "Owner"}]
    assert verify(fake, clauses, rules).accepted == []


def test_whitespace_and_curly_quotes_do_not_cause_rejection(result):
    [f] = accepted_by(result, "8.4", "no_damages_for_delay")
    assert f["quote"].startswith("Subcontractor's sole and exclusive remedy")


def test_severity_comes_from_rules_yaml_not_ai(result, rules):
    sev = {r["id"]: r["default_severity"] for r in rules}
    [f] = accepted_by(result, "5.3", "pay_if_paid")
    assert f["severity"] == "high"  # the fake AI said "low"
    for f in result.accepted:
        assert f["severity"] == sev[f["rule_id"]]


def test_severity_follows_rules_yaml_when_it_changes(clauses, rules):
    changed = [dict(r, default_severity="low") if r["id"] == "pay_if_paid" else r for r in rules]
    fake = [{"section": "5.3", "rule_id": "pay_if_paid", "confidence": "high", "reason": "x", "severity": "high",
             "quote": "Subcontractor expressly assumes the risk that Owner may never pay"}]
    [f] = verify(fake, clauses, changed).accepted
    assert f["severity"] == "low"


def test_low_confidence_becomes_unsure(result):
    [f] = accepted_by(result, "6.5", "backcharge_without_notice")
    assert f["status"] == STATUS_UNSURE == "unsure: have a person check"
    [g] = accepted_by(result, "5.3", "pay_if_paid")
    assert g["status"] == STATUS_FLAGGED


def test_missing_confidence_becomes_unsure(clauses, rules):
    fake = [{"section": "5.3", "rule_id": "pay_if_paid", "reason": "x",
             "quote": "Subcontractor expressly assumes the risk that Owner may never pay"}]
    [f] = verify(fake, clauses, rules).accepted
    assert f["status"] == STATUS_UNSURE


def test_page_comes_from_pdf(result):
    pages = {(f["section"], f["rule_id"]): f["page"] for f in result.accepted}
    assert pages[("5.3", "pay_if_paid")] == 4
    assert pages[("C-2", "short_claim_notice")] == 13
    assert pages[("13.1", "broad_form_indemnity")] == 7
