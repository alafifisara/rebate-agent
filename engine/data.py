"""Load the rule tables under data/rules into typed objects, and check they hang together."""
import csv
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml

from config import DATA_DIR
from engine.profile import DERIVED_FIELDS, FIELD_SPECS


class DataError(ValueError):
    pass


@dataclass(frozen=True)
class Rebate:
    rebate_id: str
    name: str
    tier: str            # standard | enhanced | basic
    scope: str           # whole | partial | any
    amount_type: str     # per_ton | flat | unknown
    per_ton: int | None
    cap: int | None
    bonus_of: str | None
    form_name: str
    form_url: str
    status: str          # active | unknown
    source: str
    retrieved: str


@dataclass(frozen=True)
class Condition:
    condition_id: str
    rebate_id: str       # "*" = every active non-bonus rebate
    field: str | None
    op: str | None       # is_true | is_false | eq | in
    value: str | None
    kind: str            # hard | unlockable | checklist
    text: str
    action: str | None
    source: str


@dataclass(frozen=True)
class Program:
    program_year: int
    install_start: date
    install_end: date
    submit_by: date
    income_tier_to_rebate_tier: dict[str, str]
    btu_per_sqft_low: float
    btu_per_sqft_high: float
    source: str


@dataclass(frozen=True)
class IncomeLimit:
    household_size: int
    tier: str
    max_income: int
    source: str
    retrieved: str


@dataclass(frozen=True)
class RuleData:
    rebates: dict[str, Rebate]
    conditions: list[Condition]
    program: Program
    income_limits: list[IncomeLimit]


_INT_COLUMNS = {"per_ton", "cap", "household_size", "max_income"}
_OPS = {"is_true", "is_false", "eq", "in"}
_KINDS = {"hard", "unlockable", "checklist"}


def _rows(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        out = []
        for row in csv.DictReader(f):
            clean = {}
            for k, v in row.items():
                v = v.strip() if v is not None else ""
                if v == "":
                    clean[k] = None
                elif k in _INT_COLUMNS:
                    clean[k] = int(v)
                else:
                    clean[k] = v
            out.append(clean)
        return out


def _to_date(v) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v))


def load_rule_data(rules_dir: Path = DATA_DIR / "rules") -> RuleData:
    rules_dir = Path(rules_dir)
    rebates = {r["rebate_id"]: Rebate(**r) for r in _rows(rules_dir / "rebates.csv")}
    conditions = [Condition(**r) for r in _rows(rules_dir / "conditions.csv")]
    limits = [IncomeLimit(**r) for r in _rows(rules_dir / "income_limits.csv")]
    with open(rules_dir / "program.yaml", encoding="utf-8") as f:
        y = yaml.safe_load(f)
    program = Program(
        program_year=int(y["program_year"]),
        install_start=_to_date(y["install_start"]),
        install_end=_to_date(y["install_end"]),
        submit_by=_to_date(y["submit_by"]),
        income_tier_to_rebate_tier=dict(y.get("income_tier_to_rebate_tier") or {}),
        btu_per_sqft_low=float(y["btu_per_sqft_low"]),
        btu_per_sqft_high=float(y["btu_per_sqft_high"]),
        source=str(y["source"]),
    )
    _validate(rebates, conditions)
    return RuleData(rebates=rebates, conditions=conditions, program=program, income_limits=limits)


def _validate(rebates: dict[str, Rebate], conditions: list[Condition]) -> None:
    known_fields = set(FIELD_SPECS) | DERIVED_FIELDS
    for r in rebates.values():
        if r.bonus_of is not None and r.bonus_of not in rebates:
            raise DataError(f"{r.rebate_id}: bonus_of points at missing rebate {r.bonus_of}")
        if r.status == "active":
            if r.amount_type == "per_ton" and (r.per_ton is None or r.cap is None):
                raise DataError(f"{r.rebate_id}: active per_ton rebate needs per_ton and cap")
            if r.amount_type == "flat" and r.cap is None:
                raise DataError(f"{r.rebate_id}: active flat rebate needs cap")
    for c in conditions:
        if c.rebate_id != "*" and c.rebate_id not in rebates:
            raise DataError(f"{c.condition_id}: unknown rebate {c.rebate_id}")
        if c.kind not in _KINDS:
            raise DataError(f"{c.condition_id}: unknown kind {c.kind}")
        if c.kind == "checklist":
            continue
        if c.field not in known_fields:
            raise DataError(f"{c.condition_id}: unknown field {c.field}")
        if c.op not in _OPS:
            raise DataError(f"{c.condition_id}: unknown op {c.op}")
