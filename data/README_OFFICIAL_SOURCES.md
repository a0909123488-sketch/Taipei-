# Official data provenance

| Dataset | Source | Use | Status |
|---|---|---|---|
| 2026 Taipei mayor electorate by age and sex | Central Election Commission | Citywide age/sex margins | Included |
| 2026 Taipei mayor electorate by district and sex | Central Election Commission / Taipei Election Commission | Exact district and sex margins | Included |
| 2026 mayor results by district | CEC election results | Backtest / outcome comparison | Source identified; normalized import pending |
| 2022 mayor results by district | CEC Election Database | Historical comparison | Source identified; normalized import pending |
| 2024 presidential results by district | CEC Election Database | Different election-type comparison only | Source identified; normalized import pending |
| District boundary GIS | Taipei City open data | Actual geographic dot map | Import pending |

2026 official electorate total: 2,031,431. The official district electorate counts in `official_2026_taipei_district_electorate.csv` sum to this total.

The district × age × sex cells used by the current synthetic population generator are estimates. District totals and district sex margins are official, and citywide age-by-sex margins are official, but their full joint distribution by district is not available in the included tables.
