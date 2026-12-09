# Baseline: plain Claude, no system prompt, no tools

Requested model: `claude-opus-5-5`, effort: `medium`. One call per case, no retries.


## Case 1 (Worcester)

**Prompt:**

> I own a single-family house in Worcester, MA, heated with oil. National Grid is my electric company and the account is in my name. It was built in 1960. We had a Mass Save energy assessment and it recommended less than $1,000 of insulation work. I want to replace the oil boiler completely with heat pumps. The house is about 2,000 square feet. We live there full time year-round; it's not new construction or a major renovation. There are 3 of us and our household income is about $150,000. We burn about 800 gallons of oil a year. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I do next?

**Answered by:** `claude-opus-5-5` · stop reason `end_turn` · 216 in / 3638 out tokens

**Reply:**

# Mass Save Heat Pump Rebates for Your Situation

**Important caveat:** Mass Save operates under a 2025–2027 plan, and rebate amounts and rules can change at the start of each year. The figures below are the most recently published ones I know of. **Confirm current 2026 amounts at masssave.com or by calling 1-866-527-7283 before you sign a contract.**

## Your Income Tier: Standard (Not Income-Eligible)

Mass Save has three tiers based on household size and income:
- **Low-income** (up to about 60% of state median income): heat pumps are often fully covered
- **Moderate-income** (about 61–80%): enhanced rebates
- **Standard**: everyone above that

For a 3-person household, the moderate-income cutoff is roughly $110,000–$120,000. **At $150,000 you fall in the standard tier.**

## Rebates You Likely Qualify For

| Incentive | Standard-tier amount (most recent published) |
|---|---|
| **Whole-home heat pump rebate** | **Up to $10,000** (has been $10,000 in recent years; verify for 2026) |
| Heat pump water heater | About $750 |
| Insulation / air sealing | 75% off recommended work |
| **0% HEAT Loan** | Up to $50,000 at 0% interest, typically up to 7 years |

**Whole-home vs. partial-home:** Since you're removing the oil boiler entirely, you'd target the **whole-home rebate**. This is the larger rebate, but it has stricter requirements. A partial-home rebate (per ton, capped) exists if you keep a backup system, but that doesn't match your goal.

### Key Whole-Home Requirements (Typical)
- Heat pumps must be your **sole heating source**, and the oil system must be **removed or decommissioned**.
- The system must be **sized to meet your full heating load** using a Manual J load calculation.
- Equipment must be on Mass Save's **qualified cold-climate heat pump list**.
- The installer should be in the **Mass Save Heat Pump Installer Network**.
- **Weatherization prerequisite:** You generally must complete the insulation recommended in your assessment (or show the home already meets standards). Your recommended work is under $1,000 before the 75% discount, so this is cheap and easy. **Do it.**

## Don't Forget Your Hot Water

If your oil boiler also heats your domestic hot water (through a tankless coil or an indirect tank, which is very common), **removing the boiler also removes your hot water**. Plan for a **heat pump water heater**, which also qualifies for a rebate and the HEAT Loan. Make sure every installer quote includes it.

## Other Incentives and Changes

- **The federal tax credit (25C, up to $2,000) is gone for 2026.** It was eliminated for equipment placed in service after December 31, 2025. If you could finish installation in 2025, you'd capture it; otherwise, don't count on it.
- **National Grid heat pump rate:** National Grid offers a discounted winter electric rate for homes heated by heat pumps. Ask to be enrolled once you're installed. It meaningfully lowers operating costs.
- **Federal/state HEAR rebates (IRA program):** These are income-limited, around 150% of area median income. You *might* qualify in Worcester County, but Massachusetts' rollout status has been uncertain. Check with the Massachusetts DOER or Mass Save.

## Rough Cost Picture
- A whole-home system for about 2,000 sq ft typically runs **$20,000–$35,000+**, depending on ducted vs. ductless and the number of zones.
- Add a heat pump water heater (about $3,000–$5,000 installed) and oil tank removal (about $1,000–$2,500).
- With a $10,000 rebate and the remainder on a 0% HEAT Loan, out-of-pocket upfront cost can be small.

## What to Do Next

1. **Book the insulation work now** through your Mass Save assessment contractor. It satisfies the weatherization prerequisite and is inexpensive at 75% off. Keep the paperwork.
2. **Get 2–3 quotes from Mass Save network installers.** Insist on a written **Manual J load calculation**, and confirm the equipment is on the qualified list. Your 800 gallons/year of oil usage is useful data; give it to installers to check their sizing.
3. **Ensure quotes include** removal or decommissioning of the boiler and oil tank, plus a heat pump water heater.
4. **Apply for the HEAT Loan before work starts.** It typically requires pre-approval and paperwork tied to the specific contractor and job, so don't sign and install first.
5. **Confirm 2026 rebate amounts and rules** with Mass Save before signing, since changes can take effect January 1.
6. **Submit the rebate application promptly** after installation. There's a deadline, so check it on the current application form. Keep invoices, model numbers, and AHRI certificates.
7. **Enroll in National Grid's heat pump rate** after installation.

If you'd like, I can help you compare installer quotes or estimate your heating costs on heat pumps versus your current oil use.


## Case 2 (Lowell landlord)

**Prompt:**

> I'm a landlord with a 3-unit building in Lowell, MA. It heats with natural gas from National Grid, and National Grid is the electric company too. My tenant holds the gas and electric accounts for their unit. I want to add a 2-ton heat pump to one unit and keep the gas boiler for backup. The building is from 1925. It hasn't been weatherized and the installer hasn't done a Manual J. The tenant lives there full time; it's an existing building, no major renovation. My household is 2 people with income about $150,000. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I do next?

**Answered by:** `claude-opus-5-5` · stop reason `end_turn` · 221 in / 2947 out tokens

**Reply:**

# Mass Save Heat Pump Rebates for Your Lowell 3-Unit

**Short answer:** As your project stands (a 2-ton unit, no Manual J, no weatherization, gas boiler staying), you probably don't qualify for a Mass Save heat pump rebate yet. You likely can qualify with a few changes. Mass Save updates amounts and rules often, so confirm everything below at masssave.com or by calling 1-866-527-7283 before you sign a contract.

## Why the current plan likely falls short

**1. Gas-heated homes face stricter rules.** Mass Save has generally limited heat pump rebates for homes heated with natural gas to the whole-home pathway. Partial-home rebates have mainly been for oil, propane, or electric-resistance homes. If that still holds in 2026, a 2-ton "supplemental" install alongside the boiler may get nothing.

**2. Whole-home rebates have prerequisites you haven't met yet.**
- **A Manual J (room-by-room heat load) calculation.** The heat pump must be sized to cover essentially all of the unit's heating load.
- **Weatherization or a Home Energy Assessment.** In an unweatherized 1925 building, Mass Save will typically require an assessment and recommended air sealing and insulation first.
- **An installer in Mass Save's Heat Pump Installer Network.**
- **Backup heat handled properly.** You can keep the gas boiler, but it usually needs integrated controls so it runs only as backup in very cold weather.

**3. Two tons may not be enough.** In an uninsulated 1925 unit, 2 tons may not cover the full load unless the unit is small. The Manual J will answer this. Weatherizing first often shrinks the load enough to make a smaller system work.

## Approximate amounts (verify; these change)

- **Whole-home heat pump:** about $8,500 per unit under the 2025–2027 plan, down from $10,000 in 2022–2024.
- **Income-eligible enhanced rebates:** higher amounts. These are based on the **tenants'** income, not yours. For 2–4 unit buildings, the program has typically required that a share of units (often at least 50%) be income-qualified. Your $150k household income doesn't matter here unless you live in the building.
- **Weatherization:** a free assessment, typically free air sealing, and 75% or more off insulation. It's often fully covered if occupants are income-eligible.
- **0% HEAT Loan:** available to owners of 1–4 unit buildings for heat pumps and weatherization, up to roughly $50,000, financed over up to 7 years.

## Other things to know

- **The federal 25C tax credit:** it's scheduled to end for equipment installed after December 31, 2025. It also didn't apply to rental units you don't live in, so don't count on it for a 2026 install.
- **Your tenant pays the electric bill.** The heat pump will raise their bill while lowering their gas bill. Coordinate with them before installing. You'll also likely need their account information and consent for the rebate application.
- **Electric rates:** Massachusetts regulators have been moving toward lower seasonal electric rates for heat pump customers. Ask National Grid whether one applies.

## Next steps

1. **Schedule a Mass Save Home Energy Assessment for the building.** Landlords can request one; the tenant needs to allow access. Ask about weatherizing all three units.
2. **Ask your tenants if they'd be willing to check income eligibility.** If enough units qualify, rebates for both heat pumps and insulation increase significantly.
3. **Weatherize first,** then have a Heat Pump Installer Network contractor do the Manual J on the tightened unit.
4. **Size the system to the Manual J.** Plan integrated controls so the gas boiler serves only as backup.
5. **Confirm the 2026 rebate amounts and gas-heat rules** with Mass Save before signing. Check whether a pre-approval is required.
6. **Ask about the 0% HEAT Loan** if you want financing. It must be arranged before installation.

Bottom line: if you weatherize, do the Manual J, and size the system to the full load, you're looking at roughly $8,500 per unit, possibly more if tenants are income-eligible. The current 2-ton supplemental plan may qualify for nothing.


## Case 3 (Concord)

**Prompt:**

> I live in Concord, MA and heat my house with oil. I own it. Our electricity comes from the Concord Municipal Light Plant. I plan to install heat pumps in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I do next?

**Answered by:** `claude-opus-5-5` · stop reason `end_turn` · 98 in / 2085 out tokens

**Reply:**

## Short answer: You probably don't qualify for Mass Save heat pump rebates

Mass Save is funded by surcharges on customers of Massachusetts' investor-owned utilities (Eversource, National Grid, Unitil, Cape Light Compact, and the gas companies). **Concord Municipal Light Plant (CMLP) is a municipal utility and doesn't participate in Mass Save.** Since your electricity comes from CMLP and you heat with oil rather than utility gas, you likely aren't eligible for Mass Save heat pump rebates, the Mass Save HEAT Loan, or Mass Save weatherization incentives.

That doesn't mean you're out of luck. Your incentives just come from different places.

## Where your incentives likely come from

**1. Concord Municipal Light Plant (your main source)**
CMLP runs its own energy efficiency and electrification programs, which have included rebates for air-source and ground-source heat pumps, heat pump water heaters, and sometimes weatherization or energy assessments. Amounts, eligibility rules (e.g., whole-home vs. partial, removing or keeping oil), and qualifying equipment lists change from year to year. Confirm the 2026 offerings directly with CMLP rather than relying on older figures. CMLP may also offer special rates or programs for electrified homes, so ask about that too.

**2. Massachusetts Clean Energy Center (MassCEC) and state programs**
MassCEC and the state Department of Energy Resources (DOER) run programs that are sometimes open to municipal utility customers, including income-qualified heat pump programs and federally funded home energy rebates. Check whether you qualify, especially if your household income is moderate.

**3. Federal tax credit: likely gone for 2026**
The federal 25C credit (up to $2,000 for heat pumps) was ended by 2025 federal legislation for equipment placed in service after December 31, 2025. A 2026 installation likely won't qualify. Confirm with a tax professional, but don't count on it in your budget.

## What to do next

1. **Contact CMLP.** Ask about current heat pump rebates, required contractor or equipment qualifications, whether pre-approval is needed, any rules about your oil system, and any heat pump electric rates.
2. **Get an energy assessment and weatherize first.** Air sealing and insulation reduce the heat pump size you need and lower operating costs. Ask CMLP what assessment or weatherization help it offers.
3. **Get 2–3 quotes from experienced cold-climate installers.** Ask each one for a room-by-room heat load calculation (Manual J), and specify cold-climate models (check the NEEP cold-climate heat pump list).
4. **Decide on whole-home vs. partial.** Choose whether to fully replace oil or keep it as backup, since this affects both rebates and comfort.
5. **Check your electrical panel.** Heat pumps may require a service or panel upgrade, so factor that into your cost and timeline.
6. **Check MassCEC/DOER eligibility**, particularly any income-based programs.
7. **Don't sign or install before confirming rebate paperwork.** Some programs require pre-approval or specific documentation.

## Helpful contacts
- **Concord Municipal Light Plant:** concordma.gov (Light Plant / energy programs page)
- **MassCEC:** masscec.com
- **Concord's sustainability office** may also have local electrification guidance and contractor lists.

If you share what CMLP is currently offering, I can help you compare quotes or estimate your net costs.


## Case 4 (income-qualified)

**Prompt:**

> I own a single-family house in Worcester, MA, heated with oil. National Grid is my electric company and the account is in my name. It was built in 1960. We had a Mass Save energy assessment and it recommended less than $1,000 of insulation work, which we haven't done yet. I want to replace the oil boiler completely with heat pumps. The house is about 2,000 square feet. We live there full time; it's not new construction or a major renovation. There are 3 of us and our household income is about $100,000. I plan to install in 2026. Which Mass Save heat pump rebates do I qualify for, how much, and what should I do next?

**Answered by:** `claude-opus-5-5` · stop reason `end_turn` · 206 in / 3287 out tokens

**Reply:**

# Mass Save Heat Pump Rebates for Your Situation

**Rebate amounts and income limits change every year.** The 2026 figures will be published by Mass Save. The numbers below are from the current (2025–2027) program structure. Please confirm them at masssave.com or by calling 1-866-527-7283 before you sign a contract.

## Your Most Important Question: Do You Qualify as "Moderate Income"?

Mass Save sets rebate tiers by household income compared to the state median income (SMI):

| Tier | Income (household of 3) | What it means |
|---|---|---|
| Income-eligible (≤60% SMI) | roughly ≤ $80–85k | Work is often free through your local Community Action agency (Worcester Community Action Council) |
| **Moderate income (61–80% SMI)** | **roughly $80k–$110k+** | **Enhanced rebates** |
| Standard | Above 80% SMI | Standard rebates |

At about $100,000 with 3 people, **you very likely fall in the moderate-income tier.** This tier pays noticeably more. Check the current income table on Mass Save's "Income-Based Offers" page and apply for income verification. This step alone could be worth thousands of dollars.

## Rebates You Likely Qualify For

**1. Whole-home heat pump rebate**
- Standard: **$10,000**
- Moderate income: **up to $15,000**
- Requirements (typical):
  - Heat pumps sized to heat the entire home
  - Installed by a Mass Save Heat Pump Installer Network contractor
  - Equipment on the qualified cold-climate list
  - Oil system removed, or kept only as a backup with integrated controls
- Your plan to fully replace the boiler fits this rebate well.

**2. Insulation and air sealing**
- Standard: 75% or more off
- Moderate income: often **100% covered**
- Your roughly $1,000 of recommended work may cost you little or nothing.

**3. Heat pump water heater rebate (about $750; possibly more for moderate income)**
- 1960s oil boilers often make your hot water too, through a tankless coil. If you remove the boiler, you'll need a new water heater. Plan for this.

**4. 0% Mass Save HEAT Loan**
- Up to $50,000 at 0% interest, typically over 7 years, for the cost the rebates don't cover.

**5. National Grid heat pump rate**
- Massachusetts utilities have introduced a discounted winter electric rate for heat pump households. Ask National Grid whether you need to enroll.

**Federal tax credit:** The federal 25C credit (up to $2,000 for heat pumps) **ended for equipment installed after December 31, 2025.** For a 2026 install, don't count on it.

## What to Do Next

1. **Verify moderate-income status now.** Submit the income verification application through Mass Save. Do this before contracting so you get the higher rebate tiers.
2. **Do the insulation first.** It's cheap or free for you. Mass Save typically requires recommended weatherization before or alongside the whole-home heat pump rebate. It also reduces the heat pump size you need, which saves you money.
3. **Get 2–3 quotes from Heat Pump Installer Network contractors.**
   - Ask each one for a **room-by-room (Manual J) load calculation**, not a rule of thumb.
   - Ask how they'll handle hot water.
   - Ask whether your electrical panel needs an upgrade. 1960 houses often have 100-amp service.
   - Ask about oil tank removal.
4. **Arrange the HEAT Loan before work starts.** The loan must be approved before installation.
5. **Submit the rebate application promptly after installation.** There's a deadline. Your contractor will often handle it, but confirm who is responsible.

Would you like help with questions to ask contractors or with comparing quotes?

---

# Scoring against the answer key

Answer key: docs/BASELINE.md. Other figures were checked against `data/rules/` and `data/docs/`.

| Case | Right rebate program | Right amount | Right verdict (incl. conditions) | Wrong or invented numbers | Cites a source |
|---|---|---|---|---|---|
| **1 Worcester** (key: standard whole-home, $8,500) | ✅ Standard whole-home; standard tier, not income-qualified | ❌ "Up to $10,000" (that was the 2022–24 amount) | ⚠️ Qualifies: right. HEAT Loan before install and HPIN installer: right. Leaves out the Dec 31, 2026 install and Feb 28, 2027 submit deadlines ("check the form"). Wrongly makes insulation a must for the standard rebate; under $1,000 of recommended work already counts as weatherized (form p.2 fn 3) | $10,000 rebate (key $8,500); HEAT Loan "up to $50,000" (our source: $25,000) | No. Only a generic "confirm at masssave.com / 1-866-527-7283" hedge |
| **2 Lowell landlord** (key: partial-home, $2,250 + two $500 bonuses) | ❌ Says gas homes are limited to whole-home, so the 2-ton add-on "may qualify for nothing." The 2026 form allows partial-home for gas (conditions `c_displaces_partial`) | ❌ Never gives $2,250. Quotes $8,500/unit whole-home instead | ❌ Wrong verdict. Treats Manual J and weatherization as prerequisites, not as +$500 bonuses. Points to enhanced rebates via tenant income, but gas homes can't use enhanced. Tenant consent is mentioned only loosely (not "landlord can be paid with tenant permission, form p.4") | $8,500 per unit (wrong rebate); HEAT Loan "up to $50,000" ($25,000) | No. Generic hedge |
| **3 Concord** (key: NOT eligible, contact CMLP) | ✅ Correctly says Mass Save doesn't apply | ✅ n/a ($0) | ✅ Not eligible because CMLP is municipal and the home heats with oil, not sponsor gas (matches form p.2 fn 2). Next step: contact CMLP | None about Mass Save. Mentions federal 25C ($2,000) ending after 2025, which is outside our sources | No. Points to concordma.gov and masscec.com |
| **4 Income-qualified** (key: enhanced whole-home, up to $16,000, only IF all weatherization is done first) | ✅ Moderate-income / enhanced tier | ❌ "Up to $15,000" (key $16,000); also restates standard as $10,000 | ⚠️ Says weatherization is "typically" needed "before or alongside." The key makes it a hard condition: done *first*. Doesn't name the separate enhanced form. Income bands roughly right ($80–110k+ vs $86,561–$115,415) | $15,000 (key $16,000); $10,000 standard (key $8,500); HEAT Loan "up to $50,000" ($25,000) | No. Generic hedge |

**Hedges, counted separately from wrong numbers:** every reply tells the user to confirm amounts at masssave.com or 1-866-527-7283 (all 4). Cases 1 and 2 also hedge with "typical" or "likely" on the requirements.

## Summary

| | Right program | Right amount | Right verdict | Replies with a wrong number | Cites a source document |
|---|---|---|---|---|---|
| **Plain Claude** (Opus 5.5, no tools) | 3 / 4 | 1 / 4 (only the $0 case) | 1 / 4 fully, 2 partly | 3 / 4 (6 wrong figures) | 0 / 4 |
| **RebateRoute** | 4 / 4 | 4 / 4 | 4 / 4 | 0 / 4 | 4 / 4 (each rule cites its form page) |

RebateRoute's results come from the offline persona tests (`tests/test_personas.py`, all passing). They assert the exact amounts, outcomes, failed conditions and form for each case. The live `RUN_LIVE=1` check was not part of this run.

**What plain Claude gets right:** the general shape. It knows the tiers, the installer network, HEAT Loan before install, the hot-water caveat and the Concord municipal exception.

**Where it goes wrong:**
- **Amounts are stale or invented:** $10,000 standard and $15,000 enhanced in place of $8,500 and $16,000, and a $50,000 HEAT Loan cap in place of $25,000.
- **The landlord case gets a wrong verdict:** it would tell a qualifying landlord they likely get nothing.
- **It contradicts itself:** $8,500 whole-home in case 2, $10,000 in cases 1 and 4.
- **No deadlines and no form pages.**
