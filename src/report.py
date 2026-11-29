"""M3: run the M2 pipeline on a PDF held in memory and turn the result into a report.

Nothing here touches Streamlit, so it can be unit tested with the saved fake
AI reply. The M2 steps are reused as they are:

    pages   = text of each PDF page (read from bytes, never written to disk)
    clauses = src.extract.split_pages(pages)
    ai      = src.classify.classify(clauses, rules, client)
    checked = src.verify.verify(ai.findings, clauses, rules)

`build_report` then ranks the accepted findings (high -> medium -> low, then
in contract order), splits off the "unsure" ones, attaches each rule's
suggested wording and source, and counts what was read, flagged, unsure and
rejected by the checks.
"""

from __future__ import annotations

import io
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from pypdf import PdfReader

from src.classify import classify
from src.extract import Clause, split_pages
from src.verify import STATUS_UNSURE, verify

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
SEVERITY_LABEL = {"high": "High risk", "medium": "Medium risk", "low": "Low risk"}
# Below this many numbered sections the splitter has little to work with.
MIN_NUMBERED_SECTIONS = 5
INDUSTRY_PRACTICE = "Industry practice; no Nevada statute"

# Input limits, checked BEFORE the AI is called (cost, memory and CPU caps).
# The page count is read without extracting any text, so a huge PDF fails fast.
# 250,000 characters is roughly 62,000 input tokens: a dense 60-page contract.
MAX_PAGES = 60
MAX_CONTRACT_CHARS = 250_000
# Less readable text than this means a scanned (image) PDF, or one with only a
# header or page numbers: nothing worth sending to the AI.
MIN_CONTRACT_CHARS = 200

FEW_SECTIONS_WARNING = (
    "This contract has few or no numbered sections (such as 5.3 or C-2). "
    "The tool works best on contracts with numbered sections; on this one it "
    "may miss clauses or show the wrong section."
)


class ContractReadError(ValueError):
    """The PDF could not be read, or has no text the tool can use.

    `key` names the screen text in src/i18n.py (so the message can be shown in
    Spanish too) and `params` fills it in; str(exc) is the English message.
    """

    def __init__(self, message: str, key: str = "err_pdf_unreadable", **params) -> None:
        super().__init__(message)
        self.key = key
        self.params = params


def _unreadable() -> ContractReadError:
    return ContractReadError("This file could not be read as a PDF.", "err_pdf_unreadable")


def _password_protected() -> ContractReadError:
    return ContractReadError("This PDF is password-protected. Remove the password and try again.",
                             "err_pdf_password")


def _no_text() -> ContractReadError:
    return ContractReadError(
        "No text could be read from this PDF. It may be a scanned image; "
        "the tool needs a PDF with selectable text.", "err_pdf_no_text")


# ------------------------------------------------------------------ data

@dataclass
class Source:
    citation: str | None
    url: str | None
    verified: bool
    scope: str | None = None
    no_statute_label: str | None = None  # rules.yaml source_label, shown when there is no statute
    no_statute_label_es: str | None = None  # rules.yaml source_label_es (Spanish screen only)

    @property
    def is_statute(self) -> bool:
        return bool(self.url and self.citation)

    @property
    def label(self) -> str:
        if not self.is_statute:
            return self.no_statute_label or INDUSTRY_PRACTICE
        text = self.citation
        if self.scope:
            text += f" ({self.scope})"
        if self.verified:
            return f"{text}. Verified: checked against the official NRS text."
        return f"{text}. Not yet verified: check the statute before relying on it."


@dataclass
class ReportItem:
    rule_id: str
    rule_name: str
    severity: str
    status: str
    section: str
    section_heading: str | None
    page: int
    quote: str
    why_it_hurts: str           # the AI's one-sentence reason for this clause
    why_it_hurts_general: str   # the rule's vetted explanation
    suggested_wording: str
    wording_basis: str | None
    source: Source
    rule_name_es: str | None = None            # rules.yaml name_es (Spanish screen only)
    why_it_hurts_general_es: str | None = None  # rules.yaml explanation_es (Spanish screen only)

    @property
    def severity_label(self) -> str:
        return SEVERITY_LABEL.get(self.severity, f"{self.severity.capitalize()} risk")

    @property
    def location(self) -> str:
        sec = f"Section {self.section}"
        if self.section_heading:
            sec += f" ({self.section_heading})"
        return f"{sec}, page {self.page}"


@dataclass
class Report:
    contract_name: str
    flagged: list[ReportItem]
    unsure: list[ReportItem]
    clauses_read: int
    numbered_sections: int
    rejected: list[dict] = field(default_factory=list)  # {"section", "rule_id", "reason"}
    seconds: float | None = None
    model: str | None = None
    created_at: datetime = field(default_factory=datetime.now)
    page_count: int | None = None  # pages in the PDF (for the screen's page strip)

    @property
    def rejected_count(self) -> int:
        return len(self.rejected)

    @property
    def few_sections(self) -> bool:
        return self.numbered_sections < MIN_NUMBERED_SECTIONS

    @property
    def summary_line(self) -> str:
        return (
            f"{_count(self.clauses_read, 'clause')} read, {len(self.flagged)} flagged, "
            f"{len(self.unsure)} unsure, {self.rejected_count} rejected by the checks"
        )


def _count(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


# ------------------------------------------------------------------ pipeline

def read_pdf_bytes(pdf_bytes: bytes, max_pages: int = MAX_PAGES) -> list[str]:
    """Text of each page, read from memory. Raises ContractReadError on a bad PDF.

    A PDF that is "encrypted" only with an owner password (it opens in any
    viewer without asking for a password, which is common for contracts sent
    by a GC) is read normally. One that needs a password to open is refused.
    More than `max_pages` pages is refused before any text is extracted.
    """
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if reader.is_encrypted:
            try:
                opened = reader.decrypt("")
            except Exception:  # e.g. AES without the optional crypto library
                opened = 0
            if not opened:
                raise _password_protected()
        page_count = len(reader.pages)
        if page_count > max_pages:
            raise ContractReadError(
                f"This PDF has {page_count} pages. The tool reads contracts of up to {max_pages} pages; "
                "split it or upload the subcontract part only.",
                "err_pdf_too_many_pages", pages=page_count, max_pages=max_pages)
        return [page.extract_text() or "" for page in reader.pages]
    except ContractReadError:
        raise
    except Exception as exc:  # pypdf raises many different errors on broken files
        raise _unreadable() from exc


def numbered_section_count(clauses: list[Clause]) -> int:
    return sum(1 for c in clauses if c.section != "PREAMBLE" and not c.is_container)


@dataclass
class CheckResult:
    clauses: list[Clause]
    accepted: list[dict]
    rejected: list[dict]
    model: str | None
    seconds: float
    page_count: int | None = None


def check_contract(
    pdf_bytes: bytes,
    rules: list[dict],
    client,
    model: str | None = None,
    progress: Callable[[str], None] | None = None,
) -> CheckResult:
    """Run M2 (extract, classify, verify) on PDF bytes. One AI call."""
    say = progress or (lambda _msg: None)
    started = time.perf_counter()

    say("Reading the PDF and splitting it into clauses...")
    pages = read_pdf_bytes(pdf_bytes)
    clauses = split_pages(pages)
    chars = sum(len(c.text.strip()) for c in clauses)
    if chars < MIN_CONTRACT_CHARS:
        raise _no_text()
    if chars > MAX_CONTRACT_CHARS:
        raise ContractReadError(
            f"This contract has about {chars:,} characters of text. The tool reads up to "
            f"{MAX_CONTRACT_CHARS:,} (about {MAX_PAGES} dense pages); upload the subcontract part only.",
            "err_pdf_too_much_text", chars=chars, max_chars=MAX_CONTRACT_CHARS, max_pages=MAX_PAGES)

    say(f"Asking the AI to look for risky clauses in {_count(len(clauses), 'clause')} "
        "(this usually takes under a minute)...")
    ai = classify([c.to_dict() for c in clauses], rules, client=client, model=model)

    say("Checking every quote word for word against the contract...")
    checked = verify(ai.findings, clauses, rules)

    return CheckResult(
        clauses=clauses,
        accepted=checked.accepted,
        rejected=checked.rejected,
        model=ai.model_served or ai.model_requested,
        seconds=time.perf_counter() - started,
        page_count=len(pages),
    )


# ------------------------------------------------------------------ report

def _item(finding: dict, rule: dict) -> ReportItem:
    return ReportItem(
        rule_id=finding["rule_id"],
        rule_name=finding.get("rule_name") or rule.get("name") or finding["rule_id"],
        severity=str(finding["severity"]).lower(),
        status=finding["status"],
        section=finding["section"],
        section_heading=finding.get("section_heading"),
        page=finding["page"],
        quote=finding["quote"],
        why_it_hurts=finding.get("reason") or "",
        # rules.yaml "explanation" is a display-only override (why_it_hurts_the_sub is also sent to the AI).
        why_it_hurts_general=" ".join(str(rule.get("explanation") or rule.get("why_it_hurts_the_sub", "")).split()),
        suggested_wording=" ".join(str(rule.get("fair_alternative", "")).split()),
        wording_basis=" ".join(str(rule["fair_alternative_basis"]).split())
        if rule.get("fair_alternative_basis") else None,
        source=Source(
            citation=rule.get("source_citation"),
            url=rule.get("source_url"),
            verified=bool(rule.get("source_verified")),
            scope=rule.get("source_scope"),
            no_statute_label=rule.get("source_label"),
            no_statute_label_es=rule.get("source_label_es"),
        ),
        rule_name_es=rule.get("name_es"),
        why_it_hurts_general_es=" ".join(str(rule["explanation_es"]).split())
        if rule.get("explanation_es") else None,
    )


def rank(items: list[ReportItem], section_order: dict[str, int] | None = None) -> list[ReportItem]:
    """High -> medium -> low; within a severity, in the order they appear in the contract."""
    order = section_order or {}
    return sorted(
        items,
        key=lambda it: (
            SEVERITY_ORDER.get(it.severity, len(SEVERITY_ORDER)),
            it.page,
            order.get(it.section, len(order)),
            it.rule_name,
        ),
    )


def build_report(
    accepted: list[dict],
    rejected: list[dict],
    clauses: list[Clause],
    rules: list[dict],
    contract_name: str,
    seconds: float | None = None,
    model: str | None = None,
    page_count: int | None = None,
) -> Report:
    rules_by_id = {r["id"]: r for r in rules}
    section_order = {c.section: i for i, c in enumerate(clauses)}
    items = [_item(f, rules_by_id.get(f["rule_id"], {})) for f in accepted]
    flagged = [it for it in items if it.status != STATUS_UNSURE]
    unsure = [it for it in items if it.status == STATUS_UNSURE]
    return Report(
        contract_name=contract_name,
        flagged=rank(flagged, section_order),
        unsure=rank(unsure, section_order),
        clauses_read=len(clauses),
        numbered_sections=numbered_section_count(clauses),
        rejected=[
            {
                "section": str(r["finding"].get("section", "")),
                "rule_id": str(r["finding"].get("rule_id", "")),
                "reason": r["reason"],
            }
            for r in rejected
        ],
        seconds=seconds,
        model=model,
        page_count=page_count or max((p for c in clauses for p in [c.page, *c.pages]), default=0) or None,
    )


def report_from_check(result: CheckResult, rules: list[dict], contract_name: str) -> Report:
    return build_report(
        result.accepted, result.rejected, result.clauses, rules, contract_name,
        seconds=result.seconds, model=result.model, page_count=result.page_count,
    )
