"""Optional PostgreSQL persistence for simulation metadata and aggregate snapshots."""
from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

import numpy as np
import pandas as pd
import psycopg
from psycopg.types.json import Jsonb

from src.simulation import DISTRICTS, SimulationResult


def save_simulation(result: SimulationResult, seed: int, parameters: dict) -> str | None:
    """Persist run metadata and district-level aggregate snapshots when DATABASE_URL exists.

    Individual synthetic-agent states stay in memory in this MVP; only aggregate
    snapshots and run metadata are persisted to avoid large unnecessary writes.
    """
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        return None

    run_id = str(uuid4())
    pop = result.population
    n_districts = len(DISTRICTS)
    district_total = np.bincount(
        pop.district, weights=pop.weight, minlength=n_districts
    )
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO simulation_runs
                   (run_id, model_version, random_seed, agent_count, parameter_json,
                    status, started_at, completed_at, notes)
                   VALUES (%s, %s, %s, %s, %s, 'completed', %s, %s, %s)""",
                (
                    run_id, "mvp-0.1", int(seed), len(pop.agent_id),
                    Jsonb(parameters),
                    datetime.now(timezone.utc), datetime.now(timezone.utc),
                    "Aggregate snapshots only; individual agent states were not persisted.",
                ),
            )
            rows = []
            for frame in result.frames:
                rates = frame["district_turnout"]
                for district_id, rate in enumerate(rates, start=1):
                    rows.append((
                        run_id, int(frame["step"]), district_id,
                        "__turnout__", 0.0, float(rate),
                    ))

            # Final district × candidate weighted votes.
            for district_id in range(n_districts):
                district_mask = pop.district == district_id
                for candidate_idx, label in enumerate(result.candidate_labels):
                    votes = float(pop.weight[
                        district_mask & result.voted & (result.choice == candidate_idx)
                    ].sum())
                    rows.append((
                        run_id, len(result.frames), district_id + 1,
                        label, votes, 0.0,
                    ))

            cur.executemany(
                """INSERT INTO simulation_snapshots
                   (run_id, time_step, district_id, candidate_label,
                    weighted_votes, weighted_turnout)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                rows,
            )
    return run_id


def load_historical_results() -> pd.DataFrame:
    """Load normalized district-level historical results from PostgreSQL."""
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        return pd.DataFrame()
    query = """
        SELECT e.election_year, e.election_type, d.district_name,
               c.candidate_name, c.party_name, r.votes, r.valid_votes,
               r.invalid_votes, r.turnout_rate
        FROM election_results AS r
        JOIN elections AS e ON e.election_id = r.election_id
        JOIN districts AS d ON d.district_id = r.district_id
        JOIN candidates AS c ON c.candidate_id = r.candidate_id
        ORDER BY e.election_year, e.election_type, d.district_id, r.votes DESC
    """
    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            rows = cur.fetchall()
            columns = [item.name for item in cur.description]
    return pd.DataFrame(rows, columns=columns)
