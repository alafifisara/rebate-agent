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

**Design and plan are done; nothing has been built yet.** Demo is before Dec 31, 2026. Built solo, in about one week.

| Document | What it is |
|---|---|
| [Design](docs/superpowers/specs/2026-12-04-rebate-agent-design.md) | What the agent does, scope, the data needed, the demo personas, and the decisions made |
| [Implementation plan](docs/superpowers/plans/2026-12-04-rebate-agent.md) | 11 tasks, each with its own tests, in build order |

**Next step:** build the plan task by task, starting at Task 1.
- How: **Native.** Build in a single session using the `superpowers:executing-plans` skill, then have one fresh reviewer check everything at the end.
- Git: this folder is a clone of the team repo [`alafifisara/rebate-agent`](https://github.com/alafifisara/rebate-agent) (`origin`). Build directly on `main`: `git pull` before starting, commit locally after each task, and never push unless the user asks.

## Files today

| File | Status |
|---|---|
| `heat-pump-rebate-form.pdf` | Mass Save 2026 air-source heat pump rebate form (4 pages). It's the source of the current rules. |
| `rebate_rules.csv` | First draft of the rules, extracted from the PDF. Task 2 replaces it with `data/rules/`. The file stays for the team. |
| `docs/` | Design and implementation plan |

## Demo personas

1. **Worcester homeowner, oil heat:** qualifies for the whole-home rebate, up to $8,500.
2. **Lowell landlord, gas heat, 3-unit building:** qualifies for the partial-home rebate, plus two $500 bonuses they could unlock.
3. **Oil heat in a municipal-electric town:** not covered by Mass Save, and the agent explains why (form p.2, footnote 2).
4. *(Optional)* **Income-qualified household:** switched to the enhanced rebate. Only included if those terms are found during data collection.

## Running it

*Coming in Task 11.* The plan expects:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
ant auth login            # or set ANTHROPIC_API_KEY
.venv/bin/python -m rag.ingest
.venv/bin/streamlit run app.py
.venv/bin/pytest          # RUN_LIVE=1 .venv/bin/pytest -m live  calls the real API
```
