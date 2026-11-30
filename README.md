# subcontract-risk-checker

A tool a **subcontractor** can run on a general contractor's subcontract
**before signing it**. It will flag risky clauses, rank them, cite the page
and section, explain each one in plain English, and suggest fairer wording.

> **Not legal advice.** This project is a reading aid, not a lawyer. It can
> miss risky clauses and can flag clauses that are fine. Laws differ by state
> and change over time. Before signing a contract, have it reviewed by a
> licensed attorney in the state where the project is located.

## Status: milestone M3 of 4 (the screen)

M3 adds a Streamlit web app, `app.py`, on top of the M2 clause finder (the M2
logic is unchanged). See "The screen (M3)" below.

### The clause finder (M2)

M2 added the clause finder and a way to measure it.

The AI's job is kept small. Code does everything that can be checked:

| Step | File | AI? | What it does |
| --- | --- | --- | --- |
| 1 | `src/extract.py` | no | Reads the PDF page by page with pypdf and splits it into clauses by section number (`5.3`, `C-2`), keeping the section, heading and page(s) of each. Repeating headers/footers are removed. |
| 2 | `src/classify.py` | yes | One Claude API call with all clauses and the rules. Returns JSON only: for each risky clause, `section`, `rule_id`, an exact `quote`, a one-sentence `reason` and `confidence` (high/medium/low). |
| 3 | `src/verify.py` | no | Rejects findings whose quote is not word for word in that section, whose `rule_id` is not in `rules.yaml`, whose section does not exist, or that repeat an accepted finding, and logs why. Severity comes from `rules.yaml`, never from the AI. The page comes from the PDF. Low confidence becomes `unsure: have a person check`. |
| 4 | `src/evaluate.py` | runs 1-3 | Scores the findings against `data/answer_key.json`. `--runs 3` runs everything 3 times and lists which findings were the same every time. |

Only the rule fields needed to recognise a clause (`id`, `name`,
`plain_meaning`, `why_it_hurts_the_sub`, `signals`) are sent to the AI.
Severity, sources and `notes` are not sent: the notes name the sample
contract's section numbers, which would give away the answer key.

M1 files:

| Path | What it is |
| --- | --- |
| `data/rules.yaml` | 10 rules describing clauses that are often risky for subcontractors. 6 cite a public Nevada source to check against; 4 have `source_url: null` because no Nevada statute was found (for indemnity: none for commercial projects). 2 are marked `source_verified: true` (signed off by the author); the rest are `false` |
| `data/sample_subcontract.pdf` | An invented 14-page framing subcontract, with page numbers |
| `data/sample_subcontract.docx` | The same contract as a Word file (its page breaks may differ from the PDF) |
| `data/answer_key.json` | The 12 planted clauses: 8 risky ones a checker should flag, and 4 it should **not** flag (2 fair clauses and 2 decoys that share warning words but are not risky) |
| `src/sample_contract_content.py` | The text of the sample contract |
| `src/build_sample_data.py` | Rebuilds the PDF, DOCX and answer key |
| `tests/test_data.py` | Checks the rules, the documents and the answer key |

All companies, people, places and contract terms in the sample are invented
(for example "Example General Contractor LLC" and "Sample Framing Co."). The
wording was written for this project and is not copied from any real contract.

## How to run

You need Python 3.10 or newer (the tests run on 3.13). Every package in
`requirements.txt` is pinned to an exact version.

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Rebuild the sample documents and the answer key (optional, they are committed):

```bash
python src/build_sample_data.py
```

Run the unit tests (they never call the API; they use a saved fake AI reply
in `tests/fixtures/fake_ai_response.json`):

```bash
pytest -v
```

Run the real evaluation (calls the Claude API once per run):

```bash
export RISK_CHECKER_API_KEY=...       # or ANTHROPIC_API_KEY; never commit it; .env files are git-ignored
export CLAUDE_MODEL=claude-sonnet-5-5 # optional, this is the default
python -m src.evaluate --runs 3
```

On Windows (PowerShell), set the variables for the current window with
`$env:RISK_CHECKER_API_KEY = "sk-ant-..."` instead of `export`.

Checks that need the real API (the sample contract, a prompt-injection test
PDF, the Spanish translation, a scanned PDF) are listed, with the expected
results, in `MANUAL_TESTS.md`.

It prints, for each run: risky clauses found (out of 8), fair clauses wrongly
flagged (out of 4), wrong rule matches, section and page accuracy, flags on
clauses the answer key does not cover, and every rejected finding with its
reason. With `--runs 3` it then lists which findings (section, rule, status)
were the same in every run. Details go to `output/` (git-ignored).

How findings are matched to the answer key: same section, or a quote that
overlaps the key quote (8 or more words in a row). A risky clause counts as
found only with the right `rule_id`; an "unsure" finding still counts, and the
report says how many were only "unsure".

Temperature: no temperature is sent, because `claude-sonnet-5-5` does not
take one. The model's answers can therefore vary from run to run, which is why
`--runs 3` matters: it measures how repeatable the results really are.

## The screen (M3)

```bash
streamlit run app.py
```

It opens in the browser at http://localhost:8501. Upload a PDF subcontract,
or click "Use the sample contract", then click "Check contract". The report
lists the risky clauses ranked high, then medium, then low. Each card shows
the rule, the severity in words, the section and page, the exact quoted
clause, why it hurts the sub, fairer wording to ask for, and the source (a
Nevada statute and whether it is verified, i.e. checked against the official
NRS text, or "Industry practice; no Nevada statute"). Low-confidence findings are shown apart under "Unsure: have a
person check". The report can be downloaded as a PDF.

The report has two tabs. "Overview" shows the counts (clauses read, risky
clauses, high risk, time taken), a strip of the contract's pages coloured by
the highest severity found on each page, a severity bar, the sources, and a
findings table; clicking a page, a severity or a table row filters the list or
opens that finding beside it. "All findings" has the full cards with filters
for severity, source and a keyword search. A "Reviewed" tick box on each
finding is a reading aid for the current session only; it is not saved.
Everything shown is counted from the report: there is no risk score.

**Theme and language.** The hero has a System / Light / Dark switch (default
System, which follows the device) and an EN / ES switch (default English).
Streamlit 1.67 cannot change its theme from Python, so the switch clicks the
matching item in Streamlit's own menu (top right; it offers the same choice).
That changes every widget, the charts and the custom CSS at once, without a
reload. In Spanish, the screen text, severity words, source labels, rule names
and "In general" explanations are in Spanish (rule texts come from the
display-only `name_es` / `explanation_es` fields in `rules.yaml`, which are
never sent to the AI). The AI's one-sentence reasons are translated with one
extra Claude call the first time Spanish is chosen for a report, cached for the
session, and labelled "Traducción automática"; if that call fails, the English
sentence is shown. The contract quotes, the suggested wording, the "Basis for
the wording" notes and the PDF report stay in English.

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit screen: password gate, choosing a contract, the check, the report |
| `src/report.py` | Runs M2 on PDF bytes held in memory and builds the ranked report and summary line |
| `src/dashboard.py` | Counts by severity, source and page, the summary sentence and the filters (no Streamlit import) |
| `src/charts.py` | The page strip and severity bar (Altair), both clickable |
| `src/ui_style.py` | Colours, the one extra CSS block (light and dark, motion off for "reduce motion"), escaped HTML helpers, the theme switch script |
| `assets/hero_bg.jpg` | Hero band illustration (original artwork); embedded into the CSS as a data URI by `src/ui_style.py` |
| `src/i18n.py` | All screen text in English and Spanish |
| `src/translate.py` | The one extra call that translates the AI's reasons into Spanish |
| `src/pdf_export.py` | Writes the report as a PDF (reportlab) |
| `src/settings.py` | Reads secrets (st.secrets, then environment variables), the password gate logic, the API client (timeout) and plain-language API error messages |
| `src/limits.py` | Per-session and per-day limits on the number of checks |
| `.streamlit/config.toml` | 20 MB upload limit, generic error messages in the browser, no usage stats, minimal toolbar (no Stop / Rerun / Deploy), and the light and dark themes |
| `.streamlit/secrets.example.toml` | Placeholders; copy to `.streamlit/secrets.toml` (git-ignored) |

Settings, read from `.streamlit/secrets.toml` (or the Secrets box on
Streamlit Community Cloud) first, then from environment variables:

- `RISK_CHECKER_API_KEY`: the Claude API key (`ANTHROPIC_API_KEY` also works).
  It is never shown on screen; error messages have it removed.
- `APP_PASSWORD`: if set, nothing runs until it is entered. If not set, the
  app runs without a gate and logs a warning once in the server console
  (fine for local use only).
- `REQUIRE_PASSWORD`: when on, a missing `APP_PASSWORD` stops the app with
  "This app is not set up yet" instead of running it open. It is on
  automatically on Streamlit Community Cloud and off on your own computer;
  set `"true"` or `"false"` to override.
- `CLAUDE_MODEL`: optional model override.
- `MAX_CHECKS_PER_SESSION` (default 10) and `MAX_CHECKS_PER_DAY` (default 100,
  shared by all visitors of one running app): optional limits on how many
  contracts can be checked, so nobody can run up the API bill.

**Limits.** A contract can have at most 60 pages and about 250,000 characters
of text (a dense 60-page contract); larger ones get a plain message and are not
sent to the AI. Scanned PDFs (no selectable text) and PDFs that need a password
to open are refused with a plain message. PDFs locked only against editing are
read normally. Each AI call times out after 3 minutes (one retry).

**Deploying.** See `DEPLOY_CHECKLIST.md` for the step-by-step Streamlit
Community Cloud deploy (secrets, password, spending limit, waking the app
before a demo, local backup). The pre-deployment audit and its open decisions
are in `AUDIT.md`.

Privacy: uploaded contracts are read in memory only. They are never written
to disk or to the logs and are not kept between sessions; the report lives
only in that browser session's memory. The contract text is sent to the
Claude API to be checked. The page loads the Inter font from Google Fonts
(fonts.googleapis.com, fonts.gstatic.com); it makes no other outside requests.

## Terms used in this project

- **General contractor (GC)**: the company hired by the property owner to build
  the whole project. In the sample it is called "Contractor".
- **Subcontractor (sub)**: a company hired by the general contractor to do one
  trade, such as framing (building the wood and metal skeleton of walls,
  floors and roof).
- **Subcontract**: the contract between the general contractor and the sub.
- **Prime contract**: the contract between the owner and the general contractor.
- **Clause**: one provision or section of a contract.
- **Retainage**: part of each payment the general contractor holds back until later.
- **Change order**: a signed document that changes the work, price or schedule.
- **Backcharge**: a cost the general contractor deducts from the sub's pay.
- **Lien / lien waiver**: a lien is a legal claim against the property that
  helps unpaid contractors get paid; a lien waiver gives up that claim.
- **Indemnity**: a promise to cover someone else's losses or legal costs.
- **Venue**: the place (state and court) where a lawsuit must be filed.

## About the sources in `rules.yaml`

Each rule cites one public source (and sometimes extra ones). Nevada sources
are preferred: Nevada Revised Statutes (NRS) chapter 624 (contractors) and
chapter 108 (liens) on leg.state.nv.us. `source_url` only ever points to a
Nevada statute on leg.state.nv.us, or is `null`. Explainers, bills and
articles are never sources; where useful they appear in `notes`, labelled
"lead only, not a source of law". Where no Nevada statute was found,
`source_url` is `null` and the notes say
"basis: general industry practice; no Nevada statute found". The indemnity
rule has no source: its `source_label` reads "Industry practice; no Nevada
statute found for commercial projects", and its notes say "NRS 40.693 covers
residential construction only; not a source for this commercial wording."

Each rule also has `source_citation` (the exact subsection), `verified_notes`
(what the statute does and does not support, from the author's reading
of the official leg.state.nv.us pages) and `fair_alternative_basis` (which parts
of the suggested wording rest on a statute and which are a fairness ask or
industry practice).

**Verification status.** Only `no_damages_for_delay` and
`unconditional_lien_waiver_before_payment` are `source_verified: true`, after
the author checked them against the official statutes. Every other rule
stays `source_verified: false` until a person signs it off.
The `notes` field of each rule says what is uncertain.
