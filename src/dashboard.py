"""M3 UI: the numbers behind the Dashboard tab, built only from a Report.

Pure Python, no Streamlit, so it can be unit tested with the saved fake AI
reply. Nothing here is estimated or scored: every number is a count of items
already in the report.

Scope: the severity, source and page splits and the ranked table cover the
*flagged* clauses (the same list as "Risky clauses" in the full report).
"Unsure" clauses are counted in their own tile and listed in the full report,
because the AI was not confident they match a rule.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.report import INDUSTRY_PRACTICE, SEVERITY_LABEL, SEVERITY_ORDER, Report, ReportItem

SEVERITIES = list(SEVERITY_ORDER)  # ["high", "medium", "low"]

SOURCE_VERIFIED = "verified"
SOURCE_UNVERIFIED = "unverified"
SOURCE_INDUSTRY = "industry"
SOURCE_LABEL = {
    SOURCE_VERIFIED: "Nevada statute, verified",
    SOURCE_UNVERIFIED: "Nevada statute, not yet verified",
    SOURCE_INDUSTRY: INDUSTRY_PRACTICE,
}
SOURCE_ORDER = [SOURCE_VERIFIED, SOURCE_UNVERIFIED, SOURCE_INDUSTRY]


@dataclass
class Kpi:
    key: str
    label: str
    value: str


@dataclass
class TableRow:
    index: int
    severity: str
    severity_label: str
    rule_name: str
    section: str
    section_heading: str | None
    page: int
    source_status: str
    source_label: str


@dataclass
class DashboardData:
    kpis: list[Kpi]
    flagged_count: int
    unsure_count: int
    by_severity: list[dict] = field(default_factory=list)  # {"severity", "label", "count"}
    by_source: list[dict] = field(default_factory=list)    # {"status", "label", "count"}
    by_page: list[dict] = field(default_factory=list)      # {"page", "severity", "label", "count"}, count > 0
    pages: list[int] = field(default_factory=list)         # every page on the x axis, 1..last
    table: list[TableRow] = field(default_factory=list)

    @property
    def has_flags(self) -> bool:
        return self.flagged_count > 0


def source_status(item: ReportItem) -> str:
    """verified / unverified (a Nevada statute) or industry (no statute)."""
    if not item.source.is_statute:
        return SOURCE_INDUSTRY
    return SOURCE_VERIFIED if item.source.verified else SOURCE_UNVERIFIED


def format_seconds(seconds: float | None) -> str:
    return f"{seconds:.1f} s" if seconds is not None else "n/a"


def build_dashboard_data(report: Report) -> DashboardData:
    flagged = report.flagged  # already ranked high -> medium -> low, then contract order
    sev_counts = {s: sum(1 for it in flagged if it.severity == s) for s in SEVERITIES}
    src_counts = {s: sum(1 for it in flagged if source_status(it) == s) for s in SOURCE_ORDER}

    kpis = [
        Kpi("clauses", "Clauses read", str(report.clauses_read)),
        Kpi("flagged", "Flagged", str(len(flagged))),
        Kpi("high", "High", str(sev_counts["high"])),
        Kpi("medium", "Medium", str(sev_counts["medium"])),
        Kpi("low", "Low", str(sev_counts["low"])),
        Kpi("unsure", "Unsure", str(len(report.unsure))),
        Kpi("rejected", "Rejected by the checks", str(report.rejected_count)),
        Kpi("time", "Time taken", format_seconds(report.seconds)),
    ]

    page_counts: dict[tuple[int, str], int] = {}
    for it in flagged:
        page_counts[(it.page, it.severity)] = page_counts.get((it.page, it.severity), 0) + 1
    by_page = [
        {"page": page, "severity": sev, "label": SEVERITY_LABEL.get(sev, sev), "count": n}
        for (page, sev), n in sorted(page_counts.items(),
                                     key=lambda kv: (kv[0][0], SEVERITY_ORDER.get(kv[0][1], 9)))
    ]
    last_page = max([report.page_count or 0] + [it.page for it in flagged])
    pages = list(range(1, last_page + 1)) if last_page else []

    table = [
        TableRow(
            index=i,
            severity=it.severity,
            severity_label=it.severity_label,
            rule_name=it.rule_name,
            section=it.section,
            section_heading=it.section_heading,
            page=it.page,
            source_status=source_status(it),
            source_label=SOURCE_LABEL[source_status(it)],
        )
        for i, it in enumerate(flagged, start=1)
    ]

    return DashboardData(
        kpis=kpis,
        flagged_count=len(flagged),
        unsure_count=len(report.unsure),
        by_severity=[{"severity": s, "label": SEVERITY_LABEL[s], "count": sev_counts[s]}
                     for s in SEVERITIES],
        by_source=[{"status": s, "label": SOURCE_LABEL[s], "count": src_counts[s]}
                   for s in SOURCE_ORDER],
        by_page=by_page,
        pages=pages,
        table=table,
    )
