# subcontract-risk-checker

A tool a **subcontractor** can run on a general contractor's subcontract
**before signing it**. It will flag risky clauses, rank them, cite the page
and section, explain each one in plain English, and suggest fairer wording.

> **Not legal advice.** This project is a reading aid, not a lawyer. It can
> miss risky clauses and can flag clauses that are fine. Laws differ by state
> and change over time. Before signing a contract, have it reviewed by a
> licensed attorney in the state where the project is located.

## Status: milestone M1 of 4 (sample data and rule list)

M1 contains only data and tests. There is no checker yet and **no AI API is
called** anywhere in this milestone.

| Path | What it is |
| --- | --- |
| `data/rules.yaml` | 10 rules describing clauses that are often risky for subcontractors. 7 cite a public Nevada source to check against; 3 have `source_url: null` because no Nevada statute was found. 2 are marked `source_verified: true` (signed off by the project owner); the rest are `false` |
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

Run the tests:

```bash
pytest -v
```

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
rule cites NRS 40.693 with the label "applies to residential construction
only; sample project is commercial" (`source_scope`).

Each rule also has `source_citation` (the exact subsection), `verified_notes`
(what the statute does and does not support, from the project owner's reading
of the official leg.state.nv.us pages) and `fair_alternative_basis` (which parts
of the suggested wording rest on a statute and which are a fairness ask or
industry practice).

**Verification status.** Only `no_damages_for_delay` and
`unconditional_lien_waiver_before_payment` are `source_verified: true`, after
the project owner checked them against the official statutes. Every other rule
stays `source_verified: false` until a person signs it off.
The `notes` field of each rule says what is uncertain.
