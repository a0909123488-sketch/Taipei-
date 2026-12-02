# Data directory

- `raw/`: original public aggregate data downloaded from official sources.
- `processed/`: normalized data and generated synthetic agents.

Do not commit personal data, voter-level records, credentials, or large generated outputs.

Every imported dataset should have a source record including publisher, exact URL, retrieval date, publication/version date, license note, field definitions, and whether any values are estimated.

Expected Phase 1 population input: `raw/population_strata.csv`.

Required columns:
`district_id,district_name,age_group,gender_group,population_count`

Rows must describe non-overlapping population strata. Do not mix electorate counts with resident population counts. Use eligible voter counts when representing the electorate.
