# What RebateRoute costs to run, compared with plain Claude chat

Prepared 2026-12-07, after the demo recording.

## What we actually spent

All of our live testing and the recorded demo ran through MIT's Parley gateway on one key: **$1.12 in total**.
That covers several full conversations (test runs, a failed first attempt and the recorded run), so a single
conversation cost well under $1.12. We did not log the number of runs, so we can't give an exact per-conversation
figure from the bill.

## Estimate per conversation

| Item | Value |
|---|---|
| Model | Claude Opus 5.5 (`config.py`), effort `medium` |
| Standard API price | $4 per million input tokens, $20 per million output tokens (Anthropic list price; Parley's price to MIT may differ) |
| Fixed instructions + tool definitions | about 1,300 tokens, sent with every request (measured from `agent/prompts.py` and `agent/tools.py`) |
| Requests in a 3-message conversation | about 8 (Claude also calls the app's tools to record facts and look up the utility) |
| Input tokens, whole conversation | about 40,000 (each request resends the conversation so far) |
| Output tokens, whole conversation | about 4,000–5,000 (replies, tool calls and reasoning) |
| **Cost per conversation** | **about $0.15–0.30**, lower when prompt caching reuses the repeated text |

These are estimates from the app's size and the demo script, consistent with the $1.12 we spent across several runs.

## RebateRoute vs plain Claude chat

| | RebateRoute (our agent, via the API) | Plain Claude chat (claude.ai) |
|---|---|---|
| How it's paid | Per use, by the token | A monthly subscription per person, or the free tier with usage limits |
| Cost per customer | About $0.15–0.30 per full conversation | $0 on the free tier, or a subscription each customer pays for themselves |
| 10,000 customers | About $1,500–3,000, paid only for conversations that happen | Not something a program can buy for its customers; each person signs up on their own |
| Where amounts come from | A rules engine built from the 2026 Mass Save forms; every figure cites its form and page | Claude's general knowledge or documents the customer uploads; can be out of date, and nothing checks it |
| Can it live on a program website? | Yes, it's an app | No, it's a separate consumer product |

## Takeaways

- The AI cost per customer is small: cents per conversation, paid only when someone uses it.
- The bigger difference is not price but reliability: RebateRoute never lets the model invent a dollar amount or an
  eligibility verdict, which a general chatbot can't promise.
- To get an exact per-conversation cost, log `response.usage` for each request, or note the Parley spend before and
  after a single run.
