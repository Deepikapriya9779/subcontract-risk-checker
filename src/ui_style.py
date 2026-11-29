"""M3 look and feel: colours, the one CSS block, and small HTML / markdown helpers.

Most of the styling lives in .streamlit/config.toml ([theme]): font, page and
card colours, borders, radius, and the badge colours (Streamlit's red /
orange / gray / green badges are themed to the severity and source colours
below). This file only adds what the theme cannot do: the hero band, card
padding and shadow, severity stripes, the quote box, hover and press
feedback, focus rings and the first-render motion.

CSS that targets Streamlit internals (may need a look after a Streamlit
upgrade; everything else targets our own classes or `st-key-<key>` classes,
which Streamlit adds to any element created with `key=`):
  [data-testid="stMainBlockContainer"]   page max width
  [data-testid="stHeading"] h1           the product name inside the hero
  [role="tab"] p                         tab label size
  [data-testid="stBaseButton-primary"],
  [data-testid="stBaseButton-secondary"],
  [data-testid="stBaseButton-tertiary"]  hover / press feedback
  [data-testid="stButtonGroup"] button[data-selected="true"]   selected pills in indigo
  [data-testid="stButtonGroup"] [role="radiogroup"]            pills wrap on narrow screens
  [data-testid="stCode"] pre             border of the "Ask for instead" box
  [data-testid="stFileUploaderDropzone"] dashed upload box

Every piece of contract or AI text that goes into HTML passes through esc().
Text that goes into st.markdown goes through md() (markdown escaping).
"""

from __future__ import annotations

import html
import re

# ------------------------------------------------------------------ colours

PAGE = "#F7F8FA"
CARD = "#FFFFFF"
BORDER = "#E4E7EC"
TEXT = "#101828"
SECONDARY = "#475467"
MUTED = "#667085"
NAVY = "#1D2B53"
NAVY_DARK = "#141E3D"
INDIGO = "#4F46E5"
INDIGO_DEEP = "#312E81"
INDIGO_TINT = "#F5F7FF"

SEVERITY_COLOURS = {  # text, background, stripe / chart fill
    "high": {"text": "#B42318", "bg": "#FEF3F2", "fill": "#D92D20"},
    "medium": {"text": "#B54708", "bg": "#FFFAEB", "fill": "#F79009"},
    "low": {"text": "#344054", "bg": "#F2F4F7", "fill": "#98A2B3"},
}
UNSURE_STRIPE = "#D0D5DD"
NO_FINDINGS_FILL = "#F2F4F7"

SOURCE_COLOURS = {  # text, background
    "verified": {"text": "#067647", "bg": "#ECFDF3"},
    "unverified": {"text": "#B54708", "bg": "#FFFAEB"},
    "industry": {"text": "#344054", "bg": "#F2F4F7"},
}

# Streamlit markdown badge colours, themed in config.toml to the values above.
SEVERITY_BADGE = {"high": "red", "medium": "orange", "low": "gray"}
SOURCE_BADGE = {"verified": "green", "unverified": "orange", "industry": "gray"}


# ------------------------------------------------------------------ escaping

_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|>~$:<])")


def md(text: str | None) -> str:
    """Escape contract or AI text so Streamlit shows it literally, not as markdown."""
    return _MD_SPECIAL.sub(r"\\\1", (text or "").replace("\n", " "))


def esc(text: str | None) -> str:
    """Escape contract or AI text for HTML."""
    return html.escape(" ".join(str(text or "").split()), quote=True)


# ------------------------------------------------------------------ markdown badges

def severity_badge(severity: str, label: str) -> str:
    """Markdown badge such as :red-badge[HIGH RISK]. Severity is always in words."""
    return f":{SEVERITY_BADGE.get(severity, 'gray')}-badge[{md(label)}]"


def source_badge(source: str, label: str) -> str:
    return f":{SOURCE_BADGE.get(source, 'gray')}-badge[{md(label)}]"


# ------------------------------------------------------------------ HTML helpers

def hero_html() -> str:
    return (
        '<div class="rc-hero-copy">'
        '<h2 class="rc-hero-h">Know what you’re signing.</h2>'
        '<p class="rc-hero-sub">Upload a subcontract from a general contractor. Get the risky '
        'clauses ranked, explained in plain English, with fairer wording to ask for.</p>'
        '</div>'
    )


def tag_html(text: str, kind: str = "tag") -> str:
    """Small label on the hero: kind "tag" (filled) or "pill" (white outline)."""
    return f'<span class="rc-{kind}">{esc(text)}</span>'


def label_html(text: str, extra: str = "") -> str:
    """Small uppercase section label, e.g. WHAT THE CONTRACT SAYS."""
    extra_html = f'<span class="rc-label-extra">{esc(extra)}</span>' if extra else ""
    return f'<div class="rc-label">{esc(text)}{extra_html}</div>'


def why_html(why: str | None, general: str | None) -> str:
    parts = [label_html("Why it hurts you")]
    if why:
        parts.append(f'<p class="rc-why">{esc(why)}</p>')
    if general:
        parts.append(f'<p class="rc-general">In general: {esc(general)}</p>')
    return '<div class="rc-why-block">' + "".join(parts) + "</div>"


def quote_html(quote: str, heading: str | None = None) -> str:
    return (label_html("What the contract says", heading or "")
            + f'<blockquote class="rc-quote">{esc(quote)}</blockquote>')


def legend_html(entries: list[tuple[str, str, str]]) -> str:
    """Inline legend: (colour, word, extra text) per entry; words carry the meaning."""
    items = "".join(
        f'<span class="rc-legend-item"><span class="rc-swatch" style="background:{c}"></span>'
        f'{esc(word)}{(" " + esc(extra)) if extra else ""}</span>'
        for c, word, extra in entries
    )
    return f'<div class="rc-legend">{items}</div>'


def progress_html(done: int, total: int) -> str:
    pct = 0 if not total else round(100 * done / total)
    return (
        f'<div class="rc-progress" role="progressbar" aria-valuemin="0" aria-valuemax="{total}" '
        f'aria-valuenow="{done}" aria-label="Findings reviewed">'
        f'<div class="rc-progress-bar" style="width:{pct}%"></div></div>'
    )


# ------------------------------------------------------------------ CSS

_CSS = f"""
:root {{
  --rc-border: {BORDER}; --rc-text: {TEXT}; --rc-secondary: {SECONDARY}; --rc-muted: {MUTED};
  --rc-navy: {NAVY}; --rc-indigo: {INDIGO};
  --rc-shadow: 0 1px 2px rgba(16,24,40,.06);
  --rc-shadow-hover: 0 6px 16px -4px rgba(16,24,40,.10), 0 2px 4px -2px rgba(16,24,40,.06);
  --rc-ease: cubic-bezier(.2,.7,.2,1);
}}
[data-testid="stMainBlockContainer"].block-container {{ max-width: 1200px; padding-top: 5rem; padding-bottom: 4rem; }}
[role="tab"] p {{ font-size: 15px; font-weight: 600; }}

/* Cards: every container keyed rc_... */
[class*="st-key-rc_"] {{
  background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px;
  box-shadow: var(--rc-shadow); padding: 24px;
}}
[class*="st-key-rc_kpi_"], [class*="st-key-rc_fc_"] {{
  transition: transform 180ms var(--rc-ease), box-shadow 180ms var(--rc-ease);
}}
[class*="st-key-rc_kpi_"]:hover, [class*="st-key-rc_fc_"]:hover {{
  transform: translateY(-2px); box-shadow: var(--rc-shadow-hover);
}}
[class*="st-key-rc_kpi_"] {{ padding: 18px 20px; }}
.st-key-kpi_row > * {{ flex: 1 1 150px; min-width: 140px; }}

/* Severity stripe on finding cards */
[class*="st-key-rc_fc_"] {{ position: relative; overflow: hidden; padding-left: 28px; }}
[class*="st-key-rc_fc_"]::before {{
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
  background: {UNSURE_STRIPE}; transform-origin: top;
}}
[class*="st-key-rc_fc_high_"]::before {{ background: {SEVERITY_COLOURS["high"]["fill"]}; }}
[class*="st-key-rc_fc_medium_"]::before {{ background: {SEVERITY_COLOURS["medium"]["fill"]}; }}
[class*="st-key-rc_fc_low_"]::before {{ background: {SEVERITY_COLOURS["low"]["fill"]}; }}

/* Hero band */
.st-key-hero {{
  background: linear-gradient(120deg, {NAVY} 0%, {INDIGO_DEEP} 100%);
  border-radius: 16px; padding: 28px 36px 32px; color: #fff;
  box-shadow: 0 12px 32px -12px rgba(29,43,83,.45);
}}
.st-key-hero [data-testid="stHeading"] h1 {{
  color: #fff; font-size: 15px; font-weight: 600; line-height: 1.4; padding: 0; letter-spacing: .01em;
}}
.st-key-hero_top > :last-child {{ margin-left: auto; }}
.rc-tag {{
  display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase;
  color: #E0E7FF; background: rgba(255,255,255,.12); border-radius: 999px; padding: 2px 9px;
}}
.rc-pill {{
  display: inline-block; font-size: 12px; font-weight: 600; color: #fff;
  border: 1px solid rgba(255,255,255,.7); border-radius: 999px; padding: 4px 12px; white-space: nowrap;
}}
.rc-hero-h {{
  color: #fff; font-size: 36px; line-height: 1.15; font-weight: 600; letter-spacing: -.02em;
  margin: 6px 0 10px; padding: 0;
}}
.rc-hero-sub {{ color: #D9DEF5; font-size: 16px; line-height: 1.55; max-width: 640px; margin: 0; }}

/* Not-legal-advice notice */
.st-key-notice {{ background: {INDIGO_TINT}; border: 1px solid #D6DBFA; border-radius: 12px; padding: 14px 18px; }}
.st-key-notice p {{ color: #26324F; font-size: 15px; line-height: 1.55; }}

/* Input card */
.st-key-sample_panel {{ background: #F9FAFB; border: 1px dashed #D0D5DD; border-radius: 10px; padding: 18px 20px; height: 100%; }}
[data-testid="stFileUploaderDropzone"] {{ border: 1px dashed #C4CAD4; background: #FBFCFD; }}

/* Report header */
.st-key-rc_head h3 {{ font-size: 22px; line-height: 1.3; padding: 2px 0 0; }}

/* Card titles, empty detail panel */
.rc-card-title {{ font-size: 16px; font-weight: 600; color: {TEXT}; line-height: 1.4; }}
.rc-card-sub {{ font-size: 13px; color: {MUTED}; line-height: 1.45; margin-top: 2px; }}
.rc-empty-detail {{
  display: flex; gap: 12px; align-items: flex-start; padding: 20px; border: 1px dashed #D0D5DD;
  border-radius: 12px; color: {MUTED}; font-size: 14px; line-height: 1.5; background: #FBFCFD;
}}
.rc-empty-icon {{ font-size: 18px; color: #98A2B3; line-height: 1.2; }}

/* Labels and text blocks */
.rc-eyebrow, .rc-label {{
  font-size: 11px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: {MUTED};
}}
.rc-label {{ margin: 0 0 6px; }}
.rc-label-extra {{ text-transform: none; letter-spacing: 0; font-weight: 500; margin-left: 6px; color: #98A2B3; }}
.rc-label-extra::before {{ content: "· "; }}
.rc-why {{ color: {TEXT}; font-size: 15px; line-height: 1.55; margin: 0 0 4px; }}
.rc-general {{ color: {MUTED}; font-size: 13px; line-height: 1.5; margin: 0; }}
.rc-quote {{
  margin: 0; padding: 12px 14px; background: #F9FAFB; border-left: 3px solid #D0D5DD;
  border-radius: 0 8px 8px 0; color: #1D2939; font-size: 15px; line-height: 1.6;
}}
[data-testid="stCode"] pre {{ border: 1px solid #E0E4FB; border-radius: 8px; }}
.rc-legend {{ display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: {SECONDARY}; }}
.rc-legend-item {{ display: inline-flex; align-items: center; gap: 6px; }}
.rc-swatch {{ width: 10px; height: 10px; border-radius: 3px; display: inline-block; box-shadow: inset 0 0 0 1px rgba(16,24,40,.08); }}
.rc-progress {{ height: 4px; background: #EAECF0; border-radius: 999px; overflow: hidden; }}
.rc-progress-bar {{ height: 100%; background: {INDIGO}; border-radius: 999px; transition: width 240ms var(--rc-ease); }}

/* Buttons: darken on hover, press down 1px */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-tertiary"] {{
  transition: background-color 150ms ease-out, border-color 150ms ease-out, color 150ms ease-out, transform 100ms ease-out;
}}
[data-testid="stBaseButton-primary"]:hover {{ background: {NAVY_DARK}; border-color: {NAVY_DARK}; color: #fff; }}
[data-testid="stBaseButton-secondary"]:hover {{ background: #F2F4F7; border-color: #C4CAD4; color: {TEXT}; }}
[data-testid="stBaseButton-tertiary"] {{ color: {INDIGO}; }}
[data-testid="stBaseButton-tertiary"]:hover {{ color: #3730A3; }}
[data-testid="stBaseButton-primary"]:active, [data-testid="stBaseButton-secondary"]:active,
[data-testid="stBaseButton-tertiary"]:active {{ transform: translateY(1px); }}
[data-testid="stButtonGroup"] [role="radiogroup"] {{ flex-wrap: wrap !important; row-gap: 6px; }}
[data-testid="stButtonGroup"] button[data-selected="true"] {{
  background: #EEF2FF !important; border-color: {INDIGO} !important; color: #3730A3 !important;
}}

/* Visible focus rings for keyboard users */
a:focus-visible, button:focus-visible, input:focus-visible, textarea:focus-visible,
[tabindex]:focus-visible, [role="tab"]:focus-visible {{
  outline: 2px solid {INDIGO} !important; outline-offset: 2px; border-radius: 6px;
}}

/* Narrow screens */
@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"].block-container {{ padding-top: 4.25rem; }}
  .st-key-hero {{ padding: 20px 20px 24px; border-radius: 14px; }}
  .rc-hero-h {{ font-size: 28px; }}
  .rc-hero-sub {{ font-size: 15px; }}
  [class*="st-key-rc_"] {{ padding: 16px; }}
  [class*="st-key-rc_fc_"] {{ padding-left: 20px; }}
}}

/* No motion for people who asked for less */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
  [class*="st-key-rc_kpi_"]:hover, [class*="st-key-rc_fc_"]:hover {{ transform: none; }}
}}
"""

FADE_MS = 260
STRIPE_MS = 300
STAGGER_MS = 40
MAX_STAGGER_STEPS = 8  # never hold a card back more than 320 ms


def base_css() -> str:
    return f"<style>{_CSS}</style>"


def motion_css(groups: list[list[str]]) -> str:
    """First-render motion for the element keys given, staggered within each group.

    Each group is a list of `key=` values in the order they appear; groups start
    their stagger again from 0 (the "All findings" tab starts when it is opened).
    Only sent on the first render of a report, so reruns (filters, ticking
    "Reviewed") do not replay it. `backwards` fill keeps hover transforms working
    once the animation has ended.
    """
    rules = [
        "@keyframes rc-fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }",
        "@keyframes rc-stripe { from { transform: scaleY(0); } to { transform: scaleY(1); } }",
    ]
    for keys in groups:
        for i, key in enumerate(keys):
            delay = min(i, MAX_STAGGER_STEPS) * STAGGER_MS
            sel = f".st-key-{key}"
            rules.append(f"{sel} {{ animation: rc-fade-up {FADE_MS}ms var(--rc-ease) {delay}ms backwards; }}")
            if key.startswith("rc_fc_"):
                rules.append(f"{sel}::before {{ animation: rc-stripe {STRIPE_MS}ms ease-out {delay + 60}ms backwards; }}")
    body = "\n".join(rules)
    return f"<style>@media (prefers-reduced-motion: no-preference) {{\n{body}\n}}</style>"
