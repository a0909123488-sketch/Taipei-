"""Check included CEC electorate CSVs against published totals."""
from __future__ import annotations

import pandas as pd

AGE_FILE = "data/raw/official_2026_taipei_age_gender.csv"
DISTRICT_FILE = "data/raw/official_2026_taipei_district_electorate.csv"
EXPECTED_TOTAL = 2_031_431


def main() -> None:
    age = pd.read_csv(AGE_FILE)
    district = pd.read_csv(DISTRICT_FILE)
    age_total = int(age["total"].sum())
    district_total = int(district["total"].sum())
    district_sex_total = int(district["male"].sum() + district["female"].sum())
    assert age_total == EXPECTED_TOTAL, (age_total, EXPECTED_TOTAL)
    assert district_total == EXPECTED_TOTAL, (district_total, EXPECTED_TOTAL)
    assert district_sex_total == EXPECTED_TOTAL, (district_sex_total, EXPECTED_TOTAL)
    assert len(district) == 12, f"Expected 12 districts, found {len(district)}"
    assert (age[["male", "female", "total"]] >= 0).all().all()
    assert (district[["male", "female", "total"]] >= 0).all().all()
    print("CEC population source files validated.")
    print(f"Citywide electorate: {EXPECTED_TOTAL:,}")
    print(f"District rows: {len(district)}")


if __name__ == "__main__":
    main()
