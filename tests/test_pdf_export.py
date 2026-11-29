"""M3 PDF export, from a report built with the saved fake AI reply."""

import io
import re
from pathlib import Path

import pytest
from pypdf import PdfReader

from src.classify import load_rules
from src.extract import extract_clauses, split_pages
from src.pdf_export import DISCLAIMER, report_to_pdf
from src.report import FEW_SECTIONS_WARNING, INDUSTRY_PRACTICE, build_report
from src.verify import verify

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def rules():
    return load_rules(ROOT / "data" / "rules.yaml")


@pytest.fixture
def report(fake_findings, rules):
    clauses = extract_clauses(ROOT / "data" / "sample_subcontract.pdf")
    checked = verify(fake_findings, clauses, rules)
    return build_report(checked.accepted, checked.rejected, clauses, rules, "sample.pdf", seconds=3.25)


def pdf_text(data: bytes) -> str:
    text = "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)
    return re.sub(r"\s+", " ", text)


def test_pdf_is_valid_and_has_the_report(report):
    data = report_to_pdf(report)
    assert data.startswith(b"%PDF")
    text = pdf_text(data)
    assert re.sub(r"\s+", " ", DISCLAIMER) in text
    assert "84 clauses read, 7 flagged, 2 unsure, 4 rejected by the checks" in text
    assert "Report for: sample.pdf" in text
    assert "Time taken: 3.2 seconds" in text or "Time taken: 3.3 seconds" in text
    assert "HIGH RISK" in text and "MEDIUM RISK" in text
    assert "Section 5.3 (Time of Payment), page 4" in text
    assert "Receipt of payment by Contractor from Owner" in text
    assert "Suggested fairer wording:" in text
    assert "NRS 624.628(3)(c). Verified: checked against the official NRS text." in text
    assert INDUSTRY_PRACTICE in text
    assert "Industry practice; no Nevada statute found for commercial projects" in text
    assert "NRS 40.693" not in text
    assert "project owner checked" not in text
    assert "quote check" not in text
    assert "https://www.leg.state.nv.us/NRS/NRS-624.html#NRS624Sec628" in text
    assert "Unsure: have a person check" in text
    assert "Rejected by the checks" in text
    assert "quote does not appear word for word in section 10.2" in text
    assert FEW_SECTIONS_WARNING not in text


def test_pdf_keeps_the_ranking(report):
    text = pdf_text(report_to_pdf(report))
    order = ["Section 5.3 ", "Section 5.7 ", "Section 8.4 ", "Section 13.1 ", "Section C-2 ",
             "Section 5.5 ", "Section 16.3 ", "Unsure: have a person check", "Section 6.5 ", "Section 15.2 "]
    positions = [text.index(s) for s in order]
    assert positions == sorted(positions)


def test_pdf_shows_few_sections_warning_and_empty_groups(rules):
    clauses = split_pages(["A short agreement with no numbered sections."])
    rep = build_report([], [], clauses, rules, "plain.pdf")
    text = pdf_text(report_to_pdf(rep))
    assert re.sub(r"\s+", " ", FEW_SECTIONS_WARNING) in text
    assert "No risky clauses were flagged" in text
    assert "1 clause read, 0 flagged, 0 unsure, 0 rejected by the checks" in text


def test_pdf_survives_markup_and_unusual_characters(report):
    report.flagged[0].quote = "Owner <b>& Contractor</b> agree → 中文 ✓"
    report.contract_name = "a<b>&c.pdf"
    text = pdf_text(report_to_pdf(report))
    assert "Owner <b>& Contractor</b> agree" in text
    assert "a<b>&c.pdf" in text
