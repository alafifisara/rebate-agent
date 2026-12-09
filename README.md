# rebate-agent

15.071 The AI Edge (MIT Sloan, Fall 2026), Project 2 · Audrey DeVault, Paul Bustarret, Charles Loriot, Sara Alafifi

An AI agent that helps Massachusetts homeowners, landlords and renters find the Mass Save heat pump rebates they qualify for.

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

**Built.** All 11 tasks of the plan are done, with tests. Since then: shorter agent replies, a panel that fills in as you answer, RebateRoute branding, and a **Save my rebate plan** PDF. The demo video was recorded on Dec 7, 2026 with the chat running live against Claude through MIT Parley. The automated live check (`RUN_LIVE=1`) passed for all four personas on Dec 7, 2026.

| Document | What it is |
|---|---|
| [Design](docs/superpowers/specs/2026-12-04-rebate-agent-design.md) | What the agent does, scope, the data needed, the demo personas, and the decisions made |
| [Implementation plan](docs/superpowers/plans/2026-12-04-rebate-agent.md) | 11 tasks, each with its own tests, in build order |
| [Testing guide](docs/TESTING.md) | How to test the agent: offline tests, demo buttons, what to type in the chat, and the live check |
| [Baseline](docs/BASELINE.md) | Instructions to run the 4 demo cases against plain Claude (no tools) and score the replies |
| [Demo Day](docs/DEMO_DAY.md) | The 1-minute pitch script, the live demo plan and short answers for the discussion |

Git: this folder is a clone of the team repo [`alafifisara/rebate-agent`](https://github.com/alafifisara/rebate-agent) (`origin`).

## Getting started

You need Python 3.13 and, to chat with the agent, Claude API credentials.

```bash
git clone https://github.com/alafifisara/rebate-agent && cd rebate-agent
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/pytest                      # all offline tests, no API calls: expect ~107 passed, 5 skipped
.venv/bin/streamlit run app.py        # the chat app, at http://localhost:8501
```

**Credentials.** The app and the live checks use the Anthropic SDK, which finds credentials on its own. Do one of these:

- `export ANTHROPIC_API_KEY=sk-ant-...` with a key from [console.anthropic.com](https://console.anthropic.com), or
- `ant auth login` if you have the `ant` CLI, or
- **MIT Parley:** create a key on the Parley Platform, then set both variables in the terminal that starts the app
  (PowerShell: `$env:ANTHROPIC_BASE_URL = "https://parley.api.mit.edu"; $env:ANTHROPIC_API_KEY = "sk-parley-v1-..."`).
  Set them only in that terminal, not system-wide, so other tools such as Claude Code don't start using the key.
  Through a gateway like Parley the app asks for each reply whole instead of streaming it, because the gateway can
  drop stream events; replies appear all at once.

Don't commit a key. `.env` and `.streamlit/secrets.toml` are in `.gitignore`.

Without credentials, the demo buttons and the PDF still work. Only the chat needs the API.

Other commands:

```bash
RUN_LIVE=1 .venv/bin/pytest -m live                  # plays each demo persona against the real API
.venv/bin/python -m agent.cli --persona persona_1     # one persona: prints the transcript and the plan
.venv/bin/python -m rag.ingest                        # only after changing data/docs/: rebuilds chunks.json
```

The sidebar's demo buttons load a persona's answers straight into the plan, with no API call. To see the agent at work, type the answers into the chat instead. **[docs/TESTING.md](docs/TESTING.md)** has what to type and what to expect.

## Where things are

| Path | What it holds |
|---|---|
| `app.py`, `ui/` | Streamlit app: chat on the left, the rebate plan on the right. `ui/render.py` draws the panel, `ui/pdf.py` makes the downloadable PDF, `ui/assets/` holds the logo |
| `agent/` | Claude system prompt, the three tools (`update_profile`, `lookup_utility`, `search_documents`), the tool loop, and the persona CLI |
| `engine/` | The rules engine: user profile, rule loading, eligibility, the plan, savings estimate, town-to-utility lookup |
| `rag/` | Splits the documents into page chunks and searches them (BM25) |
| `data/rules/` | Rebates, conditions, income limits and program settings, each row with its source page |
| `data/docs/` | The Mass Save documents the agent searches, with `manifest.yaml` |
| `data/demo/personas.yaml` | The demo personas: their answers, chat script and expected plan |
| `tests/` | Offline tests for every part, plus `test_live.py` (API, opt-in) |
| `config.py` | App name, Claude model and effort setting |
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
