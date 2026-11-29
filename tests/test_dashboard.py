"""M3 UI: the Dashboard numbers, from the saved fake AI reply (no real API)."""

from pathlib import Path

import pytest

from src import charts
from src.classify import load_rules
from src.dashboard import (
    SOURCE_INDUSTRY,
    SOURCE_UNVERIFIED,
    SOURCE_VERIFIED,
    build_dashboard_data,
    source_status,
)
from src.extract import extract_clauses
from src.report import Report, build_report
from src.verify import verify

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def rules():
    return load_rules(ROOT / "data" / "rules.yaml")


@pytest.fixture(scope="module")
def clauses():
    return extract_clauses(ROOT / "data" / "sample_subcontract.pdf")


@pytest.fixture
def report(fake_findings, clauses, rules):
    checked = verify(fake_findings, clauses, rules)
    return build_report(checked.accepted, checked.rejected, clauses, rules, "sample.pdf", seconds=2.5, model="m")


@pytest.fixture
def data(report):
    return build_dashboard_data(report)


def counts(rows, key):
    return {r[key]: r["count"] for r in rows}


def test_kpis_match_the_report(report, data):
    kpis = {k.label: k.value for k in data.kpis}
    assert kpis == {
        "Clauses read": "84",
        "Flagged": "7",
        "High": "5",
        "Medium": "2",
        "Low": "0",
        "Unsure": "2",
        "Rejected by the checks": "4",
        "Time taken": "2.5 s",
    }
    # Same numbers as the report's own summary line.
    assert report.summary_line == "84 clauses read, 7 flagged, 2 unsure, 4 rejected by the checks"
    assert data.flagged_count == len(report.flagged) == 7
    assert data.unsure_count == len(report.unsure) == 2
    assert data.has_flags


def test_severity_split(report, data):
    assert counts(data.by_severity, "severity") == {"high": 5, "medium": 2, "low": 0}
    assert [r["label"] for r in data.by_severity] == ["High risk", "Medium risk", "Low risk"]
    assert sum(r["count"] for r in data.by_severity) == len(report.flagged)
    for sev, n in counts(data.by_severity, "severity").items():
        assert n == sum(1 for it in report.flagged if it.severity == sev)


def test_source_split(report, data):
    assert counts(data.by_source, "status") == {SOURCE_VERIFIED: 2, SOURCE_UNVERIFIED: 2, SOURCE_INDUSTRY: 3}
    assert [r["label"] for r in data.by_source] == [
        "Nevada statute, verified",
        "Nevada statute, not yet verified",
        "Industry practice; no Nevada statute",
    ]
    by_section = {it.section: source_status(it) for it in report.flagged}
    assert by_section == {
        "5.3": SOURCE_UNVERIFIED, "5.5": SOURCE_UNVERIFIED,
        "5.7": SOURCE_VERIFIED, "8.4": SOURCE_VERIFIED,
        "13.1": SOURCE_INDUSTRY, "C-2": SOURCE_INDUSTRY, "16.3": SOURCE_INDUSTRY,
    }


def test_page_split(report, data):
    got = {(r["page"], r["severity"]): r["count"] for r in data.by_page}
    assert got == {(4, "high"): 2, (4, "medium"): 1, (6, "high"): 1, (7, "high"): 1,
                   (8, "medium"): 1, (13, "high"): 1}
    assert all(r["count"] > 0 for r in data.by_page)
    assert sum(got.values()) == len(report.flagged)
    # The x axis covers the whole contract, not just the pages with flags.
    assert data.pages == list(range(1, 15))


def test_table_is_ranked_like_the_report(report, data):
    rows = [(r.index, r.severity_label, r.section, r.page, r.source_label) for r in data.table]
    assert rows == [
        (1, "High risk", "5.3", 4, "Nevada statute, not yet verified"),
        (2, "High risk", "5.7", 4, "Nevada statute, verified"),
        (3, "High risk", "8.4", 6, "Nevada statute, verified"),
        (4, "High risk", "13.1", 7, "Industry practice; no Nevada statute"),
        (5, "High risk", "C-2", 13, "Industry practice; no Nevada statute"),
        (6, "Medium risk", "5.5", 4, "Nevada statute, not yet verified"),
        (7, "Medium risk", "16.3", 8, "Industry practice; no Nevada statute"),
    ]
    assert [r.rule_name for r in data.table] == [it.rule_name for it in report.flagged]
    # Unsure clauses are not in the table.
    assert {r.section for r in data.table}.isdisjoint({it.section for it in report.unsure})


def test_nothing_flagged_gives_an_empty_dashboard():
    empty = Report(contract_name="x.pdf", flagged=[], unsure=[], clauses_read=12, numbered_sections=12)
    d = build_dashboard_data(empty)
    assert not d.has_flags
    assert d.table == [] and d.by_page == [] and d.pages == []
    assert all(r["count"] == 0 for r in d.by_severity + d.by_source)
    kpis = {k.label: k.value for k in d.kpis}
    assert kpis["Clauses read"] == "12" and kpis["Flagged"] == "0" and kpis["Time taken"] == "n/a"


def test_charts_build_from_the_data(data):
    for chart in (charts.severity_donut(data), charts.source_donut(data), charts.page_bars(data)):
        config = chart.to_dict()["config"]
        assert config["background"] == "transparent"
        assert config["view"]["stroke"] is None  # no chart border
    assert "High risk 5, Medium risk 2, Low risk 0" in charts.alt_text_severity(data)
    assert "page 4: 3" in charts.alt_text_pages(data)
