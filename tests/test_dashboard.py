"""M3 dashboard numbers and filters, using the saved fake AI reply (no real API)."""

from pathlib import Path

import pytest

from src.charts import page_strip, page_strip_frame, selected_value, severity_bar, severity_frame
from src.classify import load_rules
from src.dashboard import build_dashboard_data, filter_findings, summary_sentence
from src.extract import extract_clauses
from src.report import build_report, check_contract, report_from_check
from src.ui_style import esc, md, motion_css
from src.verify import verify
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


@pytest.fixture
def data(report):
    return build_dashboard_data(report)


def sections(rows):
    return [r.section for r in rows]


# ------------------------------------------------------------------ build_dashboard_data

def test_counts_from_fake_reply(data):
    assert (data.clauses_read, data.risky, data.unsure, data.rejected) == (84, 7, 2, 4)
    assert data.high == 5
    assert data.seconds == 2.5


def test_severity_counts_cover_risky_clauses_only(data):
    assert data.by_severity == {"high": 5, "medium": 2, "low": 0}
    assert sum(data.by_severity.values()) == data.risky


def test_source_counts(data):
    assert data.by_source == {"verified": 2, "unverified": 2, "industry": 3}


def test_page_counts(data):
    assert data.page_count == 14
    assert [p.page for p in data.by_page] == list(range(1, 15))
    busy = {p.page: (p.count, p.top_severity, p.sections) for p in data.by_page if p.count}
    assert busy == {
        4: (3, "high", ["5.3", "5.7", "5.5"]),
        6: (1, "high", ["8.4"]),
        7: (1, "high", ["13.1"]),
        8: (1, "medium", ["16.3"]),
        13: (1, "high", ["C-2"]),
    }
    assert sum(p.count for p in data.by_page) == data.risky
    page4 = data.by_page[3]
    assert "Pay-if-paid / pay-when-paid" in page4.rules and "Excessive or long-held retainage" in page4.rules
    # The unsure finding on page 5 is not counted as a risky clause.
    assert data.by_page[4].count == 0 and data.by_page[4].top_severity is None


def test_rows_are_ranked_flagged_then_unsure(data):
    assert [r.id for r in data.rows] == ["f0", "f1", "f2", "f3", "f4", "f5", "f6", "u0", "u1"]
    assert sections(data.flagged_rows) == ["5.3", "5.7", "8.4", "13.1", "C-2", "5.5", "16.3"]
    assert sections(data.unsure_rows) == ["6.5", "15.2"]
    assert [r.severity_word for r in data.flagged_rows] == ["High"] * 5 + ["Medium"] * 2
    assert data.rows[1].source_label == "Verified statute"
    assert data.rows[0].source_label == "Statute, not yet verified"
    assert data.rows[3].source_label == "Industry practice"


def test_summary_sentence_from_fake_reply(data):
    assert data.summary == (
        "7 risky clauses found: 5 high, 2 medium. 2 more clauses are unsure: have a person check. "
        "Every quote shown was matched to the contract text; 4 AI findings were rejected by the checks."
    )


@pytest.mark.parametrize("by_sev, risky, unsure, rejected, expected", [
    ({"high": 5, "medium": 3, "low": 0}, 8, 0, 0,
     "8 risky clauses found: 5 high, 3 medium. Every quote was matched to the contract text."),
    ({"high": 1, "medium": 0, "low": 0}, 1, 1, 1,
     "1 risky clause found: 1 high. 1 more clause is unsure: have a person check. "
     "Every quote shown was matched to the contract text; 1 AI finding was rejected by the checks."),
    ({"high": 0, "medium": 0, "low": 2}, 2, 0, 0,
     "2 risky clauses found: 2 low. Every quote was matched to the contract text."),
    ({"high": 0, "medium": 0, "low": 0}, 0, 0, 0, "No risky clauses found."),
    ({"high": 0, "medium": 0, "low": 0}, 0, 0, 3, "No risky clauses found. 3 AI findings were rejected by the checks."),
    ({"high": 0, "medium": 0, "low": 0}, 0, 2, 0,
     "No risky clauses found. 2 clauses are unsure: have a person check. "
     "Every quote was matched to the contract text."),
])
def test_summary_sentence_variants(by_sev, risky, unsure, rejected, expected):
    assert summary_sentence(by_sev, risky, unsure, rejected) == expected


def test_empty_report(clauses, rules):
    data = build_dashboard_data(build_report([], [], clauses, rules, "empty.pdf"))
    assert data.risky == data.unsure == data.rejected == 0
    assert data.rows == [] and data.page_count == 14
    assert all(p.count == 0 for p in data.by_page)
    assert data.summary == "No risky clauses found."


def test_page_count_comes_from_the_pdf(fake_reply_text, rules):
    result = check_contract(PDF.read_bytes(), rules, FakeClient([fake_reply_text]))
    assert result.page_count == 14
    assert report_from_check(result, rules, "s.pdf").page_count == 14


# ------------------------------------------------------------------ filter_findings

def test_no_filter_keeps_everything_in_order(data):
    assert filter_findings(data.rows) == data.rows
    assert filter_findings(data.rows, severity="all", source="All", page=None, query="  ") == data.rows


def test_filter_by_severity(data):
    assert sections(filter_findings(data.rows, severity="high")) == ["5.3", "5.7", "8.4", "13.1", "C-2"]
    assert sections(filter_findings(data.rows, severity="Medium")) == ["5.5", "16.3", "6.5", "15.2"]
    assert filter_findings(data.rows, severity="low") == []


def test_filter_by_source(data):
    assert sections(filter_findings(data.rows, source="verified")) == ["5.7", "8.4"]
    assert sections(filter_findings(data.rows, source="unverified")) == ["5.3", "5.5", "6.5"]
    assert sections(filter_findings(data.rows, source="industry")) == ["13.1", "C-2", "16.3", "15.2"]


def test_filter_by_page(data):
    assert sections(filter_findings(data.rows, page=4)) == ["5.3", "5.7", "5.5"]
    assert sections(filter_findings(data.flagged_rows, page=5)) == []
    assert sections(filter_findings(data.rows, page=5)) == ["6.5"]


def test_filter_by_keyword(data):
    assert sections(filter_findings(data.rows, query="lien")) == ["5.7"]
    assert sections(filter_findings(data.rows, query="LIEN Waiver")) == ["5.7"]  # case-insensitive, all words
    assert sections(filter_findings(data.rows, query="c-2")) == ["C-2"]          # section numbers
    assert sections(filter_findings(data.rows, query="Travis County")) == ["16.3"]  # contract quote
    assert filter_findings(data.rows, query="lien nonsenseword") == []


def test_filters_combine(data):
    assert sections(filter_findings(data.rows, severity="high", source="industry")) == ["13.1", "C-2"]
    assert sections(filter_findings(data.rows, severity="high", page=4, query="payment")) == ["5.3", "5.7"]


# ------------------------------------------------------------------ charts and style helpers

def test_chart_frames_use_real_counts(data):
    pages = page_strip_frame(data)
    assert len(pages) == 14
    assert pages.loc[pages.page == 4, "label"].item() == "3"
    assert pages.loc[pages.page == 4, "level"].item() == "High"
    assert pages.loc[pages.page == 8, "level"].item() == "Medium"
    assert pages.loc[pages.page == 1, "label"].item() == ""
    sev = severity_frame(data)
    assert list(sev.word) == ["High", "Medium"] and list(sev["count"]) == [5, 2]
    # Both charts build and carry the named selections the screen reads.
    assert "page_pick" in str(page_strip(data).to_dict())
    assert "severity_pick" in str(severity_bar(data).to_dict())


def test_selected_value_reads_streamlit_selection_state():
    assert selected_value({"selection": {"page_pick": [{"page": 4}]}}, "page_pick", "page") == 4
    assert selected_value({"selection": {"page_pick": []}}, "page_pick", "page") is None
    assert selected_value({"selection": {}}, "page_pick", "page") is None
    assert selected_value(None, "page_pick", "page") is None


def test_contract_text_is_escaped():
    assert esc('<script>alert("x")</script> & co') == "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; co"
    assert md("Section 5.3 [link](x)") == "Section 5\\.3 \\[link\\]\\(x\\)"


def test_motion_respects_reduced_motion_and_staggers():
    css = motion_css([["rc_head", "rc_kpi_0"], ["rc_fc_high_all_f0"] + [f"rc_fc_low_all_f{i}" for i in range(1, 12)]])
    assert css.startswith("<style>@media (prefers-reduced-motion: no-preference)")
    assert ".st-key-rc_kpi_0 { animation: rc-fade-up 260ms var(--rc-ease) 40ms backwards; }" in css
    assert ".st-key-rc_fc_high_all_f0::before" in css            # stripe draws in
    assert "320ms backwards" in css and "360ms backwards" not in css  # stagger is capped
