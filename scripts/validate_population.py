"""Validate a generated synthetic-agent CSV."""
from __future__ import annotations

import argparse

import pandas as pd

from src.population import validate_agents


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--expected-sample-size", type=int, default=200_000)
    args = parser.parse_args()

    agents = pd.read_csv(args.csv_path)
    summary = validate_agents(agents, args.expected_sample_size)
    print("Population validation passed")
    for key, value in summary.items():
        print(f"{key}: {value:,}" if isinstance(value, (int, float)) else f"{key}: {value}")


if __name__ == "__main__":
    main()
