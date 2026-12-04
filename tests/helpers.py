from dataclasses import replace
from engine.profile import Profile

_FULL = Profile(
    town="Worcester", electric_utility="National Grid", heating_fuel="oil", home_type="single_family",
    occupancy="owner_occupied", is_account_holder=True, year_built=2005, project_scope="unsure",
    system_tons=3, manual_j_sized=True, weatherized_via_mass_save=True, household_size=3,
    income_tier="standard", occupied_full_time_winter=True, new_construction_or_major_reno=False,
)

def full(**overrides) -> Profile:
    """An all-known, eligible oil / National Grid owner profile, with overrides."""
    return replace(_FULL, **overrides)
