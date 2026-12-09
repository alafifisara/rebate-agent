# Testing the agent

Five ways to check RebateRoute, from cheapest to most thorough. The first two need no Claude credentials.

## 1. Offline tests (no API calls)

```bash
.venv/bin/pytest
```

Expect about 103 passed and 5 skipped. The skipped ones are the live checks in step 5. These tests cover the rules engine, the plan builder, the town-to-utility lookup, document search, the savings estimate, the agent's tool loop (with a fake Claude client) and the panel and PDF rendering.

Run a single area with `.venv/bin/pytest tests/test_rules.py`. The table below shows which test file covers what:

| Test file | Checks |
|---|---|
| `test_rules.py`, `test_data.py` | Rule tables load, every rule has a source, eligibility gives yes / no / "qualifies if" |
| `test_plan.py`, `test_personas.py` | The plan's four sections, and each demo persona gets its expected plan |
| `test_profile.py` | Answers are validated and normalized (towns, fuels, home types) |
| `test_utilities.py` | Town to electric/gas utility, including split and municipal towns |
| `test_search.py` | Document search returns the right page |
| `test_savings.py` | Yearly cost and payback estimate |
| `test_agent.py`, `test_cli.py` | Tool loop with a scripted client, and the check that Claude never states a dollar figure no tool gave it |
| `test_ui.py` | Panel HTML and the PDF export |

## 2. Demo buttons in the app (no API calls)

```bash
.venv/bin/streamlit run app.py
```

In the sidebar, click a **Demo:** button. It loads that household's answers straight into the plan, so you can check the panel and the **Save my rebate plan** PDF without calling Claude. **Reset** clears everything.

What each demo should show:

| Demo | Expected plan |
|---|---|
| Worcester homeowner | Whole-home rebate, **$8,500**, qualifies. |
| Lowell landlord | Partial-home rebate, **$2,250**, qualifies. Two **+$500** unlocks: Manual J sizing and weatherization. A next step about the tenant. |
| Municipal-electric town | Not eligible: Concord Municipal Light Plant isn't a Mass Save sponsor. One next step: contact the light plant. |
| Income-qualified household | Enhanced whole-home rebate, **$16,000**, shown as "qualifies if" (the weatherization from the energy assessment isn't done yet). |

In December, every plan also warns that less than 6 weeks are left before the December 31 install deadline. That's expected.

## 3. Chat with the agent (uses the API)

Click **Reset**, then type the answers into the chat as a homeowner would. This is the real test of the agent: it should ask one question at a time, fill in the panel as you answer, and only quote amounts that come from the rules engine.

You can use your own made-up household, or paste a persona's lines one message at a time. The full scripts are in [`data/demo/personas.yaml`](../data/demo/personas.yaml). Here's the Worcester homeowner:

1. Hi, I own a single-family house in Worcester and I heat with oil. National Grid is my electric company and the account is in my name.
2. It was built in 1960. We had a Mass Save energy assessment and it recommended less than $1,000 of insulation work.
3. I want to replace the oil boiler completely with heat pumps. The house is about 2,000 square feet.
4. We live there full time year-round, it's not new construction or a major renovation.
5. There are 3 of us.
6. Our income is above that limit. (Send this only after the agent names the limit.)
7. We burn about 800 gallons of oil a year.

What to look for:

- The plan ends up matching the table in step 2.
- Every dollar amount in the chat is also in the panel. The agent should never come up with a figure of its own.
- Fine-print questions get an answer that cites the document and page. Try "Can I keep my oil boiler as backup?" or "What's the deadline to submit the form?"
- Off-script answers are handled well: a town in a split utility area, a renter, "I don't know my square footage."

If you see **"No Claude credentials found"**, set up credentials as described in the README.

## 4. One persona from the command line (uses the API)

```bash
.venv/bin/python -m agent.cli --persona persona_1
```

Plays the persona's script through the real agent and prints the conversation and the final plan. Personas: `persona_1` to `persona_4`.

## 5. Live check of all personas (uses the API)

```bash
RUN_LIVE=1 .venv/bin/pytest -m live
```

Plays every persona against the real API. For each one, it checks two things:

- The agent's plan matches the expected plan.
- Claude stated no dollar figure that didn't come from a tool result or from the user.

This takes a few minutes. Run it before the demo and after any change to `agent/prompts.py` or the tools.

## Reporting a problem

When the agent gets something wrong, note:

- what you typed
- what it replied
- what the panel showed
- what you expected

Click **Save my rebate plan** to attach the PDF. If the error is in a rule or an amount, find the row in `data/rules/` and check its source page.
