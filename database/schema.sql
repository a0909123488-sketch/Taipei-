-- Taipei Election ABM - PostgreSQL schema
-- Store public aggregate observations separately from synthetic agents and model outputs.

CREATE TABLE IF NOT EXISTS data_sources (
    source_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    publisher TEXT,
    publication_date DATE,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    data_version TEXT,
    license_note TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS districts (
    district_id SMALLINT PRIMARY KEY,
    district_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS elections (
    election_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    election_year SMALLINT NOT NULL,
    election_type TEXT NOT NULL,
    election_date DATE,
    total_electors BIGINT CHECK (total_electors IS NULL OR total_electors >= 0),
    source_id BIGINT REFERENCES data_sources(source_id),
    UNIQUE (election_year, election_type)
);

CREATE TABLE IF NOT EXISTS candidates (
    candidate_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    election_id BIGINT NOT NULL REFERENCES elections(election_id),
    candidate_name TEXT NOT NULL,
    party_name TEXT,
    UNIQUE (election_id, candidate_name)
);

CREATE TABLE IF NOT EXISTS election_results (
    result_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    election_id BIGINT NOT NULL REFERENCES elections(election_id),
    district_id SMALLINT NOT NULL REFERENCES districts(district_id),
    candidate_id BIGINT NOT NULL REFERENCES candidates(candidate_id),
    votes BIGINT NOT NULL CHECK (votes >= 0),
    valid_votes BIGINT CHECK (valid_votes IS NULL OR valid_votes >= 0),
    invalid_votes BIGINT CHECK (invalid_votes IS NULL OR invalid_votes >= 0),
    turnout_rate NUMERIC(8, 6) CHECK (turnout_rate IS NULL OR turnout_rate BETWEEN 0 AND 1),
    source_id BIGINT REFERENCES data_sources(source_id),
    UNIQUE (election_id, district_id, candidate_id)
);

CREATE TABLE IF NOT EXISTS population_strata (
    strata_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    district_id SMALLINT NOT NULL REFERENCES districts(district_id),
    age_group TEXT NOT NULL,
    gender_group TEXT NOT NULL,
    population_count BIGINT NOT NULL CHECK (population_count >= 0),
    source_id BIGINT REFERENCES data_sources(source_id),
    is_estimated BOOLEAN NOT NULL DEFAULT FALSE,
    estimation_method TEXT,
    UNIQUE (district_id, age_group, gender_group),
    CHECK (NOT is_estimated OR estimation_method IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS simulation_runs (
    run_id UUID PRIMARY KEY,
    model_version TEXT NOT NULL,
    random_seed BIGINT NOT NULL,
    agent_count INTEGER NOT NULL CHECK (agent_count > 0),
    parameter_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    status TEXT NOT NULL CHECK (status IN ('pending', 'running', 'completed', 'failed')),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS agent_profiles (
    agent_id BIGINT PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES simulation_runs(run_id) ON DELETE CASCADE,
    strata_id BIGINT REFERENCES population_strata(strata_id),
    district_id SMALLINT NOT NULL REFERENCES districts(district_id),
    age_group TEXT NOT NULL,
    gender_group TEXT NOT NULL,
    sample_weight DOUBLE PRECISION NOT NULL CHECK (sample_weight > 0),
    x_coord DOUBLE PRECISION,
    y_coord DOUBLE PRECISION
);

CREATE INDEX IF NOT EXISTS idx_agent_profiles_run_district
    ON agent_profiles (run_id, district_id);

CREATE TABLE IF NOT EXISTS simulation_agent_states (
    run_id UUID NOT NULL REFERENCES simulation_runs(run_id) ON DELETE CASCADE,
    agent_id BIGINT NOT NULL REFERENCES agent_profiles(agent_id) ON DELETE CASCADE,
    voted BOOLEAN NOT NULL DEFAULT FALSE,
    vote_choice TEXT,
    PRIMARY KEY (run_id, agent_id)
);

CREATE TABLE IF NOT EXISTS simulation_snapshots (
    snapshot_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES simulation_runs(run_id) ON DELETE CASCADE,
    time_step INTEGER NOT NULL CHECK (time_step >= 0),
    district_id SMALLINT NOT NULL REFERENCES districts(district_id),
    candidate_label TEXT NOT NULL,
    weighted_votes DOUBLE PRECISION NOT NULL DEFAULT 0,
    weighted_turnout DOUBLE PRECISION NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (run_id, time_step, district_id, candidate_label)
);
