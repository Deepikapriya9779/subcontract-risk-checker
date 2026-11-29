"""M3 report building and ranking, using the saved fake AI reply (no real API)."""

import io
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from src.classify import load_rules
from src.extract import extract_clauses, split_pages
from src.report import (
    FEW_SECTIONS_WARNING,
    INDUSTRY_PRACTICE,
    ContractReadError,
    Report,
    ReportItem,
    Source,
    build_report,
    check_contract,
    numbered_section_count,
    rank,
    read_pdf_bytes,
    report_from_check,
)
from src.verify import STATUS_FLAGGED, STATUS_UNSURE, verify
from tests.conftest import FakeClient

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "sample_subcontract.pdf"


@pytest.fixture(scope="module")
def rules():
    return load_rules(ROOT / "data" / "rules.yaml")


@pytest.fixture(scope="module")
def clauses():
    return extract_clauses(PDF)


@pytest.fixture
def report(fake_findings, clauses, rules):
    checked = verify(fake_findings, clauses, rules)
    return build_report(checked.accepted, checked.rejected, clauses, rules, "sample.pdf", seconds=2.5, model="m")


def make_pdf(lines_per_page: list[list[str]]) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for lines in lines_per_page:
        y = 760
        for line in lines:
            c.drawString(72, y, line)
            y -= 14
        c.showPage()
    c.save()
    return buf.getvalue()


def item(severity, page, section="1.1", name="r", status=STATUS_FLAGGED):
    return ReportItem(rule_id=name, rule_name=name, severity=severity, status=status, section=section,
                      section_heading=None, page=page, quote="q", why_it_hurts="w", why_it_hurts_general="g",
                      suggested_wording="s", wording_basis=None, source=Source(None, None, False))


# ------------------------------------------------------------------ building

def test_summary_counts(report):
    assert report.clauses_read == 84
    assert len(report.flagged) == 7
    assert len(report.unsure) == 2
    assert report.rejected_count == 4
    assert report.summary_line == "84 clauses read, 7 flagged, 2 unsure, 4 rejected by the checks"


def test_flagged_are_ranked_high_then_medium_in_contract_order(report):
    got = [(it.severity, it.section) for it in report.flagged]
    assert got == [
        ("high", "5.3"), ("high", "5.7"), ("high", "8.4"), ("high", "13.1"), ("high", "C-2"),
        ("medium", "5.5"), ("medium", "16.3"),
    ]


def test_unsure_group_is_separate_and_ranked(report):
    assert [(it.section, it.rule_id) for it in report.unsure] == [
        ("6.5", "backcharge_without_notice"), ("15.2", "termination_for_convenience"),
    ]
    assert all(it.status == STATUS_UNSURE for it in report.unsure)
    assert all(it.status == STATUS_FLAGGED for it in report.flagged)


def test_card_fields_come_from_pdf_and_rules_not_ai(report, rules):
    first = report.flagged[0]
    rule = next(r for r in rules if r["id"] == "pay_if_paid")
    assert first.severity == "high"          # the fake AI said "low"; rules.yaml wins
    assert first.severity_label == "High risk"
    assert first.location == "Section 5.3 (Time of Payment), page 4"
    assert first.quote.startswith("Receipt of payment by Contractor from Owner")
    assert first.why_it_hurts.startswith("You only get paid if the owner pays")
    assert first.suggested_wording == " ".join(rule["fair_alternative"].split())
    assert first.why_it_hurts_general == " ".join(rule["why_it_hurts_the_sub"].split())
    assert "NRS 624.628(3)(a)-(b)" in first.wording_basis


def test_source_labels(report):
    by_rule = {it.rule_id: it.source for it in report.flagged + report.unsure}
    verified = by_rule["no_damages_for_delay"]
    assert verified.is_statute and verified.verified
    assert verified.label == "NRS 624.628(3)(c). Verified: checked against the official NRS text."
    unverified = by_rule["pay_if_paid"]
    assert unverified.label.startswith("NRS 624.628(3)(a)-(b). Not yet verified")
    assert unverified.url.startswith("https://www.leg.state.nv.us/NRS/")
    industry = by_rule["short_claim_notice"]
    assert not industry.is_statute and industry.label == INDUSTRY_PRACTICE
    indemnity = by_rule["broad_form_indemnity"]
    assert not indemnity.is_statute
    assert indemnity.label == "Industry practice; no Nevada statute found for commercial projects"
    assert "40.693" not in indemnity.label


def test_no_label_mentions_the_project_owner(report):
    for it in report.flagged + report.unsure:
        assert "owner" not in it.source.label.lower(), it.rule_id


def test_rejected_reasons_are_kept(report):
    reasons = {(r["section"], r["rule_id"]): r["reason"] for r in report.rejected}
    assert "word for word" in reasons[("10.2", "short_claim_notice")]
    assert "not a section" in reasons[("9.9", "change_order_only_signed")]
    assert "not in rules.yaml" in reasons[("5.3", "late_payment_penalty")]


def test_empty_report_summary_and_singular():
    r = Report(contract_name="x", flagged=[], unsure=[], clauses_read=1, numbered_sections=0)
    assert r.summary_line == "1 clause read, 0 flagged, 0 unsure, 0 rejected by the checks"


# ------------------------------------------------------------------ ranking

def test_rank_orders_by_severity_then_page_then_section():
    items = [item("low", 1, "1.1"), item("medium", 9, "9.1"), item("high", 5, "5.2"),
             item("medium", 2, "2.1"), item("high", 5, "5.1"), item("odd", 1, "1.2")]
    order = {"1.1": 0, "1.2": 1, "2.1": 2, "5.1": 3, "5.2": 4, "9.1": 5}
    got = [(i.severity, i.section) for i in rank(items, order)]
    assert got == [("high", "5.1"), ("high", "5.2"), ("medium", "2.1"), ("medium", "9.1"),
                   ("low", "1.1"), ("odd", "1.2")]


def test_rank_does_not_change_input():
    items = [item("low", 1), item("high", 2)]
    rank(items)
    assert [i.severity for i in items] == ["low", "high"]


# ------------------------------------------------------------------ few numbered sections

def test_sample_has_enough_numbered_sections(report, clauses):
    assert numbered_section_count(clauses) > 50
    assert not report.few_sections


def test_unnumbered_contract_gets_warning(rules):
    pages = ["THIS AGREEMENT is made between the parties.\nThe Subcontractor shall do the work.\n"
             "Payment is due when the Owner pays."]
    cls = split_pages(pages)
    assert numbered_section_count(cls) == 0
    r = build_report([], [], cls, rules, "plain.pdf")
    assert r.few_sections
    assert "numbered sections" in FEW_SECTIONS_WARNING


def test_few_numbered_sections_gets_warning(rules):
    cls = split_pages(["1.1 Scope. Do the work.\n1.2 Price. One dollar.\nOther text here."])
    assert numbered_section_count(cls) == 2
    assert build_report([], [], cls, rules, "short.pdf").few_sections


# ------------------------------------------------------------------ check_contract (in memory, fake AI)

def test_check_contract_runs_m2_once_from_bytes(rules, fake_reply_text):
    client = FakeClient([fake_reply_text])
    messages = []
    result = check_contract(PDF.read_bytes(), rules, client, progress=messages.append)
    assert len(client.calls) == 1
    assert len(messages) == 3 and "Reading the PDF" in messages[0]
    assert len(result.clauses) == 84
    assert len(result.accepted) == 9 and len(result.rejected) == 4
    assert result.model == "fake-model"
    assert result.seconds >= 0
    rep = report_from_check(result, rules, "sample.pdf")
    assert rep.summary_line == "84 clauses read, 7 flagged, 2 unsure, 4 rejected by the checks"
    assert rep.seconds == result.seconds


def test_check_contract_matches_path_based_extract(rules):
    # Reading from bytes must give the same clauses as M2 reading from the file.
    from_bytes = split_pages(read_pdf_bytes(PDF.read_bytes()))
    assert [c.to_dict() for c in from_bytes] == [c.to_dict() for c in extract_clauses(PDF)]


def test_not_a_pdf_is_rejected_without_ai_call(rules):
    client = FakeClient(['{"findings": []}'])
    with pytest.raises(ContractReadError, match="could not be read"):
        check_contract(b"this is not a pdf", rules, client)
    assert client.calls == []


def test_pdf_without_text_is_rejected_without_ai_call(rules):
    client = FakeClient(['{"findings": []}'])
    with pytest.raises(ContractReadError, match="No text"):
        check_contract(make_pdf([[]]), rules, client)
    assert client.calls == []


def test_short_unnumbered_pdf_still_runs(rules):
    client = FakeClient(['{"findings": []}'])
    lines = ["Plain agreement text with no numbers. The Subcontractor will frame the walls and roof.",
             "The Contractor will pay for the work each month after it receives an invoice for it.",
             "Either party may end this agreement with thirty days of written notice to the other."]
    result = check_contract(make_pdf([lines]), rules, client)
    rep = report_from_check(result, rules, "plain.pdf")
    assert rep.few_sections and rep.flagged == [] and rep.unsure == []
