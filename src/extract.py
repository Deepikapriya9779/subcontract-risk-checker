"""Step 1 (no AI): read a contract PDF and split it into clauses.

A clause starts at a line that begins with a section number such as "5.3" or
"C-2." followed by a capitalised word. Text before the first numbered section
is kept as "PREAMBLE"; unnumbered text after an exhibit or article heading
(for example the Exhibit B table) is kept under that heading's label, such as
"EXHIBIT B". Running headers and footers that repeat on most pages, and
"Page N of M" lines, are removed.

Each clause keeps the page where it starts and the pages it covers, so that
later steps can tell which page a quoted sentence is on.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from pypdf import PdfReader

SECTION_RE = re.compile(r"^(?P<num>\d{1,2}\.\d{1,2}|[A-Z]-\d{1,2})\.?\s+(?P<rest>[A-Z(\"].*)$")
CONTAINER_RE = re.compile(r"^(?P<label>ARTICLE \d+|EXHIBIT [A-Z])\s+-\s+(?P<title>.+)$")
PAGE_NUMBER_RE = re.compile(r"^Page \d+ of \d+$", re.IGNORECASE)
# A short heading such as "Time of Payment." at the start of the section text.
HEADING_RE = re.compile(r"^(?P<heading>[^.]{1,80}?)\.\s")
MAX_HEADING_WORDS = 8


def normalize(text: str) -> str:
    """Collapse whitespace, drop control characters and straighten quote marks.

    Used on both the contract text and the AI's quotes, so a quote can be
    compared word for word without tripping over line breaks or curly quotes.
    """
    text = (
        text.replace("‘", "'").replace("’", "'")
        .replace("“", '"').replace("”", '"')
    )
    text = "".join(
        " " if unicodedata.category(ch) in ("Cc", "Co") and not ch.isspace() else ch
        for ch in text
    )
    return re.sub(r"\s+", " ", text).strip()


@dataclass
class Clause:
    section: str
    heading: str | None
    page: int  # page where the clause starts (1-based)
    text: str = ""
    # (offset in text, page) for each page the clause text continues onto.
    page_starts: list[tuple[int, int]] = field(default_factory=list)
    line_count: int = 0
    is_container: bool = False  # starts at an ARTICLE / EXHIBIT heading

    @property
    def pages(self) -> list[int]:
        return [p for _, p in self.page_starts]

    def page_at(self, offset: int) -> int:
        """Return the page that holds character `offset` of this clause's text."""
        page = self.page
        for start, p in self.page_starts:
            if start <= offset:
                page = p
            else:
                break
        return page

    def add_line(self, line: str, page: int) -> None:
        line = normalize(line)
        if not line:
            return
        if self.text:
            self.text += " "
        if not self.page_starts or self.page_starts[-1][1] != page:
            self.page_starts.append((len(self.text), page))
        self.text += line
        self.line_count += 1

    def to_dict(self) -> dict:
        return {
            "section": self.section,
            "heading": self.heading,
            "page": self.page,
            "pages": self.pages,
            "text": self.text,
        }


def read_pdf_pages(pdf_path: str | Path) -> list[str]:
    reader = PdfReader(str(pdf_path))
    return [page.extract_text() or "" for page in reader.pages]


def _repeating_lines(pages: list[str]) -> set[str]:
    """Lines (with digits masked) that appear on at least 60% of pages."""
    if len(pages) < 3:
        return set()
    counts: Counter[str] = Counter()
    for text in pages:
        masked = {re.sub(r"\d", "#", normalize(l)) for l in text.splitlines() if normalize(l)}
        counts.update(masked)
    return {line for line, n in counts.items() if n >= 0.6 * len(pages)}


def _heading_of(rest: str) -> str | None:
    m = HEADING_RE.match(rest + " ")
    if m and len(m.group("heading").split()) <= MAX_HEADING_WORDS:
        return m.group("heading").strip()
    return None


def split_pages(pages: list[str]) -> list[Clause]:
    """Split page texts (index 0 = page 1) into clauses."""
    boilerplate = _repeating_lines(pages)
    clauses: list[Clause] = []
    current = Clause(section="PREAMBLE", heading=None, page=1)
    seen: Counter[str] = Counter()

    def start(section: str, heading: str | None, page: int) -> Clause:
        nonlocal current
        if current.text:
            clauses.append(current)
        seen[section] += 1
        if seen[section] > 1:  # keep section labels unique
            section = f"{section} ({seen[section]})"
        current = Clause(section=section, heading=heading, page=page)
        return current

    for page_no, page_text in enumerate(pages, start=1):
        for raw in page_text.splitlines():
            line = normalize(raw)
            if not line:
                continue
            if PAGE_NUMBER_RE.match(line) or re.sub(r"\d", "#", line) in boilerplate:
                continue
            m = SECTION_RE.match(line)
            if m:
                start(m.group("num"), _heading_of(m.group("rest")), page_no)
                current.add_line(line, page_no)
                continue
            c = CONTAINER_RE.match(line)
            if c:
                # Text right after the heading, before any numbered section,
                # belongs to the article/exhibit itself (e.g. Exhibit B's table).
                start(c.group("label"), c.group("title").strip(), page_no).is_container = True
                current.add_line(line, page_no)
                continue
            current.add_line(line, page_no)

    if current.text:
        clauses.append(current)
    # An article heading followed straight away by section 1 has only its own
    # heading line; that adds nothing for the classifier, so drop it.
    return [cl for cl in clauses if not (cl.is_container and cl.line_count == 1)]


def extract_clauses(pdf_path: str | Path) -> list[Clause]:
    return split_pages(read_pdf_pages(pdf_path))


if __name__ == "__main__":  # pragma: no cover - manual inspection helper
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_subcontract.pdf"
    for cl in extract_clauses(path):
        print(f"[{cl.section}] p.{cl.pages} {cl.heading!r}: {cl.text[:90]}")
