"""M3: write a Report as a PDF (in memory, with reportlab).

The PDF has the same content as the screen: the not-legal-advice notice, the
summary line, the numbered-sections warning when it applies, the ranked
flagged clauses and the "unsure" group. Severity is written in words.
"""

from __future__ import annotations

import io
import re
from pathlib import PurePath
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.report import FEW_SECTIONS_WARNING, Report, ReportItem

APP_TITLE = "Subcontract Risk Checker"
DISCLAIMER = (
    "Not legal advice. This report is a reading aid produced with the help of AI. "
    "It can miss risky clauses and can flag clauses that are fine. Have an attorney "
    "licensed in the project's state review the contract before you sign it."
)
SEVERITY_BG = {"high": colors.HexColor("#fde2e1"), "medium": colors.HexColor("#fff1cc"),
               "low": colors.HexColor("#e3effd")}


def download_name(contract_name: str, is_sample: bool = False) -> str:
    """File name for the downloaded report: letters, digits, dot, dash and underscore only."""
    stem = "sample_subcontract" if is_sample else PurePath(contract_name.replace("\\", "/")).stem
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._")[:80] or "contract"
    return f"risk_report_{stem}.pdf"


def _t(text: str | None) -> str:
    """Escape for reportlab's mini-markup; keep only characters the built-in fonts have."""
    text = (text or "").encode("cp1252", errors="replace").decode("cp1252")
    return escape(text)


def _styles():
    base = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=base["BodyText"], fontSize=9.5, leading=12.5, alignment=TA_LEFT)
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontSize=18, spaceAfter=4, alignment=TA_LEFT),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=4),
        "card_title": ParagraphStyle("card_title", parent=body, fontName="Helvetica-Bold", fontSize=11, leading=14),
        "body": body,
        "small": ParagraphStyle("small", parent=body, fontSize=8.5, leading=11, textColor=colors.HexColor("#444444")),
        "quote": ParagraphStyle("quote", parent=body, fontName="Helvetica-Oblique", leftIndent=10,
                                textColor=colors.HexColor("#222222")),
        "notice": ParagraphStyle("notice", parent=body, fontName="Helvetica-Bold", textColor=colors.HexColor("#7a1f1f")),
    }


def _card(n: int, item: ReportItem, st) -> KeepTogether:
    rows = [
        [Paragraph(f"{n}. {_t(item.rule_name)}", st["card_title"]),
         Paragraph(f"<b>{_t(item.severity_label.upper())}</b>", st["body"])],
    ]
    details = [
        Paragraph(f"<b>Where:</b> {_t(item.location)}", st["body"]),
        Paragraph("<b>Exact clause text:</b>", st["body"]),
        Paragraph(f"“{_t(item.quote)}”", st["quote"]),
        Paragraph(f"<b>Why it hurts you:</b> {_t(item.why_it_hurts)}", st["body"]),
        Paragraph(f"<b>In general:</b> {_t(item.why_it_hurts_general)}", st["small"]),
        Paragraph(f"<b>Suggested fairer wording:</b> {_t(item.suggested_wording)}", st["body"]),
    ]
    if item.wording_basis:
        details.append(Paragraph(f"<b>Basis for the wording:</b> {_t(item.wording_basis)}", st["small"]))
    source = _t(item.source.label)
    if item.source.is_statute:
        source += f"<br/>{_t(item.source.url)}"
    details.append(Paragraph(f"<b>Source:</b> {source}", st["body"]))
    for d in details:
        rows.append([d, ""])

    table = Table(rows, colWidths=[5.3 * inch, 1.6 * inch])
    style = [
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#999999")),
        ("BACKGROUND", (1, 0), (1, 0), SEVERITY_BG.get(item.severity, colors.HexColor("#eeeeee"))),
        ("LINEBELOW", (0, 0), (-1, 0), 0.4, colors.HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    style += [("SPAN", (0, i), (1, i)) for i in range(1, len(rows))]
    table.setStyle(TableStyle(style))
    return KeepTogether([table, Spacer(1, 8)])


def report_to_pdf(report: Report) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=LETTER, leftMargin=0.8 * inch, rightMargin=0.8 * inch,
        topMargin=0.7 * inch, bottomMargin=0.7 * inch,
        title=f"{APP_TITLE} report", author=APP_TITLE,
    )
    st = _styles()
    story = [
        Paragraph(APP_TITLE, st["title"]),
        Paragraph(f"Report for: <b>{_t(report.contract_name)}</b>", st["body"]),
        Paragraph(f"Checked: {report.created_at:%Y-%m-%d %H:%M}"
                  + (f" &nbsp; Time taken: {report.seconds:.1f} seconds" if report.seconds is not None else ""),
                  st["small"]),
        Spacer(1, 6),
        Paragraph(_t(DISCLAIMER), st["notice"]),
        Spacer(1, 6),
        Paragraph(f"<b>Summary:</b> {_t(report.summary_line)}", st["body"]),
    ]
    if report.few_sections:
        story += [Spacer(1, 4), Paragraph(f"<b>Warning:</b> {_t(FEW_SECTIONS_WARNING)}", st["body"])]

    story.append(Paragraph("Risky clauses (ranked high to medium to low)", st["h2"]))
    if report.flagged:
        story += [_card(i, it, st) for i, it in enumerate(report.flagged, start=1)]
    else:
        story.append(Paragraph("No risky clauses were flagged. That does not mean the contract is safe.",
                               st["body"]))

    story.append(Paragraph("Unsure: have a person check", st["h2"]))
    if report.unsure:
        story.append(Paragraph("The AI was not confident these clauses match a rule. A person should read them.",
                               st["small"]))
        story.append(Spacer(1, 4))
        story += [_card(i, it, st) for i, it in enumerate(report.unsure, start=1)]
    else:
        story.append(Paragraph("None.", st["body"]))

    if report.rejected:
        story.append(Paragraph("Rejected by the checks", st["h2"]))
        story.append(Paragraph(
            "These AI findings were thrown out by code because they did not hold up "
            "(for example, the quote was not word for word in the contract). They are not shown above.",
            st["small"]))
        for r in report.rejected:
            story.append(Paragraph(
                f"Section {_t(r['section']) or '?'}, rule {_t(r['rule_id']) or '?'}: {_t(r['reason'])}",
                st["small"]))

    def footer(canvas, doc_):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(0.8 * inch, 0.45 * inch, "Not legal advice. Have an attorney review the contract.")
        canvas.drawRightString(LETTER[0] - 0.8 * inch, 0.45 * inch, f"Page {doc_.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
