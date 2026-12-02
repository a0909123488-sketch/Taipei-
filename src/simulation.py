"""Synthetic agent election simulation.

The model uses only aggregate public population margins. It does not infer
individual political preferences from age, gender, district, or historical
aggregate vote totals. Candidate choice is drawn independently from scenario
probabilities supplied by the user.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
import pandas as pd

DISTRICTS = [
    "北投區", "士林區", "內湖區", "南港區",
    "松山區", "信義區", "中山區", "大同區",
    "中正區", "萬華區", "大安區", "文山區",
]

# Official 2026 Taipei City mayor-election electorate age/gender margins.
# Source: Central Election Commission, 115年各年齡層選舉人人數確定統計表.
AGE_GENDER = pd.DataFrame([
    ("20–29", 110174, 104403),
    ("30–39", 143112, 153102),
    ("40–49", 177055, 202945),
    ("50–59", 163937, 192148),
    ("60–69", 163225, 197576),
    ("70–79", 129786, 162946),
    ("80–89", 41922, 63125),
    ("90+", 9604, 16371),
], columns=["age_group", "male", "female"])

OFFICIAL_ELECTORS = 2_031_431


@dataclass
class AgentPopulation:
    agent_id: np.ndarray
    district: np.ndarray
    age_group: np.ndarray
    gender: np.ndarray
    weight: np.ndarray
    x: np.ndarray
    y: np.ndarray


@dataclass
class SimulationResult:
    population: AgentPopulation
    voted: np.ndarray
    choice: np.ndarray
    turnout_rate: float
    candidate_labels: list[str]
    candidate_shares: list[float]
    frames: list[dict]
    event_order: np.ndarray


def _largest_remainder(values: np.ndarray, n: int) -> np.ndarray:
    exact = values / values.sum() * n
    counts = np.floor(exact).astype(int)
    remainder = n - int(counts.sum())
    order = np.argsort(-(exact - counts), kind="stable")
    counts[order[:remainder]] += 1
    return counts


def generate_population(
    n_agents: int = 200_000,
    seed: int = 42,
    district_weights: list[float] | None = None,
) -> AgentPopulation:
    """Create synthetic agents using official citywide age/sex margins.

    District weights default to equal shares because the citywide CEC age/sex
    table does not provide a district × age × sex cross-tab. Users can supply
    official district electorate weights to replace this explicit assumption.
    """
    if n_agents < 1:
        raise ValueError("n_agents must be positive")
    rng = np.random.default_rng(seed)

    age_values: list[str] = []
    gender_values: list[str] = []
    counts: list[int] = []
    for row in AGE_GENDER.itertuples(index=False):
        for gender, count in (("男", row.male), ("女", row.female)):
            age_values.append(row.age_group)
            gender_values.append(gender)
            counts.append(int(count))

    allocations = _largest_remainder(np.asarray(counts, dtype=np.float64), n_agents)
    age = np.concatenate([
        np.repeat(age_values[i], int(k)) for i, k in enumerate(allocations) if k
    ])
    gender = np.concatenate([
        np.repeat(gender_values[i], int(k)) for i, k in enumerate(allocations) if k
    ])

    if district_weights is None:
        district_weights = [1.0] * len(DISTRICTS)
    weights = np.asarray(district_weights, dtype=np.float64)
    if len(weights) != len(DISTRICTS) or np.any(weights < 0) or weights.sum() <= 0:
        raise ValueError("district_weights must contain 12 non-negative values with positive sum")
    district_counts = _largest_remainder(weights, n_agents)
    district = np.concatenate([
        np.repeat(i, int(k)) for i, k in enumerate(district_counts) if k
    ])

    permutation = rng.permutation(n_agents)
    age, gender, district = age[permutation], gender[permutation], district[permutation]

    # Schematic 4×3 district layout for a fast mobile-friendly dot matrix.
    # These are visualization coordinates, not real GIS coordinates.
    cols = np.asarray([0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], dtype=float)
    rows = np.asarray([0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2], dtype=float)
    x = cols[district] + rng.uniform(0.08, 0.92, n_agents)
    y = rows[district] + rng.uniform(0.08, 0.92, n_agents)

    return AgentPopulation(
        agent_id=np.arange(1, n_agents + 1, dtype=np.int64),
        district=district,
        age_group=age,
        gender=gender,
        weight=np.full(n_agents, OFFICIAL_ELECTORS / n_agents, dtype=np.float64),
        x=x,
        y=y,
    )


def simulate(
    population: AgentPopulation,
    turnout_rate: float,
    candidate_labels: list[str],
    candidate_shares: list[float],
    seed: int = 42,
    n_steps: int = 40,
) -> SimulationResult:
    """Run one independent-agent scenario and produce cumulative snapshots."""
    if not 0 <= turnout_rate <= 1:
        raise ValueError("turnout_rate must be between 0 and 1")
    if len(candidate_labels) != len(candidate_shares) or not candidate_labels:
        raise ValueError("candidate labels and shares must have equal non-zero length")
    shares = np.asarray(candidate_shares, dtype=np.float64)
    if np.any(shares < 0) or not np.isclose(shares.sum(), 1.0, atol=1e-6):
        raise ValueError("candidate shares must be non-negative and sum to 1")
    if n_steps < 1:
        raise ValueError("n_steps must be positive")

    rng = np.random.default_rng(seed)
    n = len(population.agent_id)
    voted = rng.random(n) < turnout_rate
    choice = np.full(n, -1, dtype=np.int16)
    choice[voted] = rng.choice(len(shares), size=int(voted.sum()), p=shares)

    voter_indices = np.flatnonzero(voted)
    rng.shuffle(voter_indices)
    batches = np.array_split(voter_indices, n_steps)
    visible_voted = np.zeros(n, dtype=bool)
    frames: list[dict] = []
    cumulative = np.zeros(len(shares), dtype=np.float64)
    district_turnout = np.zeros(len(DISTRICTS), dtype=np.float64)
    district_total = np.bincount(
        population.district, weights=population.weight, minlength=len(DISTRICTS)
    )

    for step, batch in enumerate(batches, start=1):
        visible_voted[batch] = True
        for candidate_index in range(len(shares)):
            cumulative[candidate_index] = np.sum(
                population.weight[visible_voted & (choice == candidate_index)]
            )
        district_voted = np.bincount(
            population.district[visible_voted],
            weights=population.weight[visible_voted],
            minlength=len(DISTRICTS),
        )
        district_turnout = np.divide(
            district_voted, district_total,
            out=np.zeros_like(district_voted), where=district_total > 0
        )
        frames.append({
            "step": step,
            "weighted_votes": cumulative.copy(),
            "district_turnout": district_turnout.copy(),
            "voted_count": int(visible_voted.sum()),
        })

    return SimulationResult(
        population=population,
        voted=visible_voted,
        choice=choice,
        turnout_rate=turnout_rate,
        candidate_labels=candidate_labels,
        candidate_shares=shares.tolist(),
        frames=frames,
        event_order=voter_indices.copy(),
    )


def summarize(result: SimulationResult) -> dict:
    """Return weighted result totals and population counts."""
    pop = result.population
    totals = {
        label: float(pop.weight[result.voted & (result.choice == i)].sum())
        for i, label in enumerate(result.candidate_labels)
    }
    total_electors = float(pop.weight.sum())
    turnout = float(pop.weight[result.voted].sum() / total_electors)
    return {
        "agents": int(len(pop.agent_id)),
        "represented_electors": total_electors,
        "voted_electors": float(pop.weight[result.voted].sum()),
        "turnout": turnout,
        "candidate_votes": totals,
    }
