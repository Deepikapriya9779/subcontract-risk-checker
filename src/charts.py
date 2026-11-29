"""M3 UI: the Dashboard charts (Altair), drawn from DashboardData only.

Styled to match the screen: greys plus orange for HIGH, hairline axes, mono
labels, no chart border or background. Counts and word labels are shown next
to every chart (see the legends in app.py), so colour is never the only cue.
"""

from __future__ import annotations

import altair as alt
import pandas as pd

from src.dashboard import SOURCE_ORDER, DashboardData
from src.report import SEVERITY_LABEL
from src.ui_style import HAIRLINE, INK, MONO, MUTED, PAPER, SECONDARY, SEVERITY_COLOUR, SOURCE_COLOUR

SEVERITY_DOMAIN = [SEVERITY_LABEL[s] for s in ("high", "medium", "low")]
SEVERITY_RANGE = [SEVERITY_COLOUR[s] for s in ("high", "medium", "low")]
DONUT_SIZE = 190


def _style(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    return (
        chart.configure(background="transparent", font=MONO, padding={"left": 4, "right": 4, "top": 10, "bottom": 4})
        .configure_view(stroke=None, fill=None)
        .configure_axis(
            domainColor=HAIRLINE, domainWidth=1, tickColor=HAIRLINE, tickSize=4,
            labelColor=SECONDARY, labelFont=MONO, labelFontSize=11,
            titleColor=MUTED, titleFont=MONO, titleFontSize=10, titleFontWeight=500,
            gridColor=HAIRLINE, gridOpacity=0.45, gridWidth=1,
        )
        .configure_legend(disable=True)
    )


def _donut(rows: list[dict], domain: list[str], colours: list[str], total: int, title: str):
    data = pd.DataFrame([r for r in rows if r["count"] > 0])
    base = alt.Chart(data).encode(
        theta=alt.Theta("count:Q", stack=True),
        order=alt.Order("order:Q"),
        color=alt.Color("label:N", scale=alt.Scale(domain=domain, range=colours), legend=None),
        tooltip=[alt.Tooltip("label:N", title=title), alt.Tooltip("count:Q", title="Clauses")],
    )
    arcs = base.mark_arc(innerRadius=DONUT_SIZE * 0.31, outerRadius=DONUT_SIZE * 0.48,
                         stroke=PAPER, strokeWidth=2)
    centre = pd.DataFrame({"n": [str(total)], "t": ["FLAGGED"]})
    number = alt.Chart(centre).mark_text(font=MONO, fontSize=30, fontWeight=500, color=INK, dy=-6).encode(
        text="n:N", x=alt.value(DONUT_SIZE / 2), y=alt.value(DONUT_SIZE / 2))
    word = alt.Chart(centre).mark_text(font=MONO, fontSize=9, color=MUTED, dy=16).encode(
        text="t:N", x=alt.value(DONUT_SIZE / 2), y=alt.value(DONUT_SIZE / 2))
    return _style(alt.layer(arcs, number, word).properties(width=DONUT_SIZE, height=DONUT_SIZE))


def severity_donut(d: DashboardData):
    rows = [{**r, "order": i} for i, r in enumerate(d.by_severity)]
    return _donut(rows, SEVERITY_DOMAIN, SEVERITY_RANGE, d.flagged_count, "Severity")


def source_donut(d: DashboardData):
    rows = [{**r, "order": i} for i, r in enumerate(d.by_source)]
    domain = [r["label"] for r in d.by_source]
    colours = [SOURCE_COLOUR[s] for s in SOURCE_ORDER]
    return _donut(rows, domain, colours, d.flagged_count, "Source")


def page_bars(d: DashboardData, height: int = 250):
    data = pd.DataFrame(d.by_page)
    data["order"] = data["severity"].map({"high": 0, "medium": 1, "low": 2})
    max_count = int(data.groupby("page")["count"].sum().max()) if len(data) else 1
    chart = alt.Chart(data).mark_bar(size=14, stroke=PAPER, strokeWidth=1).encode(
        x=alt.X("page:O", scale=alt.Scale(domain=d.pages), title="CONTRACT PAGE",
                axis=alt.Axis(labelAngle=0, grid=False)),
        y=alt.Y("count:Q", stack="zero", title="FLAGS",
                scale=alt.Scale(domain=[0, max(max_count, 1)], nice=False),
                axis=alt.Axis(tickMinStep=1, format="d", values=list(range(0, max_count + 1)),
                              domain=False, ticks=False)),
        color=alt.Color("label:N", scale=alt.Scale(domain=SEVERITY_DOMAIN, range=SEVERITY_RANGE),
                        legend=None),
        order=alt.Order("order:Q"),
        tooltip=[alt.Tooltip("page:O", title="Page"), alt.Tooltip("label:N", title="Severity"),
                 alt.Tooltip("count:Q", title="Flags")],
    )
    return _style(chart.properties(height=height))


def alt_text_severity(d: DashboardData) -> str:
    parts = ", ".join(f"{r['label']} {r['count']}" for r in d.by_severity)
    return f"Donut chart of {d.flagged_count} flagged clauses by severity: {parts}."


def alt_text_source(d: DashboardData) -> str:
    parts = ", ".join(f"{r['label']} {r['count']}" for r in d.by_source)
    return f"Donut chart of the source of each finding: {parts}."


def alt_text_pages(d: DashboardData) -> str:
    totals: dict[int, int] = {}
    for r in d.by_page:
        totals[r["page"]] = totals.get(r["page"], 0) + r["count"]
    parts = ", ".join(f"page {p}: {n}" for p, n in sorted(totals.items()))
    return f"Bar chart of flagged clauses per contract page, stacked by severity. {parts}."
