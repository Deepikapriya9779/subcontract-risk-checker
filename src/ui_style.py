"""M3 UI: the look of the screen, in one place.

"Technical blueprint on paper": a neutral paper background, ink text, 1px
hairline borders shared between cells like a drawing sheet, square corners,
no shadows or gradients, and one accent colour (orange) used only as a signal:
the primary button, HIGH RISK badges and markers, and the active tab.

Fonts, colours and corner radius are set in .streamlit/config.toml [theme]
(the supported way). This module holds the colour constants, the extra CSS
that the theme cannot express, and small HTML helpers. The CSS hooks on
classes this app sets itself (rc-*, and st-key-* classes that Streamlit adds
for a widget's or container's key) wherever possible; the few Streamlit
element selectors it uses are listed in STREAMLIT_SELECTORS so they are easy
to check after a Streamlit upgrade. If one stops matching, the element just
keeps Streamlit's default look.
"""

from __future__ import annotations

from html import escape

# ------------------------------------------------------------------ colours

PAPER = "#F2F2F1"      # page background
INK = "#282828"        # text, strong lines
SECONDARY = "#414140"  # secondary text
MUTED = "#72726F"      # labels, low-emphasis text
HAIRLINE = "#B3B3AF"   # 1px borders, axes
ACCENT = "#FA3600"     # signal only: primary button, HIGH RISK, active tab
WHITE = "#FFFFFF"

# Severity colours: HIGH is the only orange; MEDIUM ink; LOW grey.
SEVERITY_COLOUR = {"high": ACCENT, "medium": INK, "low": HAIRLINE}
# Source status colours (no orange: the source is not a risk signal).
SOURCE_COLOUR = {"verified": INK, "unverified": MUTED, "industry": HAIRLINE}

SANS = '"Inter Tight", "Inter", system-ui, -apple-system, "Segoe UI", sans-serif'
MONO = '"JetBrains Mono", ui-monospace, "SFMono-Regular", Menlo, Consolas, monospace'

# Streamlit's own element hooks used below (data-testid / element classes).
STREAMLIT_SELECTORS = (
    '[data-testid="stMainBlockContainer"]',
    ".stButton / .stDownloadButton / .stFormSubmitButton",
    '[data-testid="stTab"]',
    '[data-testid="stColumn"]',
    '[data-testid="stCode"]',
    '[data-testid="stExpander"] summary',
    '[data-testid="stHeadingWithActionElements"] (heading anchor link)',
)

# ------------------------------------------------------------------ CSS

CSS = f"""
<style>
:root {{
  --rc-paper: {PAPER}; --rc-ink: {INK}; --rc-secondary: {SECONDARY};
  --rc-muted: {MUTED}; --rc-hair: {HAIRLINE}; --rc-accent: {ACCENT};
  --rc-sans: {SANS}; --rc-mono: {MONO};
}}

/* Page width: wide layout, but capped so lines stay readable on 1920px screens. */
[data-testid="stMainBlockContainer"] {{
  max-width: 1280px; padding-left: 2rem; padding-right: 2rem; padding-top: 4.5rem;
}}
@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"] {{ padding-left: 1rem; padding-right: 1rem; padding-top: 4rem; }}
}}

/* Headings: uppercase and tight. Body text keeps sentence case. */
h1, h2, h3, h4, h5, h6 {{
  text-transform: uppercase; line-height: 1 !important; letter-spacing: -0.02em;
}}
h1 {{ font-weight: 600 !important; }}

/* ---------- mono labels, bracketed indices ---------- */
.rc-label, .rc-idx {{
  font-family: var(--rc-mono); font-size: 0.72rem; font-weight: 500; line-height: 1.2;
  text-transform: uppercase; letter-spacing: 0.04em; color: var(--rc-muted);
}}
.rc-idx {{ color: var(--rc-ink); }}

.rc-eyebrow {{
  display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; justify-content: space-between;
  border-top: 1px solid var(--rc-ink); border-bottom: 1px solid var(--rc-hair);
  padding: 0.45rem 0; margin-bottom: 1.25rem;
}}

.rc-intro {{ max-width: 46rem; color: var(--rc-secondary); font-size: 1.05rem; line-height: 1.45; }}

/* Section heads: [01] CHOOSE A CONTRACT, on a hairline. */
.rc-sec {{
  display: flex; align-items: baseline; gap: 0.75rem;
  border-top: 1px solid var(--rc-ink); padding-top: 0.6rem; margin-top: 1.5rem;
}}
.rc-sec h3 {{ font-size: 1.35rem; font-weight: 600; margin: 0; padding: 0; }}
.rc-sub {{
  display: flex; align-items: baseline; gap: 0.75rem;
  border-top: 1px solid var(--rc-hair); padding-top: 0.5rem; margin-top: 0.75rem; margin-bottom: 0.6rem;
}}
.rc-sub h4 {{ font-size: 1.05rem; font-weight: 600; margin: 0; padding: 0; }}

/* ---------- registration marks (+) on drawing-sheet cells ---------- */
.rc-marks {{ position: relative; }}
.rc-marks::before, .rc-marks::after {{
  content: "+"; position: absolute; font-family: var(--rc-mono); font-size: 0.9rem;
  line-height: 1; color: var(--rc-ink); pointer-events: none;
}}
.rc-marks::before {{ top: -0.5rem; left: -0.34rem; }}
.rc-marks::after {{ bottom: -0.5rem; right: -0.34rem; }}

/* ---------- not-legal-advice notice ---------- */
.rc-notice {{
  display: flex; gap: 0.9rem; align-items: flex-start;
  border: 1px solid var(--rc-ink); background: var(--rc-paper);
  padding: 0.85rem 1rem; margin: 1rem 0 0.5rem 0;
}}
.rc-notice .rc-marker {{
  flex: 0 0 auto; width: 0.7rem; height: 0.7rem; margin-top: 0.3rem; background: var(--rc-accent);
}}
.rc-notice .rc-label {{ color: var(--rc-ink); display: block; margin-bottom: 0.25rem; }}
.rc-notice p {{ margin: 0; color: var(--rc-ink); font-size: 1rem; line-height: 1.45; }}

/* ---------- badges: severity always in words ---------- */
.rc-badge {{
  display: inline-block; font-family: var(--rc-mono); font-size: 0.7rem; font-weight: 600;
  line-height: 1; letter-spacing: 0.05em; text-transform: uppercase; white-space: nowrap;
  padding: 0.32rem 0.5rem; border: 1px solid; vertical-align: middle;
}}
.rc-badge--high {{ background: var(--rc-accent); border-color: var(--rc-accent); color: {WHITE}; }}
.rc-badge--medium {{ background: transparent; border-color: var(--rc-ink); color: var(--rc-ink); }}
.rc-badge--low {{ background: transparent; border-color: var(--rc-hair); color: var(--rc-muted); }}

.rc-swatch {{
  display: inline-block; width: 0.6rem; height: 0.6rem; margin-right: 0.4rem; vertical-align: 0.05rem;
  border: 1px solid var(--rc-ink);
}}

/* ---------- buttons: square, 1px border, mono label, arrow cell ---------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{
  border: 1px solid var(--rc-ink); box-shadow: none; min-height: 2.6rem;
}}
.stButton button p, .stDownloadButton button p, .stFormSubmitButton button p {{
  font-family: var(--rc-mono); font-size: 0.8rem; font-weight: 500;
  text-transform: uppercase; letter-spacing: 0.04em;
}}
.stButton button[kind="primary"], .stFormSubmitButton button[kind="primaryFormSubmit"] {{
  border-color: var(--rc-accent);
}}
.stButton button:disabled {{ border-color: var(--rc-hair); }}
/* The separate arrow cell on the right: CHECK CONTRACT | -> */
.st-key-check_contract button, .st-key-download_pdf button, .st-key-sample_btn button {{
  padding-right: 0; gap: 0; align-items: stretch;
}}
.st-key-check_contract button p, .st-key-download_pdf button p, .st-key-sample_btn button p {{
  padding: 0 1rem 0 0.25rem; display: flex; align-items: center;
}}
.st-key-check_contract button::after, .st-key-download_pdf button::after, .st-key-sample_btn button::after {{
  content: "\\2192"; display: flex; align-items: center; justify-content: center;
  min-width: 2.6rem; border-left: 1px solid currentColor; font-family: var(--rc-mono);
}}
.st-key-download_pdf button::after {{ content: "\\2193"; }}
.st-key-check_contract button:disabled::after {{ border-left-color: var(--rc-hair); }}

/* ---------- tabs: mono uppercase; active tab uses the accent (theme primaryColor) ---------- */
[data-testid="stTab"] p {{
  font-family: var(--rc-mono); font-size: 0.8rem; font-weight: 500;
  text-transform: uppercase; letter-spacing: 0.04em;
}}

/* ---------- KPI tiles: bordered cells with shared hairlines ---------- */
.rc-kpis {{
  display: grid; grid-template-columns: repeat(8, minmax(0, 1fr));
  border-top: 1px solid var(--rc-ink); border-left: 1px solid var(--rc-hair);
  margin: 0.5rem 0 1.25rem 0;
}}
.rc-kpi {{
  border-right: 1px solid var(--rc-hair); border-bottom: 1px solid var(--rc-hair);
  padding: 0.7rem 0.75rem 0.8rem 0.75rem; min-height: 5.6rem;
  display: flex; flex-direction: column; justify-content: space-between; gap: 0.6rem;
}}
.rc-kpi .rc-label {{ display: flex; align-items: baseline; gap: 0.35rem; }}
.rc-kpi .rc-value {{
  font-family: var(--rc-sans); font-size: 2.1rem; font-weight: 500; line-height: 1;
  letter-spacing: -0.02em; color: var(--rc-ink); font-variant-numeric: tabular-nums;
}}
.rc-kpi .rc-value--small {{ font-size: 1.6rem; }}
.rc-kpi--high .rc-value {{ color: var(--rc-accent); }}
.rc-kpi .rc-dot {{ display: inline-block; width: 0.5rem; height: 0.5rem; background: var(--rc-accent); }}
@media (max-width: 1100px) {{ .rc-kpis {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }} }}
@media (max-width: 520px) {{ .rc-kpis {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }} }}

/* ---------- chart row: one bordered sheet, columns split by hairlines ---------- */
.st-key-dash_charts {{
  border-top: 1px solid var(--rc-ink); border-bottom: 1px solid var(--rc-hair);
  border-left: 1px solid var(--rc-hair); border-right: 1px solid var(--rc-hair);
  gap: 0;
}}
.st-key-dash_charts [data-testid="stColumn"] {{ padding: 0.75rem 0.9rem 1rem 0.9rem; }}
.st-key-dash_charts [data-testid="stColumn"] + [data-testid="stColumn"] {{
  border-left: 1px solid var(--rc-hair);
}}
@media (max-width: 640px) {{
  .st-key-dash_charts [data-testid="stColumn"] + [data-testid="stColumn"] {{
    border-left: none; border-top: 1px solid var(--rc-hair);
  }}
}}
.rc-cell-head {{ display: flex; justify-content: space-between; gap: 0.5rem; margin-bottom: 0.4rem; }}
.rc-legend {{ list-style: none; margin: 0.35rem 0 0 0; padding: 0; }}
.rc-legend li {{
  display: flex; justify-content: space-between; gap: 0.75rem; align-items: baseline;
  border-top: 1px solid var(--rc-hair); padding: 0.35rem 0; margin: 0;
  font-size: 0.9rem; color: var(--rc-ink);
}}
.rc-legend li:last-child {{ border-bottom: 1px solid var(--rc-hair); }}
.rc-legend--inline {{ display: flex; flex-wrap: wrap; gap: 0.2rem 1.25rem; }}
.rc-legend--inline li, .rc-legend--inline li:last-child {{ border: none; padding: 0.2rem 0; gap: 0.4rem; }}
.rc-legend .rc-count {{ font-family: var(--rc-mono); font-size: 0.85rem; font-variant-numeric: tabular-nums; }}

/* ---------- ranked table ---------- */
.rc-table-wrap {{ overflow-x: auto; margin-top: 0.5rem; }}
.rc-table {{ width: 100%; min-width: 680px; border-collapse: collapse; font-size: 0.92rem; color: var(--rc-ink); }}
.rc-table th {{
  font-family: var(--rc-mono); font-size: 0.7rem; font-weight: 500; text-transform: uppercase;
  letter-spacing: 0.04em; color: var(--rc-muted); text-align: left; white-space: nowrap;
  border-top: 1px solid var(--rc-ink); border-bottom: 1px solid var(--rc-ink);
  padding: 0.5rem 0.6rem; background: transparent;
}}
.rc-table td {{
  border-bottom: 1px solid var(--rc-hair); padding: 0.55rem 0.6rem; vertical-align: middle;
  background: transparent;
}}
.rc-table th + th, .rc-table td + td {{ border-left: 1px solid var(--rc-hair); }}
.rc-table td.rc-num {{ font-family: var(--rc-mono); font-size: 0.82rem; white-space: nowrap; }}
.rc-table td.rc-muted {{ color: var(--rc-secondary); }}
.rc-table tr {{ background: transparent !important; }}
.rc-note {{ color: var(--rc-secondary); font-size: 0.9rem; margin-top: 0.6rem; }}

.rc-empty {{
  border: 1px solid var(--rc-hair); border-top: 1px solid var(--rc-ink);
  padding: 1rem; color: var(--rc-ink);
}}
.rc-empty p {{ margin: 0.25rem 0 0 0; }}

/* ---------- full report cards ---------- */
.rc-card-head {{
  display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem;
  border-bottom: 1px solid var(--rc-hair); padding-bottom: 0.6rem; margin-bottom: 0.2rem;
}}
.rc-card-title {{ display: flex; gap: 0.7rem; align-items: baseline; }}
.rc-card-title h5 {{ font-size: 1.05rem; font-weight: 600; margin: 0; padding: 0; }}
[class*="st-key-card_"] strong {{
  font-family: var(--rc-mono); font-size: 0.72rem; font-weight: 500;
  text-transform: uppercase; letter-spacing: 0.04em; color: var(--rc-muted);
}}
[class*="st-key-card_"] blockquote {{
  border-left: 2px solid var(--rc-ink); margin: 0; padding: 0.1rem 0 0.1rem 0.9rem;
}}
[class*="st-key-card_"] blockquote, [class*="st-key-card_"] blockquote p {{ color: var(--rc-ink) !important; }}
[class*="st-key-card_"] [data-testid="stCode"] code {{
  font-family: var(--rc-sans); font-size: 0.95rem; line-height: 1.45;
}}
[class*="st-key-card_"] a {{ color: var(--rc-ink); text-decoration: underline; }}

/* Expander header in mono, like other labels. */
[data-testid="stExpander"] summary p {{
  font-family: var(--rc-mono); font-size: 0.78rem; text-transform: uppercase; letter-spacing: 0.04em;
}}

/* No heading anchor-link icons (they look like decoration here). */
[data-testid="stHeadingWithActionElements"] a[href^="#"] {{ display: none; }}
</style>
"""

# ------------------------------------------------------------------ HTML helpers

BADGE_CLASS = {"high": "rc-badge--high", "medium": "rc-badge--medium", "low": "rc-badge--low"}


def h(text: object) -> str:
    """Escape any contract, AI or rule text for use inside HTML."""
    return escape(str(text if text is not None else ""), quote=True)


def idx(n: int | str) -> str:
    """Bracketed index like [01]."""
    return f"[{n:02d}]" if isinstance(n, int) else f"[{n}]"


def badge(severity: str, label: str) -> str:
    cls = BADGE_CLASS.get(severity, "rc-badge--low")
    return f'<span class="rc-badge {cls}">{h(label.upper())}</span>'


def eyebrow(left: str, right: str) -> str:
    return (f'<div class="rc-eyebrow"><span class="rc-label">{h(left)}</span>'
            f'<span class="rc-label">{h(right)}</span></div>')


def intro(text: str) -> str:
    return f'<div class="rc-intro">{h(text)}</div>'


def notice(text: str) -> str:
    """The not-legal-advice notice: a bordered cell with an orange marker."""
    head, _, rest = text.partition(". ")
    return (
        '<div class="rc-notice rc-marks" role="note">'
        '<span class="rc-marker" aria-hidden="true"></span>'
        f'<div><span class="rc-label">{h(head)}</span><p>{h(rest or text)}</p></div>'
        "</div>"
    )


def section_head(n: int, title: str) -> str:
    return f'<div class="rc-sec"><span class="rc-idx">{idx(n)}</span><h3>{h(title)}</h3></div>'


def sub_head(label: str, title: str) -> str:
    return f'<div class="rc-sub"><span class="rc-idx">{h(label)}</span><h4>{h(title)}</h4></div>'


def kpi_tiles(kpis) -> str:
    cells = []
    for i, k in enumerate(kpis, start=1):
        extra = " rc-kpi--high" if k.key == "high" else ""
        dot = '<span class="rc-dot" aria-hidden="true"></span>' if k.key == "high" else ""
        small = " rc-value--small" if k.key == "time" else ""
        cells.append(
            f'<div class="rc-kpi{extra}"><span class="rc-label">{idx(i)} {dot}{h(k.label)}</span>'
            f'<span class="rc-value{small}">{h(k.value)}</span></div>'
        )
    return f'<div class="rc-kpis rc-marks">{"".join(cells)}</div>'


def cell_head(label: str, title: str, right: str = "") -> str:
    return (f'<div class="rc-cell-head"><span class="rc-label"><span class="rc-idx">{h(label)}</span> '
            f'{h(title)}</span><span class="rc-label">{h(right)}</span></div>')


def legend(rows: list[dict], colours: dict[str, str], key: str, inline: bool = False) -> str:
    items = []
    for r in rows:
        colour = colours.get(r[key], HAIRLINE)
        items.append(
            f'<li><span><span class="rc-swatch" style="background:{colour};border-color:{colour}"></span>'
            f'{h(r["label"])}</span><span class="rc-count">{r["count"]}</span></li>'
        )
    cls = "rc-legend rc-legend--inline" if inline else "rc-legend"
    return f'<ul class="{cls}">{"".join(items)}</ul>'


def ranked_table(rows) -> str:
    head = "".join(f"<th>{h(c)}</th>" for c in ("[#]", "Severity", "Rule", "Section", "Page", "Source"))
    body = []
    for r in rows:
        section = r.section + (f" ({r.section_heading})" if r.section_heading else "")
        body.append(
            "<tr>"
            f'<td class="rc-num">{idx(r.index)}</td>'
            f"<td>{badge(r.severity, r.severity_label)}</td>"
            f"<td>{h(r.rule_name)}</td>"
            f'<td class="rc-muted">{h(section)}</td>'
            f'<td class="rc-num">{r.page}</td>'
            f'<td class="rc-muted">{h(r.source_label)}</td>'
            "</tr>"
        )
    return (f'<div class="rc-table-wrap"><table class="rc-table"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


def empty_state(title: str, text: str) -> str:
    return f'<div class="rc-empty"><span class="rc-label">{h(title)}</span><p>{h(text)}</p></div>'


def card_head(n: int, title: str, severity: str, severity_label: str) -> str:
    return (f'<div class="rc-card-head"><div class="rc-card-title"><span class="rc-idx">{idx(n)}</span>'
            f'<h5>{h(title)}</h5></div>{badge(severity, severity_label)}</div>')
