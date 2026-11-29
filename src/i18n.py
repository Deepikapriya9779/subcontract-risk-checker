"""Screen text in English and Spanish. No Streamlit import.

    t("tab_overview", "es")             -> "Resumen"
    tn("n_findings", 3, "es")           -> picks the "_one" or "_other" form

Every key must exist in both languages (tests/test_i18n.py checks this).
English is the default. What stays in English on purpose, in both modes:
the exact contract quotes, the suggested fairer wording, the "Basis for the
wording" notes, the checks' rejection reasons and the PDF report.
"""

from __future__ import annotations

from src.pdf_export import DISCLAIMER
from src.report import FEW_SECTIONS_WARNING, INDUSTRY_PRACTICE

LANGS = ("en", "es")
DEFAULT_LANG = "en"

EN: dict[str, str] = {
    # hero and notice
    "prototype": "Prototype",
    "not_legal_advice": "Not legal advice",
    "hero_heading": "Know what you’re signing.",
    "hero_sub": ("Upload a subcontract from a general contractor. Get the risky clauses ranked, "
                 "explained in plain English, with fairer wording to ask for."),
    "notice_first": DISCLAIMER.split(". ", 1)[0] + ".",
    "notice_rest": DISCLAIMER.split(". ", 1)[1],
    "theme_label": "Theme",
    "theme_system": "System",
    "theme_light": "Light",
    "theme_dark": "Dark",
    "lang_label": "Language",
    "about": "Subcontract Risk Checker: a reading aid for subcontractors. Not legal advice.",
    # password gate
    "pw_heading": "Enter the password",
    "pw_label": "Password",
    "pw_button": "Enter",
    "pw_wrong": "That password is not right.",
    # input card
    "upload_label": "Upload a subcontract",
    "upload_help": "The file is read in memory only. It is not saved and is gone when you close the page.",
    "upload_caption": "PDF with selectable text, up to 20 MB. Read in memory only, never saved.",
    "no_contract": "No contract handy?",
    "use_sample": "Use the sample contract",
    "use_sample_help": "A 14-page invented framing subcontract with planted risky clauses.",
    "sample_caption": "An invented 14-page framing subcontract.",
    "sample_name": "Sample subcontract (invented example)",
    "selected": "Selected: **{name}**",
    "choose_first": "Upload a PDF or click “Use the sample contract” first.",
    "check_button": "Check contract",
    # checking
    "step_read": "Reading the PDF",
    "step_find": "Finding risky clauses",
    "step_verify": "Checking every quote against the contract",
    "step_read_detail": "Splitting the contract into clauses…",
    "step_find_detail": "Asking the AI to look for risky clauses (this usually takes under a minute)…",
    "step_verify_detail": "Checking every quote word for word against the contract…",
    "done_in": "Done in {seconds:.1f} seconds",
    "report_ready": "Report ready",
    "copied": "Copied",
    "err_no_key": ("No API key is set. Put RISK_CHECKER_API_KEY in .streamlit/secrets.toml "
                   "or in an environment variable, then restart the app."),
    "err_read": "Could not read the contract",
    "err_ai": "The AI step failed",
    "err_ai_detail": "The AI step failed: {detail}",
    "err_check": "The check failed",
    "err_pdf_unreadable": "This file could not be read as a PDF.",
    "err_pdf_password": "This PDF is password-protected. Remove the password and try again.",
    "err_pdf_no_text": ("No text could be read from this PDF. It may be a scanned image; "
                        "the tool needs a PDF with selectable text."),
    "err_pdf_too_many_pages": ("This PDF has {pages} pages. The tool reads contracts of up to {max_pages} "
                               "pages; split it or upload the subcontract part only."),
    "err_pdf_too_much_text": ("This contract has about {chars:,} characters of text. The tool reads up to "
                              "{max_chars:,} (about {max_pages} dense pages); upload the subcontract part only."),
    "err_api_timeout": "The AI took too long to answer. Please try again in a minute.",
    "err_api_connection": "The app could not reach the AI service. Check the connection and try again.",
    "err_api_rate_limit": "The AI service is busy right now (too many requests). Please wait a minute and try again.",
    "err_api_overloaded": "The AI service is overloaded right now. Please try again in a few minutes.",
    "err_api_auth": "The app's API key was not accepted. If you run this app, check RISK_CHECKER_API_KEY.",
    "err_api_credit": "The app's AI account has no credit left. If you run this app, check its billing.",
    "err_api_model": "The AI model name was not found. If you run this app, check CLAUDE_MODEL.",
    "err_api_other": "Something went wrong while talking to the AI. Please try again.",
    "err_api_logged": "Details are in the server log.",
    "limit_session": ("You have used all {n} checks for this session. Thank you for trying the tool! "
                      "To check more contracts, ask the person who shared it with you."),
    "limit_day": "The tool has reached its limit of {n} checks for today. Please try again tomorrow.",
    "checks_left_one": "1 check left in this session.",
    "checks_left_other": "{n} checks left in this session.",
    "not_set_up_heading": "This app is not set up yet",
    "not_set_up": ("It needs a password before it can be used online. If you run this app, add "
                   "APP_PASSWORD in its Secrets settings and reload the page."),
    # report header
    "report": "Report",
    "results_notice": ("Not legal advice. Have an attorney licensed in the project's state review "
                       "the contract before you sign."),
    "checked_in": "Checked in {seconds:.1f} seconds · ",
    "download_pdf": "Download PDF report",
    "pdf_english_note": "The PDF report is in English.",
    "english_kept_note": ("The contract text and suggested wording stay in English because the "
                          "contract is in English."),
    "few_sections": FEW_SECTIONS_WARNING,
    "tab_overview": "Overview",
    "tab_all": "All findings",
    # overview
    "kpi_clauses": "Clauses read",
    "kpi_risky": "Risky clauses",
    "kpi_high": "High risk",
    "kpi_time": "Time taken",
    "seconds_short": "{seconds:.1f} s",
    "seconds_long": "{seconds:.1f} seconds",
    "kpi_sub": "{unsure} unsure (have a person check) · {rejected} rejected by the checks",
    "empty_title": "No risky clauses were flagged.",
    "empty_line": "That does not mean the contract is safe.",
    "empty_attorney": "Have an attorney licensed in the project's state review it before you sign.",
    "empty_unsure_one": " 1 clause is unsure: see “All findings”.",
    "empty_unsure_other": " {n} clauses are unsure: see “All findings”.",
    "where_title": "Where the risk is",
    "where_sub": "Each box is a page of the contract ({pages} pages). Click a page to see its clauses below.",
    "no_risky_on_page": "No risky clauses",
    "by_severity": "By severity",
    "by_severity_sub": "Click a part to filter the list",
    "sources": "Sources",
    "sources_sub": "What each suggested change rests on",
    "risky_clauses": "Risky clauses",
    "select_row": "Select a row to read the full finding",
    "filtered_to": "Filtered to {active}: {shown} of {total}",
    "filter_page": "page {page}",
    "clear_filter": "Clear filter",
    "no_match_overview": "No risky clauses match ({active}).",
    "detail_empty": ("Select a row to see the full finding here: the exact quote, why it hurts you "
                     "and the wording to ask for."),
    "reviewed_progress": "{done} of {total} reviewed",
    "col_severity": "Severity",
    "col_rule": "Rule",
    "col_section": "Section",
    "col_page": "Page",
    "col_source": "Source",
    "col_why": "Why it hurts you",
    # all findings
    "filter_severity": "Severity",
    "filter_source": "Source",
    "filter_all": "All",
    "search": "Search",
    "search_placeholder": "Keyword, e.g. lien or 5.3",
    "showing": "Showing **{shown} of {total}** findings",
    "ranked_heading": "Risky clauses, ranked high → medium → low",
    "none_flagged": "No risky clauses were flagged. That does not mean the contract is safe.",
    "none_match": "No risky clauses match these filters.",
    "unsure_heading": "Unsure: have a person check",
    "unsure_caption": "The AI was not confident these clauses match a rule. A person should read them.",
    "unsure_none_match": "None match these filters.",
    "none": "None.",
    "rejected_label": "Rejected by the checks ({n})",
    "rejected_caption": ("{n} AI findings rejected by the checks. Code threw these out (for example, the "
                         "quote was not word for word in the contract). They are not in the report above."),
    "rejected_line": "Section {section}, rule {rule}: {reason}",
    # finding card
    "reviewed": "Reviewed",
    "unsure_badge": "UNSURE",
    "section_page": "Section {section} · Page {page}",
    "why_label": "Why it hurts you",
    "in_general": "In general: {text}",
    "machine_translation": "Machine translation",
    "translation_failed": "Could not translate; showing the English original",
    "quote_label": "What the contract says",
    "ask_label": "Ask for instead",
    "ask_hint": "copy button on the box",
    "read_statute": "Read the statute",
    "basis": "Basis for the wording: {text}",
    # severity and sources
    "sev_high": "High",
    "sev_medium": "Medium",
    "sev_low": "Low",
    "sev_badge_high": "HIGH RISK",
    "sev_badge_medium": "MEDIUM RISK",
    "sev_badge_low": "LOW RISK",
    "sev_risk_high": "High risk",
    "sev_risk_medium": "Medium risk",
    "sev_risk_low": "Low risk",
    "sev_lower_high": "high",
    "sev_lower_medium": "medium",
    "sev_lower_low": "low",
    "src_verified": "Verified statute",
    "src_unverified": "Statute, not yet verified",
    "src_industry": "Industry practice",
    "src_filter_verified": "Verified",
    "src_filter_unverified": "Not yet verified",
    "src_filter_industry": "Industry practice",
    "src_label_verified": "{citation}. Verified: checked against the official NRS text.",
    "src_label_unverified": "{citation}. Not yet verified: check the statute before relying on it.",
    "src_label_industry": INDUSTRY_PRACTICE,
    # charts
    "chart_page": "Page",
    "chart_findings": "Findings",
    "chart_highest": "Highest",
    "chart_sections": "Sections",
    "chart_rules": "Rules",
    "chart_severity": "Severity",
    "chart_none": "None",
    "chart_risky_one": "1 risky clause",
    "chart_risky_other": "{n} risky clauses",
    "chart_sev_count_one": "1 {sev}-risk clause",
    "chart_sev_count_other": "{n} {sev}-risk clauses",
    "chart_seg_label": "{n} {sev}",
    # summary sentence
    "sum_found_one": "1 risky clause found: {parts}.",
    "sum_found_other": "{n} risky clauses found: {parts}.",
    "sum_part": "{n} {sev}",
    "sum_none": "No risky clauses found.",
    "sum_unsure_more_one": " 1 more clause is unsure: have a person check.",
    "sum_unsure_more_other": " {n} more clauses are unsure: have a person check.",
    "sum_unsure_one": " 1 clause is unsure: have a person check.",
    "sum_unsure_other": " {n} clauses are unsure: have a person check.",
    "sum_quotes_all": " Every quote was matched to the contract text.",
    "sum_quotes_shown_one": (" Every quote shown was matched to the contract text; "
                             "1 AI finding was rejected by the checks."),
    "sum_quotes_shown_other": (" Every quote shown was matched to the contract text; "
                               "{n} AI findings were rejected by the checks."),
    "sum_rejected_one": " 1 AI finding was rejected by the checks.",
    "sum_rejected_other": " {n} AI findings were rejected by the checks.",
    # footer
    "details": "Report details: {summary} · Time taken: {seconds}{model}",
    "model": " · Model: {model}",
    "not_available": "n/a",
    "translating": "Translating the explanations into Spanish…",
    "footer_translation": "Machine translation; not reviewed by a translator.",
    "engineered_by": "Engineered by {name}",
}

ES: dict[str, str] = {
    "prototype": "Prototipo",
    "not_legal_advice": "No es asesoría legal",
    "hero_heading": "Sepa lo que está firmando.",
    "hero_sub": ("Suba un subcontrato de un contratista general. Vea las cláusulas de riesgo ordenadas, "
                 "explicadas en lenguaje sencillo, con una redacción más justa para pedir."),
    "notice_first": "No es asesoría legal.",
    "notice_rest": ("Este informe es una ayuda de lectura hecha con ayuda de IA. Puede pasar por alto "
                    "cláusulas de riesgo y puede señalar cláusulas que están bien. Pida a un abogado con "
                    "licencia en el estado del proyecto que revise el contrato antes de firmarlo."),
    "theme_label": "Tema",
    "theme_system": "Sistema",
    "theme_light": "Claro",
    "theme_dark": "Oscuro",
    "lang_label": "Idioma",
    "about": "Subcontract Risk Checker: una ayuda de lectura para subcontratistas. No es asesoría legal.",
    "pw_heading": "Escriba la contraseña",
    "pw_label": "Contraseña",
    "pw_button": "Entrar",
    "pw_wrong": "Esa contraseña no es correcta.",
    "upload_label": "Suba un subcontrato",
    "upload_help": "El archivo se lee solo en memoria. No se guarda y desaparece al cerrar la página.",
    "upload_caption": "PDF con texto seleccionable, hasta 20 MB. Se lee solo en memoria, nunca se guarda.",
    "no_contract": "¿No tiene un contrato a mano?",
    "use_sample": "Usar el contrato de muestra",
    "use_sample_help": "Un subcontrato de estructura inventado de 14 páginas, con cláusulas de riesgo sembradas.",
    "sample_caption": "Un subcontrato de estructura inventado de 14 páginas.",
    "sample_name": "Subcontrato de muestra (ejemplo inventado)",
    "selected": "Seleccionado: **{name}**",
    "choose_first": "Primero suba un PDF o haga clic en «Usar el contrato de muestra».",
    "check_button": "Revisar contrato",
    "step_read": "Leyendo el PDF",
    "step_find": "Buscando cláusulas de riesgo",
    "step_verify": "Comprobando cada cita con el contrato",
    "step_read_detail": "Dividiendo el contrato en cláusulas…",
    "step_find_detail": "Pidiendo a la IA que busque cláusulas de riesgo (suele tardar menos de un minuto)…",
    "step_verify_detail": "Comprobando cada cita palabra por palabra con el contrato…",
    "done_in": "Listo en {seconds:.1f} segundos",
    "report_ready": "Informe listo",
    "copied": "Copiado",
    "err_no_key": ("No hay una clave de API. Ponga RISK_CHECKER_API_KEY en .streamlit/secrets.toml "
                   "o en una variable de entorno y reinicie la aplicación."),
    "err_read": "No se pudo leer el contrato",
    "err_ai": "Falló el paso de IA",
    "err_ai_detail": "Falló el paso de IA: {detail}",
    "err_check": "Falló la revisión",
    "err_pdf_unreadable": "Este archivo no se pudo leer como PDF.",
    "err_pdf_password": "Este PDF está protegido con contraseña. Quite la contraseña y vuelva a intentarlo.",
    "err_pdf_no_text": ("No se pudo leer texto de este PDF. Puede ser una imagen escaneada; "
                        "la herramienta necesita un PDF con texto seleccionable."),
    "err_pdf_too_many_pages": ("Este PDF tiene {pages} páginas. La herramienta lee contratos de hasta "
                               "{max_pages} páginas; divídalo o suba solo la parte del subcontrato."),
    "err_pdf_too_much_text": ("Este contrato tiene unos {chars:,} caracteres de texto. La herramienta lee hasta "
                              "{max_chars:,} (unas {max_pages} páginas densas); suba solo la parte del subcontrato."),
    "err_api_timeout": "La IA tardó demasiado en responder. Vuelva a intentarlo en un minuto.",
    "err_api_connection": "La aplicación no pudo conectar con el servicio de IA. Revise la conexión y vuelva a intentarlo.",
    "err_api_rate_limit": ("El servicio de IA está ocupado (demasiadas solicitudes). Espere un minuto "
                           "y vuelva a intentarlo."),
    "err_api_overloaded": "El servicio de IA está sobrecargado. Vuelva a intentarlo en unos minutos.",
    "err_api_auth": ("La clave de API de la aplicación no fue aceptada. Si usted administra esta aplicación, "
                     "revise RISK_CHECKER_API_KEY."),
    "err_api_credit": ("La cuenta de IA de la aplicación no tiene saldo. Si usted administra esta aplicación, "
                       "revise la facturación."),
    "err_api_model": ("No se encontró el modelo de IA. Si usted administra esta aplicación, "
                      "revise CLAUDE_MODEL."),
    "err_api_other": "Algo salió mal al comunicarse con la IA. Vuelva a intentarlo.",
    "err_api_logged": "Los detalles están en el registro del servidor.",
    "limit_session": ("Ya usó las {n} revisiones de esta sesión. ¡Gracias por probar la herramienta! "
                      "Para revisar más contratos, pregunte a la persona que se la compartió."),
    "limit_day": "La herramienta llegó a su límite de {n} revisiones por hoy. Vuelva a intentarlo mañana.",
    "checks_left_one": "Queda 1 revisión en esta sesión.",
    "checks_left_other": "Quedan {n} revisiones en esta sesión.",
    "not_set_up_heading": "Esta aplicación aún no está configurada",
    "not_set_up": ("Necesita una contraseña antes de poder usarse en línea. Si usted administra esta "
                   "aplicación, agregue APP_PASSWORD en su configuración de Secrets y recargue la página."),
    "report": "Informe",
    "results_notice": ("No es asesoría legal. Pida a un abogado con licencia en el estado del proyecto "
                       "que revise el contrato antes de firmar."),
    "checked_in": "Revisado en {seconds:.1f} segundos · ",
    "download_pdf": "Descargar informe PDF",
    "pdf_english_note": "El informe PDF está en inglés por ahora.",
    "english_kept_note": ("El texto del contrato y la redacción sugerida se mantienen en inglés "
                          "porque el contrato está en inglés."),
    "few_sections": ("Este contrato tiene pocas o ninguna sección numerada (como 5.3 o C-2). La herramienta "
                     "funciona mejor con contratos con secciones numeradas; en este puede pasar por alto "
                     "cláusulas o mostrar la sección equivocada."),
    "tab_overview": "Resumen",
    "tab_all": "Todos los hallazgos",
    "kpi_clauses": "Cláusulas leídas",
    "kpi_risky": "Con riesgo",
    "kpi_high": "Riesgo alto",
    "kpi_time": "Tiempo",
    "seconds_short": "{seconds:.1f} s",
    "seconds_long": "{seconds:.1f} segundos",
    "kpi_sub": "{unsure} dudosas (que las revise una persona) · {rejected} rechazadas por las comprobaciones",
    "empty_title": "No se señaló ninguna cláusula de riesgo.",
    "empty_line": "Eso no significa que el contrato sea seguro.",
    "empty_attorney": "Pida a un abogado con licencia en el estado del proyecto que lo revise antes de firmar.",
    "empty_unsure_one": " 1 cláusula es dudosa: vea «Todos los hallazgos».",
    "empty_unsure_other": " {n} cláusulas son dudosas: vea «Todos los hallazgos».",
    "where_title": "Dónde está el riesgo",
    "where_sub": ("Cada casilla es una página del contrato ({pages} páginas). Haga clic en una página "
                  "para ver sus cláusulas abajo."),
    "no_risky_on_page": "Sin cláusulas de riesgo",
    "by_severity": "Por gravedad",
    "by_severity_sub": "Haga clic en una parte para filtrar la lista",
    "sources": "Fuentes",
    "sources_sub": "En qué se basa cada cambio sugerido",
    "risky_clauses": "Cláusulas de riesgo",
    "select_row": "Seleccione una fila para leer el hallazgo completo",
    "filtered_to": "Filtrado por {active}: {shown} de {total}",
    "filter_page": "página {page}",
    "clear_filter": "Quitar filtro",
    "no_match_overview": "Ninguna cláusula de riesgo coincide ({active}).",
    "detail_empty": ("Seleccione una fila para ver aquí el hallazgo completo: la cita exacta, por qué le "
                     "perjudica y la redacción que puede pedir."),
    "reviewed_progress": "{done} de {total} revisados",
    "col_severity": "Gravedad",
    "col_rule": "Regla",
    "col_section": "Sección",
    "col_page": "Página",
    "col_source": "Fuente",
    "col_why": "Por qué le perjudica",
    "filter_severity": "Gravedad",
    "filter_source": "Fuente",
    "filter_all": "Todas",
    "search": "Buscar",
    "search_placeholder": "Palabra clave, p. ej. gravamen o 5.3",
    "showing": "Mostrando **{shown} de {total}** hallazgos",
    "ranked_heading": "Cláusulas de riesgo, de alto → medio → bajo",
    "none_flagged": "No se señaló ninguna cláusula de riesgo. Eso no significa que el contrato sea seguro.",
    "none_match": "Ninguna cláusula de riesgo coincide con estos filtros.",
    "unsure_heading": "Dudosas: que las revise una persona",
    "unsure_caption": ("La IA no estaba segura de que estas cláusulas coincidan con una regla. "
                       "Una persona debería leerlas."),
    "unsure_none_match": "Ninguna coincide con estos filtros.",
    "none": "Ninguna.",
    "rejected_label": "Rechazados por las comprobaciones ({n})",
    "rejected_caption": ("{n} hallazgos de la IA fueron rechazados por las comprobaciones. El código los "
                         "descartó (por ejemplo, la cita no estaba palabra por palabra en el contrato). "
                         "No aparecen en el informe de arriba. Los motivos se muestran en inglés."),
    "rejected_line": "Sección {section}, regla {rule}: {reason}",
    "reviewed": "Revisado",
    "unsure_badge": "DUDOSA",
    "section_page": "Sección {section} · Página {page}",
    "why_label": "Por qué le perjudica",
    "in_general": "En general: {text}",
    "machine_translation": "Traducción automática",
    "translation_failed": "No se pudo traducir; se muestra el original en inglés",
    "quote_label": "Lo que dice el contrato",
    "ask_label": "Pida en su lugar",
    "ask_hint": "botón de copiar en el recuadro",
    "read_statute": "Leer la ley",
    "basis": "Base de la redacción (en inglés): {text}",
    "sev_high": "Alto",
    "sev_medium": "Medio",
    "sev_low": "Bajo",
    "sev_badge_high": "RIESGO ALTO",
    "sev_badge_medium": "RIESGO MEDIO",
    "sev_badge_low": "RIESGO BAJO",
    "sev_risk_high": "Riesgo alto",
    "sev_risk_medium": "Riesgo medio",
    "sev_risk_low": "Riesgo bajo",
    "sev_lower_high": "alto",
    "sev_lower_medium": "medio",
    "sev_lower_low": "bajo",
    "src_verified": "Ley verificada",
    "src_unverified": "Ley, aún no verificada",
    "src_industry": "Práctica del sector",
    "src_filter_verified": "Verificada",
    "src_filter_unverified": "Aún no verificada",
    "src_filter_industry": "Práctica del sector",
    "src_label_verified": "{citation}. Verificada: comparada con el texto oficial de las NRS.",
    "src_label_unverified": "{citation}. Aún no verificada: revise la ley antes de confiar en ella.",
    "src_label_industry": "Práctica del sector; no hay una ley de Nevada",
    "chart_page": "Página",
    "chart_findings": "Hallazgos",
    "chart_highest": "Mayor",
    "chart_sections": "Secciones",
    "chart_rules": "Reglas",
    "chart_severity": "Gravedad",
    "chart_none": "Ninguno",
    "chart_risky_one": "1 cláusula de riesgo",
    "chart_risky_other": "{n} cláusulas de riesgo",
    "chart_sev_count_one": "1 cláusula de riesgo {sev}",
    "chart_sev_count_other": "{n} cláusulas de riesgo {sev}",
    "chart_seg_label": "{n} {sev}",
    "sum_found_one": "1 cláusula de riesgo encontrada: {parts}.",
    "sum_found_other": "{n} cláusulas de riesgo encontradas: {parts}.",
    "sum_part": "{n} de riesgo {sev}",
    "sum_none": "No se encontraron cláusulas de riesgo.",
    "sum_unsure_more_one": " 1 cláusula más es dudosa: que la revise una persona.",
    "sum_unsure_more_other": " {n} cláusulas más son dudosas: que las revise una persona.",
    "sum_unsure_one": " 1 cláusula es dudosa: que la revise una persona.",
    "sum_unsure_other": " {n} cláusulas son dudosas: que las revise una persona.",
    "sum_quotes_all": " Cada cita coincide con el texto del contrato.",
    "sum_quotes_shown_one": (" Cada cita mostrada coincide con el texto del contrato; "
                             "1 hallazgo de la IA fue rechazado por las comprobaciones."),
    "sum_quotes_shown_other": (" Cada cita mostrada coincide con el texto del contrato; "
                               "{n} hallazgos de la IA fueron rechazados por las comprobaciones."),
    "sum_rejected_one": " 1 hallazgo de la IA fue rechazado por las comprobaciones.",
    "sum_rejected_other": " {n} hallazgos de la IA fueron rechazados por las comprobaciones.",
    "details": "Detalles del informe (en inglés, como el PDF): {summary} · Tiempo: {seconds}{model}",
    "model": " · Modelo: {model}",
    "not_available": "n/d",
    "translating": "Traduciendo las explicaciones al español…",
    "footer_translation": "Traducción automática; no revisada por un traductor.",
    "engineered_by": "Desarrollado por {name}",
}

STRINGS = {"en": EN, "es": ES}

# Shown only in Spanish mode (the English text exists so every key is filled).
SPANISH_ONLY_NOTES = ("pdf_english_note", "english_kept_note", "machine_translation",
                      "translation_failed", "footer_translation")


def norm_lang(lang: str | None) -> str:
    return lang if lang in LANGS else DEFAULT_LANG


def t(key: str, lang: str | None = DEFAULT_LANG, **kwargs) -> str:
    text = STRINGS[norm_lang(lang)][key]
    return text.format(**kwargs) if kwargs else text


def tn(key: str, n: int, lang: str | None = DEFAULT_LANG, **kwargs) -> str:
    """Plural-aware: uses key + "_one" when n == 1, else key + "_other"."""
    return t(f"{key}_{'one' if n == 1 else 'other'}", lang, n=n, **kwargs)
