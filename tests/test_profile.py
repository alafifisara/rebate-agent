from engine.profile import Profile, apply_updates, derived

def upd(p, **kw):
    p2, errs = apply_updates(p, [{"field": k, "value": v} for k, v in kw.items()])
    assert errs == []
    return p2

def test_parses_types():
    p = upd(Profile(), heating_fuel="Oil", year_built="1960", system_tons="2.5", is_account_holder="yes")
    assert (p.heating_fuel, p.year_built, p.system_tons, p.is_account_holder) == ("oil", 1960, 2.5, True)

def test_enum_normalizes_spaces():
    assert upd(Profile(), heating_fuel="Electric Resistance").heating_fuel == "electric_resistance"

def test_apply_updates_overwrites():
    p = upd(upd(Profile(), heating_fuel="oil"), heating_fuel="propane")
    assert p.heating_fuel == "propane"

def test_unknown_clears():
    assert upd(upd(Profile(), year_built="1960"), year_built="unknown").year_built is None

def test_apply_updates_reports_bad_values():
    p, errs = apply_updates(Profile(), [
        {"field": "heating_fuel", "value": "wood"},
        {"field": "year_built", "value": "1960s"},
        {"field": "shoe_size", "value": "9"},
        {"field": "town", "value": "Worcester"},
    ])
    assert p.town == "Worcester" and p.heating_fuel is None and p.year_built is None
    assert len(errs) == 3 and any("heating_fuel" in e and "oil" in e for e in errs)

def test_sponsor_ok():
    assert derived(Profile(heating_fuel="oil", electric_utility="National Grid"))["sponsor_ok"] is True
    assert derived(Profile(heating_fuel="oil", electric_utility="Concord Municipal Light Plant", electric_is_municipal=True))["sponsor_ok"] is False
    assert derived(Profile(heating_fuel="natural_gas", electric_is_municipal=True, gas_utility="Eversource"))["sponsor_ok"] is True
    assert derived(Profile(heating_fuel="natural_gas"))["sponsor_ok"] is None
    assert derived(Profile())["sponsor_ok"] is None

def test_weatherized():
    assert derived(Profile(year_built=2005))["weatherized"] is True
    assert derived(Profile(year_built=1960, weatherization_status="hea_under_1000"))["weatherized"] is True
    assert derived(Profile(year_built=1960, weatherization_status="no_hea"))["weatherized"] is False
    assert derived(Profile(year_built=1960))["weatherized"] is None

def test_account_ok():
    assert derived(Profile(occupancy="landlord", is_account_holder=False))["account_ok"] is True
    assert derived(Profile(occupancy="owner_occupied", is_account_holder=False))["account_ok"] is False
    assert derived(Profile(is_account_holder=True))["account_ok"] is True

def test_displaces():
    assert derived(Profile(heating_fuel="none_or_other"))["displaces_eligible_heat"] is False
    assert derived(Profile(heating_fuel="propane"))["displaces_eligible_heat"] is True
