# Massachusetts Rebate Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Streamlit web app where a Claude-powered agent interviews a Massachusetts homeowner, landlord or renter and builds a live, sourced Mass Save heat-pump rebate plan in a side panel.

**Architecture:** The LLM only collects facts (via an `update_profile` tool) and explains. A deterministic Python engine turns the profile into the plan (`build_plan(profile, data, today)`), and that plan is the only source of eligibility verdicts and dollar amounts. Rules live in CSV/YAML with source pages. Fine-print questions go to BM25 search over the Mass Save documents.

**Tech Stack:** Python 3.13, `anthropic` SDK (Messages API, manual tool loop, streaming), Streamlit, `rank_bm25`, `pypdf`, PyYAML, pytest.

**Spec:** `docs/superpowers/specs/2026-12-04-rebate-agent-design.md`. Read it before starting any task.

## Global Constraints

- All paths are relative to the project root `rebate-agent/rebate-agent/`. Use a venv at `.venv`. Run tests with `.venv/bin/pytest`.
- Dependencies (`requirements.txt`): `anthropic`, `streamlit`, `rank_bm25`, `pypdf`, `pyyaml`, `pytest`. Nothing else.
- Model `claude-opus-5-5`. Omit `thinking` (it runs adaptive). `output_config={"effort": "medium"}`. `max_tokens=16000`. `betas=["server-side-fallback-2026-07-01"]`, `fallbacks="default"`. Top-level `cache_control={"type": "ephemeral"}`. `tool_choice` stays `auto` (forced tool choice returns a 400 on this model).
- **Every dollar amount and eligibility verdict comes from the engine.** The system prompt forbids the LLM from stating any other number.
- App name constant `APP_NAME = "RebateRoute"` (in `config.py`). The header must show `Not affiliated with Mass Save · 2026 program terms`.
- Program year 2026: install window 2026-01-01 to 2026-12-31; submit by 2027-02-28 (form p.2, p.4).
- **Never invent a value.** If a source can't be found, the rebate gets `status=unknown` (engine outcome `UNKNOWN_RULE`). Every data row carries `source` and `retrieved`.
- Electric sponsors: `{"Cape Light Compact", "Eversource", "National Grid", "Unitil"}`. Gas sponsors: `{"Berkshire Gas", "Eversource", "Liberty", "National Grid", "Unitil"}` (form p.3, p.4).
- The agent never asks for an exact income, account numbers or a full street address.
- Form page citations: p.2 = how it works, eligibility check and footnotes 1–5 (weatherization, municipal rule); p.3 = rebate amounts and bonuses; p.4 = terms (tenant-permission payee, geography, dates). Page 1 has no extractable text.
- The project folder is a clone of `alafifisara/rebate-agent` (`origin`). Commit locally at each commit step and never push unless the user asks. Teammates share this repo, so `git pull` before starting a session.

## Review Focus

1. **The user corrects an earlier answer** ("actually it's propane"): the field is overwritten and the plan recomputes. Pinned in Task 1 (`test_apply_updates_overwrites`) and Task 5 (`test_plan_recomputes_after_correction`).
2. **The model sends a malformed value** ("Oil heat", "about 3", "1960s"): valid updates still apply, invalid ones return readable errors to the model, nothing crashes. Pinned in Task 1 (`test_apply_updates_reports_bad_values`) and Task 9 (`test_dispatch_update_profile_error_is_flagged`).
3. **A town typed with odd case or a suffix, or a town missing from the table:** normalized lookup, otherwise `found=False` so the agent asks who sends the electric bill. Pinned in Task 6.
4. **The user declines to give income, or household size is unknown:** the agent stops asking, the standard rebates show, and the enhanced tier is listed under *Couldn't confirm*. Pinned in Task 5 (`test_declined_income_stops_asking`).
5. **The API fails mid-turn, or the page reruns:** chat history rolls back to its state before the turn, with no orphan `tool_use`. Pinned in Task 9 (`test_run_turn_rolls_back_on_api_error`).

## File Structure

```
config.py                    # APP_NAME, MODEL, EFFORT, paths
engine/profile.py            # Profile dataclass, FIELD_SPECS, apply_updates, derived, get_value
engine/data.py               # load_rule_data -> RuleData (rebates, conditions, program, income limits)
engine/rules.py              # Outcome, RebateResult, evaluate, amount_range
engine/plan.py               # RebatePlan & parts, build_plan, next_question, plan_summary, estimate_tons
engine/utilities.py          # TownTable, lookup_utility
engine/savings.py            # Assumptions, SavingsEstimate, estimate_savings
engine/personas.py           # load_personas, persona_profile (used by tests and the app's demo buttons)
rag/ingest.py                # ingest(manifest) -> chunks.json
rag/search.py                # Corpus, Hit, search
agent/prompts.py             # SYSTEM_PROMPT
agent/tools.py               # TOOLS schemas, AgentState, dispatch
agent/loop.py                # run_turn
agent/cli.py                 # headless persona runner (live API)
ui/render.py                 # render_plan (Streamlit), plan_to_markdown
app.py                       # Streamlit entry point
data/rules/{program.yaml, rebates.csv, conditions.csv, income_limits.csv}
data/utilities/towns.csv
data/assumptions.yaml
data/docs/{manifest.yaml, *.pdf, *.txt, chunks.json, MISSING.md}
data/demo/personas.yaml
tests/fixtures/{assumptions_fixture.yaml, enhanced_rules/}
tests/helpers.py             # full() eligible-profile builder
tests/test_*.py
```

---

### Task 1: Scaffolding, Profile, validation and derived fields

**Files:**
- Create: `requirements.txt`, `pytest.ini` (`[pytest]\npythonpath = .\nmarkers = live: calls the real API`), `config.py`, `engine/__init__.py`, `engine/profile.py`
- Test: `tests/test_profile.py`

**Interfaces:**
- Produces:
  - `Profile`: a frozen dataclass, every field defaulting to `None`:
    - Location and utilities: `town: str`, `electric_utility: str`, `electric_is_municipal: bool`, `gas_utility: str`
    - Fuel and home: `heating_fuel` ∈ `FUELS`, `home_type` ∈ `("single_family","2_4_unit","5_plus_unit")`, `units_served: int` (1–4)
    - Occupancy: `occupancy` ∈ `("owner_occupied","landlord","renter")`, `is_account_holder: bool`
    - Weatherization: `year_built: int`, `weatherization_status` ∈ `("hea_under_1000","recs_completed_since_2013","no_hea","hea_work_not_done")`, `weatherized_via_mass_save: bool`
    - Project: `project_scope` ∈ `("whole","partial","unsure")`, `system_tons: float`, `square_footage: int`, `manual_j_sized: bool`
    - Income: `household_size: int`, `income_tier` ∈ `("standard","moderate","low","declined")`
    - Usage and cost: `annual_use_amount: float`, `annual_use_unit` ∈ `("gallons","therms","kwh")`, `annual_use_includes_hot_water: bool`, `quoted_install_cost: int`
    - Eligibility basics: `occupied_full_time_winter: bool`, `new_construction_or_major_reno: bool`
  - `FUELS = ("oil","propane","electric_resistance","natural_gas","none_or_other")`
  - `ELECTRIC_SPONSORS`, `GAS_SPONSORS` (frozensets, values from Global Constraints)
  - `apply_updates(profile: Profile, updates: list[dict[str, str]]) -> tuple[Profile, list[str]]`. Each update is `{"field": name, "value": str}`. Returns a new profile plus error strings. Valid updates apply even when others fail. `"unknown"` or `""` clears a field to `None`.
  - `derived(profile: Profile) -> dict[str, bool | None]` with keys `displaces_eligible_heat`, `sponsor_ok`, `account_ok`, `weatherized`
  - `get_value(profile: Profile, field: str) -> object`: a profile attribute or a derived key
  - `DERIVED_FIELDS: frozenset[str]`; `FIELD_LABELS: dict[str, str]` (plain-English labels for the panel)

- [ ] **Step 1: Create venv and install deps**

Run: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
Expected: installs without error.

- [ ] **Step 2: Write failing tests** in `tests/test_profile.py`

```python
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
```

- [ ] **Step 3: Run tests, expect failure**

Run: `.venv/bin/pytest tests/test_profile.py -v`
Expected: FAIL (`ModuleNotFoundError: engine.profile`).

- [ ] **Step 4: Implement `engine/profile.py` and `config.py`**

Field parsing:
- Drive it from one `FIELD_SPECS: dict[str, tuple[type, tuple|None]]` table.
- Enums: lowercase, then spaces and hyphens become `_`.
- Bools accept `true/false/yes/no/y/n`.

Derived fields (each one is `None` when its inputs are unknown):
- `sponsor_ok` uses the gas utility when the fuel is `natural_gas`, otherwise the electric utility. It is `False` when the utility is municipal or not in the sponsor set.
- `weatherized` is `True` if built in 2000 or later, or the status is `hea_under_1000` or `recs_completed_since_2013`. It is `False` if built before 2000 and the status is `no_hea` or `hea_work_not_done`.
- `account_ok` is `True` if the user holds the account, or if they're a landlord and the tenant holds it. It is `False` if they don't hold the account and aren't a landlord.

`config.py` holds `APP_NAME = "RebateRoute"`, `MODEL = "claude-opus-5-5"`, `EFFORT = "medium"`, `ROOT = Path(__file__).parent`, and `DATA_DIR = ROOT / "data"`.

- [ ] **Step 5: Run tests, expect pass**

Run: `.venv/bin/pytest tests/test_profile.py -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add requirements.txt pytest.ini config.py engine tests/test_profile.py
git commit -m "feat: home profile with validation and derived eligibility fields"
```

---

### Task 2: Standard-rebate rules data from the form, plus loader

**Files:**
- Create: `data/rules/program.yaml`, `data/rules/rebates.csv`, `data/rules/conditions.csv`, `data/rules/income_limits.csv` (header only for now), `engine/data.py`
- Copy: `heat-pump-rebate-form.pdf` → `data/docs/heat-pump-rebate-form.pdf`. Keep `rebate_rules.csv` at the root untouched for the team.
- Test: `tests/test_data.py`

**Interfaces:**
- Consumes: `Profile` fields and `DERIVED_FIELDS` (Task 1)
- Produces:
  - `Rebate`: dataclass with `rebate_id`, `name`, `tier` (`standard|enhanced|basic`), `scope` (`whole|partial|any`), `amount_type` (`per_ton|flat|unknown`), `per_ton: int|None`, `cap: int|None`, `bonus_of: str|None`, `form_name`, `form_url`, `status` (`active|unknown`), `source`, `retrieved`
  - `Condition`: dataclass with `condition_id`, `rebate_id` (`*` = every active non-bonus rebate), `field`, `op` (`is_true|is_false|eq|in`), `value`, `kind` (`hard|unlockable|checklist`), `text`, `action`, `source`
  - `Program`: dataclass with `program_year: int`, `install_start: date`, `install_end: date`, `submit_by: date`, `income_tier_to_rebate_tier: dict[str,str]`, `btu_per_sqft_low: float`, `btu_per_sqft_high: float`, `source: str`
  - `IncomeLimit`: dataclass with `household_size: int`, `tier: str`, `max_income: int`, `source`, `retrieved`
  - `RuleData`: dataclass with `rebates: dict[str, Rebate]`, `conditions: list[Condition]`, `program: Program`, `income_limits: list[IncomeLimit]`
  - `load_rule_data(rules_dir: Path = DATA_DIR / "rules") -> RuleData`. It raises `DataError` when a condition references an unknown rebate or field, a bonus points at a missing parent, or an active per_ton/flat rebate has no amount.

- [ ] **Step 1: Write failing tests** in `tests/test_data.py`

```python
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
```

- [ ] **Step 2: Run, expect failure**

Run: `.venv/bin/pytest tests/test_data.py -v`
Expected: FAIL (`ModuleNotFoundError: engine.data`).

- [ ] **Step 3: Write the data files**

`program.yaml`:
- `program_year: 2026`, `install_start: 2026-01-01`, `install_end: 2026-12-31`, `submit_by: 2027-02-28`
- `income_tier_to_rebate_tier: {standard: standard, declined: standard}`. Task 3 adds `moderate`/`low` once sourced.
- `btu_per_sqft_low: 20`, `btu_per_sqft_high: 30`, with the comment `rough rule of thumb, shown as estimate`
- `source: "form p.2, p.4"`

`rebates.csv` rows (`retrieved` = 2026-12-04 for form rows):

| rebate_id | tier | scope | amount_type | per_ton | cap | bonus_of | status | source |
|---|---|---|---|---|---|---|---|---|
| whole_home | standard | whole | per_ton | 2650 | 8500 | | active | form p.3 |
| partial_home | standard | partial | per_ton | 1125 | 8500 | | active | form p.3 |
| partial_weatherization_bonus | standard | partial | flat | 500 | 500 | partial_home | active | form p.3 |
| partial_sizing_bonus | standard | partial | flat | 500 | 500 | partial_home | active | form p.3 |
| basic_hp | basic | any | unknown | | | | unknown | form p.2 footnote 5 (MassSave.com/BasicHPRebate) |
| enhanced_whole | enhanced | whole | unknown | | | | unknown | form p.2 footnote 1 (MassSave.com/EnhancedHPRebate) |
| enhanced_partial | enhanced | partial | unknown | | | | unknown | form p.2 footnote 1 |

Form name and URL for the standard rows: "Residential Air Source Heat Pump Rebate Form", `MassSave.com/Savings`.

`conditions.csv` rows (field, op, kind, then text / action / source):
- `c_displaces`: `*`, `displaces_eligible_heat`, `is_true`, hard. "You're replacing oil, propane, electric resistance or natural gas heat." Source: form p.2 footnote 2
- `c_sponsor`: `*`, `sponsor_ok`, `is_true`, hard. "Your utility for your heating fuel is a Mass Save sponsor (municipal electric customers qualify only if they heat with gas from a sponsor)." Source: form p.2 footnote 2; p.4
- `c_account`: `*`, `account_ok`, `is_true`, hard. "You hold the utility account, or you're the landlord and your tenant does." Source: form p.4
- `c_winter`: `*`, `occupied_full_time_winter`, `is_true`, hard. "The home is lived in full-time during the winter heating season." Source: form p.4
- `c_newcon`: `*`, `new_construction_or_major_reno`, `is_false`, hard. "It's an existing home, not new construction or a major renovation." Source: form p.4
- `c_weatherized`: `whole_home`, `weatherized`, `is_true`, unlockable. Text: "Your home counts as weatherized (built 2000 or later, an energy assessment found under $1,000 of work, or past recommendations are done)." Action: "Book a free Home Energy Assessment at MassSave.com/HEA and complete the recommended weatherization." Source: form p.2 footnote 3
- `c_wx_bonus`: `partial_weatherization_bonus`, `weatherized_via_mass_save`, `is_true`, unlockable. Text: "Weatherized through Mass Save." Action: "Weatherize through Mass Save before the install or up to 6 months after." Source: form p.3
- `c_sizing_bonus`: `partial_sizing_bonus`, `manual_j_sized`, `is_true`, unlockable. Text: "System sized to 90–120% of your heating load (Manual J)." Action: "Ask your installer for a Manual J load calculation and sizing to 90–120%." Source: form p.3
- Checklist rows (`field`/`op` empty), each `*` unless noted:
  - `k_qpl`: equipment on the Heat Pump Qualified Product List (MassSave.com/HPQPL). Source: p.4
  - `k_hpin`: use an installer in the Mass Save Heat Pump Installer Network (MassSave.com/FindAHeatPumpInstaller). Source: p.2
  - `k_nocombine`: can't combine with other utility offers for the same equipment; the HEAT Loan is OK. Source: p.4
  - `k_cost`: the rebate can't exceed your total install cost. Source: p.2
  - `k_verify` (`whole_home`): signed whole-home verification form; one whole-home rebate per account. Source: p.2
  - `k_replace` (`whole_home`): must replace the existing primary heating system. Source: p.2
  - `k_ic` (`partial_home`): an integrated control for zones still on oil/propane/gas, or the old heat removed or disabled there, noted on the invoice. Source: p.2

`income_limits.csv` header: `household_size,tier,max_income,source,retrieved`.

- [ ] **Step 4: Implement `engine/data.py`**, using `csv.DictReader` and `yaml.safe_load`. Empty CSV cells become `None`, and numeric cells become `int`.

- [ ] **Step 5: Run, expect pass**

Run: `.venv/bin/pytest tests/test_data.py tests/test_profile.py -v`
Expected: all PASS.

- [ ] **Step 6: Commit**

```bash
git add data/rules data/docs/heat-pump-rebate-form.pdf engine/data.py tests/test_data.py
git commit -m "feat: standard heat pump rebate rules with sources and loader"
```

---

### Task 3: Collect external data (enhanced tier, income limits, docs, towns, assumptions)

A research task. Its deliverable is data files that pass the extended `tests/test_data.py`. Use a web-fetch tool or the browser. **Never type a number that isn't on the fetched page.** If a source can't be read, leave the rebate `status=unknown` and add a line to `data/docs/MISSING.md` (URL, date, what happened).

**Files:**
- Create: `data/docs/manifest.yaml`, `data/docs/*.pdf|*.txt`, `data/docs/MISSING.md`, `data/utilities/towns.csv`, `data/assumptions.yaml`
- Modify: `data/rules/rebates.csv` (enhanced_* and basic_hp rows), `data/rules/conditions.csv` (new rows for enhanced/basic), `data/rules/income_limits.csv`, `data/rules/program.yaml` (`income_tier_to_rebate_tier`)
- Test: `tests/test_data.py` (extend)

**Interfaces:**
- Produces:
  - `manifest.yaml`: a list of `{doc_id, title, url, file, retrieved}`. `doc_id` values: `rebate_form`, `enhanced_form`, `income_limits`, `basic_form`, `whole_home_verification`, `hea`, `heat_loan`, `renters_landlords`. Save web pages as `.txt` with the visible text only.
  - `towns.csv`: `town,electric_utility,electric_is_municipal,gas_utilities,source,retrieved`. `gas_utilities` is `;`-separated and may be empty.
  - `assumptions.yaml`:
    - `fuels.{oil,propane,natural_gas,electric_resistance}.{btu_per_unit, unit, efficiency, price, price_source, price_date}`
    - `heat_pump.{seasonal_cop, source}`
    - `electricity.{price_per_kwh, source, date}`
    - `hot_water_share` (with source)
    - Fixed values: oil 138500 BTU/gallon at 0.80, propane 91500/gallon at 0.80, natural gas 100000/therm at 0.85, electric resistance 3412/kWh at 1.0, `seasonal_cop` 2.8 (cold-climate heat pump; give the source used).
    - **Prices come from a dated source** (MA DOER heating fuel price survey or EIA for fuels; a sponsor utility's residential rate for electricity).

- [ ] **Step 1: Fetch the documents**, in this order:
  1. MassSave.com/EnhancedHPRebate
  2. MassSave.com/Income
  3. MassSave.com/BasicHPRebate
  4. The whole-home verification form (linked from the rebate pages)
  5. MassSave.com/HEA
  6. MassSave.com/HEATLoan
  7. The Mass Save renters & landlords page

  Save each one and add it to the manifest. Add `rebate_form` pointing at `heat-pump-rebate-form.pdf`.

- [ ] **Step 2: Encode the enhanced tier.** If the terms were found:
  - Set `enhanced_whole`/`enhanced_partial` to `active` with `per_ton`, `cap` and source = the doc and page or section.
  - Add any enhanced-only conditions to `conditions.csv`.
  - Fill `income_limits.csv` with every household size listed, each tier exactly as the page names it, mapped to `moderate`/`low`.
  - Set `program.yaml` `income_tier_to_rebate_tier` for `moderate` and `low` per the page. If low-income households are sent to a no-cost program instead, map `low` to `enhanced` only if the page says so; otherwise leave it unmapped and note it in MISSING.md.

- [ ] **Step 3: Encode the basic rebate** the same way, or leave it `unknown`.

- [ ] **Step 4: Build `towns.csv`** from the Mass.gov/DPU electric and gas companies by town and the municipal light plant list.
  - **Must include Worcester, Lowell and Concord.** Check them: Concord's electric must be municipal, or else pick another municipal-electric town for persona 3 and update `tests/fixtures/personas.yaml` in Task 5. Lowell's gas company must be a sponsor.
  - Add the remaining towns as time allows.

- [ ] **Step 5: Write `assumptions.yaml`** with dated price sources.

- [ ] **Step 6: Extend `tests/test_data.py`**

```python
import csv, yaml
from config import DATA_DIR
from engine.data import load_rule_data

def test_enhanced_is_complete_or_unknown():
    d = load_rule_data()
    for rid in ("enhanced_whole", "enhanced_partial"):
        r = d.rebates[rid]
        if r.status == "active":
            assert r.per_ton and r.cap and "MassSave" in (r.source + r.form_url)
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
```

- [ ] **Step 7: Run**

Run: `.venv/bin/pytest tests/test_data.py -v`
Expected: all PASS.

- [ ] **Step 8: Commit**

```bash
git add data tests/test_data.py
git commit -m "data: enhanced/basic rebate terms, income limits, towns, assumptions with sources"
```

---

### Task 4: Rules evaluation

**Files:**
- Create: `engine/rules.py`, `tests/helpers.py` with `full(**overrides) -> Profile`. The defaults are an all-known eligible profile: town Worcester, electric_utility National Grid, heating_fuel oil, home_type single_family, occupancy owner_occupied, is_account_holder True, year_built 2005, project_scope unsure, system_tons 3, manual_j_sized True, weatherized_via_mass_save True, household_size 3, income_tier standard, occupied_full_time_winter True, new_construction_or_major_reno False.
- Create: `tests/fixtures/enhanced_rules/` (a copy of `data/rules/` with `enhanced_whole` active at `per_ton=4000`, `cap=12000` and `income_limits.csv` rows for sizes 1–4. These are fake values, for engine tests only.)
- Test: `tests/test_rules.py`

**Interfaces:**
- Consumes: `Profile`, `get_value` (Task 1); `RuleData`, `Rebate`, `Condition` (Task 2)
- Produces:
  - `class Outcome(StrEnum)` with members `ELIGIBLE`, `ELIGIBLE_IF`, `NOT_ELIGIBLE`, `UNKNOWN_RULE`
  - `RebateResult`: dataclass with `rebate: Rebate`, `outcome: Outcome`, `met: list[Condition]`, `failed: list[Condition]`, `open: list[Condition]`
  - `evaluate(profile: Profile, data: RuleData) -> dict[str, RebateResult]`, keyed by `rebate_id` and covering every rebate
  - `amount_range(rebate: Rebate, tons: tuple[float, float] | None) -> tuple[int, int] | None`: per-ton values are `round(per_ton * t)` capped at `cap`; flat gives `(cap, cap)`; per-ton with no tons gives `None`

The outcome algorithm (the signature doesn't determine it):
```
status unknown                         -> UNKNOWN_RULE
bonus: parent outcome NOT_ELIGIBLE     -> NOT_ELIGIBLE (failed = parent's failed)
conditions = own (+ "*" ones if not a bonus), excluding checklist
value False/True per op; None = unknown
any hard condition false               -> NOT_ELIGIBLE
any hard unknown, or any unlockable not true -> ELIGIBLE_IF (open = those)
else                                   -> ELIGIBLE
bonus whose parent is ELIGIBLE_IF and own conditions all true -> ELIGIBLE_IF
```

- [ ] **Step 1: Write failing tests** in `tests/test_rules.py`. Build the profile fixtures from one helper `full(**overrides)`, which returns an all-known eligible oil/National Grid owner profile.

```python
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
def test_amount_cap():
    assert amount_range(data.rebates["partial_home"], (2, 2)) == (2250, 2250)
    assert amount_range(data.rebates["partial_home"], (10, 10)) == (8500, 8500)
    assert amount_range(data.rebates["whole_home"], (3.33, 5.0)) == (8500, 8500)
    assert amount_range(data.rebates["whole_home"], None) is None
def test_enhanced_fixture_active():
    d = load_rule_data(FIXTURES / "enhanced_rules")
    assert evaluate(full(), d)["enhanced_whole"].outcome is Outcome.ELIGIBLE
```

- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_rules.py -v`. Expected: FAIL (import error).
- [ ] **Step 3: Implement `engine/rules.py`.**
- [ ] **Step 4: Run, expect pass.** `.venv/bin/pytest -v`. Expected: all PASS.
- [ ] **Step 5: Commit.** `git commit -am "feat: three-valued rules evaluation and capped amounts"` (after `git add engine/rules.py tests`)

---

### Task 5: Plan builder, next question, personas

**Files:**
- Create: `engine/plan.py`, `engine/personas.py`, `data/demo/personas.yaml`
- Test: `tests/test_plan.py`, `tests/test_personas.py`

**Interfaces:**
- Consumes: `evaluate`, `amount_range`, `Outcome` (Task 4); `RuleData` (Task 2); `Profile`, `derived`, `FIELD_LABELS` (Task 1). Savings is optional and is wired in Task 7.
- Produces the plan types (dataclasses):
  - `RebateLine(rebate_id, name, outcome: Outcome, amount: tuple[int,int]|None, formula: str, why: list[str], needs: list[str], sources: list[str], form_name, form_url)`. `formula` reads like `"$2,650 per ton, up to $8,500"`.
  - `Unlock(text, action, amount: int|None, source)`
  - `Step(title, detail, due: date|None)`
  - `NextQuestion(field, hint)`
  - `RebatePlan(qualified: list[RebateLine], eligible_if: list[RebateLine], not_eligible: list[RebateLine], unlocks: list[Unlock], next_steps: list[Step], unconfirmed: list[str], warnings: list[str], profile_chips: list[tuple[str,str]], savings: object|None, next_question: NextQuestion|None)`
- Produces the functions:
  - `estimate_tons(profile, program) -> tuple[float,float] | None`: `system_tons` gives `(t, t)`; otherwise `sqft*btu_low/12000, sqft*btu_high/12000` rounded to 0.1
  - `build_plan(profile: Profile, data: RuleData, today: date, savings_fn=None) -> RebatePlan`
  - `next_question(profile: Profile, data: RuleData, plan_results) -> NextQuestion | None`
  - `plan_summary(plan: RebatePlan) -> dict`: compact JSON-able form for the tool result: lines with outcome, amount, needs, the `unlocks`, `warnings`, `unconfirmed` and `next_question`

Rules `build_plan` must follow (from the spec):
- **Visible rebates:**
  - By scope: `whole` shows whole + any; `partial` shows partial + any; `unsure`/`None` shows all.
  - By tier: `program.income_tier_to_rebate_tier.get(income_tier, "standard")`. If that tier is `enhanced` but the enhanced rebates are `UNKNOWN_RULE`, show standard and add "You may qualify for the income-based enhanced rebate — check MassSave.com/Income" to `unconfirmed`.
  - The basic rebate shows only when `displaces_eligible_heat is False`.
- **Unlocks:** for each visible `ELIGIBLE_IF` line whose open conditions are all `unlockable`, add an `Unlock` with the condition's action and that line's high amount.
- **Next steps:**
  - HEA step (only if `weatherized` is not True)
  - "Apply for the 0% HEAT Loan before you install (MassSave.com/HEATLoan)"
  - "Choose a Mass Save HPIN installer", with the checklist texts for the visible rebates as detail
  - Tenant-permission step (landlord and not the account holder)
  - "Install by December 31, 2026", `due=install_end`
  - "Submit the rebate form by February 28, 2027", `due=submit_by`. The detail is the document list from form p.2: signed form; installer invoice with installer name and address, outdoor and indoor model numbers, integrated control model if any, install date and address, total install cost; proof of payment; Manual J documentation for the sizing bonus; verification form for whole-home; nameplate photo.
  - **If every visible main line is `NOT_ELIGIBLE`,** the steps are replaced by one step: when `electric_is_municipal`, "Ask {electric_utility} about its own heat pump rebates — Mass Save rebates don't cover oil, propane or electric heat in municipal-electric towns (form p.2, footnote 2)"; otherwise "Check which rebate form fits your situation at MassSave.com".
- **Warnings:**
  - When `today > install_end`: "The 2026 program has closed to new installs; 2027 terms aren't loaded yet."
  - Otherwise, when `(install_end - today).days < 42`: "Less than 6 weeks until the December 31 install deadline. The energy assessment → HEAT Loan → install sequence may not fit, and 2027 terms may differ."
- **Unconfirmed:**
  - `UNKNOWN_RULE` lines
  - When `home_type == "2_4_unit"`: "For 2–4 unit buildings, whether the $8,500 cap applies per unit is unconfirmed; this plan uses the cap per customer account."
  - When tons were estimated from square footage: "System size estimated from square footage — your installer's Manual J will set the real number."
  - When `income_tier == "declined"`: the enhanced-tier line
- **Next question order:**
  - Order: town, electric_utility, heating_fuel, gas_utility (only for natural_gas), occupancy, is_account_holder, home_type, units_served (only 2_4_unit), project_scope, year_built (skip if weatherization_status is set), weatherization_status (skip if year_built ≥ 2000), occupied_full_time_winter, new_construction_or_major_reno, household_size, income_tier (only if `income_limits` are loaded), system_tons (skip if square_footage is set), square_footage (skip if system_tons is set), manual_j_sized and weatherized_via_mass_save (only partial/unsure), annual_use_amount, annual_use_unit.
  - Return the first field that is still `None`. Return `None` as soon as every visible main line is `NOT_ELIGIBLE`.
  - The `income_tier` hint gives the thresholds for `household_size` from `income_limits` as a yes/no question.

- `load_personas(path=DATA_DIR/"demo/personas.yaml") -> dict[str, dict]` and `persona_profile(pid: str) -> Profile` (built via `apply_updates`) in `engine/personas.py`

- [ ] **Step 1: Write `data/demo/personas.yaml`** with three personas. Each has `today: 2026-12-07`, a `profile` (field: value strings), a `script` (the user's lines, in order, for the live check) and an `expect` block.
  - **persona_1:**
    - Profile: town Worcester, electric_utility National Grid, heating_fuel oil, home_type single_family, occupancy owner_occupied, is_account_holder true, year_built 1960, weatherization_status hea_under_1000, project_scope whole, square_footage 2000, annual_use_amount 800, annual_use_unit gallons, household_size 3, income_tier standard, occupied_full_time_winter true, new_construction_or_major_reno false.
    - Expect: `whole_home` ELIGIBLE, amount [8500, 8500], no unlocks, warning contains "6 weeks".
  - **persona_2:**
    - Profile: town Lowell, electric_utility National Grid, gas_utility = Lowell's gas sponsor from towns.csv, heating_fuel natural_gas, home_type 2_4_unit, units_served 1, occupancy landlord, is_account_holder false, year_built 1925, project_scope partial, system_tons 2, manual_j_sized false, weatherized_via_mass_save false, household_size 2, income_tier standard, occupied true, new_construction false.
    - Expect: `partial_home` ELIGIBLE [2250, 2250]; `partial_sizing_bonus` and `partial_weatherization_bonus` ELIGIBLE_IF, 2 unlocks of 500 each; a step title containing "tenant"; unconfirmed contains "2–4 unit".
  - **persona_3:**
    - Profile: town Concord (or the Task 3 replacement), electric_utility Concord Municipal Light Plant, electric_is_municipal true, heating_fuel oil, single_family, owner_occupied, is_account_holder true, project_scope unsure.
    - Expect: `whole_home` and `partial_home` NOT_ELIGIBLE with failed `c_sponsor`; exactly one next step, mentioning the electric utility; `next_question` null.
  - **persona_4 (only if Task 3 activated `enhanced_*`):** persona_1's profile with `income_tier` moderate. Expect: `enhanced_whole` shown instead of `whole_home`, with the enhanced form name. Mark it `skip_unless_enhanced: true` so the test skips when the enhanced terms are unknown.

- [ ] **Step 2: Write failing tests.**
  - `tests/test_personas.py` is parametrized over the personas. It builds the profile with `persona_profile`, then asserts each `expect` key against `build_plan(...)`.
  - `tests/test_plan.py`:

```python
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
```

  (`D = date(2026, 12, 7)`. `all_lines` is a local helper concatenating `qualified`, `eligible_if` and `not_eligible`. `full()` is shared with Task 4 via `tests/helpers.py`.)

- [ ] **Step 3: Run, expect failure.** `.venv/bin/pytest tests/test_plan.py tests/test_personas.py -v`
- [ ] **Step 4: Implement `engine/plan.py`.**
- [ ] **Step 5: Run, expect pass.** `.venv/bin/pytest -v`. All PASS.
- [ ] **Step 6: Commit.** `git add engine/plan.py tests && git commit -m "feat: rebate plan builder, next question, demo personas"`

---

### Task 6: Utility lookup by town

**Files:** Create `engine/utilities.py`. Test `tests/test_utilities.py`.

**Interfaces:**
- Consumes: `data/utilities/towns.csv` (Task 3)
- Produces:
  - `UtilityLookup`: dataclass with `found: bool`, `town: str`, `electric_utility: str|None`, `electric_is_municipal: bool|None`, `gas_utilities: list[str]`
  - `TownTable.load(path=DATA_DIR/"utilities/towns.csv")`
  - `TownTable.lookup(town: str) -> UtilityLookup`. Normalization: strip, casefold, collapse whitespace, drop a trailing `, ma` / `, massachusetts` / ` ma`.

- [ ] **Step 1: Failing tests**

```python
def test_lookup_normalizes(): assert TownTable.load().lookup("  worcester, MA ").found
def test_lookup_municipal(): r = TownTable.load().lookup(MUNI_TOWN); assert r.electric_is_municipal is True
def test_lookup_missing(): r = TownTable.load().lookup("Springfeld"); assert r.found is False and r.electric_utility is None
```
(`MUNI_TOWN` = the persona 3 town, read from `load_personas()`.)
- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_utilities.py -v`
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run, expect pass.**
- [ ] **Step 5: Commit.** `git add engine/utilities.py tests/test_utilities.py && git commit -m "feat: town to utility lookup"`

---

### Task 7: Savings estimate (first thing to cut if short on time)

**Files:** Create `engine/savings.py`, `tests/fixtures/assumptions_fixture.yaml` (oil price 4.00 $/gal, electricity 0.30 $/kWh, COP 2.8, oil 138500 BTU at 0.80, `hot_water_share` 0.15). Modify `engine/plan.py` so `build_plan` sets `plan.savings = savings_fn(profile, rebate_high)` when it's given. Test `tests/test_savings.py`.

**Interfaces:**
- Produces:
  - `Assumptions.load(path=DATA_DIR/"assumptions.yaml")`
  - `SavingsEstimate`: dataclass with `current_cost`, `heat_pump_kwh`, `heat_pump_cost`, `annual_savings`, `net_cost: float|None`, `payback_years: float|None`, `notes: list[str]`
  - `estimate_savings(profile: Profile, assumptions: Assumptions, rebate_high: int | None) -> SavingsEstimate | None`
  - Returns `None` when the amount, unit or fuel is missing, or when the unit doesn't match the fuel's unit (in that case it adds no plan section).
  - Heat delivered = amount × (1 − hot_water_share if the usage includes hot water) × btu × efficiency. HP kWh = delivered / (3412 × COP).
  - `net_cost = quoted_install_cost − rebate_high` and `payback = net_cost / annual_savings`, only when `quoted_install_cost` is set and savings > 0.

- [ ] **Step 1: Failing tests**

```python
def test_oil_savings():
    s = estimate_savings(Profile(heating_fuel="oil", annual_use_amount=800, annual_use_unit="gallons"), A, None)
    assert round(s.heat_pump_kwh, 2) == 9278.18 and round(s.annual_savings, 2) == 416.55 and s.payback_years is None
def test_unit_mismatch_returns_none():
    assert estimate_savings(Profile(heating_fuel="natural_gas", annual_use_amount=800, annual_use_unit="gallons"), A, None) is None
def test_payback_with_quote():
    s = estimate_savings(Profile(heating_fuel="oil", annual_use_amount=800, annual_use_unit="gallons", quoted_install_cost=20000), A, 8500)
    assert s.net_cost == 11500 and round(s.payback_years, 1) == 27.6
```
- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_savings.py -v`
- [ ] **Step 3: Implement, and wire it into `build_plan`.**
- [ ] **Step 4: Run, expect pass.** `.venv/bin/pytest -v`. All PASS.
- [ ] **Step 5: Commit.** `git add engine tests && git commit -m "feat: rough savings and payback estimate"`

---

### Task 8: Document search (RAG)

**Files:** Create `rag/__init__.py`, `rag/ingest.py`, `rag/search.py`. Generate `data/docs/chunks.json`. Test `tests/test_search.py`.

**Interfaces:**
- Consumes: `data/docs/manifest.yaml` (Task 3)
- Produces:
  - `ingest(docs_dir: Path = DATA_DIR/"docs") -> int`: writes `chunks.json` and returns the chunk count. PDFs: one chunk per page via `pypdf`, skipping empty pages, `page` = 1-based PDF page. `.txt`: chunks of ~1,500 chars split on blank lines, `page` = chunk index starting at 1. Each chunk is `{doc_id, title, url, page, text}`.
  - `Hit`: dataclass with `doc_id, title, url, page, text, score`
  - `Corpus.load(path=DATA_DIR/"docs/chunks.json")`
  - `Corpus.search(query: str, k: int = 4) -> list[Hit]`: BM25Okapi over lowercase `[a-z0-9$]+` tokens; `text` truncated to 1,200 chars; empty or stopword-only query returns `[]`
  - CLI: `python -m rag.ingest`

- [ ] **Step 1: Failing tests**

```python
def test_weatherization_finds_p2(): h = C.search("built during or after 2000 weatherization assessment")[0]; assert (h.doc_id, h.page) == ("rebate_form", 2)
def test_tenant_payee_finds_p4(): h = C.search("tenant permission rebate payee rental")[0]; assert (h.doc_id, h.page) == ("rebate_form", 4)
def test_amounts_find_p3(): assert C.search("per ton whole-home partial-home sizing bonus")[0].page == 3
def test_empty_query(): assert C.search("   ") == []
```
(`C` is a module fixture: `ingest()` then `Corpus.load()`.)
- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_search.py -v`
- [ ] **Step 3: Implement both modules, then run `python -m rag.ingest`.**
- [ ] **Step 4: Run, expect pass.**
- [ ] **Step 5: Commit.** `git add rag data/docs/chunks.json tests/test_search.py && git commit -m "feat: BM25 search over Mass Save documents"`

---

### Task 9: Agent tools and conversation loop

**Files:** Create `agent/__init__.py`, `agent/prompts.py`, `agent/tools.py`, `agent/loop.py`. Test `tests/test_agent.py` (fake client, no network).

**Interfaces:**
- Consumes: `apply_updates`, `Profile` (Task 1); `load_rule_data` (Task 2); `build_plan`, `plan_summary` (Task 5); `TownTable` (Task 6); `Assumptions`, `estimate_savings` (Task 7, optional); `Corpus` (Task 8)
- Produces:
  - `AgentState`: dataclass with `profile: Profile`, `plan: RebatePlan`, `data: RuleData`, `towns: TownTable`, `corpus: Corpus`, `today: date`, `savings_fn`. Also `AgentState.create(today: date) -> AgentState`, which loads everything and builds the initial plan.
  - `TOOLS: list[dict]`, three tools, all `"strict": True` with `additionalProperties: false`:
    - `update_profile` input: `{"updates": [{"field": <enum of Profile field names>, "value": <string>}]}`. Description: "Record facts the user stated. Call as soon as you learn any. Use 'unknown' to clear. Returns the current rebate plan summary and the next most useful question."
    - `lookup_utility` input: `{"town": string}`. Description: "Suggest the likely electric/gas utility for a Massachusetts town. Always confirm with the user before recording."
    - `search_documents` input: `{"query": string}`. Description: "Search the Mass Save documents for fine print. Cite results as (title, p.N)."
  - `dispatch(name: str, tool_input: dict, state: AgentState) -> tuple[str, bool]` returns `(json_content, is_error)`. `update_profile` mutates `state.profile` and `state.plan`; `is_error` is True when any update failed, and the content still includes the summary plus `errors`.
  - `SYSTEM_PROMPT: str`. It must state these rules, from spec §5:
    - You help Massachusetts residents find Mass Save heat pump rebates.
    - Ask one plain-language question at a time and skip what's known. Follow `next_question` from tool results.
    - Call `update_profile` whenever the user states a fact.
    - Only state dollar amounts and eligibility verdicts that appear in the latest tool result, and say "you qualify if…" while conditions are open.
    - Cite search results as (title, p.N).
    - Ask about income only as yes/no against the given threshold, and never repeat a stated income back.
    - Never ask for account numbers or a street address.
    - Federal 25C/25D credits ended for installs after 2025.
    - You're not affiliated with Mass Save, and these are 2026 program terms.
    - Politely decline topics unrelated to home heating rebates.
    - Keep replies short: the plan panel shows the details.
  - `run_turn(client, state: AgentState, history: list, user_text: str, on_text: Callable[[str], None], on_plan: Callable[[RebatePlan], None], max_steps: int = 8) -> None`
    - Each step calls `client.beta.messages.stream(model=MODEL, max_tokens=16000, system=SYSTEM_PROMPT, tools=TOOLS, messages=history, output_config={"effort": EFFORT}, betas=["server-side-fallback-2026-07-01"], fallbacks="default", cache_control={"type": "ephemeral"})`. It forwards `stream.text_stream` to `on_text`, then takes `stream.get_final_message()`.
    - It appends `{"role": "assistant", "content": message.content}` unchanged.
    - On `stop_reason == "tool_use"`: dispatch every `tool_use` block, call `on_plan(state.plan)` if `update_profile` ran, and append **one** user message holding all `tool_result` blocks (`is_error` set).
    - On `"refusal"`: `on_text("Sorry — I can't help with that one. I can help with heat pump rebates.")` and stop.
    - On `"end_turn"`: stop.
    - On any `anthropic.APIError`: truncate `history` back to its length before this turn (removing the user message), restore `state.profile`/`state.plan` to their pre-turn values, then re-raise.
    - Fine-grained tool input streaming stays off. The inputs are tiny and `strict` validation is wanted.

- [ ] **Step 1: Failing tests.** `FakeClient` returns scripted messages: `SimpleNamespace(content=[...], stop_reason=...)` blocks with `.type/.text/.id/.name/.input`, through an object exposing `text_stream` and `get_final_message()` as a context manager.

```python
def test_run_turn_tool_then_text():
    client = FakeClient([tool_use_msg("update_profile", {"updates": [{"field": "heating_fuel", "value": "oil"}]}), text_msg("Got it.")])
    st, hist, plans = AgentState.create(D), [], []
    run_turn(client, st, hist, "I heat with oil", on_text=lambda t: None, on_plan=plans.append)
    assert st.profile.heating_fuel == "oil" and len(plans) == 1
    assert [m["role"] for m in hist] == ["user", "assistant", "user", "assistant"]
    assert hist[2]["content"][0]["type"] == "tool_result"
def test_dispatch_update_profile_error_is_flagged():
    content, is_error = dispatch("update_profile", {"updates": [{"field": "heating_fuel", "value": "wood"}]}, AgentState.create(D))
    assert is_error and "heating_fuel" in json.loads(content)["errors"][0]
def test_dispatch_lookup_and_search():
    st = AgentState.create(D)
    assert json.loads(dispatch("lookup_utility", {"town": "Worcester"}, st)[0])["found"] is True
    assert json.loads(dispatch("search_documents", {"query": "tenant permission payee"}, st)[0])[0]["page"] == 4
def test_run_turn_rolls_back_on_api_error():
    client = FakeClient([tool_use_msg("update_profile", {"updates": [{"field": "town", "value": "Lowell"}]}), APIConnectionErrorStub()])
    st, hist = AgentState.create(D), [{"role": "user", "content": "hi"}, {"role": "assistant", "content": [text_block("Hello")]}]
    with pytest.raises(anthropic.APIError): run_turn(client, st, hist, "Lowell", lambda t: None, lambda p: None)
    assert len(hist) == 2 and st.profile.town is None
def test_request_params():
    client = FakeClient([text_msg("hi")]); run_turn(client, AgentState.create(D), [], "hi", lambda t: None, lambda p: None)
    kw = client.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["fallbacks"] == "default" and kw["output_config"] == {"effort": "medium"} and "thinking" not in kw
```
- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_agent.py -v`
- [ ] **Step 3: Implement `prompts.py`, `tools.py`, `loop.py`.**
- [ ] **Step 4: Run, expect pass.** `.venv/bin/pytest -v`. All PASS.
- [ ] **Step 5: Commit.** `git add agent tests/test_agent.py && git commit -m "feat: Claude agent loop with profile, utility and document tools"`

---

### Task 10: Streamlit UI with live plan panel

**Files:** Create `ui/__init__.py`, `ui/render.py`, `app.py`. Test `tests/test_ui.py`.

**Interfaces:**
- Consumes: `AgentState`, `run_turn` (Task 9); `RebatePlan` (Task 5); `APP_NAME` (config)
- Produces:
  - `plan_to_markdown(plan: RebatePlan) -> str`: all six plan sections in spec order: You qualify for / You could unlock / Next steps / Couldn't confirm / Rough savings / What we know.
  - `render_plan(plan: RebatePlan, container) -> None`: the same sections with Streamlit elements. Amounts are formatted `$8,500`, or `$2,250–$3,000` for a range, or `formula` when there's no amount. Each line shows its outcome badge and sources.
  - `app.py`:
    - Layout: `st.set_page_config(layout="wide")`; `st.title(APP_NAME)` plus caption `Not affiliated with Mass Save · 2026 program terms`; `chat, panel = st.columns([3, 2])`.
    - `st.session_state` holds `state` (`AgentState.create(date.today())`), `history` and `display` (list of `(role, text)`).
    - Sidebar:
      - Buttons "Demo: Worcester homeowner", "Demo: Lowell landlord" and "Demo: municipal-electric town". Each loads that persona's profile via `persona_profile(pid)` and rebuilds the plan, with no API call.
      - "Reset"
      - `st.download_button("Download plan", plan_to_markdown(plan), "rebate-plan.md")`
    - Chat: `st.chat_input` → `run_turn` with `on_text` writing into an `st.empty()` in the assistant bubble, and `on_plan` re-rendering the panel placeholder.
    - On `anthropic.APIError`: `st.error("Couldn't reach the assistant — try again.")`.
    - First assistant message (static, no API call): a one-line greeting plus "What town is the home in?"

- [ ] **Step 1: Failing tests** with `streamlit.testing.v1.AppTest`:

```python
def test_header_and_disclaimer():
    at = AppTest.from_file("app.py").run()
    assert not at.exception and any("RebateRoute" in t.value for t in at.title)
    assert any("Not affiliated with Mass Save" in c.value for c in at.caption)
def test_demo_persona_fills_panel():
    at = AppTest.from_file("app.py").run()
    at.sidebar.button[0].click().run()
    assert any("$8,500" in m.value for m in at.markdown)
def test_markdown_sections():
    md = plan_to_markdown(build_plan(persona_profile("persona_2"), load_rule_data(), D))
    for h in ("You qualify for", "You could unlock", "Next steps", "Couldn't confirm"): assert h in md
```
- [ ] **Step 2: Run, expect failure.** `.venv/bin/pytest tests/test_ui.py -v`
- [ ] **Step 3: Implement `ui/render.py` and `app.py`.** Apply the frontend-design skill for typography and colour, keeping Streamlit's built-in components.
- [ ] **Step 4: Run, expect pass.** `.venv/bin/pytest -v`. All PASS.
- [ ] **Step 5: Manual smoke test.** Run `ant auth login` (or set `ANTHROPIC_API_KEY`), then `.venv/bin/streamlit run app.py`. Chat "I'm in Worcester and heat with oil". Expected: the panel updates after the agent's tool call, before its reply finishes.
- [ ] **Step 6: Commit.** `git add ui app.py tests/test_ui.py && git commit -m "feat: Streamlit chat with live rebate plan panel"`

---

### Task 11: Live persona check, README, demo rehearsal

**Files:** Create `agent/cli.py`, `tests/test_live.py`. Modify `README.md`.

**Interfaces:**
- Consumes: `run_turn`, `AgentState` (Task 9); `load_personas`, `persona_profile` (Task 5)
- Produces:
  - `python -m agent.cli --persona persona_1` plays the persona's `script` lines through `run_turn` with the real client, prints the transcript and `plan_summary`, and exits 0.
  - `run_persona(persona_id: str, client) -> tuple[AgentState, list[str], list[str]]` returns the state, the assistant texts and the tool-result strings.

- [ ] **Step 1: Write `tests/test_live.py`**, marked `@pytest.mark.live` and skipped unless `RUN_LIVE=1`. It's parametrized over the personas:

```python
def test_persona_live(pid):
    st, texts, tool_results = run_persona(pid, anthropic.Anthropic())
    expected = build_plan(persona_profile(pid), st.data, st.today)
    assert outcomes(st.plan) == outcomes(expected)               # same verdicts per rebate_id
    stated = set(re.findall(r"\$[\d,]+", " ".join(texts)))
    sourced = set(re.findall(r"\$?[\d,]+", " ".join(tool_results)))
    assert {s.lstrip("$") for s in stated} <= {s.lstrip("$") for s in sourced}   # anti-goal: no invented dollars
```
  (`outcomes(plan)` = `{line.rebate_id: line.outcome}` over all lines.)

- [ ] **Step 2: Run the live check.** `RUN_LIVE=1 .venv/bin/pytest -m live -v`. Expected: 3 PASS. If a persona fails, fix the system prompt or the script lines, not the expectations.
- [ ] **Step 3: Update `README.md`** with:
  - What it is (one paragraph, including the not-affiliated note)
  - Setup: venv, `pip install -r requirements.txt`, `ant auth login   # or set ANTHROPIC_API_KEY`
  - `python -m rag.ingest`, `streamlit run app.py`, `pytest`, `RUN_LIVE=1 pytest -m live`
  - The data sources list, pointing at `data/docs/manifest.yaml` and `MISSING.md`
- [ ] **Step 4: Rehearse the demo.** Run each demo persona by chatting, not with the sidebar buttons. Check that:
  - the panel updates live
  - each citation names the right document and page
  - persona 3 gives the municipal explanation
  - the deadline warning shows

  Note any wording fixes and apply them.
- [ ] **Step 5: Run the full suite.** `.venv/bin/pytest -v`. Expected: all non-live tests PASS.
- [ ] **Step 6: Commit.** `git add agent/cli.py tests/test_live.py README.md && git commit -m "feat: live persona check and README"`
