from pathlib import Path
import pytest
from engine.data import load_rule_data
from engine.rules import Outcome, amount_range, evaluate
from tests.helpers import full

FIXTURES = Path(__file__).parent / "fixtures"
data = load_rule_data()

def test_all_met_is_eligible(): assert evaluate(full(), data)["whole_home"].outcome is Outcome.ELIGIBLE
def test_municipal_oil_not_eligible():
    r = evaluate(full(electric_utility="Concord Municipal Light Plant", electric_is_municipal=True), data)["whole_home"]
    assert r.outcome is Outcome.NOT_ELIGIBLE and [c.condition_id for c in r.failed] == ["c_sponsor"]
def test_municipal_with_sponsor_gas_ok():
    p = full(heating_fuel="natural_gas", electric_is_municipal=True, electric_utility="Concord Municipal Light Plant", gas_utility="Eversource")
    assert evaluate(p, data)["partial_home"].outcome is Outcome.ELIGIBLE
def test_unknown_year_is_eligible_if():
    r = evaluate(full(year_built=None, weatherization_status=None), data)["whole_home"]
    assert r.outcome is Outcome.ELIGIBLE_IF and r.open[0].condition_id == "c_weatherized"
def test_bonus_follows_parent():
    res = evaluate(full(manual_j_sized=False), data)
    assert res["partial_sizing_bonus"].outcome is Outcome.ELIGIBLE_IF
    res = evaluate(full(heating_fuel="none_or_other"), data)
    assert res["partial_sizing_bonus"].outcome is Outcome.NOT_ELIGIBLE
def test_unknown_rule():
    if data.rebates["basic_hp"].status == "active": pytest.skip("basic terms were sourced in Task 3")
    assert evaluate(full(), data)["basic_hp"].outcome is Outcome.UNKNOWN_RULE
def test_unknown_rule_fixture():
    d = load_rule_data(FIXTURES / "enhanced_rules")
    assert evaluate(full(), d)["enhanced_partial"].outcome is Outcome.UNKNOWN_RULE
def test_amount_cap():
    assert amount_range(data.rebates["partial_home"], (2, 2)) == (2250, 2250)
    assert amount_range(data.rebates["partial_home"], (10, 10)) == (8500, 8500)
    assert amount_range(data.rebates["whole_home"], (3.33, 5.0)) == (8500, 8500)
    assert amount_range(data.rebates["whole_home"], None) is None
def test_enhanced_fixture_active():
    d = load_rule_data(FIXTURES / "enhanced_rules")
    # The enhanced tier requires every HEA-recommended weatherization upgrade done (enhanced form p.2).
    assert evaluate(full(weatherization_status="recs_completed_since_2013"), d)["enhanced_whole"].outcome is Outcome.ELIGIBLE
    assert amount_range(d.rebates["enhanced_whole"], (2, 4)) == (8000, 12000)

# Beyond the plan: the rules Task 3 added.
def test_basic_not_blocked_by_displacement():
    assert evaluate(full(heating_fuel="none_or_other"), data)["basic_hp"].outcome is Outcome.ELIGIBLE
def test_enhanced_excludes_gas():
    p = full(heating_fuel="natural_gas", gas_utility="National Grid", weatherization_status="recs_completed_since_2013")
    r = evaluate(p, data)["enhanced_whole"]
    assert r.outcome is Outcome.NOT_ELIGIBLE and [c.condition_id for c in r.failed] == ["c_enh_fuel"]
def test_enhanced_needs_all_weatherization():
    r = evaluate(full(weatherization_status="hea_under_1000"), data)["enhanced_whole"]
    assert r.outcome is Outcome.ELIGIBLE_IF and [c.condition_id for c in r.open] == ["c_enh_wx"]
    assert amount_range(data.rebates["enhanced_whole"], None) == (16000, 16000)

# Final review fixes
def test_enhanced_whole_requires_1_to_4_units():
    res = evaluate(full(income_tier="moderate", home_type="5_plus_unit", project_scope="whole"), load_rule_data())
    assert res["enhanced_whole"].outcome is Outcome.NOT_ELIGIBLE
