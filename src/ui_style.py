"""M3 look and feel: colours, the one CSS block, and small HTML / markdown helpers.

Most of the styling lives in .streamlit/config.toml: [theme] (font, radius)
and [theme.light] / [theme.dark] (page, card, text and badge colours; the red /
orange / gray / green badges are themed to the severity and source colours).
This file only adds what the theme cannot do: the hero band, card padding and
shadow, severity stripes, the quote box, hover and press feedback, focus rings
and the first-render motion.

Light and dark: Streamlit puts `color-scheme: light` or `dark` on `.stApp`
for the active theme. Every colour below is a CSS `light-dark(light, dark)`
token, so the custom CSS follows whatever theme Streamlit shows (device
setting, the menu, or the in-app toggle), instantly and without a rerun.

CSS that targets Streamlit internals (may need a look after a Streamlit
upgrade; everything else targets our own classes or `st-key-<key>` classes,
which Streamlit adds to any element created with `key=`):
  .stApp (its color-scheme)              where the light/dark tokens are defined
  [data-testid="stMainBlockContainer"]   full width and side padding
  [data-testid="stStatusWidget"]         hides the "running" indicator / Stop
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

Every piece of contract or AI text that goes into HTML passes through esc().
Text that goes into st.markdown goes through md() (markdown escaping).
"""

from __future__ import annotations

import html
import json
import re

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


def theme_script(choice: str) -> str:
    """Switch Streamlit's own theme (System / Light / Dark) from the in-app toggle.

    Streamlit 1.67 has no Python API to change the theme, so this clicks the
    matching item in Streamlit's own menu (kept hidden while it does so). That
    changes every Streamlit widget, the charts and our CSS at once, without a
    page reload, so the report on screen is kept. If the menu is not there
    (for example a host hides it), nothing happens.
    """
    item = json.dumps(f'[data-testid="stMainMenuItem-theme-{THEME_MENU_ITEM.get(choice, "System")}"]')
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
}

/* Full width with comfortable side padding (16 px on phones, up to 48 px). */
[data-testid="stMainBlockContainer"].block-container {
  max-width: none; padding-top: 4.25rem; padding-bottom: 4rem;
  padding-left: clamp(16px, 3.2vw, 48px); padding-right: clamp(16px, 3.2vw, 48px);
}
/* No "running" indicator or Stop button for viewers. */
[data-testid="stStatusWidget"] { display: none !important; }
[role="tab"] p { font-size: 15px; font-weight: 600; }
.st-key-js_sink { display: none; }

/* Cards: every container keyed rc_... */
.stVerticalBlock[class*="st-key-rc_"] {
  background: var(--rc-card); border: 1px solid var(--rc-border); border-radius: 12px;
  box-shadow: var(--rc-shadow); padding: 24px;
}
[class*="st-key-rc_kpi_"], [class*="st-key-rc_fc_"] {
  transition: transform 180ms var(--rc-ease), box-shadow 180ms var(--rc-ease);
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
  background: linear-gradient(120deg, var(--rc-hero-a) 0%, var(--rc-hero-b) 100%);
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
}
.rc-hero-h {
  color: #fff; font-size: 36px; line-height: 1.15; font-weight: 600; letter-spacing: -.02em;
  margin: 6px 0 10px; padding: 0;
}
.rc-hero-sub { color: #D9DEF5; font-size: 16px; line-height: 1.55; max-width: 680px; margin: 0; }
/* Theme and language switches on the hero */
.st-key-hero [data-testid="stButtonGroup"] button {
  background: rgba(255,255,255,.08) !important; border-color: rgba(255,255,255,.28) !important;
  color: #E0E7FF !important; min-height: 30px; padding: 2px 12px;
}
.st-key-hero [data-testid="stButtonGroup"] button:hover { background: rgba(255,255,255,.18) !important; }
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

/* Report header */
.st-key-rc_head h3 { font-size: 22px; line-height: 1.3; padding: 2px 0 0; }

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

/* Narrow screens */
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"].block-container { padding-top: 4rem; }
  .st-key-hero { padding: 18px 18px 24px; border-radius: 14px; }
  .st-key-hero_top > :last-child { margin-left: 0; }
  .rc-hero-h { font-size: 28px; }
  .rc-hero-sub { font-size: 15px; }
  .stVerticalBlock[class*="st-key-rc_"] { padding: 16px; }
  .stVerticalBlock[class*="st-key-rc_fc_"] { padding-left: 20px; }
}

/* No motion for people who asked for less */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
  [class*="st-key-rc_kpi_"]:hover, [class*="st-key-rc_fc_"]:hover { transform: none; }
}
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
