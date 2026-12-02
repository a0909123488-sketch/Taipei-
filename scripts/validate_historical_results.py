"""Validate a normalized historical election results CSV without inventing missing data."""
from __future__ import annotations

import argparse
import pandas as pd

REQUIRED = {
    "election_year", "election_type", "district_name", "candidate_name",
    "votes", "source_url",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    args = parser.parse_args()
    frame = pd.read_csv(args.csv_path)
    missing = REQUIRED.difference(frame.columns)
    if missing:
        raise SystemExit(f"Missing required columns: {sorted(missing)}")
    if frame[list(REQUIRED)].isna().any().any():
        raise SystemExit("Required fields contain blank values.")
    frame["votes"] = pd.to_numeric(frame["votes"], errors="raise")
    if (frame["votes"] < 0).any():
        raise SystemExit("Votes cannot be negative.")
    if "turnout_rate" in frame and frame["turnout_rate"].notna().any():
        rate = pd.to_numeric(frame["turnout_rate"], errors="coerce").dropna()
        if ((rate < 0) | (rate > 1)).any():
            raise SystemExit("turnout_rate must be stored as a fraction between 0 and 1.")
    print(f"Historical results CSV passed basic validation: {len(frame):,} rows")
    print("Reminder: verify source, election type, district boundary, and candidate totals against CEC.")


if __name__ == "__main__":
    main()
