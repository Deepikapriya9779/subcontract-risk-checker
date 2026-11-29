"""M3: the screen. A Streamlit web app on top of the M2 clause finder.

    streamlit run app.py

Settings (Streamlit secrets or environment variables; see src/settings.py):
RISK_CHECKER_API_KEY (required to check a contract), APP_PASSWORD (optional
password gate), CLAUDE_MODEL (optional).

Uploaded contracts are only held in memory for the current request. They are
never written to disk and are not kept between sessions.

Layout: hero band, not-legal-advice notice, input card, then the report
(header card, "Overview" and "All findings" tabs). Numbers come from
src/dashboard.py, charts from src/charts.py, colours / CSS / HTML helpers from
src/ui_style.py.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from src import settings
from src.charts import PAGE_SELECTION, SEVERITY_SELECTION, page_strip, selected_value, severity_bar
from src.classify import ClassifyError, load_rules
from src.dashboard import (
    SEVERITIES,
    SEVERITY_WORD,
    SOURCE_FILTER_LABEL,
    SOURCE_LABEL,
    SOURCES,
    DashboardData,
    FindingRow,
    build_dashboard_data,
    filter_findings,
)
from src.pdf_export import APP_TITLE, DISCLAIMER, report_to_pdf
from src.report import (
    FEW_SECTIONS_WARNING,
    ContractReadError,
    Report,
    check_contract,
    report_from_check,
)
from src.ui_style import (
    NO_FINDINGS_FILL,
    SEVERITY_COLOURS,
    SOURCE_COLOURS,
    base_css,
    esc,
    hero_html,
    label_html,
    legend_html,
    md,
    motion_css,
    progress_html,
    quote_html,
    severity_badge,
    source_badge,
    tag_html,
    why_html,
)

ROOT = Path(__file__).resolve().parent
SAMPLE_PDF = ROOT / "data" / "sample_subcontract.pdf"
RULES_PATH = ROOT / "data" / "rules.yaml"
SAMPLE_NAME = "Sample subcontract (invented example)"
WRONG_PASSWORD_DELAY_SECONDS = 1.0
CHECK_STEPS = ("Reading the PDF", "Finding risky clauses", "Checking every quote against the contract")


@st.cache_data
def get_rules() -> list[dict]:
    return load_rules(RULES_PATH)


def secrets():
    """st.secrets when a secrets file exists, else None (avoids an error box locally)."""
    try:
        return st.secrets if st.secrets.load_if_toml_exists() else None
    except Exception:
        return None


def card_title(title: str, sub: str = "") -> None:
    sub_html = f'<div class="rc-card-sub">{esc(sub)}</div>' if sub else ""
    st.html(f'<div class="rc-card-title">{esc(title)}</div>{sub_html}')


# ------------------------------------------------------------------ header and gate

def header() -> None:
    with st.container(key="hero"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key="hero_top"):
            st.title(APP_TITLE, anchor=False, width="content")
            st.html(tag_html("Prototype"), width="content")
            with st.container(key="hero_pill", width="content"):
                st.html(tag_html("Not legal advice", "pill"), width="content")
        st.html(hero_html())
    first, rest = DISCLAIMER.split(". ", 1)
    with st.container(key="notice"):
        st.markdown(f":material/gavel: **{first}.** {rest}")


def password_gate() -> None:
    """Stop the script here until the right password is entered (if one is set)."""
    expected = settings.get_password(secrets(), os.environ)
    state = settings.gate_state(expected, st.session_state.get("unlocked", False))
    if state == settings.GATE_OPEN_NO_PASSWORD:
        st.caption(":warning: No APP_PASSWORD is set, so this app is not password-protected. "
                   "That is fine on your own computer; set one before putting it online.")
        return
    if state == settings.GATE_UNLOCKED:
        return

    st.subheader("Enter the password", anchor=False)
    with st.form("password_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter", type="primary")
    if submitted:
        if settings.password_matches(entered, expected):
            st.session_state.unlocked = True
            st.rerun()
        time.sleep(WRONG_PASSWORD_DELAY_SECONDS)  # slows down guessing
        st.error("That password is not right.")
    st.stop()


# ------------------------------------------------------------------ choosing a contract

def _clear_report() -> None:
    for key in ("report", "report_pdf", "check_error", "check_seconds"):
        st.session_state.pop(key, None)
    st.session_state.reviewed = set()


def _on_upload() -> None:
    st.session_state.use_sample = False
    _clear_report()


def _use_sample() -> None:
    st.session_state.use_sample = True
    # A new key empties the file uploader, so it is clear which contract is used.
    st.session_state.uploader_key = st.session_state.get("uploader_key", 0) + 1
    _clear_report()


def choose_contract() -> tuple[str, bytes] | None:
    left, right = st.columns([1.6, 1], gap="medium")
    with left:
        uploaded = st.file_uploader(
            "Upload a subcontract", type=["pdf"], on_change=_on_upload,
            key=f"upload_{st.session_state.get('uploader_key', 0)}",
            help="The file is read in memory only. It is not saved and is gone when you close the page.",
        )
        st.caption("PDF with selectable text, up to 20 MB. Read in memory only, never saved.")
    with right, st.container(key="sample_panel", gap="small"):
        st.markdown("**No contract handy?**")
        st.button("Use the sample contract", on_click=_use_sample, icon=":material/description:",
                  help="A 14-page invented framing subcontract with planted risky clauses.")
        st.caption("An invented 14-page framing subcontract.")

    if uploaded is not None:
        return uploaded.name, uploaded.getvalue()
    if st.session_state.get("use_sample"):
        return SAMPLE_NAME, SAMPLE_PDF.read_bytes()
    return None


# ------------------------------------------------------------------ checking

def _step_line(i: int, state: str, detail: str = "") -> str:
    name = CHECK_STEPS[i]
    if state == "done":
        return f":green[:material/check_circle:] {name}"
    if state == "now":
        line = f":blue[:material/radio_button_checked:] **{name}**"
        return line + (f"  \n:gray[{md(detail)}]" if detail else "")
    return f":gray[:material/radio_button_unchecked: {name}]"


def run_check(name: str, pdf_bytes: bytes) -> None:
    _clear_report()
    api_key = settings.get_api_key(secrets(), os.environ)
    if not api_key:
        st.session_state.check_error = (
            "No API key is set. Put RISK_CHECKER_API_KEY in .streamlit/secrets.toml "
            "or in an environment variable, then restart the app."
        )
        return
    model = settings.read_setting("CLAUDE_MODEL", secrets(), os.environ)
    rules = get_rules()
    with st.status(f"{CHECK_STEPS[0]}…", expanded=True) as status:
        slots = [st.empty() for _ in CHECK_STEPS]
        for i, slot in enumerate(slots):
            slot.markdown(_step_line(i, "todo"))
        step = {"n": 0}

        def progress(message: str) -> None:
            i = min(step["n"], len(CHECK_STEPS) - 1)
            if i > 0:
                slots[i - 1].markdown(_step_line(i - 1, "done"))
            slots[i].markdown(_step_line(i, "now", message))
            status.update(label=f"{CHECK_STEPS[i]}…", expanded=True)
            step["n"] += 1

        try:
            client = settings.make_client(api_key)
            result = check_contract(pdf_bytes, rules, client, model=model, progress=progress)
            report = report_from_check(result, rules, name)
            pdf = report_to_pdf(report)
        except ContractReadError as exc:
            status.update(label="Could not read the contract", state="error", expanded=False)
            st.session_state.check_error = str(exc)
            return
        except ClassifyError as exc:
            status.update(label="The AI step failed", state="error", expanded=False)
            st.session_state.check_error = settings.scrub(f"The AI step failed: {exc}", api_key)
            return
        except Exception as exc:  # network or API errors from the client library
            status.update(label="The check failed", state="error", expanded=False)
            st.session_state.check_error = settings.scrub(
                f"The check failed ({type(exc).__name__}): {exc}", api_key)
            return
        for i, slot in enumerate(slots):
            slot.markdown(_step_line(i, "done"))
        status.update(label=f"Done in {report.seconds:.1f} seconds", state="complete", expanded=False)
    st.toast("Report ready", icon=":material/task_alt:")
    st.session_state.report = report
    st.session_state.report_pdf = pdf
    st.session_state.report_token = st.session_state.get("report_token", 0) + 1
    st.session_state.reviewed = set()


# ------------------------------------------------------------------ finding cards

def card_key(row: FindingRow, where: str) -> str:
    stripe = "unsure" if row.unsure else row.severity
    return f"rc_fc_{stripe}_{where}_{row.id}"


def _sync_reviewed(widget_key: str, row_id: str) -> None:
    reviewed = st.session_state.setdefault("reviewed", set())
    if st.session_state.get(widget_key):
        reviewed.add(row_id)
    else:
        reviewed.discard(row_id)


def reviewed_checkbox(row: FindingRow, where: str) -> None:
    """Session-only reading aid. Two views of one finding share one value."""
    key = f"rev_{where}_{row.id}_{st.session_state.get('report_token', 0)}"
    st.session_state[key] = row.id in st.session_state.setdefault("reviewed", set())
    st.checkbox("Reviewed", key=key, on_change=_sync_reviewed, args=(key, row.id))


def source_line(row: FindingRow) -> str:
    src = row.item.source
    if not src.is_statute:
        return source_badge(row.source, src.label)
    return f"{source_badge(row.source, SOURCE_LABEL[row.source])} {md(src.label)} [Read the statute]({src.url})"


def finding_card(row: FindingRow, where: str, compact: bool = False) -> None:
    it = row.item
    with st.container(border=True, key=card_key(row, where)):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            unsure = " :gray-badge[UNSURE]" if row.unsure else ""
            st.markdown(
                f"{severity_badge(it.severity, it.severity_label.upper())}{unsure} &nbsp;**{md(it.rule_name)}** "
                f"&nbsp;:gray-badge[Section {md(it.section)} · Page {it.page}]",
                width="stretch",
            )
            reviewed_checkbox(row, where)
        st.html(why_html(it.why_it_hurts, it.why_it_hurts_general))
        if compact:
            quote_col, ask_col = st.container(), st.container()
        else:
            quote_col, ask_col = st.columns(2, gap="medium")
        with quote_col, st.container(gap=None):
            st.html(quote_html(it.quote, it.section_heading))
        with ask_col, st.container(gap=None):
            st.html(label_html("Ask for instead", "copy button on the box"))
            st.code(it.suggested_wording, language=None, wrap_lines=True)
        st.markdown(source_line(row))
        if it.wording_basis:
            st.caption(f"Basis for the wording: {md(it.wording_basis)}")


# ------------------------------------------------------------------ report: header

def results_header(report: Report, data: DashboardData, pdf: bytes) -> None:
    with st.container(border=True, key="rc_head"):
        left, right = st.columns([3, 1.2], vertical_alignment="center")
        with left:
            st.html('<div class="rc-eyebrow">Report</div>')
            st.subheader(report.contract_name, anchor=False)
            when = f"{report.created_at:%d %b %Y, %H:%M}"
            secs = f"Checked in {report.seconds:.1f} seconds · " if report.seconds is not None else ""
            st.caption(f"{secs}{when}")
        with right:
            stem = (Path(report.contract_name).stem if report.contract_name != SAMPLE_NAME
                    else "sample_subcontract")
            st.download_button(
                "Download PDF report", data=pdf, file_name=f"risk_report_{stem}.pdf",
                mime="application/pdf", icon=":material/download:", on_click="ignore", width="stretch",
            )
        st.markdown(f"**{md(data.summary)}**")
        if report.few_sections:
            st.warning(FEW_SECTIONS_WARNING, icon=":material/format_list_numbered:")


# ------------------------------------------------------------------ report: overview

def _clear_overview_filter() -> None:
    st.session_state.ov_nonce = st.session_state.get("ov_nonce", 0) + 1


def kpis(data: DashboardData) -> None:
    secs = f"{data.seconds:.1f} s" if data.seconds is not None else "n/a"
    tiles = [("Clauses read", data.clauses_read), ("Risky clauses", data.risky),
             ("High risk", data.high), ("Time taken", secs)]
    with st.container(horizontal=True, gap="medium", key="kpi_row"):
        for i, (label, value) in enumerate(tiles):
            with st.container(border=True, key=f"rc_kpi_{i}", width="stretch"):
                st.metric(label, value)
    st.caption(f"{data.unsure} unsure (have a person check) · {data.rejected} rejected by the checks")


def sources_card(data: DashboardData) -> None:
    card_title("Sources", "What each suggested change rests on")
    for key in SOURCES:
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.markdown(source_badge(key, SOURCE_LABEL[key]), width="content")
            st.markdown(f"**{data.by_source.get(key, 0)}**", width="content")


def findings_table(rows: list[FindingRow], key: str):
    df = pd.DataFrame({
        "Severity": [r.severity_word for r in rows],
        "Rule": [r.rule for r in rows],
        "Section": [r.section for r in rows],
        "Page": [r.page for r in rows],
        "Source": [SOURCE_FILTER_LABEL[r.source] for r in rows],
    })
    word_to_sev = {SEVERITY_WORD[s]: s for s in SEVERITIES}

    def sev_style(word: str) -> str:
        c = SEVERITY_COLOURS.get(word_to_sev.get(word, ""), {})
        return f"color: {c.get('text', '#344054')}; background-color: {c.get('bg', '#F2F4F7')}; font-weight: 600"

    def src_style(label: str) -> str:
        key = next((k for k, v in SOURCE_FILTER_LABEL.items() if v == label), "industry")
        return f"color: {SOURCE_COLOURS[key]['text']}"

    styled = df.style.map(sev_style, subset=["Severity"]).map(src_style, subset=["Source"])
    return st.dataframe(
        styled, hide_index=True, on_select="rerun", selection_mode="single-row", key=key,
        column_config={
            "Severity": st.column_config.TextColumn(width=76),
            "Rule": st.column_config.TextColumn(width=268),
            "Section": st.column_config.TextColumn(width=66),
            "Page": st.column_config.NumberColumn(width=50, format="%d"),
            "Source": st.column_config.TextColumn(width=132),
        },
    )


def review_progress(data: DashboardData) -> None:
    total = len(data.rows)
    done = len(st.session_state.get("reviewed", set()) & {r.id for r in data.rows})
    with st.container(gap="xsmall", width=200):
        st.caption(f"{done} of {total} reviewed")
        st.html(progress_html(done, total))


def overview(data: DashboardData) -> None:
    kpis(data)
    if not data.flagged_rows:
        with st.container(border=True, key="rc_empty"):
            st.markdown("#### :green[:material/check_circle:] No risky clauses were flagged.", anchors=False)
            st.markdown("That does not mean the contract is safe.")
            more = (f" {data.unsure} clause{'s are' if data.unsure != 1 else ' is'} unsure: "
                    "see “All findings”." if data.unsure else "")
            st.caption("Have an attorney licensed in the project's state review it before you sign." + more)
        return

    token = st.session_state.get("report_token", 0)
    nonce = st.session_state.get("ov_nonce", 0)

    with st.container(border=True, key="rc_ov_pages"):
        card_title("Where the risk is", f"Each box is a page of the contract ({data.page_count} pages). "
                                        "Click a page to see its clauses below.")
        page_event = st.altair_chart(page_strip(data), on_select="rerun", selection_mode=PAGE_SELECTION,
                                     key=f"ov_pages_{token}_{nonce}", width="stretch", height=84)
        st.html(legend_html([(SEVERITY_COLOURS[s]["fill"], f"{SEVERITY_WORD[s]} risk", "") for s in SEVERITIES]
                            + [(NO_FINDINGS_FILL, "No risky clauses", "")]))

    sev_col, src_col = st.columns([1.6, 1], gap="medium")
    with sev_col, st.container(border=True, key="rc_ov_sev", height="stretch"):
        card_title("By severity", "Click a part to filter the list")
        sev_event = st.altair_chart(severity_bar(data), on_select="rerun", selection_mode=SEVERITY_SELECTION,
                                    key=f"ov_sev_{token}_{nonce}", width="stretch", height=52)
        st.html(legend_html([(SEVERITY_COLOURS[s]["fill"], SEVERITY_WORD[s], str(data.by_severity.get(s, 0)))
                             for s in SEVERITIES]))
    with src_col, st.container(border=True, key="rc_ov_src", height="stretch"):
        sources_card(data)

    page = selected_value(page_event, PAGE_SELECTION, "page")
    severity = selected_value(sev_event, SEVERITY_SELECTION, "severity")
    page = int(page) if page is not None else None
    rows = filter_findings(data.flagged_rows, severity=severity, page=page)

    with st.container(border=True, key="rc_ov_table"):
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            filters = [f"page {page}" if page else "", f"{SEVERITY_WORD.get(severity, '')} risk" if severity else ""]
            active = " · ".join(f for f in filters if f)
            with st.container(gap="xsmall", width="stretch"):
                card_title("Risky clauses", f"Filtered to {active}: {len(rows)} of {data.risky}" if active
                           else "Select a row to read the full finding")
            if active:
                st.button("Clear filter", type="tertiary", icon=":material/close:",
                          on_click=_clear_overview_filter, key="ov_clear")
            review_progress(data)
        if not rows:
            st.info(f"No risky clauses match ({active}).", icon=":material/filter_alt_off:")
            return
        table_col, detail_col = st.columns([1.8, 1], gap="medium")
        with table_col:
            event = findings_table(rows, key=f"ov_table_{token}_{nonce}_{page}_{severity}")
        picked = event.selection.rows if event is not None and hasattr(event, "selection") else []
        with detail_col:
            if picked and picked[0] < len(rows):
                finding_card(rows[picked[0]], "ov", compact=True)
            else:
                with st.container(key="ov_detail_empty"):
                    st.html('<div class="rc-empty-detail"><span class="rc-empty-icon">☰</span>'
                            'Select a row to see the full finding here: the exact quote, why it hurts '
                            'you and the wording to ask for.</div>')


# ------------------------------------------------------------------ report: all findings

SEVERITY_PILLS = ["All"] + [SEVERITY_WORD[s] for s in SEVERITIES]
SOURCE_PILLS = ["All"] + [SOURCE_FILTER_LABEL[s] for s in SOURCES]


def all_findings(report: Report, data: DashboardData) -> None:
    token = st.session_state.get("report_token", 0)
    with st.container(border=True, key="rc_filters"):
        sev_col, src_col, q_col = st.columns([1, 1.55, 1.05], vertical_alignment="bottom", gap="medium")
        sev_choice = sev_col.pills("Severity", SEVERITY_PILLS, default="All", required=True, key=f"flt_sev_{token}")
        src_choice = src_col.pills("Source", SOURCE_PILLS, default="All", required=True, key=f"flt_src_{token}")
        query = q_col.text_input("Search", key=f"flt_q_{token}", placeholder="Keyword, e.g. lien or 5.3",
                                 icon=":material/search:")
    severity = {SEVERITY_WORD[s]: s for s in SEVERITIES}.get(sev_choice or "All")
    source = {SOURCE_FILTER_LABEL[s]: s for s in SOURCES}.get(src_choice or "All")
    flagged = filter_findings(data.flagged_rows, severity=severity, source=source, query=query)
    unsure = filter_findings(data.unsure_rows, severity=severity, source=source, query=query)

    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"Showing **{len(flagged) + len(unsure)} of {len(data.rows)}** findings", width="stretch")
        review_progress(data)

    st.markdown("#### Risky clauses, ranked high → medium → low", anchors=False)
    if not data.flagged_rows:
        st.caption("No risky clauses were flagged. That does not mean the contract is safe.")
    elif not flagged:
        st.caption("No risky clauses match these filters.")
    for row in flagged:
        finding_card(row, "all")

    st.markdown("#### Unsure: have a person check", anchors=False)
    if data.unsure_rows:
        st.caption("The AI was not confident these clauses match a rule. A person should read them.")
        if not unsure:
            st.caption("None match these filters.")
        for row in unsure:
            finding_card(row, "all")
    else:
        st.caption("None.")

    if report.rejected:
        with st.expander(f"Rejected by the checks ({report.rejected_count})", icon=":material/block:"):
            st.caption(f"{report.rejected_count} AI findings rejected by the checks. Code threw these out "
                       "(for example, the quote was not word for word in the contract). "
                       "They are not in the report above.")
            for r in report.rejected:
                st.markdown(f"- Section {md(r['section']) or '?'}, rule {md(r['rule_id']) or '?'}: "
                            f"{md(r['reason'])}")


# ------------------------------------------------------------------ report

def show_report(report: Report, pdf: bytes) -> None:
    data = build_dashboard_data(report)
    token = st.session_state.get("report_token", 0)
    if st.session_state.get("animated_token") != token:
        # Motion only on the first render of this report, sent before the elements it animates.
        overview_keys = ["rc_head"] + [f"rc_kpi_{i}" for i in range(4)]
        overview_keys += ["rc_ov_pages", "rc_ov_sev", "rc_ov_src", "rc_ov_table"] if data.flagged_rows else ["rc_empty"]
        st.html(motion_css([overview_keys, ["rc_filters"] + [card_key(r, "all") for r in data.rows]]))
        st.session_state.animated_token = token

    results_header(report, data, pdf)
    tab_overview, tab_all = st.tabs(["Overview", "All findings"])
    with tab_overview:
        overview(data)
    with tab_all:
        all_findings(report, data)

    seconds = f"{report.seconds:.1f} seconds" if report.seconds is not None else "n/a"
    model = f" · Model: {md(report.model)}" if report.model else ""
    st.caption(f"Report details: {md(report.summary_line)} · Time taken: {seconds}{model}")


# ------------------------------------------------------------------ page

def main() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon=":material/fact_check:", layout="wide")
    st.html(base_css())
    header()
    password_gate()

    with st.container(border=True, key="rc_input"):
        contract = choose_contract()
        with st.container(horizontal=True, vertical_alignment="center", gap="medium", key="check_row"):
            if contract:
                st.markdown(f":material/draft: Selected: **{md(contract[0])}**", width="stretch")
            else:
                st.caption("Upload a PDF or click “Use the sample contract” first.", width="stretch")
            clicked = st.button("Check contract", type="primary", disabled=contract is None,
                                icon=":material/fact_check:")
        if clicked:
            run_check(*contract)

    if st.session_state.get("check_error"):
        st.error(st.session_state.check_error)
    if st.session_state.get("report") is not None:
        show_report(st.session_state.report, st.session_state.report_pdf)


main()
