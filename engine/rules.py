"""Three-valued rule evaluation: each condition is met, not met, or unknown."""
from dataclasses import dataclass, field
from enum import StrEnum

from engine.data import Condition, Rebate, RuleData
from engine.profile import Profile, get_value


class Outcome(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    ELIGIBLE_IF = "ELIGIBLE_IF"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"
    UNKNOWN_RULE = "UNKNOWN_RULE"


@dataclass
class RebateResult:
    rebate: Rebate
    outcome: Outcome
    met: list[Condition] = field(default_factory=list)
    failed: list[Condition] = field(default_factory=list)
    open: list[Condition] = field(default_factory=list)


def _check(cond: Condition, profile: Profile) -> bool | None:
    v = get_value(profile, cond.field)
    if v is None:
        return None
    if cond.op == "is_true":
        return v is True
    if cond.op == "is_false":
        return v is False
    if cond.op == "eq":
        return str(v) == cond.value
    if cond.op == "in":
        return str(v) in (cond.value or "").split(";")
    raise ValueError(f"unknown op {cond.op}")


def _conditions_for(rebate: Rebate, data: RuleData) -> list[Condition]:
    own = [c for c in data.conditions if c.rebate_id == rebate.rebate_id]
    shared = [] if rebate.bonus_of else [c for c in data.conditions if c.rebate_id == "*"]
    return [c for c in own + shared if c.kind != "checklist"]


def _evaluate_one(rebate: Rebate, profile: Profile, data: RuleData, parent: RebateResult | None) -> RebateResult:
    if rebate.status != "active":
        return RebateResult(rebate, Outcome.UNKNOWN_RULE)
    if parent is not None and parent.outcome is Outcome.NOT_ELIGIBLE:
        return RebateResult(rebate, Outcome.NOT_ELIGIBLE, failed=list(parent.failed))
    if parent is not None and parent.outcome is Outcome.UNKNOWN_RULE:
        return RebateResult(rebate, Outcome.UNKNOWN_RULE)

    res = RebateResult(rebate, Outcome.ELIGIBLE)
    for c in _conditions_for(rebate, data):
        value = _check(c, profile)
        if value is True:
            res.met.append(c)
        elif c.kind == "hard" and value is False:
            res.failed.append(c)
        else:  # hard unknown, or unlockable not (yet) true
            res.open.append(c)

    if res.failed:
        res.outcome = Outcome.NOT_ELIGIBLE
    elif res.open:
        res.outcome = Outcome.ELIGIBLE_IF
    elif parent is not None and parent.outcome is Outcome.ELIGIBLE_IF:
        res.outcome = Outcome.ELIGIBLE_IF
        res.open = list(parent.open)
    return res


def evaluate(profile: Profile, data: RuleData) -> dict[str, RebateResult]:
    """Evaluate every rebate. Parents are evaluated before their bonuses."""
    results: dict[str, RebateResult] = {}
    for r in data.rebates.values():
        if r.bonus_of is None:
            results[r.rebate_id] = _evaluate_one(r, profile, data, None)
    for r in data.rebates.values():
        if r.bonus_of is not None:
            results[r.rebate_id] = _evaluate_one(r, profile, data, results[r.bonus_of])
    return {rid: results[rid] for rid in data.rebates}


def amount_range(rebate: Rebate, tons: tuple[float, float] | None) -> tuple[int, int] | None:
    if rebate.amount_type == "flat":
        return (rebate.cap, rebate.cap)
    if rebate.amount_type == "per_ton" and tons is not None:
        lo, hi = (min(round(rebate.per_ton * t), rebate.cap) for t in tons)
        return (lo, hi)
    return None
