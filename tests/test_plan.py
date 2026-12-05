import json
from datetime import date
from engine.data import load_rule_data
from engine.plan import build_plan, plan_summary
from engine.profile import Profile, apply_updates
from tests.helpers import full

data = load_rule_data()
D = date(2026, 12, 7)

def all_lines(plan):
    return plan.qualified + plan.eligible_if + plan.not_eligible

def test_empty_profile_asks_town(): assert build_plan(Profile(), data, D).next_question.field == "town"
def test_gas_question_skipped_for_oil():
    p = Profile(town="Worcester", electric_utility="National Grid", heating_fuel="oil")
    assert build_plan(p, data, D).next_question.field == "occupancy"
def test_unsure_shows_both_scopes():
    ids = {l.rebate_id for l in all_lines(build_plan(full(project_scope="unsure"), data, D))}
    assert {"whole_home", "partial_home"} <= ids
def test_whole_scope_hides_partial():
    assert "partial_home" not in {l.rebate_id for l in all_lines(build_plan(full(project_scope="whole"), data, D))}
def test_plan_recomputes_after_correction():
    p = full(project_scope="whole", electric_utility="Concord Municipal Light Plant", electric_is_municipal=True)
    assert build_plan(p, data, D).qualified == []
    p2, _ = apply_updates(p, [{"field": "heating_fuel", "value": "natural_gas"}, {"field": "gas_utility", "value": "Eversource"}])
    assert build_plan(p2, data, D).qualified[0].rebate_id == "whole_home"
def test_declined_income_stops_asking():
    plan = build_plan(full(income_tier="declined", system_tons=None, square_footage=None), data, D)
    assert plan.next_question.field != "income_tier"
    assert any("enhanced" in u for u in plan.unconfirmed)
def test_closed_program_warning():
    assert any("closed" in w for w in build_plan(full(), data, date(2027, 1, 5)).warnings)
def test_heat_loan_before_install():
    titles = [s.title for s in build_plan(full(), data, D).next_steps]
    assert titles.index(next(t for t in titles if "HEAT Loan" in t)) < titles.index(next(t for t in titles if t.startswith("Install by")))
def test_summary_is_json(): json.dumps(plan_summary(build_plan(full(), data, D)))

# Beyond the plan
def test_amount_not_above_install_cost():
    line = build_plan(full(project_scope="whole", quoted_install_cost=6000), data, D).qualified[0]
    assert line.rebate_id == "whole_home" and line.amount == (6000, 6000)
def test_income_question_gives_thresholds():
    nq = build_plan(full(income_tier=None), data, D).next_question
    assert nq.field == "income_tier" and "$86,561" in nq.hint and "$115,415" in nq.hint
def test_moderate_income_gas_home_keeps_standard():
    p = full(heating_fuel="natural_gas", gas_utility="National Grid", income_tier="moderate", project_scope="whole")
    plan = build_plan(p, data, D)
    assert plan.qualified[0].rebate_id == "whole_home"
    assert "enhanced_whole" in {l.rebate_id for l in plan.not_eligible}
def test_low_income_points_to_income_eligible_program():
    assert any("Income Eligible" in u for u in build_plan(full(income_tier="low"), data, D).unconfirmed)

# Final review fixes
def test_declined_income_does_not_ask_household_size():
    plan = build_plan(full(income_tier="declined", household_size=None), load_rule_data(), D)
    assert plan.next_question is None or plan.next_question.field not in ("household_size", "income_tier")

def test_about_you_shows_plain_wording():
    chips = dict(build_plan(full(occupancy="owner_occupied", weatherization_status="hea_under_1000",
                                 project_scope="whole", heating_fuel="electric_resistance"), data, D).profile_chips)
    assert chips["You are the"] == "Owner who lives there"
    assert chips["Current heating fuel"] == "Electric baseboard"
    assert chips["Project scope"].startswith("Whole-home")
    assert "_" not in "".join(chips.values())
def test_deadline_warning_counts_days():
    assert any(w.startswith("Only 24 days left until the December 31") for w in build_plan(full(), data, D).warnings)
    assert any(w.startswith("Only 1 day left") for w in build_plan(full(), data, date(2026, 12, 30)).warnings)
def test_about_you_merges_fuel_use_and_adds_commas():
    chips = dict(build_plan(full(square_footage=2000, annual_use_amount=800, annual_use_unit="gallons"), data, D).profile_chips)
    assert chips["Square footage"] == "2,000"
    assert chips["Yearly fuel use"] == "800 gallons" and "Fuel use unit" not in chips
