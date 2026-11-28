"""Checks on the M1 sample data: rules.yaml, the sample PDF and the answer key.

These tests read the generated files directly. They do not import the
generator, so they check the PDF independently of how it was made.
"""

import json
import re
from pathlib import Path

import pytest
import yaml
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
RULES_PATH = ROOT / "data" / "rules.yaml"
PDF_PATH = ROOT / "data" / "sample_subcontract.pdf"
DOCX_PATH = ROOT / "data" / "sample_subcontract.docx"
KEY_PATH = ROOT / "data" / "answer_key.json"

REQUIRED_RULE_FIELDS = {
    "id": str,
    "name": str,
    "plain_meaning": str,
    "why_it_hurts_the_sub": str,
    "default_severity": str,
    "signals": list,
    "fair_alternative": str,
    "source_url": str,
    "source_verified": bool,
    "notes": str,
}
SEVERITIES = {"high", "medium", "low"}
REQUIRED_KEY_FIELDS = {"section", "page", "quote", "rule_id", "expected_severity", "should_flag"}


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


@pytest.fixture(scope="module")
def rules():
    with RULES_PATH.open(encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict) and isinstance(data.get("rules"), list)
    return data["rules"]


@pytest.fixture(scope="module")
def key():
    with KEY_PATH.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def pdf_pages():
    reader = PdfReader(str(PDF_PATH))
    return [normalize(page.extract_text() or "") for page in reader.pages]


# ---------------------------------------------------------------- rules.yaml

def test_rules_yaml_loads_with_about_ten_rules(rules):
    assert 8 <= len(rules) <= 12


def test_every_rule_has_all_fields(rules):
    for rule in rules:
        for field, typ in REQUIRED_RULE_FIELDS.items():
            assert field in rule, f"rule {rule.get('id')} missing {field}"
            assert isinstance(rule[field], typ), f"rule {rule.get('id')} field {field} wrong type"
            if typ in (str, list):
                assert rule[field], f"rule {rule.get('id')} field {field} is empty"


def test_rule_ids_unique(rules):
    ids = [r["id"] for r in rules]
    assert len(ids) == len(set(ids))


def test_rule_severity_values(rules):
    for rule in rules:
        assert rule["default_severity"] in SEVERITIES, rule["id"]


def test_no_rule_marked_verified(rules):
    for rule in rules:
        assert rule["source_verified"] is False, rule["id"]


def test_source_urls_look_public(rules):
    for rule in rules:
        assert rule["source_url"].startswith("https://"), rule["id"]
        for extra in rule.get("additional_sources", []):
            assert extra.startswith("https://"), rule["id"]


def test_signals_are_nonempty_strings(rules):
    for rule in rules:
        assert all(isinstance(s, str) and s.strip() for s in rule["signals"]), rule["id"]


# ---------------------------------------------------------------- sample docs

def test_sample_files_exist():
    assert PDF_PATH.is_file()
    assert DOCX_PATH.is_file()


def test_pdf_is_10_to_15_pages(pdf_pages):
    assert 10 <= len(pdf_pages) <= 15


def test_pdf_has_real_page_numbers(pdf_pages):
    total = len(pdf_pages)
    for i, text in enumerate(pdf_pages, start=1):
        assert f"Page {i} of {total}" in text


def test_docx_contains_every_quote(key):
    from docx import Document

    doc = Document(str(DOCX_PATH))
    full = normalize(" ".join(p.text for p in doc.paragraphs))
    for clause in key["clauses"]:
        assert normalize(clause["quote"]) in full, clause["section"]


# ---------------------------------------------------------------- answer key

def test_answer_key_has_ten_clauses_with_fields(key):
    assert len(key["clauses"]) == 10
    for clause in key["clauses"]:
        missing = REQUIRED_KEY_FIELDS - clause.keys()
        assert not missing, f"{clause.get('section')} missing {missing}"


def test_exactly_eight_flag_and_two_fair(key):
    flags = [c["should_flag"] for c in key["clauses"]]
    assert flags.count(True) == 8
    assert flags.count(False) == 2


def test_fair_clauses_have_null_rule(key):
    for clause in key["clauses"]:
        if clause["should_flag"]:
            assert clause["rule_id"] is not None
            assert clause["expected_severity"] in SEVERITIES
        else:
            assert clause["rule_id"] is None
            assert clause["expected_severity"] is None


def test_flagged_clauses_use_different_rules(key):
    ids = [c["rule_id"] for c in key["clauses"] if c["should_flag"]]
    assert len(ids) == len(set(ids)) == 8


def test_every_key_rule_id_exists_in_rules(key, rules):
    rule_ids = {r["id"] for r in rules}
    for clause in key["clauses"]:
        if clause["rule_id"] is not None:
            assert clause["rule_id"] in rule_ids, clause["rule_id"]


def test_quote_appears_on_stated_page(key, pdf_pages):
    for clause in key["clauses"]:
        page = clause["page"]
        assert 1 <= page <= len(pdf_pages), clause["section"]
        quote = normalize(clause["quote"])
        assert quote in pdf_pages[page - 1], (
            f"Section {clause['section']}: quote not found on page {page}"
        )


def test_quote_appears_on_only_one_page(key, pdf_pages):
    for clause in key["clauses"]:
        quote = normalize(clause["quote"])
        hits = [i + 1 for i, text in enumerate(pdf_pages) if quote in text]
        assert hits == [clause["page"]], f"Section {clause['section']}: found on {hits}"


def test_section_number_on_stated_page(key, pdf_pages):
    for clause in key["clauses"]:
        assert f"{clause['section']} " in pdf_pages[clause["page"] - 1], clause["section"]
