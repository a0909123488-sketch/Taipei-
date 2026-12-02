# Data directory

- `raw/`: original public aggregate data downloaded from official sources.
- `processed/`: normalized data and generated synthetic agents.
- `templates/`: empty CSV templates for later official-data imports.

## Included verified 2026 CEC data

1. `raw/official_2026_taipei_age_gender.csv`: citywide mayoral electorate counts by age group and sex.
2. `raw/official_2026_taipei_district_electorate.csv`: 12-district mayoral electorate counts by sex.

Sources:
- CEC 2026 age-group electorate table: https://info.cec.gov.tw/vote2026/static/file/0e407c6795124fdfa9c7794a0783796a.pdf
- Taipei City Election Commission press release and district breakdown: https://web.cec.gov.tw/api/file/c04fea67-34d3-45c8-a61c-9002f4335361.pdf

The 12-district totals and district male/female margins are official. A full district × age × sex electorate cross-tab is not included in these sources. The model estimates each district-age-sex cell by applying the citywide age profile within each sex to each district's official male/female counts. This is an explicit ecological allocation assumption, not an observed official cross-tab.

## Import templates

- `templates/population_strata_template.csv`: official district × age × sex electorate cross-tab. Use only if the source is clearly identified and the measure is electorate rather than resident population.
- `templates/historical_results_template.csv`: normalized candidate-by-district historical results.

Do not commit personal data, voter-level records, credentials, or large generated outputs. Record publisher, exact URL, retrieval date, publication/version date, license note, field definitions, and whether any values are estimated.
