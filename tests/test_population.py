import numpy as np
import pandas as pd
import pytest

from src.population import allocate_proportional_counts, generate_agents, validate_agents


def sample_strata() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "district_id": [1, 1, 2, 2],
            "district_name": ["松山區", "松山區", "信義區", "信義區"],
            "age_group": ["20-39", "40+", "20-39", "40+"],
            "gender_group": ["A", "A", "B", "B"],
            "population_count": [100, 200, 300, 400],
        }
    )


def test_allocation_preserves_sample_size():
    result = allocate_proportional_counts(np.array([100, 200, 300, 400]), 200)
    assert result.sum() == 200
    assert (result > 0).all()


def test_generator_is_reproducible_and_weighted():
    strata = sample_strata()
    first = generate_agents(strata, sample_size=200, seed=7)
    second = generate_agents(strata, sample_size=200, seed=7)
    pd.testing.assert_frame_equal(first, second)
    summary = validate_agents(first, 200)
    assert summary["weighted_population"] == pytest.approx(1000.0)
    assert first["agent_id"].is_unique


def test_rejects_invalid_population():
    with pytest.raises(ValueError):
        allocate_proportional_counts(np.array([0, 0]), 10)
