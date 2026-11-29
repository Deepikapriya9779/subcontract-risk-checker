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
| `data/rules.yaml` | 10 rules describing clauses that are often risky for subcontractors. 6 cite a public Nevada source to check against; 4 have `source_url: null` because no Nevada statute was found (for indemnity: none for commercial projects). 2 are marked `source_verified: true` (signed off by the project owner); the rest are `false` |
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

You need Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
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

After a check the report has two tabs:

- **[01] Dashboard** (shown first): tiles with the counts (clauses read,
  flagged, high, medium, low, unsure, rejected by the checks, time taken), a
  donut of the flagged clauses by severity, a donut of where each finding's
  source stands ("Nevada statute, verified", "Nevada statute, not yet
  verified", "Industry practice; no Nevada statute"), a bar chart of flags per
  contract page, and a ranked table of the flagged clauses. Every number is a
  count from the report; there is no risk score. The charts and table cover the
  flagged clauses; unsure ones are counted in their own tile. If nothing is
  flagged, the tab says so instead of showing empty charts.
- **[02] Full report**: the cards described above, with the exact wording and
  the fairer wording.

The look ("technical blueprint on paper": paper and ink greys, 1px hairlines,
square corners, one orange accent used only for the primary button, HIGH RISK
and the active tab) is set in `.streamlit/config.toml` `[theme]` and
`src/ui_style.py`. Light theme only.

| File | What it does |
| --- | --- |
| `app.py` | The Streamlit screen: password gate, choosing a contract, the check, the report |
| `src/report.py` | Runs M2 on PDF bytes held in memory and builds the ranked report and summary line |
| `src/dashboard.py` | `build_dashboard_data(report)`: the Dashboard's counts, splits and table rows (pure Python, no Streamlit) |
| `src/charts.py` | The Dashboard's Altair charts |
| `src/ui_style.py` | Colours, CSS and small HTML helpers for the screen, in one place |
| `src/pdf_export.py` | Writes the report as a PDF (reportlab) |
| `src/settings.py` | Reads secrets (st.secrets, then environment variables) and the password gate logic |
| `.streamlit/config.toml` | 20 MB upload limit, generic error messages in the browser, no usage stats, the light theme (colours, fonts, square corners) |
| `.streamlit/secrets.example.toml` | Placeholders; copy to `.streamlit/secrets.toml` (git-ignored) |

Settings, read from `.streamlit/secrets.toml` (or the Secrets box on
Streamlit Community Cloud) first, then from environment variables:

- `RISK_CHECKER_API_KEY`: the Claude API key (`ANTHROPIC_API_KEY` also works).
  It is never shown on screen; error messages have it removed.
- `APP_PASSWORD`: if set, nothing runs until it is entered. If not set, the
  app runs without a gate and shows a small warning (fine for local use only).
- `CLAUDE_MODEL`: optional model override.

Privacy: uploaded contracts are read in memory only. They are never written
to disk and are not kept between sessions; the report lives only in that
browser session's memory.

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
(what the statute does and does not support, from the project owner's reading
of the official leg.state.nv.us pages) and `fair_alternative_basis` (which parts
of the suggested wording rest on a statute and which are a fairness ask or
industry practice).

**Verification status.** Only `no_damages_for_delay` and
`unconditional_lien_waiver_before_payment` are `source_verified: true`: the
author checked them against the official NRS text. Every other rule
stays `source_verified: false` until a person signs it off.
The `notes` field of each rule says what is uncertain.
