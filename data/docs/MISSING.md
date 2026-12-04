# Gaps and caveats in the source data

Retrieved 2026-12-04 unless noted. Each line says what we looked for, where, and what happened.

- **Enhanced income limits vary by area.** MassSave.com/Income shows a default table, then area-specific limits once a zip code is entered (API `GetAreaIncomeByZip`). The *Income Eligible Program* limits are the same everywhere we checked; the *Enhanced Incentive* upper limit is higher in some areas (e.g. 3-person: $115,415 default and in Worcester/Lowell, $123,400 in the Boston-area zips). `income_limits.csv` uses the default table, which is the lowest. A household above it may still qualify in its area: the plan says so and points to MassSave.com/Income.
- **Low-income households (Income Eligible Program).** The income page routes them to the no-cost Income Eligible Program and does not say they should use the enhanced rebate form, so `low` is not mapped to the enhanced tier in `program.yaml`. The plan points them to MassSave.com/Income instead.
- **Enhanced rebate amount for partial-home.** The enhanced form's table (p.2) gives "$16,000 per home" for air source heat pumps; the enhanced rebates page lists Whole-Home and Partial-Home under one "Up to $16,000" cell. Both are encoded as "up to $16,000", never more than the install cost.
- **Whole-home verification form.** Only the 2025 edition was found (linked from search, not from the 2026 rebate pages). Its weatherization test matches the 2026 rebate form p.2 footnote 3.
- **Renters & landlords.** The renters page and the landlords (1–4 units) page add no heat pump rule beyond the rebate form's tenant-permission payee clause (form p.4).
- **Cape Light Compact.** `towns.csv` lists the electric *distribution* company from the DPU data (Eversource on Cape Cod and Martha's Vineyard). The Mass Save sponsor there is Cape Light Compact. Both are sponsors, so eligibility is the same.
- **Towns with two electric companies.** 9 towns are split between a municipal light plant and an investor-owned utility; `electric_is_municipal` is left blank there so the agent asks.
- **Mass.gov utility CSVs** (`mass.gov/files/csv/2022-02/electric.csv`) returned 403 to automated download; the same DPU data was taken from MassGIS instead (see `towns.csv` source column).
