from engine.personas import load_personas
from engine.utilities import TownTable

MUNI_TOWN = load_personas()["persona_3"]["profile"]["town"]

def test_lookup_normalizes(): assert TownTable.load().lookup("  worcester, MA ").found
def test_lookup_municipal(): r = TownTable.load().lookup(MUNI_TOWN); assert r.electric_is_municipal is True
def test_lookup_missing(): r = TownTable.load().lookup("Springfeld"); assert r.found is False and r.electric_utility is None

# Beyond the plan
def test_lookup_suffixes_and_gas():
    t = TownTable.load()
    r = t.lookup("LOWELL   massachusetts")
    assert r.found and r.town == "Lowell" and r.gas_utilities == ["National Grid (Boston Gas)"]
    assert t.lookup("Lowell MA").found
def test_split_town_municipal_unknown():
    assert TownTable.load().lookup("Lakeville").electric_is_municipal is None
