"""M3 look and feel: colours, the one CSS block, and small HTML / markdown helpers.

Most of the styling lives in .streamlit/config.toml: [theme] (font, radius)
and [theme.light] / [theme.dark] (page, card, text and badge colours; the red /
orange / gray / green badges are themed to the severity and source colours).
This file only adds what the theme cannot do: the hero band, card padding and
shadow, severity stripes, the quote box, hover and press feedback, focus rings
and the motion (see "Motion" below).

Light and dark: Streamlit puts `color-scheme: light` or `dark` on `.stApp`
for the active theme. Every colour below is a CSS `light-dark(light, dark)`
token, so the custom CSS follows whatever theme Streamlit shows (device
setting, the menu, or the in-app toggle), instantly and without a rerun.

CSS that targets Streamlit internals (may need a look after a Streamlit
upgrade; everything else targets our own classes or `st-key-<key>` classes,
which Streamlit adds to any element created with `key=`):
  .stApp (its color-scheme)              where the light/dark tokens are defined
  [data-testid="stMainBlockContainer"]   full width and side padding
  [data-testid="stHeader"]               theme colour transition
  [data-testid="stHeading"] h1           the product name inside the hero
  [role="tab"] p                         tab label size
  [data-testid="stBaseButton-primary"],
  [data-testid="stBaseButton-secondary"],
  [data-testid="stBaseButton-tertiary"]  hover / press feedback, dark primary colour
  [data-testid="stButtonGroup"] button[data-selected="true"]   selected pills in indigo
  [data-testid="stButtonGroup"] [role="radiogroup"]            pills wrap on narrow screens
  [data-testid="stCode"] pre             border and line length of the "Ask for instead" box
  [data-testid="stFileUploaderDropzone"] dashed upload box
  [data-testid="stMainMenuButton"],
  [data-testid="stMainMenuItem-theme-*"],
  [data-testid="stMainMenuPopover"]      used by the theme toggle script (theme_script)
  [data-testid="stIconMaterial"]         check mark pop on a finished check step
  [data-testid="stTabPanel"]             tab content fade (with the rc-tab-fade class, report_script)
  [data-testid="stMetricValue"]          KPI count-up (report_script; changes the text only)
  .stDataFrameGlideDataEditor, .dvn-scroller   row hover band over the findings table (report_script;
                                         assumes Streamlit's 35 px rows = 2.1875rem)
  svg.marks                              the Vega chart drawing (fades in on the first render)
  [data-testid="stCode"] button[aria-label="Copied"]   "Copied" note after Streamlit's copy button
  .mark-rect path, .mark-text            Vega's SVG marks in the page strip (hover scale)

Motion. CSS first; JavaScript only for what CSS cannot do (scrolling to the
report, counting the KPI numbers up, telling a tab click from a rerun). Every
animation is 150-400 ms and eases out (the loading shimmer is a slow loop by
nature); the report reveal settles within about 0.8 s. The first-render reveal
(motion_css) and report_script are only sent on the first render of a report,
never on reruns (filters, tabs, pills, checkboxes, language or theme). People
who ask their device for reduced motion get none: every animation and
transition is switched off and the scroll to the report jumps instead of
gliding. Nothing animates the not-legal-advice notice.

Every piece of contract or AI text that goes into HTML passes through esc().
Text that goes into st.markdown goes through md() (markdown escaping).
"""

from __future__ import annotations

import base64
import functools
import html
import json
import logging
import re
from pathlib import Path

log = logging.getLogger(__name__)

# Hero band illustration (original artwork owned by the project author), pre-cropped
# to about 3:1 and kept under 80 KB because the CSS that embeds it is resent on every rerun.
HERO_BG_PATH = Path(__file__).resolve().parent.parent / "assets" / "hero_bg.jpg"

# ------------------------------------------------------------------ colours (light; dark in the CSS)

TEXT = "#101828"
INDIGO = "#4F46E5"

SEVERITY_COLOURS = {  # light theme: text, background, stripe / chart fill
    "high": {"text": "#B42318", "bg": "#FEF3F2", "fill": "#D92D20"},
    "medium": {"text": "#B54708", "bg": "#FFFAEB", "fill": "#F79009"},
    "low": {"text": "#344054", "bg": "#F2F4F7", "fill": "#98A2B3"},
}
SEVERITY_COLOURS_DARK = {
    "high": {"text": "#FDA29B", "bg": "#55160C", "fill": "#F04438"},
    "medium": {"text": "#FEC84B", "bg": "#4E1D09", "fill": "#F79009"},
    "low": {"text": "#CECFD2", "bg": "#1F242F", "fill": "#85888E"},
}
# Charts and the findings table use colours that read on both themes.
NO_FINDINGS_FILL = "rgba(152, 162, 179, 0.18)"
NO_FINDINGS_STROKE = "rgba(152, 162, 179, 0.45)"
TABLE_SEVERITY_BG = {  # translucent, so the cell text keeps the theme's own colour
    "high": "rgba(240, 68, 56, 0.16)",
    "medium": "rgba(247, 144, 9, 0.18)",
    "low": "rgba(152, 162, 179, 0.20)",
}

# Streamlit markdown badge colours, themed in config.toml.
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


# ------------------------------------------------------------------ HTML helpers (text passed in already translated)

def hero_html(heading: str, sub: str) -> str:
    return (f'<div class="rc-hero-copy"><h2 class="rc-hero-h">{esc(heading)}</h2>'
            f'<p class="rc-hero-sub">{esc(sub)}</p></div>')


def tag_html(text: str, kind: str = "tag") -> str:
    """Small label on the hero: kind "tag" (filled) or "pill" (white outline)."""
    return f'<span class="rc-{kind}">{esc(text)}</span>'


def label_html(text: str, extra: str = "", extra_kind: str = "") -> str:
    """Small uppercase section label, e.g. WHAT THE CONTRACT SAYS, with an optional note."""
    cls = "rc-label-extra" + (f" rc-label-{extra_kind}" if extra_kind else "")
    extra_html = f'<span class="{cls}">{esc(extra)}</span>' if extra else ""
    return f'<div class="rc-label">{esc(text)}{extra_html}</div>'


def why_html(label: str, why: str | None, general: str | None, note: str = "", note_kind: str = "") -> str:
    """'Why it hurts you' block. `general` is the full "In general: ..." line."""
    parts = [label_html(label, note, note_kind)]
    if why:
        parts.append(f'<p class="rc-why">{esc(why)}</p>')
    if general:
        parts.append(f'<p class="rc-general">{esc(general)}</p>')
    return '<div class="rc-why-block">' + "".join(parts) + "</div>"


def quote_html(label: str, quote: str, heading: str | None = None) -> str:
    return (label_html(label, heading or "")
            + f'<blockquote class="rc-quote" lang="en">{esc(quote)}</blockquote>')


def legend_html(entries: list[tuple[str, str, str]]) -> str:
    """Inline legend: (colour, word, extra text) per entry; words carry the meaning."""
    items = "".join(
        f'<span class="rc-legend-item"><span class="rc-swatch" style="background:{c}"></span>'
        f'{esc(word)}{(" " + esc(extra)) if extra else ""}</span>'
        for c, word, extra in entries
    )
    return f'<div class="rc-legend">{items}</div>'


def progress_html(done: int, total: int, label: str) -> str:
    pct = 0 if not total else round(100 * done / total)
    return (
        f'<div class="rc-progress" role="progressbar" aria-valuemin="0" aria-valuemax="{total}" '
        f'aria-valuenow="{done}" aria-label="{esc(label)}">'
        f'<div class="rc-progress-bar" style="width:{pct}%"></div></div>'
    )


# ------------------------------------------------------------------ theme toggle

THEME_MENU_ITEM = {"system": "System", "light": "Light", "dark": "Dark"}


def script_json(value) -> str:
    """JSON for inside a <script>: "<" is escaped, so no text can ever close the script tag."""
    return json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def theme_script(choice: str) -> str:
    """Switch Streamlit's own theme (System / Light / Dark) from the in-app toggle.

    Streamlit 1.67 has no Python API to change the theme, so this clicks the
    matching item in Streamlit's own menu (kept hidden while it does so). That
    changes every Streamlit widget, the charts and our CSS at once, without a
    page reload, so the report on screen is kept. If the menu is not there
    (for example a host hides it), nothing happens.
    """
    item = script_json(f'[data-testid="stMainMenuItem-theme-{THEME_MENU_ITEM.get(choice, "System")}"]')
    return """<script>
(function () {
  var doc = document, tries = 0, btn = null;
  var POPOVER = '[data-testid="stMainMenuPopover"]';
  var hide = doc.createElement("style");
  hide.textContent = POPOVER + '{opacity:0!important;pointer-events:none!important}';
  function cleanup(n) {
    // Close Streamlit's menu if it is still open, then stop hiding it.
    if (doc.querySelector(POPOVER) && n < 20) {
      if (n === 0 && btn) { btn.click(); }
      else { doc.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape", bubbles: true})); }
      setTimeout(function () { cleanup(n + 1); }, 40);
      return;
    }
    setTimeout(function () { hide.remove(); }, 60);
  }
  function pick() {
    var item = doc.querySelector(ITEM);
    if (item) { item.click(); setTimeout(function () { cleanup(0); }, 60); return; }
    if (++tries > 60) { cleanup(1); return; }
    setTimeout(pick, 30);
  }
  function open() {
    btn = doc.querySelector('[data-testid="stMainMenuButton"]');
    if (!btn) { if (++tries < 60) { setTimeout(open, 50); } return; }
    tries = 0; doc.head.appendChild(hide); btn.click(); setTimeout(pick, 30);
  }
  open();
})();
</script>""".replace("ITEM", item)


# ------------------------------------------------------------------ CSS

_CSS = """
.stApp {
  --rc-card: light-dark(#FFFFFF, #161B26);
  --rc-page: light-dark(#F7F8FA, #0C111D);
  --rc-border: light-dark(#E4E7EC, #333741);
  --rc-text: light-dark(#101828, #F5F5F6);
  --rc-secondary: light-dark(#475467, #CECFD2);
  --rc-muted: light-dark(#667085, #94969C);
  --rc-indigo: light-dark(#4F46E5, #6172F3);
  --rc-link: light-dark(#4F46E5, #8098F9);
  --rc-hero-a: light-dark(#1D2B53, #111A3A);
  --rc-hero-b: light-dark(#312E81, #1E1B4B);
  --rc-quote-bg: light-dark(#F9FAFB, #1F242F);
  --rc-quote-line: light-dark(#D0D5DD, #475467);
  --rc-ask-line: light-dark(#E0E4FB, #2D3366);
  --rc-notice-bg: light-dark(#F5F7FF, #1A1F3A);
  --rc-notice-line: light-dark(#D6DBFA, #2D3366);
  --rc-notice-text: light-dark(#26324F, #CECFD2);
  --rc-panel: light-dark(#F9FAFB, #131823);
  --rc-dashed: light-dark(#D0D5DD, #475467);
  --rc-track: light-dark(#EAECF0, #333741);
  --rc-stripe-high: light-dark(#D92D20, #F04438);
  --rc-stripe-medium: #F79009;
  --rc-stripe-low: light-dark(#98A2B3, #85888E);
  --rc-stripe-unsure: light-dark(#D0D5DD, #475467);
  --rc-btn: light-dark(#1D2B53, #444CE7);
  --rc-btn-hover: light-dark(#141E3D, #3538CD);
  --rc-btn2-hover: light-dark(#F2F4F7, #1F242F);
  --rc-btn2-line: light-dark(#C4CAD4, #475467);
  --rc-pill-bg: light-dark(#EEF2FF, #1A1F3A);
  --rc-pill-text: light-dark(#3730A3, #A4BCFD);
  --rc-shadow: light-dark(0 1px 2px rgba(16,24,40,.06), 0 1px 2px rgba(0,0,0,.40));
  --rc-shadow-hover: light-dark(0 6px 16px -4px rgba(16,24,40,.10), 0 8px 20px -6px rgba(0,0,0,.55));
  --rc-ease: cubic-bezier(.2,.7,.2,1);
  --rc-theme-t: background-color 250ms ease-out, color 250ms ease-out, border-color 250ms ease-out;
  --rc-skel: light-dark(#EAECF0, #262B36);
  --rc-skel-shine: light-dark(#F7F8FA, #323844);
  --rc-ok: light-dark(#067647, #75E0A7);
  --rc-ok-bg: light-dark(#ECFDF3, #053321);
  --rc-ok-line: light-dark(#ABEFC6, #085D3A);
}

/* Full width with comfortable side padding (16 px on phones, up to 48 px). */
[data-testid="stMainBlockContainer"].block-container {
  max-width: none; padding-top: 4.25rem; padding-bottom: 4rem;
  padding-left: clamp(16px, 3.2vw, 48px); padding-right: clamp(16px, 3.2vw, 48px);
}
[role="tab"] p { font-size: 15px; font-weight: 600; }
.st-key-js_sink, .st-key-fx_report { display: none; }

/* Cards: every container keyed rc_... */
.stVerticalBlock[class*="st-key-rc_"] {
  background: var(--rc-card); border: 1px solid var(--rc-border); border-radius: 12px;
  box-shadow: var(--rc-shadow); padding: 24px;
}
[class*="st-key-rc_kpi_"], [class*="st-key-rc_fc_"] {
  transition: transform 180ms var(--rc-ease), box-shadow 180ms var(--rc-ease), var(--rc-theme-t);
}
[class*="st-key-rc_kpi_"]:hover, [class*="st-key-rc_fc_"]:hover {
  transform: translateY(-2px); box-shadow: var(--rc-shadow-hover);
}
.stVerticalBlock[class*="st-key-rc_kpi_"] { padding: 18px 22px; }
.st-key-kpi_row > * { flex: 1 1 150px; min-width: 140px; }

/* Severity stripe on finding cards */
.stVerticalBlock[class*="st-key-rc_fc_"] { position: relative; overflow: hidden; padding-left: 28px; }
[class*="st-key-rc_fc_"]::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px;
  background: var(--rc-stripe-unsure); transform-origin: top;
}
[class*="st-key-rc_fc_high_"]::before { background: var(--rc-stripe-high); }
[class*="st-key-rc_fc_medium_"]::before { background: var(--rc-stripe-medium); }
[class*="st-key-rc_fc_low_"]::before { background: var(--rc-stripe-low); }

/* Hero band */
.st-key-hero {
  /* The illustration (hero_bg_css) sits under a navy shade: darkest on the left,
     where the heading and text are, lighter on the right so the crane and the
     person show through. The top edge is darkened too, for the switches on the
     right. Without the image the plain gradient below stays. */
  --rc-hero-shade:
    linear-gradient(180deg, rgba(17,26,58,.55) 0%, rgba(17,26,58,0) 42%),
    linear-gradient(90deg, light-dark(rgba(17,26,58,.86), rgba(12,17,38,.90)) 0%,
      light-dark(rgba(17,26,58,.78), rgba(12,17,38,.84)) 45%,
      light-dark(rgba(17,26,58,.38), rgba(12,17,38,.50)) 100%);
  background-color: var(--rc-hero-a);
  background-image: linear-gradient(120deg, var(--rc-hero-a) 0%, var(--rc-hero-b) 100%);
  background-repeat: no-repeat; background-size: cover; background-position: center, center, 75% 12%;
  background-origin: border-box;  /* the shade covers the 1px border too */
  border-radius: 16px; padding: 22px 36px 32px; color: #fff;
  box-shadow: light-dark(0 12px 32px -12px rgba(29,43,83,.45), 0 12px 32px -12px rgba(0,0,0,.6));
  border: 1px solid light-dark(transparent, #26305A);
}
.st-key-hero [data-testid="stHeading"] h1 {
  color: #fff; font-size: 15px; font-weight: 600; line-height: 1.4; padding: 0; letter-spacing: .01em;
}
.st-key-hero_top > :last-child { margin-left: auto; }
.rc-tag {
  display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase;
  color: #E0E7FF; background: rgba(255,255,255,.12); border-radius: 999px; padding: 2px 9px;
}
.rc-pill {
  display: inline-block; font-size: 12px; font-weight: 600; color: #fff;
  border: 1px solid rgba(255,255,255,.7); border-radius: 999px; padding: 4px 12px; white-space: nowrap;
  background: rgba(17,26,58,.45);
}
.rc-hero-h {
  color: #fff; font-size: 36px; line-height: 1.15; font-weight: 600; letter-spacing: -.02em;
  margin: 6px 0 10px; padding: 0;
}
.rc-hero-sub { color: #D9DEF5; font-size: 16px; line-height: 1.55; max-width: 680px; margin: 0; }
/* Theme and language switches on the hero */
.st-key-hero [data-testid="stButtonGroup"] button {
  /* A dark, frosted fill so the labels stay readable over the bright part of the image. */
  background: rgba(17,26,58,.62) !important; border-color: rgba(255,255,255,.32) !important;
  -webkit-backdrop-filter: blur(6px); backdrop-filter: blur(6px);
  color: #E0E7FF !important; min-height: 30px; padding: 2px 12px;
}
.st-key-hero [data-testid="stButtonGroup"] button:hover { background: rgba(44,58,112,.82) !important; }
.st-key-hero [data-testid="stButtonGroup"] button[data-selected="true"] {
  background: #FFFFFF !important; border-color: #FFFFFF !important; color: #1D2B53 !important;
}
.st-key-hero [data-testid="stButtonGroup"] button p { font-size: 13px; font-weight: 600; }

/* Not-legal-advice notice */
.st-key-notice { background: var(--rc-notice-bg); border: 1px solid var(--rc-notice-line); border-radius: 12px; padding: 14px 18px; }
.st-key-notice p { color: var(--rc-notice-text); font-size: 15px; line-height: 1.55; max-width: 150ch; }

/* Input card */
.st-key-sample_panel { background: var(--rc-panel); border: 1px dashed var(--rc-dashed); border-radius: 10px; padding: 18px 20px; height: 100%; }
[data-testid="stFileUploaderDropzone"] { border: 1px dashed var(--rc-btn2-line); background: var(--rc-panel); }

/* Report header (the scroll to the report stops below Streamlit's 60 px top bar) */
.st-key-rc_head { scroll-margin-top: 76px; }
.st-key-rc_head h3 { font-size: 22px; line-height: 1.3; padding: 2px 0 0; }
/* Short not-legal-advice line in the report header (still on screen after the scroll to the report) */
.st-key-head_notice p { color: var(--rc-notice-text); font-size: 14px; line-height: 1.5; margin: 0; }

/* Card titles, empty detail panel */
.rc-card-title { font-size: 16px; font-weight: 600; color: var(--rc-text); line-height: 1.4; }
.rc-card-sub { font-size: 13px; color: var(--rc-muted); line-height: 1.45; margin-top: 2px; }
.rc-empty-detail {
  display: flex; gap: 12px; align-items: flex-start; padding: 20px; border: 1px dashed var(--rc-dashed);
  border-radius: 12px; color: var(--rc-muted); font-size: 14px; line-height: 1.5; background: var(--rc-panel);
}
.rc-empty-icon { font-size: 18px; color: var(--rc-muted); line-height: 1.2; }

/* Labels and text blocks; long reading text keeps a comfortable line length */
.rc-eyebrow, .rc-label {
  font-size: 11px; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--rc-muted);
}
.rc-label { margin: 0 0 6px; }
.rc-label-extra { text-transform: none; letter-spacing: 0; font-weight: 500; margin-left: 6px; color: var(--rc-muted); }
.rc-label-extra::before { content: "· "; }
.rc-label-mt { color: var(--rc-link); }
.rc-label-mt::before { content: "· ◆ "; }
.rc-why { color: var(--rc-text); font-size: 15px; line-height: 1.55; margin: 0 0 4px; max-width: 110ch; }
.rc-general { color: var(--rc-muted); font-size: 13px; line-height: 1.5; margin: 0; max-width: 130ch; }
.rc-quote {
  margin: 0; padding: 12px 16px; background: var(--rc-quote-bg); border-left: 3px solid var(--rc-quote-line);
  border-radius: 0 8px 8px 0; color: var(--rc-text); font-size: 15px; line-height: 1.6; max-width: 90ch;
}
[data-testid="stCode"] pre { border: 1px solid var(--rc-ask-line); border-radius: 8px; max-width: 90ch; }
.rc-legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; color: var(--rc-secondary); }
.rc-legend-item { display: inline-flex; align-items: center; gap: 6px; }
.rc-swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block; box-shadow: inset 0 0 0 1px rgba(127,127,127,.35); }
.rc-progress { height: 4px; background: var(--rc-track); border-radius: 999px; overflow: hidden; }
.rc-progress-bar { height: 100%; background: var(--rc-indigo); border-radius: 999px; transition: width 240ms var(--rc-ease); }

/* Buttons: darken on hover, press down 1px. Dark theme primary is #444CE7 so white text passes AA. */
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-tertiary"] {
  transition: background-color 150ms ease-out, border-color 150ms ease-out, color 150ms ease-out, transform 100ms ease-out;
}
[data-testid="stBaseButton-primary"]:not(:disabled) { background: var(--rc-btn); border-color: var(--rc-btn); color: #fff; }
[data-testid="stBaseButton-primary"]:not(:disabled):hover { background: var(--rc-btn-hover); border-color: var(--rc-btn-hover); color: #fff; }
[data-testid="stBaseButton-secondary"]:hover { background: var(--rc-btn2-hover); border-color: var(--rc-btn2-line); color: var(--rc-text); }
[data-testid="stBaseButton-tertiary"] { color: var(--rc-link); }
[data-testid="stBaseButton-tertiary"]:hover { color: light-dark(#3730A3, #A4BCFD); }
[data-testid="stBaseButton-primary"]:active, [data-testid="stBaseButton-secondary"]:active,
[data-testid="stBaseButton-tertiary"]:active { transform: translateY(1px); }
[data-testid="stButtonGroup"] [role="radiogroup"] { flex-wrap: wrap !important; row-gap: 6px; }
[data-testid="stButtonGroup"] button[data-selected="true"] {
  background: var(--rc-pill-bg) !important; border-color: var(--rc-indigo) !important; color: var(--rc-pill-text) !important;
}

/* Bottom credit line */
.rc-credit {
  margin-top: 24px; padding-top: 16px; border-top: 1px solid var(--rc-border);
  text-align: center; font-size: 13px; color: var(--rc-muted); letter-spacing: .01em;
}

/* Visible focus rings for keyboard users */
a:focus-visible, button:focus-visible, input:focus-visible, textarea:focus-visible,
[tabindex]:focus-visible, [role="tab"]:focus-visible {
  outline: 2px solid var(--rc-indigo) !important; outline-offset: 2px; border-radius: 6px;
}
.st-key-hero button:focus-visible { outline-color: #FFFFFF !important; }

/* ---------------------------------------------------------------- motion */

/* Skeleton cards while a contract is being checked */
.rc-skel-row { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.rc-skel-card {
  background: var(--rc-card); border: 1px solid var(--rc-border); border-radius: 12px;
  padding: 16px 18px; display: flex; flex-direction: column; gap: 10px;
}
.rc-skel-bar { height: 10px; border-radius: 999px; background: var(--rc-skel); }
.rc-skel-bar.rc-w30 { width: 30%; height: 8px; }
.rc-skel-bar.rc-w70 { width: 70%; height: 14px; }
.rc-skel-bar.rc-w50 { width: 50%; }

/* Streamlit's copy button on the "Ask for instead" box: a short "Copied" note */
[data-testid="stCode"] button[aria-label="Copied"] { position: relative; color: var(--rc-ok); }
[data-testid="stCode"] button[aria-label="Copied"]::after {
  content: var(--rc-copied-text, "Copied"); position: absolute; right: calc(100% + 6px); top: 50%;
  transform: translateY(-50%); white-space: nowrap; font-size: 12px; font-weight: 600; line-height: 1;
  color: var(--rc-ok); background: var(--rc-ok-bg); border: 1px solid var(--rc-ok-line);
  border-radius: 999px; padding: 4px 9px; pointer-events: none; box-shadow: var(--rc-shadow-hover);
}

/* Findings table: Streamlit draws it on a canvas, so a pointer-events-free band
   (placed by report_script) marks the row under the pointer. */
.rc-row-hover {
  position: absolute; left: 0; top: 0; height: 35px; pointer-events: none; z-index: 1;
  background: light-dark(rgba(79,70,229,.06), rgba(128,152,249,.10)); opacity: 0;
}
.rc-row-hover.rc-on { opacity: 1; }

/* Page strip: a page box grows a little under the pointer (Vega draws SVG paths) */
.st-key-rc_ov_pages svg { overflow: visible; }
.st-key-rc_ov_pages .mark-text { pointer-events: none; }
.st-key-rc_ov_pages .mark-rect path { transform-box: fill-box; transform-origin: center; }

@media (prefers-reduced-motion: no-preference) {
  @keyframes rc-fade { from { opacity: 0; } to { opacity: 1; } }
  @keyframes rc-pop { from { transform: scale(.6); opacity: .4; } to { transform: none; opacity: 1; } }
  @keyframes rc-shimmer { from { background-position: 100% 0; } to { background-position: -100% 0; } }

  /* Theme switch: page, text, border and card colours ease over 250 ms. Zero
     specificity, so any element with its own transition keeps it. */
  :where(.stApp, .stApp *) { transition: var(--rc-theme-t); }

  .rc-skel-row { animation: rc-fade 200ms ease-out backwards; }
  .rc-skel-bar {
    background: linear-gradient(90deg, var(--rc-skel) 30%, var(--rc-skel-shine) 50%, var(--rc-skel) 70%);
    background-size: 200% 100%; animation: rc-shimmer 1.6s ease-in-out infinite;
  }
  [class*="st-key-stepdone_"] [data-testid="stIconMaterial"] {
    display: inline-block; animation: rc-pop 260ms var(--rc-ease) backwards;
  }
  html.rc-tab-fade [data-testid="stTabPanel"] { animation: rc-fade 150ms ease-out; }
  [data-testid="stCode"] button[aria-label="Copied"] svg { animation: rc-pop 200ms var(--rc-ease); }
  [data-testid="stCode"] button[aria-label="Copied"]::after { animation: rc-fade 150ms ease-out; }
  .st-key-rc_ov_pages .mark-rect path { transition: transform 160ms var(--rc-ease); }
  .rc-row-hover { transition: opacity 150ms ease-out; }
  .st-key-rc_ov_pages .mark-rect path:hover { transform: scale(1.08); }
}

/* Narrow screens */
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"].block-container { padding-top: 4rem; }
  .st-key-hero {
    padding: 18px 18px 24px; border-radius: 14px;
    /* Text runs the full width here, so the shade is even; the image crops to the person. */
    --rc-hero-shade: linear-gradient(180deg, light-dark(rgba(17,26,58,.84), rgba(12,17,38,.88)) 0%,
      light-dark(rgba(17,26,58,.80), rgba(12,17,38,.86)) 100%);
    background-position: center, 78% 50%;
  }
  .st-key-hero_top > :last-child { margin-left: 0; }
  .rc-hero-h { font-size: 28px; }
  .rc-hero-sub { font-size: 15px; }
  .stVerticalBlock[class*="st-key-rc_"] { padding: 16px; }
  .stVerticalBlock[class*="st-key-rc_fc_"] { padding-left: 20px; }
  .rc-skel-row { grid-template-columns: 1fr; }
}

/* No motion for people who asked for less */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
  [class*="st-key-rc_kpi_"]:hover, [class*="st-key-rc_fc_"]:hover { transform: none; }
  .st-key-rc_ov_pages .mark-rect path:hover { transform: none; }
}
"""

FADE_MS = 260
STRIPE_MS = 300
STAGGER_MS = 40
MAX_STAGGER_STEPS = 8  # never hold a card back more than 320 ms
# Report reveal, in order: header, KPI tiles (staggered), page strip and the two
# panels, then the findings table. Last one starts at 420 ms, so all settle by ~0.7 s.
REVEAL_KPI_MS = 80
REVEAL_PANELS_MS = (260, 300, 340)
REVEAL_TABLE_MS = 420
COUNT_UP_MS = 600


@functools.lru_cache(maxsize=1)
def hero_bg_css() -> str:
    """The hero illustration as a CSS rule, the JPEG embedded as a base64 data URI.

    Embedded rather than served from Streamlit's static folder: no config switch,
    no URL that depends on where the app is hosted (Community Cloud, a sub-path,
    an iframe), no second request that can fail, and it works in tests. Read
    once per process. If the file is missing the hero keeps its plain gradient.
    """
    try:
        data = HERO_BG_PATH.read_bytes()
    except OSError:
        log.warning("Hero image %s not found; using the plain hero gradient.", HERO_BG_PATH.name)
        return ""
    uri = "data:image/jpeg;base64," + base64.b64encode(data).decode("ascii")
    return f'.st-key-hero {{ background-image: var(--rc-hero-shade), url("{uri}"); }}'


def base_css(copied: str = "Copied") -> str:
    """The one CSS block. `copied` (our own screen text) is the note shown after the copy button is used."""
    note = json.dumps(re.sub(r"[<>\\]", "", copied))
    return f"<style>.stApp {{ --rc-copied-text: {note}; }}\n{_CSS}\n{hero_bg_css()}</style>"


def skeleton_html(cards: int = 3) -> str:
    """Grey placeholder cards with a soft shimmer, shown while a contract is checked."""
    card = ('<div class="rc-skel-card"><div class="rc-skel-bar rc-w30"></div>'
            '<div class="rc-skel-bar rc-w70"></div><div class="rc-skel-bar rc-w50"></div></div>')
    return f'<div class="rc-skel-row" aria-hidden="true">{card * cards}</div>'


def motion_css(groups: list[list[str | tuple[str, int]]], charts: list[str] = ()) -> str:
    """First-render motion for the element keys given, staggered within each group.

    Each group is a list of `key=` values in the order they appear; groups start
    their stagger again from 0 (the "All findings" tab starts when it is opened).
    An entry can also be (key, delay in ms) to place it on the reveal timeline.
    `charts` are keys of cards with a Vega chart: the drawing fades in when it
    arrives (Vega draws a moment after its card appears).
    Only sent on the first render of a report, so reruns (filters, ticking
    "Reviewed") do not replay it. `backwards` fill keeps hover transforms working
    once the animation has ended.
    """
    rules = [
        "@keyframes rc-fade-up { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }",
        "@keyframes rc-stripe { from { transform: scaleY(0); } to { transform: scaleY(1); } }",
    ]
    for keys in groups:
        for i, entry in enumerate(keys):
            key, delay = entry if isinstance(entry, tuple) else (entry, min(i, MAX_STAGGER_STEPS) * STAGGER_MS)
            sel = f".st-key-{key}"
            rules.append(f"{sel} {{ animation: rc-fade-up {FADE_MS}ms var(--rc-ease) {delay}ms backwards; }}")
            if key.startswith("rc_fc_"):
                rules.append(f"{sel}::before {{ animation: rc-stripe {STRIPE_MS}ms ease-out {delay + 60}ms backwards; }}")
    rules += [f".st-key-{key} svg.marks {{ animation: rc-fade {FADE_MS}ms ease-out backwards; }}" for key in charts]
    body = "\n".join(rules)
    return f"<style>@media (prefers-reduced-motion: no-preference) {{\n{body}\n}}</style>"


def report_script(kpi_values: list[str]) -> str:
    """First render of a report only: scroll to it, count the KPI numbers up, fade tab switches.

    - Scrolls the report header into view (smoothly; a jump with reduced motion).
    - Counts each KPI tile's number from 0 to its value over COUNT_UP_MS, by
      changing the text Streamlit already shows (so the tile looks exactly the
      same), starting with that tile's reveal. Ends on the exact text shown.
    - Installs, once per page, a listener that marks a click on a tab, so the
      tab content fades in on a tab switch but never on a rerun, and the row
      hover band for the Overview findings table (a canvas CSS cannot reach).
    """
    cfg = script_json({"values": [str(v) for v in kpi_values], "dur": COUNT_UP_MS,
                       "start": REVEAL_KPI_MS, "step": STAGGER_MS})
    return r"""<script>
(function () {
  var doc = document, cfg = CFG;
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  function when(find, fn, n) {
    var el = find();
    if (el) { fn(el); return; }
    if ((n || 0) < 180) { requestAnimationFrame(function () { when(find, fn, (n || 0) + 1); }); }
  }
  // Scroll once the page below the header is tall enough to bring it to the top
  // (or has stopped growing), so the smooth scroll does not stop short.
  when(function () { return doc.querySelector(".st-key-rc_head"); }, function (head) {
    var sc = doc.querySelector('[data-testid="stMain"]') || doc.scrollingElement, last = -1, still = 0, n = 0;
    (function settle() {
      var top = head.getBoundingClientRect().top - (sc.getBoundingClientRect ? Math.max(0, sc.getBoundingClientRect().top) : 0);
      var room = sc.scrollHeight - sc.clientHeight - sc.scrollTop;
      still = sc.scrollHeight === last ? still + 1 : 0; last = sc.scrollHeight;
      if (room >= top - 76 || still >= 8 || ++n > 90) {
        head.scrollIntoView({behavior: reduce ? "auto" : "smooth", block: "start"});
      } else { requestAnimationFrame(settle); }
    })();
  });
  if (!window.__rcTabFade) {
    window.__rcTabFade = true;
    var timer = null;
    var mark = function (e) {
      var tab = e.target && e.target.closest && e.target.closest('[role="tab"]');
      if (!tab || tab.getAttribute("aria-selected") === "true") { return; }
      doc.documentElement.classList.add("rc-tab-fade");
      clearTimeout(timer);
      timer = setTimeout(function () { doc.documentElement.classList.remove("rc-tab-fade"); }, 400);
    };
    doc.addEventListener("pointerdown", mark, true);
    doc.addEventListener("keydown", mark, true);
    // Row hover band: one element, moved to the table and row under the pointer.
    var band = doc.createElement("div"); band.className = "rc-row-hover";
    var place = function (x, y) {
      var hit = doc.elementFromPoint(x, y), grid = hit && hit.closest && hit.closest(".st-key-rc_ov_table .stDataFrameGlideDataEditor");
      if (!grid) { band.classList.remove("rc-on"); return; }
      var sc = grid.querySelector(".dvn-scroller"), r = grid.getBoundingClientRect();
      var row = parseFloat(getComputedStyle(doc.documentElement).fontSize) * 2.1875;
      var s = sc ? sc.scrollTop : 0, inY = y - r.top, idx = Math.floor((inY - row + s) / row);
      var bottom = sc ? Math.min(sc.clientHeight, sc.scrollHeight - s) : r.height;
      if (inY < row || inY > bottom || x - r.left > (sc ? sc.clientWidth : r.width)) { band.classList.remove("rc-on"); return; }
      if (band.parentNode !== grid) { grid.appendChild(band); }
      band.style.height = row + "px"; band.style.width = (sc ? sc.clientWidth : r.width) + "px";
      band.style.transform = "translateY(" + (row + idx * row - s) + "px)";
      band.classList.add("rc-on");
    };
    var last = null;
    doc.addEventListener("pointermove", function (e) { last = e; place(e.clientX, e.clientY); }, {passive: true});
    doc.addEventListener("scroll", function () { if (last) { place(last.clientX, last.clientY); } }, {passive: true, capture: true});
  }
  if (reduce) { return; }
  cfg.values.forEach(function (value, i) {
    var m = /^(\D*?)(\d+)(?:([.,])(\d+))?(\D*)$/.exec(value);
    if (!m || value === "0") { return; }
    var dec = m[4] ? m[4].length : 0, to = parseFloat(m[2] + (m[4] ? "." + m[4] : ""));
    function fmt(v) { var s = v.toFixed(dec); return m[1] + (m[3] ? s.replace(".", m[3]) : s) + m[5]; }
    when(function () {
      var box = doc.querySelector(".st-key-rc_kpi_" + i + ' [data-testid="stMetricValue"]');
      if (!box) { return null; }
      var walk = doc.createTreeWalker(box, NodeFilter.SHOW_TEXT), node;
      while ((node = walk.nextNode())) { if (node.nodeValue.trim() === value) { return node; } }
      return null;
    }, function (node) {
      var orig = node.nodeValue, t0 = null, prev = 0, wait = cfg.start + i * cfg.step;
      node.nodeValue = fmt(0);
      function tick(ts) {
        if (t0 === null) { t0 = ts + wait; }
        // A long frame (Streamlit drawing the charts) pauses the count instead of making it jump.
        if (prev && ts - prev > 50) { t0 += ts - prev - 16; }
        prev = ts;
        var k = Math.min(1, Math.max(0, (ts - t0) / cfg.dur));
        node.nodeValue = k >= 1 ? orig : fmt(to * (1 - Math.pow(1 - k, 3)));
        if (k < 1) { requestAnimationFrame(tick); }
      }
      requestAnimationFrame(tick);
    });
  });
})();
</script>""".replace("CFG", cfg)
