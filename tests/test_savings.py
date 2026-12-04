from datetime import date
from pathlib import Path
from engine.data import load_rule_data
from engine.personas import persona_profile
from engine.plan import build_plan
from engine.profile import Profile
from engine.savings import Assumptions, estimate_savings

A = Assumptions.load(Path(__file__).parent / "fixtures/assumptions_fixture.yaml")

def test_oil_savings():
    s = estimate_savings(Profile(heating_fuel="oil", annual_use_amount=800, annual_use_unit="gallons"), A, None)
    assert round(s.heat_pump_kwh, 2) == 9278.18 and round(s.annual_savings, 2) == 416.55 and s.payback_years is None
def test_unit_mismatch_returns_none():
    assert estimate_savings(Profile(heating_fuel="natural_gas", annual_use_amount=800, annual_use_unit="gallons"), A, None) is None
def test_payback_with_quote():
    s = estimate_savings(Profile(heating_fuel="oil", annual_use_amount=800, annual_use_unit="gallons", quoted_install_cost=20000), A, 8500)
    assert s.net_cost == 11500 and round(s.payback_years, 1) == 27.6

# Beyond the plan
def test_hot_water_share_removed():
    s = estimate_savings(Profile(heating_fuel="oil", annual_use_amount=800, annual_use_unit="gallons", annual_use_includes_hot_water=True), A, None)
    assert round(s.heat_pump_kwh, 2) == round(9278.18 * 0.85, 2)
def test_build_plan_wires_savings():
    real = Assumptions.load()
    plan = build_plan(persona_profile("persona_1"), load_rule_data(), date(2026, 12, 7),
                      savings_fn=lambda p, high: estimate_savings(p, real, high))
    assert plan.savings is not None and plan.savings.heat_pump_kwh > 0 and plan.savings.notes
