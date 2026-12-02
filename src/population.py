"""Create weighted synthetic agents from verified aggregate population strata.

Input CSV columns:
district_id,district_name,age_group,gender_group,population_count

No individual-level political preference is inferred from aggregate election results.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {
    "district_id",
    "district_name",
    "age_group",
    "gender_group",
    "population_count",
}


def allocate_proportional_counts(populations: np.ndarray, sample_size: int) -> np.ndarray:
    """Allocate an exact sample total using the largest-remainder method."""
    if sample_size <= 0:
        raise ValueError("sample_size must be positive")
    if populations.ndim != 1 or len(populations) == 0:
        raise ValueError("populations must be a non-empty one-dimensional array")
    if np.any(populations < 0):
        raise ValueError("population counts cannot be negative")
    total = int(populations.sum())
    if total <= 0:
        raise ValueError("total population must be positive")
    if sample_size < int(np.count_nonzero(populations)):
        raise ValueError(
            "sample_size must be at least the number of non-empty strata "
            "to guarantee representation of every non-empty stratum"
        )

    exact = populations.astype(float) / total * sample_size
    allocated = np.floor(exact).astype(int)
    remainder = sample_size - int(allocated.sum())
    order = np.argsort(-(exact - allocated), kind="stable")
    allocated[order[:remainder]] += 1

    # Ensure every non-empty stratum has at least one sample. Move samples
    # from strata with allocation > 1, choosing the smallest fractional priority.
    empty_nonzero = np.flatnonzero((populations > 0) & (allocated == 0))
    for target in empty_nonzero:
        donors = np.flatnonzero(allocated > 1)
        if len(donors) == 0:
            raise ValueError("cannot allocate at least one sample to every non-empty stratum")
        donor = donors[np.argmin(exact[donors] - allocated[donors])]
        allocated[donor] -= 1
        allocated[target] += 1

    if int(allocated.sum()) != sample_size:
        raise RuntimeError("allocation failed to preserve requested sample size")
    return allocated


def load_strata(path: str | Path) -> pd.DataFrame:
    """Load and validate population strata from a CSV file."""
    frame = pd.read_csv(path)
    missing = REQUIRED_COLUMNS.difference(frame.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")

    frame = frame.copy()
    frame["population_count"] = pd.to_numeric(
        frame["population_count"], errors="raise"
    ).astype("int64")
    frame["district_id"] = pd.to_numeric(frame["district_id"], errors="raise").astype("int16")

    if frame[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("required columns cannot contain missing values")
    if (frame["population_count"] < 0).any():
        raise ValueError("population_count cannot be negative")
    if frame.duplicated(["district_id", "age_group", "gender_group"]).any():
        raise ValueError("duplicate district/age/gender strata found")
    if int(frame["population_count"].sum()) <= 0:
        raise ValueError("population total must be positive")

    return frame.sort_values(
        ["district_id", "age_group", "gender_group"], kind="stable"
    ).reset_index(drop=True)


def generate_agents(
    strata: pd.DataFrame, sample_size: int = 200_000, seed: int = 42
) -> pd.DataFrame:
    """Generate synthetic agents with expansion weights for each population stratum."""
    missing = REQUIRED_COLUMNS.difference(strata.columns)
    if missing:
        raise ValueError(f"missing required columns: {sorted(missing)}")

    populations = strata["population_count"].to_numpy(dtype=np.int64)
    allocations = allocate_proportional_counts(populations, sample_size)
    rng = np.random.default_rng(seed)
    parts: list[pd.DataFrame] = []

    for row_index, row in strata.reset_index(drop=True).iterrows():
        count = int(allocations[row_index])
        if count == 0:
            continue
        population_count = int(row["population_count"])
        weight = population_count / count
        parts.append(
            pd.DataFrame(
                {
                    "district_id": np.repeat(int(row["district_id"]), count),
                    "district_name": np.repeat(str(row["district_name"]), count),
                    "age_group": np.repeat(str(row["age_group"]), count),
                    "gender_group": np.repeat(str(row["gender_group"]), count),
                    "sample_weight": np.repeat(weight, count),
                    "x_coord": np.full(count, np.nan),
                    "y_coord": np.full(count, np.nan),
                }
            )
        )

    agents = pd.concat(parts, ignore_index=True)
    agents.insert(0, "agent_id", np.arange(1, len(agents) + 1, dtype=np.int64))
    agents["random_key"] = rng.random(len(agents))
    agents = agents.sort_values("random_key", kind="stable").drop(columns="random_key")
    agents = agents.reset_index(drop=True)
    agents["agent_id"] = np.arange(1, len(agents) + 1, dtype=np.int64)
    return agents


def validate_agents(agents: pd.DataFrame, expected_sample_size: int) -> dict[str, float | int]:
    """Return key integrity and weighted-population checks."""
    if len(agents) != expected_sample_size:
        raise ValueError(f"expected {expected_sample_size} agents, got {len(agents)}")
    if agents["agent_id"].duplicated().any():
        raise ValueError("agent_id must be unique")
    if agents["sample_weight"].isna().any() or (agents["sample_weight"] <= 0).any():
        raise ValueError("all sample weights must be finite and positive")
    if not np.isfinite(agents["sample_weight"].to_numpy()).all():
        raise ValueError("sample weights must be finite")
    return {
        "agent_count": int(len(agents)),
        "weighted_population": float(agents["sample_weight"].sum()),
        "district_count": int(agents["district_id"].nunique()),
        "strata_count": int(
            agents[["district_id", "age_group", "gender_group"]]
            .drop_duplicates()
            .shape[0]
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Verified population strata CSV")
    parser.add_argument("--output", required=True, help="Output synthetic agents CSV")
    parser.add_argument("--sample-size", type=int, default=200_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    strata = load_strata(args.input)
    agents = generate_agents(strata, args.sample_size, args.seed)
    summary = validate_agents(agents, args.sample_size)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    agents.to_csv(output, index=False)
    print(f"Saved {summary['agent_count']:,} agents to {output}")
    print(f"Weighted population represented: {summary['weighted_population']:,.0f}")
    print(f"Districts: {summary['district_count']}; strata: {summary['strata_count']}")


if __name__ == "__main__":
    main()
