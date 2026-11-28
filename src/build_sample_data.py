"""Build the sample subcontract (PDF + DOCX) and the answer key.

Usage (from the project root):

    python src/build_sample_data.py

Outputs:
    data/sample_subcontract.pdf
    data/sample_subcontract.docx
    data/answer_key.json

The page numbers in the answer key refer to the PDF. They are found by
extracting the text of each PDF page with pypdf and locating each planted
quote, so they always match the PDF that was just generated. The tests then
check the PDF again independently.

No network access and no AI API are used.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

import sample_contract_content as content  # noqa: E402

DATA = ROOT / "data"
PDF_PATH = DATA / "sample_subcontract.pdf"
DOCX_PATH = DATA / "sample_subcontract.docx"
KEY_PATH = DATA / "answer_key.json"

FOOTER_LEFT = "Subcontract No. SAMPLE-2026-014 - FICTIONAL SAMPLE"


def normalize(text: str) -> str:
    """Collapse all whitespace so PDF line breaks do not matter."""
    return re.sub(r"\s+", " ", text).strip()


# --------------------------------------------------------------------------
# PDF
# --------------------------------------------------------------------------

class NumberedCanvas(rl_canvas.Canvas):
    """Canvas that writes 'Page X of Y' on every page."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._draw_footer(total)
            super().showPage()
        super().save()

    def _draw_footer(self, total: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.grey)
        self.drawString(inch, 0.6 * inch, FOOTER_LEFT)
        self.drawRightString(LETTER[0] - inch, 0.6 * inch, f"Page {self._pageNumber} of {total}")
        self.drawCentredString(LETTER[0] / 2, LETTER[1] - 0.55 * inch,
                               "FICTIONAL SAMPLE - NOT A REAL CONTRACT - NOT LEGAL ADVICE")
        self.restoreState()


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=base["Title"], fontName="Times-Bold", fontSize=17,
                                spaceAfter=6),
        "subtitle": ParagraphStyle("st", parent=base["Normal"], fontName="Times-Roman",
                                   fontSize=11, alignment=TA_CENTER, spaceAfter=4),
        "banner": ParagraphStyle("b", parent=base["Normal"], fontName="Helvetica-Bold",
                                 fontSize=8.5, alignment=TA_CENTER, borderColor=colors.black,
                                 borderWidth=0.8, borderPadding=5, spaceAfter=14,
                                 leading=11),
        "article": ParagraphStyle("a", parent=base["Heading2"], fontName="Times-Bold",
                                  fontSize=12.5, spaceBefore=12, spaceAfter=6),
        "body": ParagraphStyle("p", parent=base["Normal"], fontName="Times-Roman", fontSize=11,
                               leading=15, alignment=TA_JUSTIFY, spaceAfter=7),
        "bullet": ParagraphStyle("bl", parent=base["Normal"], fontName="Times-Roman",
                                 fontSize=11, leading=15, leftIndent=24, bulletIndent=10,
                                 spaceAfter=3),
        "cell": ParagraphStyle("c", parent=base["Normal"], fontName="Times-Roman", fontSize=10,
                               leading=12.5),
        "cellb": ParagraphStyle("cb", parent=base["Normal"], fontName="Times-Bold", fontSize=10,
                                leading=12.5),
    }


def _p(text: str, style) -> Paragraph:
    return Paragraph(escape(text), style)


def build_pdf(path: Path) -> None:
    s = _styles()
    story = []
    for block in content.BLOCKS:
        kind = block["kind"]
        if kind in ("title", "subtitle", "banner", "article"):
            story.append(_p(block["text"], s[kind]))
        elif kind == "para":
            story.append(_p(block["text"], s["body"]))
        elif kind == "section":
            paras = []
            for i, text in enumerate(block["text"]):
                if i == 0:
                    lead = f"<b>{escape(block['number'])} {escape(block['heading'])}.</b> "
                    paras.append(Paragraph(lead + escape(text), s["body"]))
                else:
                    paras.append(_p(text, s["body"]))
            # Keep each section on one page so quotes never straddle a page break.
            story.append(KeepTogether(paras))
        elif kind == "bullets":
            for item in block["items"]:
                story.append(Paragraph(escape(item), s["bullet"], bulletText="•"))
            story.append(Spacer(1, 6))
        elif kind == "table":
            widths = [w * inch for w in block["widths"]]
            data = [[Paragraph(escape(h), s["cellb"]) for h in block["header"]]]
            data += [[Paragraph(escape(c), s["cell"]) for c in row] for row in block["rows"]]
            t = Table(data, colWidths=widths, repeatRows=1)
            t.setStyle(TableStyle([
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6e6e6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]))
            story.append(t)
            story.append(Spacer(1, 10))
        elif kind == "pagebreak":
            story.append(PageBreak())
        elif kind == "signature":
            story.append(Spacer(1, 10))
            story.append(_p("IN WITNESS WHEREOF, the Parties have signed this Subcontract as "
                            "of the Effective Date.", s["body"]))
            rows = []
            for company, role in content.SIGNATURE_PARTIES:
                rows.append([
                    Paragraph(f"<b>{escape(role.upper())}</b><br/>{escape(company)}<br/><br/>"
                              "By: ______________________________<br/>"
                              "Name: [fictional signer]<br/>Title: [fictional title]<br/>"
                              "Date: ____________", s["cell"])
                ])
            sig = Table([[rows[0][0], rows[1][0]]], colWidths=[3.25 * inch, 3.25 * inch])
            sig.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story.append(KeepTogether([sig]))
        else:
            raise ValueError(f"Unknown block kind: {kind}")

    doc = SimpleDocTemplate(
        str(path), pagesize=LETTER, leftMargin=inch, rightMargin=inch,
        topMargin=0.9 * inch, bottomMargin=0.9 * inch,
        title="Sample Framing Subcontract (Fictional)",
        author="subcontract-risk-checker sample data generator",
        subject="Fictional test data - not a real contract",
    )
    doc.build(story, canvasmaker=NumberedCanvas)


# --------------------------------------------------------------------------
# DOCX
# --------------------------------------------------------------------------

def _add_page_number_footer(section) -> None:
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = footer.add_run(FOOTER_LEFT + "    Page ")
    run.font.size = Pt(8)
    for code in ("PAGE",):
        r = footer.add_run()
        r.font.size = Pt(8)
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.set(qn("xml:space"), "preserve")
        instr.text = code
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        r._r.append(fld_begin)
        r._r.append(instr)
        r._r.append(fld_end)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = header.add_run("FICTIONAL SAMPLE - NOT A REAL CONTRACT - NOT LEGAL ADVICE")
    hr.font.size = Pt(8)


def build_docx(path: Path) -> None:
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(11)
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Inches(1)
    _add_page_number_footer(sec)
    doc.core_properties.title = "Sample Framing Subcontract (Fictional)"
    doc.core_properties.author = "subcontract-risk-checker sample data generator"

    for block in content.BLOCKS:
        kind = block["kind"]
        if kind == "banner":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(block["text"])
            r.bold = True
            r.font.size = Pt(9)
        elif kind == "title":
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(block["text"])
            r.bold = True
            r.font.size = Pt(16)
        elif kind == "subtitle":
            p = doc.add_paragraph(block["text"])
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif kind == "article":
            doc.add_heading(block["text"], level=2)
        elif kind == "para":
            doc.add_paragraph(block["text"])
        elif kind == "section":
            for i, text in enumerate(block["text"]):
                p = doc.add_paragraph()
                if i == 0:
                    p.add_run(f"{block['number']} {block['heading']}. ").bold = True
                p.add_run(text)
        elif kind == "bullets":
            for item in block["items"]:
                doc.add_paragraph(item, style="List Bullet")
        elif kind == "table":
            t = doc.add_table(rows=1, cols=len(block["header"]))
            t.style = "Table Grid"
            for cell, h in zip(t.rows[0].cells, block["header"]):
                cell.text = ""
                cell.paragraphs[0].add_run(h).bold = True
            for row in block["rows"]:
                cells = t.add_row().cells
                for cell, value in zip(cells, row):
                    cell.text = value
            doc.add_paragraph()
        elif kind == "pagebreak":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        elif kind == "signature":
            doc.add_paragraph("IN WITNESS WHEREOF, the Parties have signed this Subcontract "
                              "as of the Effective Date.")
            t = doc.add_table(rows=1, cols=2)
            for cell, (company, role) in zip(t.rows[0].cells, content.SIGNATURE_PARTIES):
                cell.text = ""
                para = cell.paragraphs[0]
                para.add_run(role.upper()).bold = True
                para.add_run(f"\n{company}\n\nBy: ______________________\n"
                             "Name: [fictional signer]\nTitle: [fictional title]\n"
                             "Date: ____________")
        else:
            raise ValueError(f"Unknown block kind: {kind}")
    doc.save(str(path))


# --------------------------------------------------------------------------
# Answer key
# --------------------------------------------------------------------------

def find_page(pages_text: list[str], quote: str) -> int:
    target = normalize(quote)
    hits = [i + 1 for i, t in enumerate(pages_text) if target in t]
    if len(hits) != 1:
        raise RuntimeError(f"Quote found on pages {hits}, expected exactly one: {quote[:60]}...")
    return hits[0]


def build_answer_key(pdf_path: Path, key_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    pages_text = [normalize(p.extract_text() or "") for p in reader.pages]
    clauses = []
    for n, block in enumerate(content.planted_sections(), start=1):
        pl = block["plant"]
        clauses.append({
            "clause_id": f"C{n:02d}",
            "section": block["number"],
            "section_heading": block["heading"],
            "page": find_page(pages_text, pl["quote"]),
            "quote": pl["quote"],
            "rule_id": pl["rule_id"],
            "expected_severity": pl["expected_severity"],
            "should_flag": pl["should_flag"],
            **({"comment": pl["comment"]} if "comment" in pl else {}),
        })
    key = {
        "document": "data/sample_subcontract.pdf",
        "page_count": len(reader.pages),
        "note": ("Fictional test data. Page numbers refer to the PDF. Clauses with "
                 "should_flag false (fair clauses and decoys) have rule_id null: a good "
                 "checker must NOT flag them."),
        "clauses": clauses,
    }
    key_path.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
    return key


def main() -> None:
    DATA.mkdir(exist_ok=True)
    build_pdf(PDF_PATH)
    build_docx(DOCX_PATH)
    key = build_answer_key(PDF_PATH, KEY_PATH)
    print(f"Wrote {PDF_PATH.relative_to(ROOT)} ({key['page_count']} pages)")
    print(f"Wrote {DOCX_PATH.relative_to(ROOT)}")
    print(f"Wrote {KEY_PATH.relative_to(ROOT)} ({len(key['clauses'])} clauses)")


if __name__ == "__main__":
    main()
