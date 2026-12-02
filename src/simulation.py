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

# CEC 2026 Taipei City mayor-election electorate by district and sex.
# District totals and sex margins are official; district-age-sex joint cells
# are estimated by applying the citywide age distribution within each sex.
DISTRICT_GENDER = [
    ("北投區", 91639, 105195),
    ("士林區", 102369, 114926),
    ("內湖區", 101728, 117733),
    ("南港區", 44859, 49845),
    ("松山區", 69074, 83491),
    ("信義區", 79109, 92619),
    ("中山區", 80543, 99421),
    ("大同區", 45970, 51922),
    ("中正區", 52767, 61937),
    ("萬華區", 70163, 77095),
    ("大安區", 102083, 125193),
    ("文山區", 98511, 113239),
]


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
    """Use official district × sex margins and estimate district-age-sex cells.

    Official district electorate and district sex counts are used exactly.
    Within each sex, citywide age proportions are applied to every district.
    """
    if n_agents < 1:
        raise ValueError("n_agents must be positive")
    rng = np.random.default_rng(seed)
    city_gender_totals = {
        "男": int(AGE_GENDER["male"].sum()),
        "女": int(AGE_GENDER["female"].sum()),
    }

    if district_weights is None:
        district_male = np.asarray([row[1] for row in DISTRICT_GENDER], dtype=float)
        district_female = np.asarray([row[2] for row in DISTRICT_GENDER], dtype=float)
    else:
        weights = np.asarray(district_weights, dtype=np.float64)
        if len(weights) != len(DISTRICTS) or np.any(weights < 0) or weights.sum() <= 0:
            raise ValueError("district_weights must contain 12 non-negative values with positive sum")
        totals = weights / weights.sum() * OFFICIAL_ELECTORS
        male_share = np.asarray([
            row[1] / (row[1] + row[2]) for row in DISTRICT_GENDER
        ])
        district_male = totals * male_share
        district_female = totals - district_male

    strata: list[tuple[int, str, str, float]] = []
    for district_idx in range(len(DISTRICTS)):
        for gender, district_gender_total, source_col in (
            ("男", district_male[district_idx], "male"),
            ("女", district_female[district_idx], "female"),
        ):
            denominator = city_gender_totals[gender]
            for age_row in AGE_GENDER.itertuples(index=False):
                city_age_gender = float(getattr(age_row, source_col))
                estimated_cell = district_gender_total * city_age_gender / denominator
                if estimated_cell > 0:
                    strata.append((district_idx, age_row.age_group, gender, estimated_cell))

    cell_populations = np.asarray([row[3] for row in strata], dtype=np.float64)
    allocations = _largest_remainder(cell_populations, n_agents)
    district_parts, age_parts, gender_parts, weight_parts = [], [], [], []
    for row, count in zip(strata, allocations):
        district_idx, age_group, gender, population_count = row
        if count <= 0:
            continue
        district_parts.append(np.full(int(count), district_idx, dtype=np.int16))
        age_parts.append(np.repeat(age_group, int(count)))
        gender_parts.append(np.repeat(gender, int(count)))
        weight_parts.append(np.full(int(count), population_count / int(count)))

    district = np.concatenate(district_parts)
    age = np.concatenate(age_parts)
    gender = np.concatenate(gender_parts)
    agent_weight = np.concatenate(weight_parts)
    permutation = rng.permutation(n_agents)
    district, age, gender = district[permutation], age[permutation], gender[permutation]
    agent_weight = agent_weight[permutation]

    # Schematic 4×3 district layout; these are not real GIS coordinates.
    cols = np.asarray([0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3], dtype=float)
    rows = np.asarray([0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2], dtype=float)
    x = cols[district] + rng.uniform(0.08, 0.92, n_agents)
    y = rows[district] + rng.uniform(0.08, 0.92, n_agents)

    return AgentPopulation(
        agent_id=np.arange(1, n_agents + 1, dtype=np.int64),
        district=district,
        age_group=age,
        gender=gender,
        weight=agent_weight,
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
    if any(not label.strip() for label in candidate_labels) or len(set(candidate_labels)) != len(candidate_labels):
        raise ValueError("candidate labels must be non-empty and unique")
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
