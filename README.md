# rebate-agent

15.071 Project 2: an AI agent that helps Massachusetts homeowners, landlords and renters find the Mass Save heat pump rebates they qualify for.

The user chats with the agent: which town they're in, how they heat, what kind of home it is, whether they own or rent. As they answer, a **personal rebate plan** builds up live in a side panel:

1. **What you qualify for:** each rebate with its amount and a link to the source page.
2. **What you could unlock:** one step each (e.g. "size the system with a Manual J load calculation → +$500").
3. **Next steps, in order, with deadlines.**
4. **What we couldn't confirm.**

Not affiliated with Mass Save. Uses the 2026 program terms.

## How it works

- **The rules engine decides; the AI talks.** Eligibility and dollar amounts come from deterministic Python code reading rule tables (CSV/YAML), and every rule cites the page it came from. Claude collects the answers and explains the plan, but never invents a number.
- **Document search (RAG)** answers fine-print questions from the Mass Save documents and cites the document and page.
- **Stack:** Python 3.13, Streamlit, the Anthropic SDK (Claude Opus 5.5), `rank_bm25`, `pypdf`.

## Project status

**Built.** All 11 tasks of the plan are done, with tests. The live check against the real Claude API (`RUN_LIVE=1`) has not been run yet: it needs Claude credentials. Demo is before Dec 31, 2026.

| Document | What it is |
|---|---|
| [Design](docs/superpowers/specs/2026-12-04-rebate-agent-design.md) | What the agent does, scope, the data needed, the demo personas, and the decisions made |
| [Implementation plan](docs/superpowers/plans/2026-12-04-rebate-agent.md) | 11 tasks, each with its own tests, in build order |

Git: this folder is a clone of the team repo [`alafifisara/rebate-agent`](https://github.com/alafifisara/rebate-agent) (`origin`).

## Running it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ant auth login            # or set ANTHROPIC_API_KEY
.venv/bin/python -m rag.ingest        # rebuilds data/docs/chunks.json from the documents
.venv/bin/streamlit run app.py        # the chat app
.venv/bin/pytest                      # all offline tests; no API calls
RUN_LIVE=1 .venv/bin/pytest -m live   # plays each demo persona against the real API
.venv/bin/python -m agent.cli --persona persona_1   # one persona, prints the transcript and the plan
```

The sidebar's demo buttons load a persona's answers straight into the plan, with no API call. To see the agent at work, type the answers into the chat instead.

## Where things are

| Path | What it holds |
|---|---|
| `app.py`, `ui/` | Streamlit app: chat on the left, the rebate plan on the right |
| `agent/` | Claude system prompt, the three tools (`update_profile`, `lookup_utility`, `search_documents`), the tool loop, and the persona CLI |
| `engine/` | The rules engine: user profile, rule loading, eligibility, the plan, savings estimate, town-to-utility lookup |
| `rag/` | Splits the documents into page chunks and searches them (BM25) |
| `data/rules/` | Rebates, conditions, income limits and program settings, each row with its source page |
| `data/docs/` | The Mass Save documents the agent searches, with `manifest.yaml` |
| `data/demo/personas.yaml` | The demo personas: their answers, chat script and expected plan |
| `heat-pump-rebate-form.pdf`, `rebate_rules.csv` | The original form and first draft of the rules. `data/rules/` replaces the draft; both files stay for the team. |

## Demo personas

1. **Worcester homeowner, oil heat:** qualifies for the whole-home rebate, up to $8,500.
2. **Lowell landlord, gas heat, 3-unit building:** qualifies for the partial-home rebate, plus two $500 bonuses they could unlock.
3. **Oil heat in a municipal-electric town:** not covered by Mass Save, and the agent explains why (form p.2, footnote 2).
4. **Income-qualified household, oil heat:** moved to the enhanced rebate, up to $16,000. It shows "qualifies if" because the enhanced rebate needs every weatherization upgrade from the energy assessment done, and this household hasn't done theirs yet.

## Data sources

Retrieved 2026-12-04. Every rule and figure carries its source in the file it lives in.

- **Mass Save rebate forms and pages:** listed with their URLs in [`data/docs/manifest.yaml`](data/docs/manifest.yaml): the 2026 air-source, enhanced and basic heat pump rebate forms, the whole-home verification form, and the pages on income-based offers, energy assessments, HEAT Loan, renters and landlords.
- **Income limits:** MassSave.com/Income default table, 2026–2027 heating season (`data/rules/income_limits.csv`).
- **Town to utility:** Massachusetts DPU electric and gas service areas, from MassGIS (`data/utilities/towns.csv`).
- **Savings estimate:** EIA fuel and electricity prices, the Cadmus/NYSERDA cold-climate heat pump study for seasonal efficiency, and EIA RECS for the hot-water share (`data/assumptions.yaml`).
- **Gaps and caveats:** what we looked for and couldn't confirm is in [`data/docs/MISSING.md`](data/docs/MISSING.md).
