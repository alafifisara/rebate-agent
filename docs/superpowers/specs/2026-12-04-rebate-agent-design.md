# Design: Massachusetts Rebate Agent (15.071 Project 2)

## Context

Homeowners, landlords and renters in Massachusetts struggle to work out which heat-pump rebates they qualify for. The rules are spread across Mass Save forms, footnotes, income tiers and utility territories, and most people give up or do things in the wrong order and lose money. This project builds a conversational agent that asks a handful of plain questions and produces a **personal rebate plan**: what you qualify for and how much, what one step would unlock more, what to do next in order with deadlines, and what it couldn't confirm.

The grade rests on a **working demo**, so the design prioritizes a demo that is visibly useful and trustworthy over breadth or analytic rigor.

**Constraints (from the user):** the demo is **before Dec 31, 2026**, so the 2026 terms are current. The builder is **solo, with about 1 week**. The **income-based enhanced rebate becomes real rules**, not just a pointer.

**Current state of the repo** (`rebate-agent/rebate-agent/`, not a git repo locally; the team's GitHub repo is `alafifisara/rebate-agent`):
- `heat-pump-rebate-form.pdf`: the 4-page Mass Save 2026 Residential Air Source Heat Pump rebate form (Oct 2026). It holds all hard rules used below.
- `rebate_rules.csv`: 4 rules extracted from that PDF with page citations. Whole-home and partial-home rows are filled in; the basic and income-based enhanced rows are mostly `?` because they live on other Mass Save pages.
- `README.md`: one line.

## Goals, non-goals, anti-goals

**Goals**
- A user finishes a 6–8 question conversation with a correct, sourced rebate plan on screen.
- The plan builds **live** in a side panel as the user answers, which is the demo's visual hook.
- Every dollar amount and eligibility verdict comes from deterministic code, never from the LLM.
- Fine-print questions are answered from the source documents with document + page citations.
- Three scripted demo personas produce three distinct, correct outcomes (eligible / eligible-with-unlocks / not eligible with the reason).

**Non-goals (v1)**
- Pre-filling the rebate form (most fields only exist after install), or checking documents after the install.
- Programs outside Mass Save heat pumps: MassCEC, municipal light plant programs (we only redirect), heat pump water heaters, ground source, weatherization rebate amounts. The Home Energy Assessment appears as a *step*, without dollar figures.
- Federal tax credits: 25C/25D ended for installs after 2025. If asked, the agent says so and doesn't count them.
- Accounts, saved sessions, production hosting.

**Anti-goals (failure even if it "works")**
- The agent states a dollar amount or an eligibility verdict the rules engine didn't produce.
- It says "you qualify" when a hard condition is still unknown. That must read "you qualify **if** …".
- It looks or sounds like an official Mass Save tool. It has its own name and a visible "not affiliated with Mass Save" note.
- It asks for things it doesn't need: account numbers, exact income, full address.

## Approaches considered (user picked A)

- **A. Standalone website, chat + live plan panel (chosen).** Own branding. The audience watches the plan fill in, which makes the demo easy to follow.
- B. Plain chatbot. Fastest, but the plan gets buried in text and it looks like every other chatbot demo.
- C. A chatbot inside Mass Save's site. Dropped: the team can't deploy there, and a look-alike would pass the project off as Mass Save's. The pitch can still say "a city or utility could embed this as a widget."

## Data inventory: what the agent needs to cover every in-scope rule

The current repo has only **one PDF and four CSV rows**. Covering every in-scope rule needs the following. Collecting it is Day 1 and blocks everything else. Each item records its source URL and the date it was retrieved.

### Have now
| File | What it gives the agent |
|---|---|
| `heat-pump-rebate-form.pdf` (Mass Save 2026 standard air-source heat pump form) | Whole/partial amounts and caps, bonuses, weatherization test, sponsor and municipal rule, landlord payee rule, dates |
| `rebate_rules.csv` | Whole-home and partial-home rows filled in; basic and enhanced rows mostly `?` |

### Documents to collect: feed the rules engine and the search corpus
| # | Document | Source | What it unlocks |
|---|---|---|---|
| 1 | Enhanced (income-based) heat pump rebate form | MassSave.com/EnhancedHPRebate | Enhanced amounts, caps and conditions (now real rules) |
| 2 | Income eligibility page / limits table | MassSave.com/Income | Thresholds by household size; the moderate-income vs low-income split (low income may go through the no-cost income-eligible program instead) |
| 3 | Basic heat pump rebate form | MassSave.com/BasicHPRebate | Rules for homes not displacing fossil or resistance heat |
| 4 | Whole-home heat pump verification form | linked from the form | Exactly what "sufficiently weatherized" proof looks like |
| 5 | Home Energy Assessment page | MassSave.com/HEA | The "get an HEA first" step: cost, how to book |
| 6 | HEAT Loan page | MassSave.com/HEATLoan | 0% loan terms and the "apply before install" rule |
| 7 | Renters & landlords page | MassSave.com | Landlord-specific rules beyond the payee clause, if any |

The heat pump and integrated-control qualified product lists are too large to load. They appear only as checklist links ("make sure your installer picks equipment on this list").

### Structured tables to build
| File | Built from | Used by |
|---|---|---|
| `data/rules/rebates.csv` | the form + docs 1, 3 | the rules engine: amounts, caps, dates |
| `data/rules/conditions.csv` | the form + docs 1–4 | the rules engine: one row per checkable condition, with its source page |
| `data/rules/income_limits.csv` | doc 2 | the enhanced-tier check (household size × threshold) |
| `data/utilities/towns.csv` | Mass.gov/DPU list of electric and gas companies by town, plus the list of municipal light plants | utility suggestion + the municipal rule |
| `data/assumptions.yaml` | MA DOER heating fuel price survey / EIA, utility electric rates, standard efficiencies, a cold-climate heat pump COP | savings and payback (cut first if short on time) |
| `tests/fixtures/personas.yaml` | this design | expected outcome for each persona |

### Only if scope widens later (not in v1)
Weatherization incentives (insulation and air sealing), heat pump water heaters, ground-source heat pumps, MassCEC programs, municipal light plant rebate programs.

**If a source can't be found or read**, the affected rule stays `UNKNOWN_RULE`, and the agent says "couldn't confirm" plus the link. No value is ever guessed.

## Architecture

```
┌─────────────────────── Streamlit app (app.py) ───────────────────────┐
│  Chat column                         │  Plan column (re-rendered       │
│  st.chat_input / st.chat_message     │  after every profile update)    │
└───────────────┬──────────────────────┴───────────────▲───────────────┘
                │ user turn                            │ RebatePlan
        ┌───────▼────────┐  tool calls   ┌─────────────┴─────────────┐
        │ Agent loop     │──────────────►│ Tools                     │
        │ Claude API     │◄──────────────│ update_profile → engine   │
        └────────────────┘  results      │ lookup_utility            │
                                         │ search_documents (RAG)    │
                                         └───────────────────────────┘
```

**Key principle: the plan is a pure function of the profile.** The LLM collects facts and calls `update_profile`. Python recomputes the plan (`plan = build_plan(profile)`) and the panel re-renders. The LLM explains the plan, but it never writes it.

### 1. Home profile (`engine/profile.py`)
A dataclass where every field is optional (`None` = unknown):
- `town`, `electric_utility`, `gas_utility`, plus a derived `is_municipal_electric`
- `heating_fuel`: oil | propane | electric_resistance | natural_gas | none/other
- `home_type`: single_family | 2_4_unit | 5_plus_unit; `units_served` (1–4)
- `occupancy`: owner_occupied | landlord | renter; `is_account_holder`
- `year_built` or `weatherization_status`: built ≥2000 | HEA says <$1,000 needed | recommendations since 2013 completed | none | unknown
- `project_scope`: whole | partial | unsure
- `system_tons` (optional) or `square_footage` (used to estimate tons)
- `income_band` (optional): standard | moderate | low | prefer_not_to_say
- `annual_use` (optional): amount + unit (gallons / therms / kWh), and whether it also covers hot water
- `occupied_full_time_in_winter`, `new_construction_or_major_reno`

### 2. Rules engine (`engine/rules.py`): the core
- **Data:** restructure `rebate_rules.csv` into two files under `data/rules/`:
  - `rebates.csv`: one row per rebate with id, name, program_year (2026), amount formula (per_ton, cap), install window, submit-by date and source URL.
  - `conditions.csv`: one row per *checkable* condition, with rebate_id, field, operator, value, **kind** (`hard` = must be met / `unlockable` = can be met by taking a step / `bonus`), the plain-English text, the action that would satisfy it, and the source page.
  - Free-text requirements that can't be checked from a conversation (e.g. "equipment on the Qualified Product List", "use an HPIN installer") become a **checklist** row type, shown under next steps.
- **Evaluation is three-valued per condition:** met / not met / unknown. That gives each rebate one of these outcomes:
  - `ELIGIBLE`: all hard conditions met.
  - `ELIGIBLE_IF`: no hard condition fails, but some are unknown or unlockable. The plan lists exactly what's needed.
  - `NOT_ELIGIBLE`: a hard condition fails, with the reason and its source page.
  - `UNKNOWN_RULE`: the rule itself has `?` data (e.g. enhanced tier until it's collected). The plan shows "may qualify — check MassSave.com/Income".
- **Rules encoded from the PDF (2026 program):**
  - Whole-home: $2,650/ton, cap $8,500. Displacing oil, propane, electric resistance or natural gas. Weatherization required (built ≥2000, or HEA <$1,000, or recommendations since 2013 done). Verification form. One per account. Replaces the primary system.
  - Partial-home: $1,125/ton, cap $8,500. Integrated control *or* existing heat removed in the zones served. +$500 weatherization bonus (weatherized via Mass Save before install or ≤6 months after). +$500 sizing bonus (Manual J, sized 90–120%).
  - All: MA residential, existing account holder, occupied full-time in winter, not new construction or major renovation, installed 1/1–12/31/2026 by an HPIN installer, submitted by 2/28/2027, not combined with other utility offers (the HEAT Loan is OK), rebate ≤ install cost.
  - **Sponsor rule:** oil, propane or resistance customers need a sponsor electric utility (Cape Light Compact, Eversource, National Grid, Unitil). Gas customers need a sponsor gas utility (Berkshire Gas, Eversource, Liberty, National Grid, Unitil). **Municipal electric customers qualify only if they heat with gas from a sponsor** (footnote 2). This drives demo persona 3.
  - **Landlord rule:** the owner can be the rebate payee for an individually metered rental where the tenant holds the account, with tenant permission (Terms, p.4).
  - Displacing no fossil or resistance heat → redirect to the basic rebate (`UNKNOWN_RULE` unless its terms are collected).
  - **Income-based enhanced rebate (real rules):**
    - **Data to collect:** the enhanced form at MassSave.com/EnhancedHPRebate (amounts, caps, conditions) and the income limits by household size from MassSave.com/Income, stored as `data/rules/income_limits.csv` with source and date.
    - **New profile field:** `household_size`. Eligibility is income band × household size against that table.
    - **Questions:** the agent asks "Is your household income below $X for a household of N?" as a yes/no against the threshold. It never asks for an exact figure.
    - **Routing:** income-qualified users see the enhanced rebate *instead of* the standard one, per footnote 1 ("use the enhanced form"). The plan names the right form.
    - **Fallback:** if the enhanced terms can't be sourced on day 1, the rule stays `UNKNOWN_RULE` ("may qualify — check MassSave.com/Income") and the build goes on. It never uses invented numbers.
- **"Next best question":** the engine also returns which unknown field would settle the most `ELIGIBLE_IF`/unknown outcomes. `update_profile` hands this back to the agent so the conversation stays short and on point.

### 3. Supporting engine modules
- `engine/utilities.py`: `data/utilities/towns.csv` maps town → electric utility (flagging municipal light plants) and gas utilities. The agent asks for the town, suggests the likely utility, and **the user confirms** ("Who sends your electric bill?"). People know their utility, and the table only needs to be good enough to suggest one. Coverage: at least the demo towns plus as many of the 351 towns as the source allows.
- `engine/savings.py`:
  - **Tons:** taken from the user, or estimated from square footage as a **range**. Amounts then show as a range plus the formula ("$2,650 × tons, capped at $8,500").
  - **Savings:** yearly fuel → heat delivered (oil 138,500 BTU/gal, propane 91,500 BTU/gal, gas 100,000 BTU/therm, resistance 3,412 BTU/kWh × assumed system efficiency) → heat-pump kWh at a seasonal COP → cost difference.
  - **Assumptions:** prices, efficiencies and COP live in `data/assumptions.yaml`, each with its source and date, and the panel shows them. Results are labeled "rough estimate."
- `engine/plan.py`: `build_plan(profile) -> RebatePlan` with these sections:
  1. **You qualify for:** amount (or range), why, source.
  2. **You could unlock:** one step each, with its $ impact.
  3. **Next steps in order, with deadlines:** HEA → HEAT Loan *before* install → HPIN installer → install by 12/31/2026 → submit by 2/28/2027, plus the documents to keep.
  4. **Couldn't confirm.**
  5. **Rough net cost / payback**, if usage was given.
  6. **What we know about your home:** profile chips, so the user can spot and correct mistakes.

### 4. Document search, RAG (`rag/`)
- **Corpus** (`data/docs/`): the current rebate form, plus documents to collect: the enhanced heat pump rebate form, the basic heat pump rebate form, the whole-home verification form, the income eligibility page, and the HEA and HEAT Loan pages (saved as PDF or text).
- **Ingest:** split by page, then store doc title, page number, URL and text in `chunks.json`.
- **Search:** BM25 (`rank_bm25`) over page chunks. Returns the top-k chunks with doc title and page. It's chosen because the corpus is small (tens of pages), needs no extra API key and gives the same results every time. Swap in embeddings only if the corpus grows.
- The agent must cite as "(Rebate form, p.3)". The panel's source links point at the doc and page.

### 5. Agent loop (`agent/`)
- **Model and settings:** Claude Opus 5.5 (`claude-opus-5-5`) on the Messages API with a manual tool loop, adaptive thinking, `effort: "medium"` set explicitly, streaming text into the chat, server-side refusal fallback (`fallbacks: "default"`), and prompt caching on the static system prompt + tools.
- **Why the Messages API and not Managed Agents:** every tool is a local Python function, and its result must update Streamlit session state and the panel between calls. A local loop is the simplest fit.
- **Tools** (`strict: true`, `tool_choice: auto`):
  - `update_profile(fields)` → returns the plan summary + the next best question
  - `lookup_utility(town)` → returns the likely electric and gas utilities + the municipal flag
  - `search_documents(query)` → returns cited chunks
- **System prompt rules:**
  - Ask one question at a time, in plain language, skipping anything already known.
  - Call `update_profile` as soon as a fact is learned.
  - **Never state an amount or a verdict that isn't in a tool result.**
  - Cite search results.
  - Say "you qualify if…" when conditions are unknown.
  - Convert a stated income to a band and don't repeat it back.
  - Never introduce itself or repeat its name; the app's fixed greeting already did that.
  - After the town: call `lookup_utility`, ask one question to confirm the electric company ("Cambridge is usually served by Eversource. Is that who sends your electric bill?"), and leave gas until the person says they heat with natural gas. If the town isn't found, ask them to check the spelling or name their electric company. Don't repeat panel warnings such as the install deadline unless asked about timing.
  - In the first reply, say in one sentence that it uses 2026 terms and will ask around 15 short questions (fewer if some don't apply) to work out which rebates the person qualifies for. The number is `QUESTION_ESTIMATE` in `config.py`; the actual count from the question order in `engine/plan.py` is about 14–18 depending on the answers, plus 2 optional ones for a savings estimate.
  - Mention not being affiliated with Mass Save only when asked who it is (the app header already says so).
  - Keep replies to the point: one or two short sentences, then the next question. Answer first, with no greeting, filler or restating what the person said.
  - Don't repeat rebates, amounts or steps the side panel already shows; mention only what changed or what was asked.
  - Answer fine-print questions in a sentence or two with the citation, and give more only if asked.
  - Politely decline anything off-topic.
- **Message history:** stored in session state as full API content blocks, appended unchanged every turn.

### 6. UI (`app.py`)
- `st.columns([3, 2])`: chat on the left, plan on the right, with a placeholder re-rendered whenever `update_profile` runs.
- The panel fills in progressively. It starts with **About you** (one "label: value" line per answer), plus a progress line ("4 of around 15 questions answered. Your rebates appear here once we're done.", using the same `QUESTION_ESTIMATE`; past 15 it says "almost done"). The results (warnings such as the install deadline, You qualify for, You could unlock, Next steps, Couldn't confirm, Rough savings) appear only when `RebatePlan.results_ready` is true: every required question is answered, or nothing can qualify. The two optional fuel-use questions don't hold the results back; answering them adds Rough savings.
- Header: product name + "Not affiliated with Mass Save · 2026 program terms."
- Sidebar: "Load demo persona" buttons (pre-seed the profile or a first message), "Reset", "Download plan" (Markdown/HTML).
- Visual polish uses the frontend-design skill at build time; it isn't decided here.

## Demo script: three personas (each one is a test spec)
1. **`ELIGIBLE`. Oil-heated single-family house in Worcester, built 1960, owner, HEA done and it recommended under $1,000 of work, 2,000 sq ft, ~800 gal/yr, wants whole-home.** Whole-home rebate: $2,650 × the estimated tons as a range, capped at $8,500. Payback estimate. Next steps include applying for the HEAT Loan before installing.
2. **`ELIGIBLE_IF` with unlocks. Landlord, gas-heated 3-unit building in Lowell, system serves 1 unit, tenant holds the gas account, partial-home, no Manual J, not weatherized.** Partial-home at $1,125/ton. Unlocks: +$500 sizing bonus and +$500 weatherization bonus. Flagged: tenant permission for the landlord to be payee, and "account holder" is the tenant.
3. **`NOT_ELIGIBLE`. Oil heat in a municipal-electric town (e.g. Concord).** "Mass Save doesn't cover you, and here's why (form p.2, footnote 2)", plus a pointer to the local utility.
- **Optional 4th persona, used if the enhanced terms are sourced: income-qualified household.** It switches the plan from the standard rebate to the enhanced rebate and names the enhanced form. In the demo, this shows that one honest answer can change the outcome.

**Multi-unit amounts (my call, conservative):** the form doesn't say whether the $8,500 cap is per building, per unit or per account. The engine applies the cap **per customer account** and puts "per-unit caps for 2–4 unit buildings: confirm with Mass Save" in *Couldn't confirm*. It never shows a higher number it can't source.

**Today's date:** `build_plan(profile, today)` takes the date. When the install deadline is under ~6 weeks away, the next-steps section warns that the sequence (HEA → HEAT Loan → install) may not fit and that 2027 terms may differ.

The persona towns and utilities are checked against `towns.csv` sources during the data step.

## File layout (new)
```
rebate-agent/
  app.py
  agent/{loop.py, prompts.py, tools.py}
  engine/{profile.py, rules.py, utilities.py, savings.py, plan.py}
  rag/{ingest.py, search.py}
  data/rules/{rebates.csv, conditions.csv}   # replaces rebate_rules.csv (kept as source of truth until migrated)
  data/utilities/towns.csv
  data/assumptions.yaml
  data/docs/*.pdf, data/docs/chunks.json
  tests/{test_rules.py, test_savings.py, test_plan.py, test_personas.py}
  requirements.txt  # anthropic, streamlit, rank_bm25, pypdf, pyyaml, pytest
  README.md
```

## Build order (solo, ~1 week, sequential)
- **Day 1: data.** Collect and build everything in the *Data inventory* section above:
  1. Docs 1–2 (enhanced rebate form + income limits table) first, since they're on the critical path.
  2. Docs 3–7.
  3. Migrate `rebate_rules.csv` → `rebates.csv` + `conditions.csv`, then build `income_limits.csv`.
  4. Build `towns.csv` for the demo towns, then add more towns as time allows.
  5. Fill in `assumptions.yaml`.
- **Day 2: engine + tests (TDD).** Profile → rules (including the enhanced tier and income routing) → plan → savings. The persona expectations are the tests. No LLM involved.
- **Day 3: search + agent.** Ingest the documents, build BM25 search, then the agent loop + tools, run headless from a CLI script against the personas.
- **Day 4: Streamlit UI** with the live panel and persona buttons.
- **Day 5: rehearsal and buffer.** Run all personas end to end, fix the wording, polish the visuals.

**What gets cut first if time runs short, in order:**
1. Savings/payback estimate
2. "Download plan" button
3. Towns beyond the demo towns (fall back to asking "who sends your electric bill?")
4. Visual polish

The rules engine, citations, the live panel and the three personas are never cut.

On approval: save this design to `docs/superpowers/specs/2026-12-04-rebate-agent-design.md`, then write the step-by-step implementation plan (writing-plans skill) before any code.

## Verification
- `pytest`: rules outcomes for each persona and for edge cases (municipal + gas → eligible; built 2005 → weatherization met; unknown year → `ELIGIBLE_IF`; no fossil heat → basic redirect; amount capped at $8,500 and ≤ install cost).
- RAG tests: known questions return the expected doc and page.
- **Headless agent check:** a script plays each persona's answers and asserts (a) the final plan equals `build_plan(expected_profile)` and (b) every `$` figure in the agent's text appears in a tool result. That's the anti-goal check.
- **Manual:** `ant auth login` (or set `ANTHROPIC_API_KEY`), `streamlit run app.py`, run all three personas, check the panel updates live and the citations open the right page.

## Calls I made (please check)
- **Scope:** heat pumps only, with the HEA as a step; no weatherization rebate amounts or other programs.
- **Location:** ask for the town (not the zip) and have the user confirm the utility, rather than relying on a zip→utility dataset.
- **Search:** BM25 over pages instead of embeddings, given the corpus size.
- **Agent:** Messages API with a local loop instead of Managed Agents (Anthropic-hosted, beta, billed per session).
- **Program year:** 2026 terms only, labeled as such. 2027 terms get added as new `program_year` rows when published.
- **Multi-unit cap:** applied per customer account, with per-unit caps flagged as unconfirmed.
- **Persona outcomes:** persona 1 is the clean `ELIGIBLE` case (HEA done, under $1,000 recommended), persona 2 is `ELIGIBLE_IF`, persona 3 is `NOT_ELIGIBLE`.
- **Income questions:** asked as yes/no against the threshold for the household size, never as an exact amount.
- **Hosting:** run locally for the demo; Streamlit Community Cloud is optional.
