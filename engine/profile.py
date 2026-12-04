"""The home profile: what the user has told us, with validation and derived eligibility facts."""
import math
from dataclasses import dataclass, fields, replace

FUELS = ("oil", "propane", "electric_resistance", "natural_gas", "none_or_other")
ELIGIBLE_FUELS = frozenset({"oil", "propane", "electric_resistance", "natural_gas"})

# form p.3, p.4
ELECTRIC_SPONSORS = frozenset({"Cape Light Compact", "Eversource", "National Grid", "Unitil"})
GAS_SPONSORS = frozenset({"Berkshire Gas", "Eversource", "Liberty", "National Grid", "Unitil"})


@dataclass(frozen=True)
class Profile:
    # Location and utilities
    town: str | None = None
    electric_utility: str | None = None
    electric_is_municipal: bool | None = None
    gas_utility: str | None = None
    # Fuel and home
    heating_fuel: str | None = None
    home_type: str | None = None
    units_served: int | None = None
    # Occupancy
    occupancy: str | None = None
    is_account_holder: bool | None = None
    # Weatherization
    year_built: int | None = None
    weatherization_status: str | None = None
    weatherized_via_mass_save: bool | None = None
    # Project
    project_scope: str | None = None
    system_tons: float | None = None
    square_footage: int | None = None
    manual_j_sized: bool | None = None
    # Income
    household_size: int | None = None
    income_tier: str | None = None
    # Usage and cost
    annual_use_amount: float | None = None
    annual_use_unit: str | None = None
    annual_use_includes_hot_water: bool | None = None
    quoted_install_cost: int | None = None
    # Eligibility basics
    occupied_full_time_winter: bool | None = None
    new_construction_or_major_reno: bool | None = None


FIELD_SPECS: dict[str, tuple[type, tuple | None]] = {
    "town": (str, None),
    "electric_utility": (str, None),
    "electric_is_municipal": (bool, None),
    "gas_utility": (str, None),
    "heating_fuel": (str, FUELS),
    "home_type": (str, ("single_family", "2_4_unit", "5_plus_unit")),
    "units_served": (int, None),
    "occupancy": (str, ("owner_occupied", "landlord", "renter")),
    "is_account_holder": (bool, None),
    "year_built": (int, None),
    "weatherization_status": (str, ("hea_under_1000", "recs_completed_since_2013", "no_hea", "hea_work_not_done")),
    "weatherized_via_mass_save": (bool, None),
    "project_scope": (str, ("whole", "partial", "unsure")),
    "system_tons": (float, None),
    "square_footage": (int, None),
    "manual_j_sized": (bool, None),
    "household_size": (int, None),
    "income_tier": (str, ("standard", "moderate", "low", "declined")),
    "annual_use_amount": (float, None),
    "annual_use_unit": (str, ("gallons", "therms", "kwh")),
    "annual_use_includes_hot_water": (bool, None),
    "quoted_install_cost": (int, None),
    "occupied_full_time_winter": (bool, None),
    "new_construction_or_major_reno": (bool, None),
}
assert set(FIELD_SPECS) == {f.name for f in fields(Profile)}

FIELD_LABELS: dict[str, str] = {
    "town": "Town",
    "electric_utility": "Electric utility",
    "electric_is_municipal": "Municipal electric",
    "gas_utility": "Gas utility",
    "heating_fuel": "Current heating fuel",
    "home_type": "Home type",
    "units_served": "Units the system serves",
    "occupancy": "You are the",
    "is_account_holder": "You hold the utility account",
    "year_built": "Year built",
    "weatherization_status": "Weatherization",
    "weatherized_via_mass_save": "Weatherized through Mass Save",
    "project_scope": "Project scope",
    "system_tons": "System size (tons)",
    "square_footage": "Square footage",
    "manual_j_sized": "Manual J sizing",
    "household_size": "Household size",
    "income_tier": "Income tier",
    "annual_use_amount": "Yearly fuel use",
    "annual_use_unit": "Fuel use unit",
    "annual_use_includes_hot_water": "Fuel also heats water",
    "quoted_install_cost": "Quoted install cost",
    "occupied_full_time_winter": "Lived in full-time in winter",
    "new_construction_or_major_reno": "New construction or major renovation",
    "displaces_eligible_heat": "Replaces eligible heat",
    "sponsor_ok": "Utility is a Mass Save sponsor",
    "account_ok": "Account holder rule met",
    "weatherized": "Counts as weatherized",
}

DERIVED_FIELDS: frozenset[str] = frozenset({"displaces_eligible_heat", "sponsor_ok", "account_ok", "weatherized"})

_TRUE = {"true", "yes", "y"}
_FALSE = {"false", "no", "n"}


def _parse(name: str, raw: str):
    typ, choices = FIELD_SPECS[name]
    s = raw.strip()
    if typ is bool:
        low = s.lower()
        if low in _TRUE:
            return True
        if low in _FALSE:
            return False
        raise ValueError(f"{name}: '{raw}' must be yes or no")
    if typ is int:
        try:
            f = float(s.replace(",", "").lstrip("$"))
        except ValueError:
            raise ValueError(f"{name}: '{raw}' must be a whole number") from None
        if not math.isfinite(f) or not f.is_integer():
            raise ValueError(f"{name}: '{raw}' must be a whole number")
        if f <= 0:
            raise ValueError(f"{name}: '{raw}' must be greater than zero")
        return int(f)
    if typ is float:
        try:
            f = float(s.replace(",", "").lstrip("$"))
        except ValueError:
            raise ValueError(f"{name}: '{raw}' must be a number") from None
        if not math.isfinite(f):
            raise ValueError(f"{name}: '{raw}' must be a number")
        if f <= 0:
            raise ValueError(f"{name}: '{raw}' must be greater than zero")
        return f
    if choices:
        norm = s.lower().replace(" ", "_").replace("-", "_")
        if norm not in choices:
            raise ValueError(f"{name}: '{raw}' is not one of {', '.join(choices)}")
        return norm
    return s


def apply_updates(profile: Profile, updates: list[dict[str, str]]) -> tuple[Profile, list[str]]:
    """Apply each {"field", "value"} update. Valid ones apply even when others fail."""
    changes: dict = {}
    errors: list[str] = []
    for u in updates:
        name = u.get("field")
        raw = "" if u.get("value") is None else str(u.get("value"))
        if name not in FIELD_SPECS:
            errors.append(f"{name}: unknown field")
            continue
        if raw.strip().lower() in ("", "unknown"):
            changes[name] = None
            continue
        try:
            changes[name] = _parse(name, raw)
        except ValueError as e:
            errors.append(str(e))
    if ("electric_utility" in changes and "electric_is_municipal" not in changes
            and changes["electric_utility"] != profile.electric_utility):
        changes["electric_is_municipal"] = None  # the old flag described the old utility; ask again
    return replace(profile, **changes), errors


def _is_sponsor(utility: str, sponsors: frozenset[str]) -> bool | None:
    """A split town's lookup string ("A / B") is decided only when every part agrees; otherwise unknown, so we ask."""
    parts = {any(sp.casefold() in part.casefold() for sp in sponsors) for part in utility.split(" / ")}
    return parts.pop() if len(parts) == 1 else None


def _sponsor_ok(p: Profile) -> bool | None:
    if p.heating_fuel is None:
        return None
    if p.heating_fuel == "natural_gas":
        if p.gas_utility is None:
            return None
        return _is_sponsor(p.gas_utility, GAS_SPONSORS)
    if p.electric_is_municipal:
        return False
    if p.electric_utility is None:
        return None
    return _is_sponsor(p.electric_utility, ELECTRIC_SPONSORS)


def _weatherized(p: Profile) -> bool | None:
    if p.year_built is not None and p.year_built >= 2000:
        return True
    if p.weatherization_status in ("hea_under_1000", "recs_completed_since_2013"):
        return True
    if p.year_built is not None and p.weatherization_status in ("no_hea", "hea_work_not_done"):
        return False
    return None


def _account_ok(p: Profile) -> bool | None:
    if p.is_account_holder is True:
        return True
    if p.is_account_holder is False:
        if p.occupancy == "landlord":
            return True
        if p.occupancy is not None:
            return False
    return None


def derived(profile: Profile) -> dict[str, bool | None]:
    fuel = profile.heating_fuel
    return {
        "displaces_eligible_heat": None if fuel is None else fuel in ELIGIBLE_FUELS,
        "sponsor_ok": _sponsor_ok(profile),
        "account_ok": _account_ok(profile),
        "weatherized": _weatherized(profile),
    }


def get_value(profile: Profile, field: str) -> object:
    if field in DERIVED_FIELDS:
        return derived(profile)[field]
    return getattr(profile, field)
