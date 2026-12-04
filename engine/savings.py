"""Rough yearly savings and payback from switching to a heat pump. Labeled as a rough estimate everywhere."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from config import DATA_DIR
from engine.profile import Profile

BTU_PER_KWH = 3412


@dataclass
class Assumptions:
    fuels: dict[str, dict]
    seasonal_cop: float
    cop_source: str
    electricity_price: float
    electricity_source: str
    hot_water_share: float
    hot_water_source: str

    @classmethod
    def load(cls, path: Path = DATA_DIR / "assumptions.yaml") -> "Assumptions":
        with open(path, encoding="utf-8") as f:
            y = yaml.safe_load(f)
        return cls(
            fuels=y["fuels"],
            seasonal_cop=float(y["heat_pump"]["seasonal_cop"]),
            cop_source=str(y["heat_pump"]["source"]),
            electricity_price=float(y["electricity"]["price_per_kwh"]),
            electricity_source=str(y["electricity"]["source"]),
            hot_water_share=float(y["hot_water_share"]),
            hot_water_source=str(y.get("hot_water_share_source", "")),
        )


@dataclass
class SavingsEstimate:
    current_cost: float
    heat_pump_kwh: float
    heat_pump_cost: float
    annual_savings: float
    net_cost: float | None
    payback_years: float | None
    notes: list[str] = field(default_factory=list)


def estimate_savings(profile: Profile, assumptions: Assumptions, rebate_high: int | None) -> SavingsEstimate | None:
    fuel = assumptions.fuels.get(profile.heating_fuel or "")
    amount, unit = profile.annual_use_amount, profile.annual_use_unit
    if fuel is None or amount is None or unit is None or unit != fuel["unit"]:
        return None

    space_share = 1 - assumptions.hot_water_share if profile.annual_use_includes_hot_water else 1
    space_amount = amount * space_share
    delivered_btu = space_amount * fuel["btu_per_unit"] * fuel["efficiency"]
    hp_kwh = delivered_btu / (BTU_PER_KWH * assumptions.seasonal_cop)
    current_cost = space_amount * fuel["price"]
    hp_cost = hp_kwh * assumptions.electricity_price
    savings = current_cost - hp_cost

    net_cost = payback = None
    if profile.quoted_install_cost is not None and savings > 0:
        net_cost = profile.quoted_install_cost - (rebate_high or 0)
        payback = net_cost / savings

    notes = [
        "Rough estimate for space heating only.",
        f"{profile.heating_fuel.replace('_', ' ')} at ${fuel['price']:,.2f} per {unit.rstrip('s')} "
        f"({fuel['price_source']}), {fuel['efficiency']:.0%} efficient.",
        f"Heat pump seasonal COP {assumptions.seasonal_cop} ({assumptions.cop_source}).",
        f"Electricity ${assumptions.electricity_price:.4f}/kWh ({assumptions.electricity_source}).",
    ]
    if profile.annual_use_includes_hot_water:
        notes.append(f"{assumptions.hot_water_share:.0%} of fuel assumed to heat water ({assumptions.hot_water_source}).")
    return SavingsEstimate(current_cost, hp_kwh, hp_cost, savings, net_cost, payback, notes)
