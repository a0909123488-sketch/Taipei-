import numpy as np
import pytest

from src.simulation import (
    DISTRICTS,
    DISTRICT_GENDER,
    OFFICIAL_ELECTORS,
    generate_population,
    simulate,
    summarize,
)


def test_population_size_and_weighted_total():
    pop = generate_population(10_000, seed=123)
    assert len(pop.agent_id) == 10_000
    assert pop.agent_id.min() == 1
    assert pop.agent_id.max() == 10_000
    assert pop.weight.sum() == pytest.approx(OFFICIAL_ELECTORS)


def test_simulation_reproducible_and_probabilities():
    pop = generate_population(5_000, seed=10)
    a = simulate(pop, 0.7, ["A", "B"], [0.6, 0.4], seed=99, n_steps=10)
    b = simulate(pop, 0.7, ["A", "B"], [0.6, 0.4], seed=99, n_steps=10)
    assert np.array_equal(a.voted, b.voted)
    assert np.array_equal(a.choice, b.choice)
    assert len(a.frames) == 10
    assert summarize(a)["turnout"] == pytest.approx(np.average(a.voted, weights=pop.weight))


def test_rejects_invalid_shares():
    pop = generate_population(100, seed=1)
    with pytest.raises(ValueError):
        simulate(pop, 0.5, ["A", "B"], [0.8, 0.8])



def test_official_district_margins_are_represented():
    pop = generate_population(20_000, seed=88)
    assert len(DISTRICT_GENDER) == len(DISTRICTS) == 12
    for district_idx, (_, male, female) in enumerate(DISTRICT_GENDER):
        observed = pop.weight[pop.district == district_idx].sum()
        assert observed == pytest.approx(male + female, rel=1e-10)
    assert pop.weight.sum() == pytest.approx(OFFICIAL_ELECTORS)
