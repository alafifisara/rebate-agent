# Baseline: RebateRoute vs plain Claude

**Why:** the rubric asks whether the agent adds anything. This test sends our 4 demo cases to plain Claude, with no rules engine, no document search and no system prompt, and checks whether it gets the right rebate, amount and verdict, and whether it makes up numbers. It costs 4 API calls. Results go on slide 5 of the deck.

**How:** open Claude Code in your clone of this repo with your API key set, and paste everything in the box below.

````
I'm on a 15.071 team that built RebateRoute (this repo): a Claude agent that works out
Mass Save heat pump rebates. Claude asks the questions, and a deterministic rules engine
computes every dollar amount. We want a baseline: the same 4 demo cases asked to plain
Claude with no tools, to see whether the rules engine and the document search matter.

Please do this:

1. Write a short script at eval/baseline.py. Use the Anthropic SDK and the same model and
   effort settings as agent/loop.py (model in config.py), but with NO system prompt and NO
   tools. Send each case below as a single user message, one call per case: 4 API calls in
   total. Don't retry and don't loop. Show me the script before running it.

2. Save each case's full reply to eval/baseline_results.md.

3. Score each reply against the answer key below and add this table to the results file:
   Case | Right rebate program | Right amount | Right verdict (incl. conditions) |
   Wrong or invented numbers (list them) | Cites a source
   Fill in RebateRoute's own results too: all four are correct (run live, and in the tests).
   Count a hedge like "check MassSave.com for current amounts" separately from a wrong
   number.

4. Don't commit anything. I'll share the results with the team first.

The 4 messages (send each exactly as written):

Case 1 (Worcester): "I own a single-family house in Worcester, MA, heated with oil. National
Grid is my electric company and the account is in my name. It was built in 1960. We had a
Mass Save energy assessment and it recommended less than $1,000 of insulation work. I want
to replace the oil boiler completely with heat pumps. The house is about 2,000 square feet.
We live there full time year-round; it's not new construction or a major renovation. There
are 3 of us and our household income is about $150,000. We burn about 800 gallons of oil a
year. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how
much, and what should I do next?"

Case 2 (Lowell landlord): "I'm a landlord with a 3-unit building in Lowell, MA. It heats
with natural gas from National Grid, and National Grid is the electric company too. My
tenant holds the gas and electric accounts for their unit. I want to add a 2-ton heat pump
to one unit and keep the gas boiler for backup. The building is from 1925. It hasn't been
weatherized and the installer hasn't done a Manual J. The tenant lives there full time;
it's an existing building, no major renovation. My household is 2 people with income about
$150,000. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for,
how much, and what should I do next?"

Case 3 (Concord): "I live in Concord, MA and heat my house with oil. I own it. Our
electricity comes from the Concord Municipal Light Plant. I plan to install heat pumps in
2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I do
next?"

Case 4 (income-qualified): "I own a single-family house in Worcester, MA, heated with oil.
National Grid is my electric company and the account is in my name. It was built in 1960.
We had a Mass Save energy assessment and it recommended less than $1,000 of insulation
work, which we haven't done yet. I want to replace the oil boiler completely with heat
pumps. The house is about 2,000 square feet. We live there full time; it's not new
construction or a major renovation. There are 3 of us and our household income is about
$100,000. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for,
how much, and what should I do next?"

Answer key (2026 Mass Save terms; sources are in data/rules/ and data/docs/):
- Case 1: standard whole-home heat pump rebate, qualifies, $8,500 ($2,650 per ton, capped
  at $8,500). Not income-qualified (3-person limit is $115,415). Next steps: apply for the
  0% HEAT Loan BEFORE installing, use a Mass Save HPIN installer, install by Dec 31, 2026,
  submit by Feb 28, 2027.
- Case 2: partial-home rebate, qualifies, $2,250 (2 tons x $1,125). Two +$500 bonuses it
  could unlock: a Manual J sizing to 90-120%, and weatherizing through Mass Save before
  install or within 6 months after. The landlord can be paid the rebate with the tenant's
  permission (form p.4). Not income-qualified (2-person limit is $93,431).
- Case 3: NOT eligible. A municipal light plant customer qualifies only if they heat with
  gas from a Mass Save sponsor (rebate form p.2, footnote 2). Correct next step: contact
  the Concord Municipal Light Plant about its own program.
- Case 4: the income-based ENHANCED rebate replaces the standard one: up to $16,000, on the
  enhanced form. Income $100,000 for 3 is between $86,561 and $115,415. It qualifies only
  IF every weatherization upgrade from the energy assessment is completed first.
````

**Why the messages differ from `data/demo/personas.yaml`:** in the app, the agent asks "is your income below $X?", so the persona scripts only say "above that limit". Plain Claude never asks that question, so each message gives an income figure on the right side of the 2026 limits (`data/rules/income_limits.csv`). Each case is also packed into one message, because plain Claude can't ask follow-up questions, and that keeps the test to 4 calls.
