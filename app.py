"""M3: the screen. A Streamlit web app on top of the M2 clause finder.

    streamlit run app.py

Settings (Streamlit secrets or environment variables; see src/settings.py):
RISK_CHECKER_API_KEY (required to check a contract), APP_PASSWORD (optional
password gate), CLAUDE_MODEL (optional).

Uploaded contracts are only held in memory for the current request. They are
never written to disk and are not kept between sessions.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

import streamlit as st

from src import charts, settings
from src import ui_style as ui
from src.classify import ClassifyError, load_rules
from src.dashboard import build_dashboard_data
from src.pdf_export import APP_TITLE, DISCLAIMER, report_to_pdf
from src.report import (
    FEW_SECTIONS_WARNING,
    ContractReadError,
    Report,
    ReportItem,
    check_contract,
    report_from_check,
)

ROOT = Path(__file__).resolve().parent
SAMPLE_PDF = ROOT / "data" / "sample_subcontract.pdf"
RULES_PATH = ROOT / "data" / "rules.yaml"
SAMPLE_NAME = "Sample subcontract (invented example)"
WRONG_PASSWORD_DELAY_SECONDS = 1.0
TAB_LABELS = ["[01] DASHBOARD", "[02] FULL REPORT"]
_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]()#+\-.!|>~$:<])")


def md(text: str | None) -> str:
    """Escape contract or AI text so Streamlit shows it literally, not as markdown."""
    return _MD_SPECIAL.sub(r"\\\1", (text or "").replace("\n", " "))


@st.cache_data
def get_rules() -> list[dict]:
    return load_rules(RULES_PATH)


def secrets():
    """st.secrets when a secrets file exists, else None (avoids an error box locally)."""
    try:
        return st.secrets if st.secrets.load_if_toml_exists() else None
    except Exception:
        return None


# ------------------------------------------------------------------ header and gate

def html(snippet: str) -> None:
    """Show HTML built by src/ui_style.py (all text in it is already escaped)."""
    st.markdown(snippet, unsafe_allow_html=True)


def header() -> None:
    html(ui.eyebrow("[00] Contract reading aid for subcontractors", "Nevada sources"))
    st.title(APP_TITLE, anchor=False)
    html(ui.intro(
        "For subcontractors: upload a general contractor's subcontract before you sign it, "
        "and get a ranked list of risky clauses with the exact wording, why it hurts you, "
        "fairer wording to ask for, and the Nevada source where there is one."
    ))
    html(ui.notice(DISCLAIMER))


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

    st.subheader("Enter the password")
    with st.form("password_form"):
        entered = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Enter")
    if submitted:
        if settings.password_matches(entered, expected):
            st.session_state.unlocked = True
            st.rerun()
        time.sleep(WRONG_PASSWORD_DELAY_SECONDS)  # slows down guessing
        st.error("That password is not right.")
    st.stop()


# ------------------------------------------------------------------ choosing a contract

def _clear_report() -> None:
    st.session_state.pop("report", None)
    st.session_state.pop("report_pdf", None)
    st.session_state.pop("check_error", None)


def _on_upload() -> None:
    st.session_state.use_sample = False
    _clear_report()


def _use_sample() -> None:
    st.session_state.use_sample = True
    # A new key empties the file uploader, so it is clear which contract is used.
    st.session_state.uploader_key = st.session_state.get("uploader_key", 0) + 1
    _clear_report()


def choose_contract() -> tuple[str, bytes] | None:
    html(ui.section_head(1, "Choose a contract"))
    uploaded = st.file_uploader(
        "Upload a PDF subcontract", type=["pdf"], on_change=_on_upload,
        key=f"upload_{st.session_state.get('uploader_key', 0)}",
        help="The file is read in memory only. It is not saved and is gone when you close the page.",
    )
    st.button("Use the sample contract", on_click=_use_sample, key="sample_btn",
              help="A 14-page invented framing subcontract with planted risky clauses.")

    if uploaded is not None:
        return uploaded.name, uploaded.getvalue()
    if st.session_state.get("use_sample"):
        return SAMPLE_NAME, SAMPLE_PDF.read_bytes()
    return None


# ------------------------------------------------------------------ checking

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
    with st.status("Checking contract...", expanded=True) as status:
        try:
            client = settings.make_client(api_key)
            result = check_contract(pdf_bytes, rules, client, model=model, progress=status.write)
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
        status.update(label=f"Done in {report.seconds:.1f} seconds", state="complete", expanded=False)
    st.session_state.report = report
    st.session_state.report_pdf = pdf


# ------------------------------------------------------------------ report

def card(n: int, item: ReportItem, group: str) -> None:
    with st.container(border=True, key=f"card_{group}_{n}"):
        html(ui.card_head(n, item.rule_name, item.severity, item.severity_label))
        st.markdown(f"**Where:** {md(item.location)}")
        st.markdown("**Exact clause text:**")
        st.markdown(f"> {md(item.quote)}")
        st.markdown(f"**Why it hurts you:** {md(item.why_it_hurts)}")
        if item.why_it_hurts_general:
            st.caption(f"In general: {md(item.why_it_hurts_general)}")
        st.markdown("**Suggested fairer wording** (copy button at the top right):")
        st.code(item.suggested_wording, language=None, wrap_lines=True)
        if item.wording_basis:
            st.caption(f"Basis for the wording: {md(item.wording_basis)}")
        source = f"**Source:** {md(item.source.label)}"
        if item.source.is_statute:
            source += f" [Read the statute]({item.source.url})"
        st.markdown(source)


def show_dashboard(report: Report) -> None:
    d = build_dashboard_data(report)
    html(ui.kpi_tiles(d.kpis))
    if not d.has_flags:
        more = (f" {d.unsure_count} unsure clause(s) are listed in the full report for a person to check."
                if d.unsure_count else "")
        html(ui.empty_state("[--] Nothing flagged",
                            "No risky clauses were flagged. That does not mean the contract is safe." + more))
        return

    with st.container(key="dash_charts"):
        sev_col, src_col, page_col = st.columns([1, 1, 1.9], gap=None)
        with sev_col:
            html(ui.cell_head("[A]", "Flagged by severity", f"n = {d.flagged_count}"))
            st.altair_chart(charts.severity_donut(d), width="content", alt=charts.alt_text_severity(d))
            html(ui.legend(d.by_severity, ui.SEVERITY_COLOUR, "severity"))
        with src_col:
            html(ui.cell_head("[B]", "Source of each finding", f"n = {d.flagged_count}"))
            st.altair_chart(charts.source_donut(d), width="content", alt=charts.alt_text_source(d))
            html(ui.legend(d.by_source, ui.SOURCE_COLOUR, "status"))
        with page_col:
            html(ui.cell_head("[C]", "Flags per contract page", f"pages 1-{d.pages[-1]}"))
            html(ui.legend(d.by_severity, ui.SEVERITY_COLOUR, "severity", inline=True))
            st.altair_chart(charts.page_bars(d), width="stretch", alt=charts.alt_text_pages(d))

    html(ui.sub_head("[D]", "Flagged clauses, ranked high to low"))
    html(ui.ranked_table(d.table))
    note = "See Full report for the exact wording and fairer wording."
    if d.unsure_count:
        note += (f" The {d.unsure_count} unsure clause(s) are not counted in the charts; "
                 "they are listed in Full report for a person to check.")
    st.caption(note)


def show_full_report(report: Report) -> None:
    html(ui.sub_head("[A]", "Risky clauses, ranked high → medium → low"))
    if report.flagged:
        for i, item in enumerate(report.flagged, start=1):
            card(i, item, "flagged")
    else:
        html(ui.empty_state("[--] Nothing flagged",
                            "No risky clauses were flagged. That does not mean the contract is safe."))

    html(ui.sub_head("[B]", "Unsure: have a person check"))
    if report.unsure:
        st.caption("The AI was not confident these clauses match a rule. A person should read them.")
        for i, item in enumerate(report.unsure, start=1):
            card(i, item, "unsure")
    else:
        st.caption("None.")

    if report.rejected:
        with st.expander(f"{report.rejected_count} AI findings rejected by the checks"):
            st.caption("Code threw these out (for example, the quote was not word for word in the "
                       "contract). They are not in the report above.")
            for r in report.rejected:
                st.markdown(f"- Section {md(r['section']) or '?'}, rule {md(r['rule_id']) or '?'}: "
                            f"{md(r['reason'])}")
    if report.model:
        st.caption(f"Model: {md(report.model)}")


def show_report(report: Report, pdf: bytes) -> None:
    html(ui.section_head(3, "Report"))
    st.caption(f"Contract: {md(report.contract_name)}")
    seconds = f"{report.seconds:.1f} seconds" if report.seconds is not None else "n/a"
    st.markdown(f"**{md(report.summary_line)}** · Time taken: {seconds}")
    if report.few_sections:
        st.warning(FEW_SECTIONS_WARNING, icon=":material/format_list_numbered:")
    stem = Path(report.contract_name).stem if report.contract_name != SAMPLE_NAME else "sample_subcontract"
    st.download_button(
        "Download the report as a PDF", data=pdf, file_name=f"risk_report_{stem}.pdf",
        mime="application/pdf", on_click="ignore", key="download_pdf",
    )

    dashboard_tab, full_tab = st.tabs(TAB_LABELS)
    with dashboard_tab:
        show_dashboard(report)
    with full_tab:
        show_full_report(report)


# ------------------------------------------------------------------ page

def main() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon=":material/fact_check:", layout="wide")
    st.html(ui.CSS)
    header()
    password_gate()

    contract = choose_contract()
    html(ui.section_head(2, "Check it"))
    if contract:
        st.markdown(f"Selected: **{md(contract[0])}**")
    else:
        st.caption("Upload a PDF or click “Use the sample contract” first.")
    if st.button("Check contract", type="primary", disabled=contract is None, key="check_contract"):
        run_check(*contract)

    if st.session_state.get("check_error"):
        st.error(st.session_state.check_error)
    if st.session_state.get("report") is not None:
        show_report(st.session_state.report, st.session_state.report_pdf)


main()
