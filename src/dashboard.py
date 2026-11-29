"""M3 screen data: turn a Report into the numbers and rows the dashboard shows.

Pure functions, no Streamlit import, so they can be unit tested with the saved
fake AI reply. Everything here is counted from the real report: there is no
score, gauge or invented percentage.

    data = build_dashboard_data(report)
    rows = filter_findings(data.rows, severity="high", source=None, page=4, query="lien")

"Risky clauses" are the flagged findings. The "unsure" findings are kept apart
(a person should check them): they are in `rows` with `unsure=True` but are
not counted in the severity, source or page numbers.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from src.i18n import t, tn
from src.report import SEVERITY_ORDER, Report, ReportItem

SEVERITIES = ("high", "medium", "low")
SEVERITY_WORD = {"high": "High", "medium": "Medium", "low": "Low"}

SOURCE_VERIFIED = "verified"
SOURCE_UNVERIFIED = "unverified"
SOURCE_INDUSTRY = "industry"
SOURCES = (SOURCE_VERIFIED, SOURCE_UNVERIFIED, SOURCE_INDUSTRY)
SOURCE_LABEL = {
    SOURCE_VERIFIED: "Verified statute",
    SOURCE_UNVERIFIED: "Statute, not yet verified",
    SOURCE_INDUSTRY: "Industry practice",
}
# Shorter names for the filter pills.
SOURCE_FILTER_LABEL = {
    SOURCE_VERIFIED: "Verified",
    SOURCE_UNVERIFIED: "Not yet verified",
    SOURCE_INDUSTRY: "Industry practice",
}


def source_key(item: ReportItem) -> str:
    if not item.source.is_statute:
        return SOURCE_INDUSTRY
    return SOURCE_VERIFIED if item.source.verified else SOURCE_UNVERIFIED


@dataclass
class FindingRow:
    id: str            # stable within one report: "f0", "f1", ... flagged; "u0", ... unsure
    item: ReportItem
    unsure: bool

    @property
    def severity(self) -> str:
        return self.item.severity

    @property
    def severity_word(self) -> str:
        return SEVERITY_WORD.get(self.item.severity, self.item.severity.capitalize())

    @property
    def rule(self) -> str:
        return self.item.rule_name

    @property
    def section(self) -> str:
        return self.item.section

    @property
    def page(self) -> int:
        return self.item.page

    @property
    def source(self) -> str:
        return source_key(self.item)

    @property
    def source_label(self) -> str:
        return SOURCE_LABEL[self.source]

    def matches(self, query: str, extra: tuple[str, ...] = ()) -> bool:
        """Every word of `query` appears somewhere in the finding (case-insensitive).

        Searches the English and Spanish rule texts, plus any `extra` text
        (for example the Spanish translation of the AI's sentence)."""
        it = self.item
        haystack = " ".join(str(x or "") for x in (
            it.rule_name, it.section, it.section_heading, f"page {it.page}", it.quote,
            it.why_it_hurts, it.why_it_hurts_general, it.suggested_wording,
            it.source.citation, self.severity_word, self.source_label,
            it.rule_name_es, it.why_it_hurts_general_es, *extra,
        )).lower()
        return all(word in haystack for word in query.lower().split())


@dataclass
class PageInfo:
    page: int
    count: int = 0                  # risky clauses that start their quote on this page
    top_severity: str | None = None  # highest severity on the page, None if no findings
    sections: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)


@dataclass
class DashboardData:
    contract_name: str
    clauses_read: int
    risky: int
    unsure: int
    rejected: int
    seconds: float | None
    page_count: int
    by_severity: dict[str, int]   # high / medium / low -> risky clauses
    by_source: dict[str, int]     # verified / unverified / industry -> risky clauses
    by_page: list[PageInfo]       # one entry per page, 1..page_count
    rows: list[FindingRow]        # flagged (ranked) then unsure (ranked)
    summary: str

    @property
    def high(self) -> int:
        return self.by_severity.get("high", 0)

    @property
    def flagged_rows(self) -> list[FindingRow]:
        return [r for r in self.rows if not r.unsure]

    @property
    def unsure_rows(self) -> list[FindingRow]:
        return [r for r in self.rows if r.unsure]


def summary_sentence(by_severity: dict[str, int], risky: int, unsure: int, rejected: int,
                     lang: str = "en") -> str:
    """One plain sentence (or three short ones) built from the real counts."""
    if risky:
        parts = ", ".join(t("sum_part", lang, n=by_severity[s], sev=t(f"sev_lower_{s}", lang))
                          for s in SEVERITIES if by_severity.get(s))
        text = tn("sum_found", risky, lang, parts=parts)
    else:
        text = t("sum_none", lang)
    if unsure:
        text += tn("sum_unsure_more" if risky else "sum_unsure", unsure, lang)
    if risky or unsure:
        text += tn("sum_quotes_shown", rejected, lang) if rejected else t("sum_quotes_all", lang)
    elif rejected:
        text += tn("sum_rejected", rejected, lang)
    return text


def build_dashboard_data(report: Report) -> DashboardData:
    rows = ([FindingRow(f"f{i}", it, False) for i, it in enumerate(report.flagged)]
            + [FindingRow(f"u{i}", it, True) for i, it in enumerate(report.unsure)])
    flagged = [r for r in rows if not r.unsure]

    by_severity = {s: 0 for s in SEVERITIES}
    by_source = {s: 0 for s in SOURCES}
    for r in flagged:
        by_severity[r.severity] = by_severity.get(r.severity, 0) + 1
        by_source[r.source] += 1

    pages_seen = [r.page for r in rows]
    page_count = max([report.page_count or 0, *pages_seen], default=0)
    by_page = [PageInfo(page=p) for p in range(1, page_count + 1)]
    for r in flagged:
        info = by_page[r.page - 1]
        info.count += 1
        if r.section not in info.sections:
            info.sections.append(r.section)
        if r.rule not in info.rules:
            info.rules.append(r.rule)
        if info.top_severity is None or (SEVERITY_ORDER.get(r.severity, 9)
                                         < SEVERITY_ORDER.get(info.top_severity, 9)):
            info.top_severity = r.severity

    return DashboardData(
        contract_name=report.contract_name,
        clauses_read=report.clauses_read,
        risky=len(flagged),
        unsure=len(rows) - len(flagged),
        rejected=report.rejected_count,
        seconds=report.seconds,
        page_count=page_count,
        by_severity=by_severity,
        by_source=by_source,
        by_page=by_page,
        rows=rows,
        summary=summary_sentence(by_severity, len(flagged), len(rows) - len(flagged), report.rejected_count),
    )


def filter_findings(
    findings: list[FindingRow],
    severity: str | None = None,
    source: str | None = None,
    page: int | None = None,
    query: str | None = None,
    extra_text: dict[str, str] | None = None,
) -> list[FindingRow]:
    """Keep the findings that match every filter given. None, "" or "all" means no filter.

    `extra_text` maps a row id to more searchable text (e.g. a translated sentence).

    The order of `findings` is kept (it is already ranked).
    """
    sev = (severity or "").lower()
    src = (source or "").lower()
    q = (query or "").strip()
    return [
        r for r in findings
        if (sev in ("", "all") or r.severity == sev)
        and (src in ("", "all") or r.source == src)
        and (page is None or r.page == page)
        and (not q or r.matches(q, ((extra_text or {}).get(r.id) or "",)))
    ]
