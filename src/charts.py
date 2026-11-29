"""M3 charts (Altair). Built from DashboardData only; no Streamlit import.

Both charts carry a named point selection so the screen can filter on a click
(st.altair_chart(..., on_select="rerun")). The selected mark stays at full
strength and the others are dimmed. Severity is always in words in the
tooltips and legends, never colour alone.

Colours work on both the light and the dark theme: the severity fills are the
same in both, "no findings" boxes are a translucent grey, and axis labels and
tooltips are left to Streamlit's chart theme (theme="streamlit"), which
follows the active app theme in the browser without a rerun.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from src.dashboard import SEVERITIES, SEVERITY_WORD, DashboardData
from src.i18n import t, tn
from src.ui_style import NO_FINDINGS_FILL, NO_FINDINGS_STROKE, SEVERITY_COLOURS, TEXT

PAGE_SELECTION = "page_pick"
SEVERITY_SELECTION = "severity_pick"
FONT = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
NONE_WORD = "No risky clauses"

_LEVELS = [SEVERITY_WORD[s] for s in SEVERITIES] + [NONE_WORD]
_LEVEL_FILL = [SEVERITY_COLOURS[s]["fill"] for s in SEVERITIES] + [NO_FINDINGS_FILL]


def _config(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    return (
        chart.configure(font=FONT, background="transparent")
        .configure_view(stroke=None)
        .configure_axis(labelFont=FONT, titleFont=FONT, grid=False, domain=False, ticks=False)
    )


def page_strip_frame(data: DashboardData, lang: str = "en") -> pd.DataFrame:
    rows = []
    for p in data.by_page:
        level = SEVERITY_WORD.get(p.top_severity, NONE_WORD) if p.top_severity else NONE_WORD
        rows.append({
            "page": p.page,
            "count": p.count,
            "label": str(p.count) if p.count else "",
            "level": level,  # colour key (fixed); the tooltip text below is translated
            "highest": t(f"sev_risk_{p.top_severity}", lang) if p.count else t("chart_none", lang),
            "risky": tn("chart_risky", p.count, lang) if p.count else t("no_risky_on_page", lang),
            "sections": ", ".join(p.sections) or "–",
            "rules": "; ".join(p.rules) or "–",
            "text_dark": level != SEVERITY_WORD["high"],
            "row": "",
        })
    return pd.DataFrame(rows)


def page_strip(data: DashboardData, lang: str = "en") -> alt.TopLevelMixin:
    """One small box per contract page, filled with the highest severity found on it."""
    df = page_strip_frame(data, lang)
    pick = alt.selection_point(name=PAGE_SELECTION, fields=["page"], on="click", clear="dblclick", empty=True)
    many = data.page_count > 30
    x = alt.X(
        "page:O", title=None, sort="ascending",
        scale=alt.Scale(paddingInner=0.16, paddingOuter=0),
        axis=alt.Axis(labelAngle=0, labelFontSize=11, labelPadding=6, labelOverlap="greedy",
                      labelExpr="datum.value % 5 == 0 || datum.value == 1 ? datum.label : ''" if many else alt.Undefined),
    )
    tooltip = [
        alt.Tooltip("page:O", title=t("chart_page", lang)),
        alt.Tooltip("risky:N", title=t("chart_findings", lang)),
        alt.Tooltip("highest:N", title=t("chart_highest", lang)),
        alt.Tooltip("sections:N", title=t("chart_sections", lang)),
        alt.Tooltip("rules:N", title=t("chart_rules", lang)),
    ]
    y = alt.Y("row:N", title=None, axis=None)
    base = alt.Chart(df).encode(x=x, y=y, tooltip=tooltip)
    boxes = base.mark_rect(cornerRadius=6, cursor="pointer", stroke=NO_FINDINGS_STROKE, strokeWidth=1).encode(
        color=alt.Color("level:N", scale=alt.Scale(domain=_LEVELS, range=_LEVEL_FILL), legend=None),
        opacity=alt.condition(pick, alt.value(1.0), alt.value(0.28)),
    ).add_params(pick)
    counts = base.mark_text(fontSize=13, fontWeight=600, cursor="pointer").encode(
        text="label:N",
        color=alt.condition("datum.text_dark", alt.value(TEXT), alt.value("#FFFFFF")),
        opacity=alt.condition(pick, alt.value(1.0), alt.value(0.35)),
    )
    return _config(alt.layer(boxes, counts))


def severity_frame(data: DashboardData, lang: str = "en") -> pd.DataFrame:
    rows, start = [], 0
    for s in SEVERITIES:
        n = data.by_severity.get(s, 0)
        if not n:
            continue
        rows.append({
            "severity": s, "word": SEVERITY_WORD[s], "count": n,  # word: colour key (fixed)
            "start": start, "end": start + n, "mid": start + n / 2,
            "label": t("chart_seg_label", lang, n=n, sev=t(f"sev_lower_{s}", lang)), "dark": s != "high",
            "word_label": t(f"sev_{s}", lang),
            "what": tn("chart_sev_count", n, lang, sev=t(f"sev_lower_{s}", lang)),
        })
        start += n
    return pd.DataFrame(rows)


def severity_bar(data: DashboardData, lang: str = "en") -> alt.TopLevelMixin:
    """One horizontal bar split into high / medium / low, with words and counts."""
    df = severity_frame(data, lang)
    total = max(data.risky, 1)
    pick = alt.selection_point(name=SEVERITY_SELECTION, fields=["severity"], on="click", clear="dblclick", empty=True)
    x_scale = alt.Scale(domain=[0, total], nice=False, padding=0)
    tooltip = [alt.Tooltip("word_label:N", title=t("chart_severity", lang)),
               alt.Tooltip("what:N", title=t("chart_findings", lang))]
    # x2Offset leaves a small gap between parts, on any background.
    bars = alt.Chart(df).mark_bar(cornerRadius=6, cursor="pointer", height=36, x2Offset=-3).encode(
        x=alt.X("start:Q", scale=x_scale, axis=None),
        x2="end:Q",
        color=alt.Color("word:N", scale=alt.Scale(domain=[SEVERITY_WORD[s] for s in SEVERITIES],
                                                  range=[SEVERITY_COLOURS[s]["fill"] for s in SEVERITIES]),
                        legend=None),
        opacity=alt.condition(pick, alt.value(1.0), alt.value(0.28)),
        tooltip=tooltip,
    ).add_params(pick)
    # A label only where the segment is wide enough to hold it.
    labels = alt.Chart(df[df["count"] / total >= 0.14]).mark_text(
        fontSize=13, fontWeight=600, cursor="pointer").encode(
        x=alt.X("mid:Q", scale=x_scale, axis=None),
        text="label:N",
        color=alt.condition("datum.dark", alt.value(TEXT), alt.value("#FFFFFF")),
        tooltip=tooltip,
    )
    return _config(alt.layer(bars, labels))


def selected_value(event, selection: str, field: str):
    """The clicked value from st.altair_chart's return value, or None."""
    try:
        picked = event.selection[selection]
    except (AttributeError, KeyError, TypeError):
        try:
            picked = event["selection"][selection]
        except (KeyError, TypeError):
            return None
    if isinstance(picked, list) and picked:
        first = picked[0]
        return first.get(field) if isinstance(first, dict) else None
    if isinstance(picked, dict):
        value = picked.get(field)
        return value[0] if isinstance(value, list) and value else value
    return None

