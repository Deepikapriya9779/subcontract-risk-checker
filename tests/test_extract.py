"""Splitting the PDF into clauses (no AI)."""

import json
from pathlib import Path

import pytest

from src.extract import extract_clauses, normalize, split_pages

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "sample_subcontract.pdf"
KEY = json.loads((ROOT / "data" / "answer_key.json").read_text(encoding="utf-8"))["clauses"]


@pytest.fixture(scope="module")
def clauses():
    return extract_clauses(PDF)


@pytest.fixture(scope="module")
def by_section(clauses):
    return {c.section: c for c in clauses}


def test_section_labels_are_unique(clauses):
    labels = [c.section for c in clauses]
    assert len(labels) == len(set(labels))


@pytest.mark.parametrize("kc", KEY, ids=[k["clause_id"] for k in KEY])
def test_every_key_quote_is_in_its_section_on_its_page(by_section, kc):
    clause = by_section[kc["section"]]
    offset = clause.text.find(normalize(kc["quote"]))
    assert offset >= 0, f"quote not inside section {kc['section']}"
    assert clause.page_at(offset) == kc["page"]


def test_numbered_and_lettered_sections_found(by_section):
    for label in ["1.1", "5.3", "10.2", "17.7", "A-1", "C-2", "D-2"]:
        assert label in by_section
    assert by_section["5.3"].heading == "Time of Payment"
    assert by_section["C-2"].heading == "Work Hours"


def test_unnumbered_text_is_kept(by_section):
    assert "PREAMBLE" in by_section
    assert "Schedule of Values" in by_section["EXHIBIT B"].text or "SCHEDULE OF VALUES" in by_section["EXHIBIT B"].text


def test_headers_and_footers_removed(clauses):
    for c in clauses:
        assert "Page 4 of 14" not in c.text
        assert "NOT A REAL CONTRACT - NOT LEGAL ADVICE" not in c.text


def test_section_continuing_onto_next_page():
    pages = [
        "HEADER LINE\n1.1 First. Text on page one\ncontinues here.\nPage 1 of 3",
        "HEADER LINE\nand finishes on page two.\n1.2 Second. Short.\nPage 2 of 3",
        "HEADER LINE\n2.1 Third. Last one.\nPage 3 of 3",
    ]
    cl = {c.section: c for c in split_pages(pages)}
    first = cl["1.1"]
    assert first.pages == [1, 2]
    assert first.text == "1.1 First. Text on page one continues here. and finishes on page two."
    assert first.page_at(first.text.find("continues")) == 1
    assert first.page_at(first.text.find("finishes")) == 2
    assert "HEADER LINE" not in first.text
    assert set(cl) == {"1.1", "1.2", "2.1"}


def test_money_amounts_and_wrapped_references_do_not_start_sections():
    pages = [
        "5.6 Final Payment. Final payment is subject to Sections\n5.3 and 5.5.\n38,500.00\n1,284,500.00\nS-201\nLevel 2"
    ]
    assert [c.section for c in split_pages(pages)] == ["5.6"]


def test_normalize_ignores_whitespace_and_curly_quotes_only():
    assert normalize("Subcontractor’s  sole\nremedy") == "Subcontractor's sole remedy"
    assert normalize("ten percent") != normalize("ten per cent")
