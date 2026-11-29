"""M3: the screen. A Streamlit web app on top of the M2 clause finder.

    streamlit run app.py

Settings (Streamlit secrets or environment variables; see src/settings.py):
RISK_CHECKER_API_KEY (required to check a contract), APP_PASSWORD (optional
password gate), CLAUDE_MODEL (optional).

Uploaded contracts are only held in memory for the current request. They are
never written to disk and are not kept between sessions.

Layout: hero band (with the theme and language switches), not-legal-advice
notice, input card, then the report (header card, "Overview" and "All
findings" tabs). Numbers come from src/dashboard.py, charts from
src/charts.py, colours / CSS / HTML helpers from src/ui_style.py and every
piece of screen text from src/i18n.py (English and Spanish).
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.logger import get_logger

from src import limits, settings
from src.charts import PAGE_SELECTION, SEVERITY_SELECTION, page_strip, selected_value, severity_bar
from src.classify import DEFAULT_MODEL, ClassifyError, load_rules
from src.dashboard import (
    SEVERITIES,
    SOURCES,
    DashboardData,
    FindingRow,
    build_dashboard_data,
    filter_findings,
    summary_sentence,
)
from src.i18n import LANGS, norm_lang, t, tn
from src.pdf_export import APP_TITLE, download_name, report_to_pdf
from src.report import ContractReadError, Report, check_contract, report_from_check
from src.translate import translate_to_spanish
from src.ui_style import (
    NO_FINDINGS_FILL,
    REVEAL_KPI_MS,
    REVEAL_PANELS_MS,
    REVEAL_TABLE_MS,
    STAGGER_MS,
    SEVERITY_COLOURS,
    TABLE_SEVERITY_BG,
    base_css,
    esc,
    hero_html,
    label_html,
    legend_html,
    md,
    motion_css,
    progress_html,
    quote_html,
    report_script,
    severity_badge,
    skeleton_html,
    source_badge,
    tag_html,
    theme_script,
    why_html,
)

APP_FILE = Path(__file__).resolve()
ROOT = APP_FILE.parent
SAMPLE_PDF = ROOT / "data" / "sample_subcontract.pdf"
RULES_PATH = ROOT / "data" / "rules.yaml"
SAMPLE_NAME = "Sample subcontract (invented example)"  # also the name in the (English) PDF
WRONG_PASSWORD_DELAY_SECONDS = 1.0
CHECK_STEPS = ("step_read", "step_find", "step_verify")
THEMES = ("system", "light", "dark")
AUTHOR = "Deepika Priya Kuntilla"

log = get_logger(__name__)


@st.cache_data
def get_rules() -> list[dict]:
    return load_rules(RULES_PATH)


@st.cache_resource(show_spinner=False)
def log_not_set_up_once() -> bool:
    log.error("A password is required (REQUIRE_PASSWORD, or running on Streamlit Community Cloud) "
              "but APP_PASSWORD is not set, so the app refuses to run. Add APP_PASSWORD to the secrets.")
    return True


@st.cache_resource(show_spinner=False)
def log_no_password_once() -> bool:
    """Say it once in the server console, not on the screen."""
    log.warning("No APP_PASSWORD is set, so this app is not password-protected. "
                "That is fine on your own computer; set one before putting it online.")
    return True


def secrets():
    """st.secrets when a secrets file exists, else None (avoids an error box locally)."""
    try:
        return st.secrets if st.secrets.load_if_toml_exists() else None
    except Exception:
        return None


def lang() -> str:
    return norm_lang(st.session_state.get("lang"))


def tr(key: str, **kwargs) -> str:
    return t(key, lang(), **kwargs)


def es() -> bool:
    return lang() == "es"


def display_name(name: str) -> str:
    return tr("sample_name") if name == SAMPLE_NAME else name


def credit_line() -> None:
    """Bottom line of every screen: who built the tool."""
    st.html(f'<div class="rc-credit">{esc(tr("engineered_by", name=AUTHOR))}</div>')


def card_title(title: str, sub: str = "") -> None:
    sub_html = f'<div class="rc-card-sub">{esc(sub)}</div>' if sub else ""
    st.html(f'<div class="rc-card-title">{esc(title)}</div>{sub_html}')


# ------------------------------------------------------------------ header, switches and gate

def _sync_theme(widget_key: str) -> None:
    st.session_state.theme_choice = st.session_state.get(widget_key) or "system"


def header() -> None:
    with st.container(key="hero"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key="hero_top"):
            st.title(APP_TITLE, anchor=False, width="content")
            st.html(tag_html(tr("prototype")), width="content")
            with st.container(horizontal=True, vertical_alignment="center", gap="small",
                              key="hero_controls", width="content"):
                st.html(tag_html(tr("not_legal_advice"), "pill"), width="content")
                # The theme labels change with the language, so the widget key does too;
                # the choice itself lives in session_state.theme_choice.
                choice = st.session_state.setdefault("theme_choice", "system")
                theme_key = f"theme_{lang()}"
                st.segmented_control(
                    tr("theme_label"), THEMES, default=choice, required=True, key=theme_key,
                    format_func=lambda c, lg=lang(): t(f"theme_{c}", lg), label_visibility="collapsed",
                    on_change=_sync_theme, args=(theme_key,),
                )
                st.segmented_control(
                    tr("lang_label"), LANGS, default="en", required=True, key="lang",
                    format_func=str.upper, label_visibility="collapsed",
                )
        st.html(hero_html(tr("hero_heading"), tr("hero_sub")))
    with st.container(key="notice"):
        st.markdown(f":material/gavel: **{tr('notice_first')}** {tr('notice_rest')}")
    apply_theme()


def apply_theme() -> None:
    """Make Streamlit's own theme match the switch (once per change; see ui_style.theme_script).

    The (hidden) container is there on every run, so the elements after it keep
    their place and are not rebuilt on a theme change; that lets the colours
    ease into the new theme instead of jumping.
    """
    choice = st.session_state.get("theme_choice", "system")
    with st.container(key="js_sink"):
        if st.session_state.get("theme_applied") != choice:
            st.html(theme_script(choice), unsafe_allow_javascript=True)
            st.session_state.theme_applied = choice


def password_gate() -> None:
    """Stop the script here until the right password is entered (if one is set)."""
    expected = settings.get_password(secrets(), os.environ)
    required = settings.password_required(secrets(), os.environ, APP_FILE)
    state = settings.gate_state(expected, st.session_state.get("unlocked", False), required)
    if state == settings.GATE_NOT_SET_UP:
        # Fail closed: a deployed app with no password shows nothing but this message.
        log_not_set_up_once()
        st.error(f"**{tr('not_set_up_heading')}.** {tr('not_set_up')}", icon=":material/lock:")
        credit_line()
        st.stop()
    if state == settings.GATE_OPEN_NO_PASSWORD:
        log_no_password_once()
        return
    if state == settings.GATE_UNLOCKED:
        return

    st.subheader(tr("pw_heading"), anchor=False)
    with st.form("password_form"):
        entered = st.text_input(tr("pw_label"), type="password")
        submitted = st.form_submit_button(tr("pw_button"), type="primary")
    if submitted:
        if settings.password_matches(entered, expected):
            st.session_state.unlocked = True
            st.rerun()
        time.sleep(WRONG_PASSWORD_DELAY_SECONDS)  # slows down guessing
        st.error(tr("pw_wrong"))
    credit_line()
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
            tr("upload_label"), type=["pdf"], on_change=_on_upload,
            key=f"upload_{st.session_state.get('uploader_key', 0)}", help=tr("upload_help"),
        )
        st.caption(tr("upload_caption"))
    with right, st.container(key="sample_panel", gap="small"):
        st.markdown(f"**{tr('no_contract')}**")
        st.button(tr("use_sample"), on_click=_use_sample, icon=":material/description:",
                  help=tr("use_sample_help"), key="use_sample_btn")
        st.caption(tr("sample_caption"))

    if uploaded is not None:
        return uploaded.name, uploaded.getvalue()
    if st.session_state.get("use_sample"):
        return SAMPLE_NAME, SAMPLE_PDF.read_bytes()
    return None


# ------------------------------------------------------------------ checking

def _show_step(slot, i: int, state: str) -> None:
    """One status step. A finished step sits in a "stepdone_" container, whose check mark pops in (CSS)."""
    with slot.container(key=f"step{state}_{i}"):
        st.markdown(_step_line(i, state))


def _step_line(i: int, state: str) -> str:
    name = tr(CHECK_STEPS[i])
    if state == "done":
        return f":green[:material/check_circle:] {name}"
    if state == "now":
        return f":blue[:material/radio_button_checked:] **{name}**  \n:gray[{tr(CHECK_STEPS[i] + '_detail')}]"
    return f":gray[:material/radio_button_unchecked: {name}]"


def session_limit() -> int:
    return limits.parse_limit(settings.read_setting("MAX_CHECKS_PER_SESSION", secrets(), os.environ),
                              limits.DEFAULT_MAX_CHECKS_PER_SESSION)


def day_limit() -> int:
    return limits.parse_limit(settings.read_setting("MAX_CHECKS_PER_DAY", secrets(), os.environ),
                              limits.DEFAULT_MAX_CHECKS_PER_DAY)


def checks_left() -> int:
    return max(0, session_limit() - st.session_state.get("checks_used", 0))


def take_check() -> bool:
    """Count one check against the session and daily limits, before the AI is called.

    Counted up front so that a check that fails, or is cut short by a click
    during the check, still counts (the AI call may already have been paid for).
    """
    if checks_left() <= 0:
        st.session_state.check_error = tr("limit_session", n=session_limit())
        return False
    if not limits.DAILY.try_take(day_limit()):
        log.warning("Daily check limit (%s) reached.", day_limit())
        st.session_state.check_error = tr("limit_day", n=day_limit())
        return False
    st.session_state.checks_used = st.session_state.get("checks_used", 0) + 1
    return True


def run_check(name: str, pdf_bytes: bytes) -> None:
    _clear_report()
    api_key = settings.get_api_key(secrets(), os.environ)
    if not api_key:
        st.session_state.check_error = tr("err_no_key")
        return
    if not take_check():
        return
    model = settings.read_setting("CLAUDE_MODEL", secrets(), os.environ)
    rules = get_rules()
    status = st.status(f"{tr(CHECK_STEPS[0])}…", expanded=True)
    skeleton = st.empty()  # placeholder cards under the steps until the report is ready
    skeleton.html(skeleton_html(3))
    try:
        _check_steps(status, name, pdf_bytes, api_key, model, rules)
    finally:
        skeleton.empty()


def _check_steps(status, name: str, pdf_bytes: bytes, api_key: str, model: str | None, rules: list[dict]) -> None:
    with status:
        slots = [st.empty() for _ in CHECK_STEPS]
        shown = ["todo"] * len(CHECK_STEPS)

        def show(i: int, state: str) -> None:
            if shown[i] != state:
                _show_step(slots[i], i, state)
                shown[i] = state

        for i in range(len(CHECK_STEPS)):
            _show_step(slots[i], i, "todo")
        step = {"n": 0}

        def progress(_message: str) -> None:
            i = min(step["n"], len(CHECK_STEPS) - 1)
            if i > 0:
                show(i - 1, "done")
            show(i, "now")
            status.update(label=f"{tr(CHECK_STEPS[i])}…", expanded=True)
            step["n"] += 1

        try:
            client = settings.make_client(api_key)
            result = check_contract(pdf_bytes, rules, client, model=model, progress=progress)
            report = report_from_check(result, rules, name)
            pdf = report_to_pdf(report)
        except ContractReadError as exc:
            status.update(label=tr("err_read"), state="error", expanded=False)
            st.session_state.check_error = tr(exc.key, **exc.params)
            return
        except ClassifyError as exc:
            status.update(label=tr("err_ai"), state="error", expanded=False)
            st.session_state.check_error = tr("err_ai_detail", detail=md(settings.scrub(str(exc), api_key)))
            return
        except Exception as exc:  # network or API errors from the client library, or the PDF export
            status.update(label=tr("err_check"), state="error", expanded=False)
            # The screen gets a plain sentence; the details (key removed) go to the server log only.
            log.warning("Check failed: %s", settings.scrub(f"{type(exc).__name__}: {exc}", api_key))
            st.session_state.check_error = (f"{tr('err_api_' + settings.api_error_kind(exc))} "
                                            f"{tr('err_api_logged')}")
            return
        for i in range(len(CHECK_STEPS)):
            show(i, "done")
        status.update(label=tr("done_in", seconds=report.seconds), state="complete", expanded=False)
    st.toast(tr("report_ready"), icon=":material/task_alt:")
    st.session_state.report = report
    st.session_state.report_pdf = pdf
    st.session_state.report_token = st.session_state.get("report_token", 0) + 1
    st.session_state.reviewed = set()


# ------------------------------------------------------------------ Spanish: the AI's sentences

def spanish_reasons(data: DashboardData) -> dict[str, str] | None:
    """The AI's "why it hurts you" sentences in Spanish: one extra call per report, cached.

    Returns {row id: sentence}, or None if the call failed (the screen then
    shows the English sentences). Never called in English mode.
    """
    cache = st.session_state.setdefault("translations", {})
    token = st.session_state.get("report_token", 0)
    if token in cache:
        return cache[token]
    rows = [r for r in data.rows if r.item.why_it_hurts.strip()]
    result: dict[str, str] | None = {}
    if rows:
        api_key = settings.get_api_key(secrets(), os.environ)
        try:
            if not api_key:
                raise RuntimeError("no API key")
            model = settings.read_setting("CLAUDE_MODEL", secrets(), os.environ) or DEFAULT_MODEL
            with st.spinner(tr("translating")):
                out = translate_to_spanish([r.item.why_it_hurts for r in rows],
                                           settings.make_client(api_key), model=model)
            result = {r.id: s for r, s in zip(rows, out)}
        except Exception as exc:  # any failure: show the English sentences
            log.warning("Spanish translation failed: %s", settings.scrub(f"{type(exc).__name__}: {exc}", api_key))
            result = None
    cache[token] = result
    return result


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
    key = f"rev_{where}_{row.id}_{st.session_state.get('report_token', 0)}_{lang()}"
    st.session_state[key] = row.id in st.session_state.setdefault("reviewed", set())
    st.checkbox(tr("reviewed"), key=key, on_change=_sync_reviewed, args=(key, row.id))


def rule_name(row: FindingRow) -> str:
    return (row.item.rule_name_es if es() and row.item.rule_name_es else row.item.rule_name)


def source_line(row: FindingRow) -> str:
    src = row.item.source
    if not es():  # English: the same wording as the PDF
        if not src.is_statute:
            return source_badge(row.source, src.label)
        return f"{source_badge(row.source, tr(f'src_{row.source}'))} {md(src.label)} [{tr('read_statute')}]({src.url})"
    if not src.is_statute:
        return source_badge(row.source, src.no_statute_label_es or tr("src_label_industry"))
    citation = src.citation + (f" ({src.scope})" if src.scope else "")
    label = tr("src_label_verified" if src.verified else "src_label_unverified", citation=citation)
    return f"{source_badge(row.source, tr(f'src_{row.source}'))} {md(label)} [{tr('read_statute')}]({src.url})"


def finding_card(row: FindingRow, where: str, reasons: dict[str, str] | None, compact: bool = False) -> None:
    it = row.item
    with st.container(border=True, key=card_key(row, where)):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            unsure = f" :gray-badge[{tr('unsure_badge')}]" if row.unsure else ""
            chip = tr("section_page", section=md(it.section), page=it.page)
            st.markdown(
                f"{severity_badge(it.severity, tr(f'sev_badge_{it.severity}'))}{unsure} "
                f"&nbsp;**{md(rule_name(row))}** &nbsp;:gray-badge[{chip}]",
                width="stretch",
            )
            reviewed_checkbox(row, where)
        why, note, note_kind = it.why_it_hurts, "", ""
        if es() and why:
            if reasons is not None and reasons.get(row.id):
                why, note, note_kind = reasons[row.id], tr("machine_translation"), "mt"
            else:
                note = tr("translation_failed")
        general = it.why_it_hurts_general_es if es() and it.why_it_hurts_general_es else it.why_it_hurts_general
        st.html(why_html(tr("why_label"), why, tr("in_general", text=general) if general else "", note, note_kind))
        if compact:
            quote_col, ask_col = st.container(), st.container()
        else:
            quote_col, ask_col = st.columns(2, gap="medium")
        with quote_col, st.container(gap=None):
            st.html(quote_html(tr("quote_label"), it.quote, it.section_heading))
        with ask_col, st.container(gap=None):
            st.html(label_html(tr("ask_label"), tr("ask_hint")))
            st.code(it.suggested_wording, language=None, wrap_lines=True)
        st.markdown(source_line(row))
        if it.wording_basis:
            st.caption(tr("basis", text=md(it.wording_basis)))


# ------------------------------------------------------------------ report: header

def results_header(report: Report, data: DashboardData, pdf: bytes) -> None:
    with st.container(border=True, key="rc_head"):
        left, right = st.columns([3, 1.2], vertical_alignment="center")
        with left:
            st.html(f'<div class="rc-eyebrow">{esc(tr("report"))}</div>')
            st.subheader(md(display_name(report.contract_name)), anchor=False)
            when = f"{report.created_at:%d/%m/%Y, %H:%M}" if es() else f"{report.created_at:%d %b %Y, %H:%M}"
            secs = tr("checked_in", seconds=report.seconds) if report.seconds is not None else ""
            st.caption(f"{secs}{when}")
        with right:
            st.download_button(
                tr("download_pdf"), data=pdf,
                file_name=download_name(report.contract_name, is_sample=report.contract_name == SAMPLE_NAME),
                mime="application/pdf", icon=":material/download:", on_click="ignore", width="stretch",
            )
            if es():
                st.caption(tr("pdf_english_note"))
        # The page scrolls here when a report is ready, past the notice at the top: say it again.
        with st.container(key="head_notice"):
            st.markdown(f":material/gavel: {md(tr('results_notice'))}")
        summary = summary_sentence(data.by_severity, data.risky, data.unsure, data.rejected, lang())
        st.markdown(f"**{md(summary)}**")
        if es():
            st.caption(f":material/translate: {tr('english_kept_note')}")
        if report.few_sections:
            st.warning(tr("few_sections"), icon=":material/format_list_numbered:")


# ------------------------------------------------------------------ report: overview

def _clear_overview_filter() -> None:
    st.session_state.ov_nonce = st.session_state.get("ov_nonce", 0) + 1


def kpi_tiles(data: DashboardData) -> list[tuple[str, int | str]]:
    secs = tr("seconds_short", seconds=data.seconds) if data.seconds is not None else tr("not_available")
    return [(tr("kpi_clauses"), data.clauses_read), (tr("kpi_risky"), data.risky),
            (tr("kpi_high"), data.high), (tr("kpi_time"), secs)]


def kpis(data: DashboardData) -> None:
    with st.container(horizontal=True, gap="medium", key="kpi_row"):
        for i, (label, value) in enumerate(kpi_tiles(data)):
            with st.container(border=True, key=f"rc_kpi_{i}", width="stretch"):
                st.metric(label, value)
    st.caption(tr("kpi_sub", unsure=data.unsure, rejected=data.rejected))


def sources_card(data: DashboardData) -> None:
    card_title(tr("sources"), tr("sources_sub"))
    for key in SOURCES:
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.markdown(source_badge(key, tr(f"src_{key}")), width="content")
            st.markdown(f"**{data.by_source.get(key, 0)}**", width="content")


def findings_table(rows: list[FindingRow], reasons: dict[str, str] | None, key: str):
    why = [(reasons or {}).get(r.id) or r.item.why_it_hurts if es() else r.item.why_it_hurts for r in rows]
    cols = {c: tr(f"col_{c}") for c in ("severity", "rule", "section", "page", "source", "why")}
    df = pd.DataFrame({
        cols["severity"]: [tr(f"sev_{r.severity}") for r in rows],
        cols["rule"]: [rule_name(r) for r in rows],
        cols["section"]: [r.section for r in rows],
        cols["page"]: [r.page for r in rows],
        cols["source"]: [tr(f"src_filter_{r.source}") for r in rows],
        cols["why"]: why,
    })
    word_to_sev = {tr(f"sev_{s}"): s for s in SEVERITIES}

    def sev_style(word: str) -> str:
        # Translucent background: reads on the light and the dark theme; text keeps the theme colour.
        return f"background-color: {TABLE_SEVERITY_BG.get(word_to_sev.get(word, ''), 'transparent')}; font-weight: 600"

    styled = df.style.map(sev_style, subset=[cols["severity"]])
    return st.dataframe(
        styled, hide_index=True, on_select="rerun", selection_mode="single-row", key=key,
        column_config={
            cols["severity"]: st.column_config.TextColumn(width=80),
            cols["rule"]: st.column_config.TextColumn(width=330),
            cols["section"]: st.column_config.TextColumn(width=70),
            cols["page"]: st.column_config.NumberColumn(width=60, format="%d"),
            cols["source"]: st.column_config.TextColumn(width=150),
            cols["why"]: st.column_config.TextColumn(width=480),
        },
    )


def review_progress(data: DashboardData) -> None:
    total = len(data.rows)
    done = len(st.session_state.get("reviewed", set()) & {r.id for r in data.rows})
    text = tr("reviewed_progress", done=done, total=total)
    with st.container(gap="xsmall", width=200):
        st.caption(text)
        st.html(progress_html(done, total, text))


def overview(data: DashboardData, reasons: dict[str, str] | None) -> None:
    kpis(data)
    if not data.flagged_rows:
        with st.container(border=True, key="rc_empty"):
            st.markdown(f"#### :green[:material/check_circle:] {tr('empty_title')}", anchors=False)
            st.markdown(tr("empty_line"))
            more = tn("empty_unsure", data.unsure, lang()) if data.unsure else ""
            st.caption(tr("empty_attorney") + more)
        return

    token = st.session_state.get("report_token", 0)
    nonce = st.session_state.get("ov_nonce", 0)
    lg = lang()

    with st.container(border=True, key="rc_ov_pages"):
        card_title(tr("where_title"), tr("where_sub", pages=data.page_count))
        page_event = st.altair_chart(page_strip(data, lg), on_select="rerun", selection_mode=PAGE_SELECTION,
                                     key=f"ov_pages_{token}_{nonce}_{lg}", width="stretch", height=84)
        st.html(legend_html([(SEVERITY_COLOURS[s]["fill"], tr(f"sev_risk_{s}"), "") for s in SEVERITIES]
                            + [(NO_FINDINGS_FILL, tr("no_risky_on_page"), "")]))

    sev_col, src_col = st.columns([1.6, 1], gap="medium")
    with sev_col, st.container(border=True, key="rc_ov_sev", height="stretch"):
        card_title(tr("by_severity"), tr("by_severity_sub"))
        sev_event = st.altair_chart(severity_bar(data, lg), on_select="rerun", selection_mode=SEVERITY_SELECTION,
                                    key=f"ov_sev_{token}_{nonce}_{lg}", width="stretch", height=52)
        st.html(legend_html([(SEVERITY_COLOURS[s]["fill"], tr(f"sev_{s}"), str(data.by_severity.get(s, 0)))
                             for s in SEVERITIES]))
    with src_col, st.container(border=True, key="rc_ov_src", height="stretch"):
        sources_card(data)

    page = selected_value(page_event, PAGE_SELECTION, "page")
    severity = selected_value(sev_event, SEVERITY_SELECTION, "severity")
    page = int(page) if page is not None else None
    rows = filter_findings(data.flagged_rows, severity=severity, page=page)

    with st.container(border=True, key="rc_ov_table"):
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            filters = [tr("filter_page", page=page) if page else "", tr(f"sev_risk_{severity}") if severity else ""]
            active = " · ".join(f for f in filters if f)
            with st.container(gap="xsmall", width="stretch"):
                card_title(tr("risky_clauses"),
                           tr("filtered_to", active=active, shown=len(rows), total=data.risky) if active
                           else tr("select_row"))
            if active:
                st.button(tr("clear_filter"), type="tertiary", icon=":material/close:",
                          on_click=_clear_overview_filter, key="ov_clear")
            review_progress(data)
        if not rows:
            st.info(tr("no_match_overview", active=active), icon=":material/filter_alt_off:")
            return
        table_col, detail_col = st.columns([1.7, 1], gap="medium")
        with table_col:
            event = findings_table(rows, reasons, key=f"ov_table_{token}_{nonce}_{page}_{severity}_{lg}")
        picked = event.selection.rows if event is not None and hasattr(event, "selection") else []
        with detail_col:
            if picked and picked[0] < len(rows):
                finding_card(rows[picked[0]], "ov", reasons, compact=True)
            else:
                with st.container(key="ov_detail_empty"):
                    st.html(f'<div class="rc-empty-detail"><span class="rc-empty-icon">☰</span>'
                            f'{esc(tr("detail_empty"))}</div>')


# ------------------------------------------------------------------ report: all findings

def all_findings(report: Report, data: DashboardData, reasons: dict[str, str] | None) -> None:
    token = st.session_state.get("report_token", 0)
    lg = lang()
    with st.container(border=True, key="rc_filters"):
        sev_col, src_col, q_col = st.columns([1, 1.55, 1.05], vertical_alignment="bottom", gap="medium")
        severity = sev_col.pills(
            tr("filter_severity"), ["all", *SEVERITIES], default="all", required=True, key=f"flt_sev_{token}_{lg}",
            format_func=lambda k, lg=lg: t("filter_all", lg) if k == "all" else t(f"sev_{k}", lg))
        source = src_col.pills(
            tr("filter_source"), ["all", *SOURCES], default="all", required=True, key=f"flt_src_{token}_{lg}",
            format_func=lambda k, lg=lg: t("filter_all", lg) if k == "all" else t(f"src_filter_{k}", lg))
        query = q_col.text_input(tr("search"), key=f"flt_q_{token}_{lg}", placeholder=tr("search_placeholder"),
                                 icon=":material/search:")
    extra = reasons if es() else None
    flagged = filter_findings(data.flagged_rows, severity=severity, source=source, query=query, extra_text=extra)
    unsure = filter_findings(data.unsure_rows, severity=severity, source=source, query=query, extra_text=extra)

    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(tr("showing", shown=len(flagged) + len(unsure), total=len(data.rows)), width="stretch")
        review_progress(data)
    if es():
        st.caption(f":material/translate: {tr('english_kept_note')}")

    st.markdown(f"#### {tr('ranked_heading')}", anchors=False)
    if not data.flagged_rows:
        st.caption(tr("none_flagged"))
    elif not flagged:
        st.caption(tr("none_match"))
    for row in flagged:
        finding_card(row, "all", reasons)

    st.markdown(f"#### {tr('unsure_heading')}", anchors=False)
    if data.unsure_rows:
        st.caption(tr("unsure_caption"))
        if not unsure:
            st.caption(tr("unsure_none_match"))
        for row in unsure:
            finding_card(row, "all", reasons)
    else:
        st.caption(tr("none"))

    if report.rejected:
        with st.expander(tr("rejected_label", n=report.rejected_count), icon=":material/block:"):
            st.caption(tr("rejected_caption", n=report.rejected_count))
            for r in report.rejected:
                st.markdown("- " + tr("rejected_line", section=md(r["section"]) or "?",
                                      rule=md(r["rule_id"]) or "?", reason=md(r["reason"])))


# ------------------------------------------------------------------ report

def show_report(report: Report, pdf: bytes) -> None:
    data = build_dashboard_data(report)
    token = st.session_state.get("report_token", 0)
    # Hidden and there on every run, so the report keeps its place on reruns (no rebuild).
    with st.container(key="fx_report"):
        if st.session_state.get("animated_token") != token:
            # Motion only on the first render of this report, sent before the elements it animates:
            # header, KPI tiles (staggered), page strip and the two panels, then the findings table.
            reveal = [("rc_head", 0)] + [(f"rc_kpi_{i}", REVEAL_KPI_MS + i * STAGGER_MS) for i in range(4)]
            if data.flagged_rows:
                reveal += list(zip(["rc_ov_pages", "rc_ov_sev", "rc_ov_src"], REVEAL_PANELS_MS))
                reveal.append(("rc_ov_table", REVEAL_TABLE_MS))
            else:
                reveal.append(("rc_empty", REVEAL_PANELS_MS[0]))
            st.html(motion_css([reveal, ["rc_filters"] + [card_key(r, "all") for r in data.rows]],
                               charts=["rc_ov_pages", "rc_ov_sev"] if data.flagged_rows else []))
            # Scroll to the report, count the KPI numbers up, fade tab switches (see ui_style.report_script).
            st.html(report_script([str(v) for _, v in kpi_tiles(data)]), unsafe_allow_javascript=True)
            st.session_state.animated_token = token

    reasons = spanish_reasons(data) if es() else None
    results_header(report, data, pdf)
    tab_overview, tab_all = st.tabs([tr("tab_overview"), tr("tab_all")])
    with tab_overview:
        overview(data, reasons)
    with tab_all:
        all_findings(report, data, reasons)

    seconds = tr("seconds_long", seconds=report.seconds) if report.seconds is not None else tr("not_available")
    model = tr("model", model=md(report.model)) if report.model else ""
    st.caption(tr("details", summary=md(report.summary_line), seconds=seconds, model=model))
    if es():
        st.caption(f":material/translate: {tr('footer_translation')}")


# ------------------------------------------------------------------ page

def main() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon=":material/fact_check:", layout="wide",
                       menu_items={"About": t("about", norm_lang(st.session_state.get("lang")))})
    st.html(base_css(t("copied", norm_lang(st.session_state.get("lang")))))
    header()
    password_gate()

    with st.container(border=True, key="rc_input"):
        contract = choose_contract()
        with st.container(horizontal=True, vertical_alignment="center", gap="medium", key="check_row"):
            if contract:
                st.markdown(f":material/draft: {tr('selected', name=md(display_name(contract[0])))}",
                            width="stretch")
            else:
                st.caption(tr("choose_first"), width="stretch")
            clicked = st.button(tr("check_button"), type="primary", disabled=contract is None,
                                icon=":material/fact_check:", key="check_btn")
        if clicked:
            run_check(*contract)
        if 0 < checks_left() <= 3:
            st.caption(tn("checks_left", checks_left(), lang()))

    if st.session_state.get("check_error"):
        st.error(st.session_state.check_error)
    if st.session_state.get("report") is not None:
        show_report(st.session_state.report, st.session_state.report_pdf)
    credit_line()


main()
