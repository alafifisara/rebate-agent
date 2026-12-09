# Demo Day: 1-minute pitch and discussion

The slot is a 1-minute pitch followed by 3–4 minutes of discussion. Keep the summary slide (the last slide of the [team deck](https://docs.google.com/presentation/d/1R0hjD651EZsg8O9akTVH3TwtENccgUznYmtUwIiBk_Q/edit)) on screen behind you.

## Pitch (about 100 words, roughly 45 seconds)

**Sara**
> We're RebateRoute: Sara, Paul and Charles, plus Audrey, who made our deck and video. Mass Save offers heat pump rebates of up to $16,000, but the rules span 10 documents, and one step done out of order can cost a homeowner thousands.

**Charles**
> RebateRoute is a chat assistant. Claude asks a homeowner plain questions, and a rules engine we wrote computes every dollar amount from the 2026 Mass Save forms, with page citations.

**Paul**
> We ran our four test cases live and all four came out right. We're proposing a 2027 pilot with one sponsor utility.

## Live demo, if someone asks to see it

**Before the slot:** open the app (see the README), click **Reset**, and send these four messages one at a time:

1. I'm a landlord with a 3-unit building in Lowell. It heats with natural gas from National Grid.
2. My tenant holds the gas and electric accounts for their unit. National Grid is the electric company too.
3. I want to add a 2-ton heat pump to one unit and keep the gas boiler for backup.
4. The building is from 1925. It hasn't been weatherized and the installer hasn't done a Manual J.

**During the discussion,** say the conversation was started beforehand, then send these three live:

5. The tenant lives there full time. It's an existing building, no major renovation.
6. It's a household of 2.
7. Our income is above that limit. (Send this only after the agent names the limit.)

The plan should show a $2,250 partial-home rebate, two $500 bonuses the landlord could still get (Manual J sizing and weatherization), and a step to get the tenant's permission.

If the agent asks something these messages didn't cover:

| If it asks about | Answer |
|---|---|
| Electric company | "Yes, National Grid." |
| Gas company | "National Grid (Boston Gas)." |
| How many units the heat pump serves | "Just one unit." |
| Whole or partial home | "Partial. The gas boiler stays as backup." |

**If the Wi-Fi or the API is slow or down,** click **Demo: Lowell landlord** in the sidebar and say it's the same case, loaded without the chat.

## Likely questions

- **How do you stop the AI making up numbers?** Amounts come only from the rules engine. A test fails if Claude states a dollar figure that no tool returned.
- **Why not just ask Claude directly?** We asked plain Claude our four cases: it got the rebate amount right in only 1 of 4, cited no sources, and told our landlord they'd likely get nothing. RebateRoute got all 4 right, each with its form page. See [eval/baseline_results.md](../eval/baseline_results.md).
- **What happens when the rules change?** Each rule is a row in a table with its source. When Mass Save publishes the 2027 terms, they get added as new rows.
- **Who pays?** One utility sponsors a pilot in its territory, and each plan links to that utility's energy assessment booking, HEAT Loan and installers. Mass Save keeps the final eligibility decision.
- **What doesn't it handle yet?** Its income limits come from the statewide table, which is the lowest, so it may miss households that qualify under their area's higher limit. It hasn't confirmed whether the $8,500 cap applies per unit in 2–4 unit buildings. It covers 2026 rules only.
- **Affiliated with Mass Save?** No. It's an independent student prototype we're proposing they adopt.
