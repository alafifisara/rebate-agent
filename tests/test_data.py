from datetime import date
from engine.data import load_rule_data

def test_standard_rebates_from_form():
    d = load_rule_data()
    w, p = d.rebates["whole_home"], d.rebates["partial_home"]
    assert (w.per_ton, w.cap, w.scope, w.status) == (2650, 8500, "whole", "active")
    assert (p.per_ton, p.cap, p.scope) == (1125, 8500, "partial")
    for b in ("partial_weatherization_bonus", "partial_sizing_bonus"):
        assert d.rebates[b].amount_type == "flat" and d.rebates[b].cap == 500 and d.rebates[b].bonus_of == "partial_home"

def test_program_dates():
    pr = load_rule_data().program
    assert (pr.install_start, pr.install_end, pr.submit_by) == (date(2026,1,1), date(2026,12,31), date(2027,2,28))

def test_every_row_sourced():
    d = load_rule_data()
    assert all(r.source for r in d.rebates.values())
    assert all(c.source and c.text for c in d.conditions)

def test_municipal_rule_cites_footnote():
    c = next(c for c in load_rule_data().conditions if c.condition_id == "c_sponsor")
    assert c.kind == "hard" and "p.2" in c.source

def test_bad_condition_raises(tmp_path):
    import shutil, pytest
    from config import DATA_DIR
    from engine.data import DataError
    shutil.copytree(DATA_DIR / "rules", tmp_path / "rules")
    with open(tmp_path / "rules/conditions.csv", "a") as f:
        f.write("c_bad,whole_home,shoe_size,is_true,,hard,text,,src\n")
    with pytest.raises(DataError, match="shoe_size"):
        load_rule_data(tmp_path / "rules")

import csv, yaml
from config import DATA_DIR

def test_enhanced_is_complete_or_unknown():
    d = load_rule_data()
    for rid in ("enhanced_whole", "enhanced_partial"):
        r = d.rebates[rid]
        if r.status == "active":
            # The enhanced form gives a flat amount per home, so per_ton is only required for per-ton rebates.
            assert r.cap and (r.amount_type == "flat" or r.per_ton) and "MassSave" in (r.source + r.form_url)
            assert {l.household_size for l in d.income_limits} >= {1, 2, 3, 4}

def test_demo_towns_present():
    towns = {row["town"].lower(): row for row in csv.DictReader(open(DATA_DIR / "utilities/towns.csv"))}
    assert {"worcester", "lowell"} <= towns.keys()
    assert any(r["electric_is_municipal"].lower() == "true" for r in towns.values())

def test_manifest_files_exist():
    m = yaml.safe_load(open(DATA_DIR / "docs/manifest.yaml"))
    assert {e["doc_id"] for e in m} >= {"rebate_form"}
    assert all((DATA_DIR / "docs" / e["file"]).exists() and e["url"] and e["retrieved"] for e in m)

def test_assumptions_sourced():
    a = yaml.safe_load(open(DATA_DIR / "assumptions.yaml"))
    assert all(f["price_source"] and f["price_date"] for f in a["fuels"].values())
