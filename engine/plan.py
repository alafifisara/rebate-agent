"""Turn a profile into the personal rebate plan. The plan is a pure function of (profile, data, today)."""
from dataclasses import asdict, dataclass, field, fields
from datetime import date

from engine.data import Program, Rebate, RuleData
from engine.profile import FIELD_LABELS, Profile, derived
from engine.rules import Outcome, RebateResult, amount_range, evaluate


@dataclass
class RebateLine:
    rebate_id: str
    name: str
    outcome: Outcome
    amount: tuple[int, int] | None
    formula: str
    why: list[str]
    needs: list[str]
    sources: list[str]
    form_name: str
    form_url: str
    failed_ids: list[str] = field(default_factory=list)


@dataclass
class Unlock:
    text: str
    action: str
    amount: int | None
    source: str


@dataclass
class Step:
    title: str
    detail: str
    due: date | None = None


@dataclass
class NextQuestion:
    field: str
    hint: str


@dataclass
class RebatePlan:
    qualified: list[RebateLine]
    eligible_if: list[RebateLine]
    not_eligible: list[RebateLine]
    unlocks: list[Unlock]
    next_steps: list[Step]
    unconfirmed: list[str]
    warnings: list[str]
    profile_chips: list[tuple[str, str]]
    savings: object | None
    next_question: NextQuestion | None
    progress: tuple[int, int] = (0, 0)  # (answered, rough total) of the required questions

    @property
    def results_ready(self) -> bool:
        """All required questions are answered (or nothing can qualify); only optional ones may remain."""
        return self.next_question is None or self.next_question.field in OPTIONAL_QUESTIONS


ENHANCED_POINTER = "You may qualify for the income-based enhanced rebate — check MassSave.com/Income"
REQUIRED_DOCS = (
    "Signed rebate form; installer invoice with the installer's name and address, outdoor and indoor model numbers, "
    "integrated control model number if any, install date and address, and total install cost; proof of payment; "
    "Manual J documentation if you claim the sizing bonus; signed whole-home verification form if you claim the "
    "whole-home rebate; a legible photo of the outdoor unit's nameplate showing the serial number (form p.2)."
)


def _money(n: int) -> str:
    return f"${n:,}"


def _long_date(d: date) -> str:
    return f"{d:%B} {d.day}, {d.year}"


def estimate_tons(profile: Profile, program: Program) -> tuple[float, float] | None:
    if profile.system_tons is not None:
        return (profile.system_tons, profile.system_tons)
    if profile.square_footage is not None:
        lo = round(profile.square_footage * program.btu_per_sqft_low / 12000, 1)
        hi = round(profile.square_footage * program.btu_per_sqft_high / 12000, 1)
        return (lo, hi)
    return None


def _formula(r: Rebate) -> str:
    if r.amount_type == "per_ton":
        return f"{_money(r.per_ton)} per ton, up to {_money(r.cap)}"
    if r.amount_type == "flat":
        return _money(r.cap) if r.bonus_of else f"up to {_money(r.cap)} per home"
    return "amount not confirmed"


def _visible(data: RuleData, profile: Profile, results: dict[str, RebateResult]) -> list[Rebate]:
    scopes = {"whole": {"whole", "any"}, "partial": {"partial", "any"}}.get(profile.project_scope, {"whole", "partial", "any"})
    tier = data.program.income_tier_to_rebate_tier.get(profile.income_tier, "standard")
    in_scope = [r for r in data.rebates.values() if r.scope in scopes]

    def main_of(t: str) -> list[Rebate]:
        return [r for r in in_scope if r.tier == t and r.bonus_of is None]

    tiers = {tier}
    if tier == "enhanced":
        enhanced = main_of("enhanced")
        outcomes = {results[r.rebate_id].outcome for r in enhanced}
        if not enhanced or outcomes == {Outcome.UNKNOWN_RULE}:
            tiers = {"standard"}  # enhanced terms unknown: fall back, pointer goes to unconfirmed
        elif outcomes == {Outcome.NOT_ELIGIBLE}:
            tiers = {"enhanced", "standard"}  # e.g. gas heat: enhanced excluded, standard still applies
    if derived(profile)["displaces_eligible_heat"] is False:
        tiers.add("basic")
    return [r for r in in_scope if r.tier in tiers]


def _line(r: Rebate, res: RebateResult, tons, cost: int | None) -> RebateLine:
    amount = None
    if res.outcome in (Outcome.ELIGIBLE, Outcome.ELIGIBLE_IF):
        amount = amount_range(r, tons)
        if amount is not None and cost is not None:
            amount = (min(amount[0], cost), min(amount[1], cost))
    if res.outcome is Outcome.NOT_ELIGIBLE:
        why = [f"Not met: {c.text}" for c in res.failed]
    else:
        why = [c.text for c in res.met]
    sources = [r.source] + [c.source for c in res.failed + res.open]
    return RebateLine(
        rebate_id=r.rebate_id, name=r.name, outcome=res.outcome, amount=amount, formula=_formula(r),
        why=why, needs=[c.text for c in res.open], sources=list(dict.fromkeys(sources)),
        form_name=r.form_name, form_url=r.form_url, failed_ids=[c.condition_id for c in res.failed],
    )


# Plain wording for coded answers in the "About you" panel and the PDF. Codes not listed fall back to
# replacing underscores, so a new code still shows up readably.
VALUE_LABELS: dict[str, dict[str, str]] = {
    "heating_fuel": {
        "oil": "Oil", "propane": "Propane", "electric_resistance": "Electric baseboard",
        "natural_gas": "Natural gas", "none_or_other": "None or other",
    },
    "home_type": {"single_family": "Single-family", "2_4_unit": "2–4 unit", "5_plus_unit": "5+ unit"},
    "occupancy": {"owner_occupied": "Owner who lives there", "landlord": "Landlord", "renter": "Renter"},
    "weatherization_status": {
        "hea_under_1000": "Energy assessment done, under $1,000 of work recommended",
        "recs_completed_since_2013": "Recommended work done (since 2013)",
        "no_hea": "No energy assessment yet",
        "hea_work_not_done": "Energy assessment done, recommended work not done yet",
    },
    "project_scope": {
        "whole": "Whole-home (replace the old heating)",
        "partial": "Partial-home (keep the old system as backup)",
        "unsure": "Not sure yet",
    },
    "income_tier": {"standard": "Standard", "moderate": "Moderate", "low": "Low", "declined": "Prefer not to say"},
    "annual_use_unit": {"gallons": "gallons", "therms": "therms", "kwh": "kWh"},
}


def _chip_value(v, field: str | None = None) -> str:
    if field in VALUE_LABELS and v in VALUE_LABELS[field]:
        return VALUE_LABELS[field][v]
    if isinstance(v, bool):
        return "Yes" if v else "No"
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    if isinstance(v, int):
        return f"{v:,}" if v >= 10000 else str(v)
    return str(v).replace("_", " ")


def _profile_chips(profile: Profile) -> list[tuple[str, str]]:
    chips = []
    for f in fields(profile):
        v = getattr(profile, f.name)
        if v is None:
            continue
        if f.name == "annual_use_unit" and profile.annual_use_amount is not None:
            continue  # shown with the amount, as "800 gallons"
        text = _chip_value(v, f.name)
        if f.name in ("square_footage", "quoted_install_cost") and isinstance(v, (int, float)):
            text = f"{round(v):,}" if f.name == "square_footage" else f"${round(v):,}"
        if f.name == "annual_use_amount" and profile.annual_use_unit:
            text = f"{round(v):,} {_chip_value(profile.annual_use_unit, 'annual_use_unit')}"
        chips.append((FIELD_LABELS[f.name], text))
    return chips


QUESTION_HINTS = {
    "town": "What town is the home in?",
    "electric_utility": "Who sends the electric bill? (Call lookup_utility for a suggestion, then confirm.)",
    "heating_fuel": "How is the home heated today: oil, propane, electric baseboard, natural gas, or something else?",
    "gas_utility": "Which company supplies the natural gas?",
    "occupancy": "Do you own and live in the home, own it as a landlord, or rent it?",
    "is_account_holder": "Is the utility account for the home in your name?",
    "home_type": "Is it a single-family house, a 2–4 unit building, or a building with 5 or more units?",
    "units_served": "How many units will the heat pump system heat and cool (1–4)?",
    "project_scope": "Do you want heat pumps to replace the old heating completely (whole-home), or keep the old system as backup (partial-home)? Unsure is fine.",
    "year_built": "Roughly what year was the home built?",
    "weatherization_status": "Has the home had a Mass Save Home Energy Assessment? If so, did it recommend under $1,000 of work, or has the recommended work been done?",
    "occupied_full_time_winter": "Is the home lived in full-time during the winter?",
    "new_construction_or_major_reno": "Is this new construction or part of a major renovation?",
    "household_size": "How many people live in the household?",
    "system_tons": "Do you know the size of the planned system in tons? (If not, ask the square footage instead.)",
    "square_footage": "About how many square feet is the home?",
    "manual_j_sized": "Will (or did) the installer size the system with a Manual J load calculation?",
    "weatherized_via_mass_save": "Has the home been (or will it be, within 6 months of the install) weatherized through Mass Save?",
    "annual_use_amount": "Optional, for a savings estimate: about how much fuel do you use a year?",
    "annual_use_unit": "Is that in gallons, therms, or kWh?",
}


def _income_hint(profile: Profile, data: RuleData) -> str:
    n = profile.household_size
    limits = {l.tier: l.max_income for l in data.income_limits if l.household_size == n}
    if "low" in limits and "moderate" in limits:
        return (
            f"Ask yes/no, never the exact figure: for a household of {n}, is yearly income at or below "
            f"{_money(limits['moderate'])}? If yes, is it at or below {_money(limits['low'])}? "
            f"Record low (≤ {_money(limits['low'])}), moderate (≤ {_money(limits['moderate'])}), standard (above), "
            "or declined if they'd rather not say."
        )
    return "Ask yes/no whether household income is below the Mass Save limit for their size (MassSave.com/Income); record declined if they'd rather not say."


OPTIONAL_QUESTIONS = ("annual_use_amount", "annual_use_unit")  # only for the savings estimate


def _question_order(p: Profile, data: RuleData) -> list[tuple[str, bool]]:
    """Every question in the order asked, with whether it applies given the answers so far."""
    partial_or_unsure = p.project_scope in (None, "partial", "unsure")
    has_limits = bool(data.income_limits)
    return [
        ("town", True),
        ("electric_utility", True),
        ("heating_fuel", True),
        ("gas_utility", p.heating_fuel == "natural_gas"),
        ("occupancy", True),
        ("is_account_holder", True),
        ("home_type", True),
        ("units_served", p.home_type == "2_4_unit"),
        ("project_scope", True),
        ("year_built", p.weatherization_status is None),
        ("weatherization_status", not (p.year_built is not None and p.year_built >= 2000)),
        ("occupied_full_time_winter", True),
        ("new_construction_or_major_reno", True),
        ("household_size", has_limits and p.income_tier is None),
        ("income_tier", has_limits),
        ("system_tons", p.square_footage is None),
        ("square_footage", p.system_tons is None),
        ("manual_j_sized", partial_or_unsure),
        ("weatherized_via_mass_save", partial_or_unsure),
        ("annual_use_amount", True),
        ("annual_use_unit", True),
    ]


def next_question(profile: Profile, data: RuleData, plan_results: list[RebateLine]) -> NextQuestion | None:
    main = [l for l in plan_results if not data.rebates[l.rebate_id].bonus_of]
    if main and all(l.outcome is Outcome.NOT_ELIGIBLE for l in main):
        return None
    p = profile
    for name, applies in _question_order(p, data):
        if applies and getattr(p, name) is None:
            hint = _income_hint(p, data) if name == "income_tier" else QUESTION_HINTS[name]
            return NextQuestion(name, hint)
    return None


def question_progress(p: Profile, data: RuleData) -> tuple[int, int]:
    """(answered, rough total) of the required questions. The total shifts as answers rule questions in or out."""
    required = [(n, applies) for n, applies in _question_order(p, data) if n not in OPTIONAL_QUESTIONS]
    answered = sum(1 for n, _ in required if getattr(p, n) is not None)
    left = sum(1 for n, applies in required if applies and getattr(p, n) is None)
    if p.system_tons is None and p.square_footage is None:
        left -= 1  # tons or square feet: one question, not two
    return answered, answered + left


def _checklist(data: RuleData, rebate_ids: list[str]) -> list[str]:
    ids = set(rebate_ids)
    texts = [c.text for c in data.conditions if c.kind == "checklist" and (c.rebate_id == "*" or c.rebate_id in ids)]
    return list(dict.fromkeys(texts))


def _steps(profile: Profile, data: RuleData, lines: list[RebateLine], d: dict) -> list[Step]:
    pr = data.program
    main = [l for l in lines if not data.rebates[l.rebate_id].bonus_of]
    if main and all(l.outcome is Outcome.NOT_ELIGIBLE for l in main):
        if profile.electric_is_municipal:
            return [Step(
                f"Ask {profile.electric_utility or 'your municipal light plant'} about its own heat pump rebates",
                "Mass Save rebates don't cover oil, propane or electric heat in municipal-electric towns (form p.2, footnote 2).",
            )]
        return [Step("Check which rebate form fits your situation at MassSave.com",
                     "None of the rebates checked here fit the answers so far.")]

    live = [l for l in lines if l.outcome is not Outcome.NOT_ELIGIBLE]
    enhanced_live = any(data.rebates[l.rebate_id].tier == "enhanced" for l in live)
    steps: list[Step] = []
    if d["weatherized"] is not True or (enhanced_live and profile.weatherization_status != "recs_completed_since_2013"):
        steps.append(Step(
            "Book a no-cost Home Energy Assessment",
            "MassSave.com/HEA or 866-527-7283. It shows which weatherization work your home needs; "
            "weatherization is part of the whole-home and enhanced rebates and the partial-home weatherization bonus.",
        ))
    if enhanced_live:
        steps.append(Step(
            "Verify your household income for the enhanced rebate",
            "MassSave.com/Enhanced or 866-527-7283 (Cape Light Compact customers: 800-797-6699), before you submit.",
        ))
    steps.append(Step(
        "Apply for the 0% HEAT Loan before you install (MassSave.com/HEATLoan)",
        "Up to $25,000 at 0%. Apply with a signed contractor proposal; work can start once you have the "
        "Authorization Form and a lender's commitment.",
    ))
    steps.append(Step("Choose a Mass Save HPIN installer", " ".join(_checklist(data, [l.rebate_id for l in live]))))
    if profile.occupancy == "landlord" and profile.is_account_holder is False:
        steps.append(Step(
            "Get your tenant's permission to be the rebate payee",
            "Owners of individually metered rentals where the tenant holds the account can be the payee, with tenant permission (form p.4).",
        ))
    steps.append(Step(f"Install by {_long_date(pr.install_end)}", "Installed by an HPIN installer within the 2026 program year.", pr.install_end))
    forms = ", ".join(dict.fromkeys(f"{l.form_name} ({l.form_url})" for l in live))
    steps.append(Step(f"Submit the rebate form by {_long_date(pr.submit_by)}",
                      f"Use: {forms}. Online at MassSave.com/Savings. Keep: {REQUIRED_DOCS}", pr.submit_by))
    return steps


def build_plan(profile: Profile, data: RuleData, today: date, savings_fn=None) -> RebatePlan:
    results = evaluate(profile, data)
    pr = data.program
    d = derived(profile)
    tons = estimate_tons(profile, pr)
    visible = _visible(data, profile, results)

    lines, unknown = [], []
    for r in visible:
        res = results[r.rebate_id]
        if res.outcome is Outcome.UNKNOWN_RULE:
            unknown.append(r)
        else:
            lines.append(_line(r, res, tons, profile.quoted_install_cost))

    unlocks = []
    for l in lines:
        res = results[l.rebate_id]
        if l.outcome is Outcome.ELIGIBLE_IF and res.open and all(c.kind == "unlockable" for c in res.open):
            unlocks.append(Unlock(
                text=" ".join(c.text for c in res.open),
                action=" Then: ".join(c.action for c in res.open if c.action),
                amount=l.amount[1] if l.amount else None,
                source="; ".join(dict.fromkeys(c.source for c in res.open)),
            ))

    warnings = []
    if today > pr.install_end:
        warnings.append(f"The {pr.program_year} program has closed to new installs; {pr.program_year + 1} terms aren't loaded yet.")
    elif (days_left := (pr.install_end - today).days) < 42:
        deadline = f"the {_long_date(pr.install_end).rsplit(',', 1)[0]} install deadline"
        when = f"Today is {deadline}" if days_left == 0 else \
            f"Only {days_left} day{'s' if days_left != 1 else ''} left until {deadline}"
        warnings.append(
            f"{when}. The energy assessment "
            f"→ HEAT Loan → install sequence may not fit, and {pr.program_year + 1} terms may differ."
        )

    unconfirmed = [f"{r.name}: terms not confirmed — check {r.form_url}" for r in unknown]
    tier = pr.income_tier_to_rebate_tier.get(profile.income_tier, "standard")
    enhanced_unknown = tier == "enhanced" and not any(data.rebates[l.rebate_id].tier == "enhanced" for l in lines)
    if profile.income_tier == "declined" or enhanced_unknown:
        unconfirmed.append(ENHANCED_POINTER)
    if profile.income_tier == "low":
        unconfirmed.append("Your household may qualify for no-cost heat pumps and weatherization through the Income "
                           "Eligible Program — see MassSave.com/Income.")
    if profile.income_tier == "standard" and data.income_limits:
        unconfirmed.append("Enhanced-rebate income limits are higher in some areas than the statewide table used here; "
                           "if your income is close, check MassSave.com/Income with your zip code.")
    if profile.home_type == "2_4_unit":
        unconfirmed.append("For 2–4 unit buildings, whether the $8,500 cap applies per unit is unconfirmed; this plan "
                           "uses the cap per customer account.")
    if profile.system_tons is None and tons is not None:
        unconfirmed.append("System size estimated from square footage — your installer's Manual J will set the real number.")

    qualified = [l for l in lines if l.outcome is Outcome.ELIGIBLE]
    eligible_if = [l for l in lines if l.outcome is Outcome.ELIGIBLE_IF]
    not_eligible = [l for l in lines if l.outcome is Outcome.NOT_ELIGIBLE]

    savings = None
    if savings_fn is not None:
        main_live = [l for l in qualified + eligible_if if not data.rebates[l.rebate_id].bonus_of and l.amount]
        rebate_high = max((l.amount[1] for l in main_live), default=None)
        savings = savings_fn(profile, rebate_high)

    return RebatePlan(
        qualified=qualified, eligible_if=eligible_if, not_eligible=not_eligible, unlocks=unlocks,
        next_steps=_steps(profile, data, lines, d), unconfirmed=unconfirmed, warnings=warnings,
        profile_chips=_profile_chips(profile), savings=savings,
        next_question=next_question(profile, data, lines), progress=question_progress(profile, data),
    )


def _line_summary(l: RebateLine) -> dict:
    out = {"rebate_id": l.rebate_id, "name": l.name, "outcome": str(l.outcome),
           "amount": list(l.amount) if l.amount else None, "formula": l.formula, "form": l.form_name}
    if l.needs:
        out["needs"] = l.needs
    if l.outcome is Outcome.NOT_ELIGIBLE:
        out["why_not"] = l.why
    out["sources"] = l.sources
    return out


def plan_summary(plan: RebatePlan) -> dict:
    """Compact, JSON-able form of the plan for the agent's tool result."""
    savings = None
    if plan.savings is not None:
        savings = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in asdict(plan.savings).items()}
    return {
        "qualified": [_line_summary(l) for l in plan.qualified],
        "eligible_if": [_line_summary(l) for l in plan.eligible_if],
        "not_eligible": [_line_summary(l) for l in plan.not_eligible],
        "unlocks": [{"action": u.action, "amount": u.amount, "source": u.source} for u in plan.unlocks],
        "next_steps": [{"title": s.title, "detail": s.detail, "due": s.due.isoformat() if s.due else None} for s in plan.next_steps],
        "warnings": plan.warnings,
        "unconfirmed": plan.unconfirmed,
        "savings_estimate": savings,
        "next_question": {"field": plan.next_question.field, "hint": plan.next_question.hint} if plan.next_question else None,
    }
