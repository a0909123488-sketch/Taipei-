"""Import normalized, source-attributed election result CSV rows into PostgreSQL."""
from __future__ import annotations

import argparse
import os

import pandas as pd
import psycopg

DISTRICT_IDS = {
    "北投區": 1, "士林區": 2, "內湖區": 3, "南港區": 4,
    "松山區": 5, "信義區": 6, "中山區": 7, "大同區": 8,
    "中正區": 9, "萬華區": 10, "大安區": 11, "文山區": 12,
}
REQUIRED = {
    "election_year", "election_type", "district_name", "candidate_name",
    "votes", "source_url",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", help="Normalized CEC CSV")
    args = parser.parse_args()
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        raise SystemExit("Set DATABASE_URL before importing results.")

    frame = pd.read_csv(args.csv_path)
    missing = REQUIRED.difference(frame.columns)
    if missing:
        raise SystemExit(f"Missing columns: {sorted(missing)}")
    if frame[list(REQUIRED)].isna().any().any():
        raise SystemExit("Required fields contain blank values.")
    unknown = sorted(set(frame["district_name"]) - set(DISTRICT_IDS))
    if unknown:
        raise SystemExit(f"Unknown Taipei district names: {unknown}")

    frame["election_year"] = pd.to_numeric(frame["election_year"], errors="raise").astype(int)
    frame["votes"] = pd.to_numeric(frame["votes"], errors="raise").astype(int)
    if (frame["votes"] < 0).any():
        raise SystemExit("Votes cannot be negative.")

    with psycopg.connect(dsn) as conn:
        with conn.cursor() as cur:
            for (year, election_type), group in frame.groupby(["election_year", "election_type"]):
                source_urls = sorted(group["source_url"].astype(str).unique())
                if len(source_urls) != 1:
                    raise SystemExit(
                        f"Each election group must have exactly one source_url: {year} {election_type}"
                    )
                source_url = source_urls[0]
                cur.execute(
                    """INSERT INTO data_sources (source_name, source_url, publisher, notes)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT DO NOTHING
                       RETURNING source_id""",
                    (f"{year} {election_type} 選舉結果", source_url, "中央選舉委員會",
                     "Imported from user-supplied normalized CSV; verify original CEC source."),
                )
                row = cur.fetchone()
                if row:
                    source_id = row[0]
                else:
                    cur.execute(
                        "SELECT source_id FROM data_sources WHERE source_url = %s ORDER BY source_id LIMIT 1",
                        (source_url,),
                    )
                    source_id = cur.fetchone()[0]

                district_electorates = []
                if "electorate" in group.columns:
                    for _, district_group in group.groupby("district_name"):
                        values = pd.to_numeric(
                            district_group["electorate"], errors="coerce"
                        ).dropna()
                        if not values.empty:
                            district_electorates.append(int(values.iloc[0]))
                total_electors = sum(district_electorates) if district_electorates else None

                cur.execute(
                    """INSERT INTO elections
                       (election_year, election_type, total_electors, source_id)
                       VALUES (%s, %s, %s, %s)
                       ON CONFLICT (election_year, election_type)
                       DO UPDATE SET total_electors = COALESCE(EXCLUDED.total_electors,
                                                               elections.total_electors),
                                     source_id = EXCLUDED.source_id
                       RETURNING election_id""",
                    (int(year), str(election_type), total_electors, source_id),
                )
                election_id = cur.fetchone()[0]

                for row in group.to_dict("records"):
                    district_id = DISTRICT_IDS[row["district_name"]]
                    cur.execute(
                        """INSERT INTO candidates (election_id, candidate_name, party_name)
                           VALUES (%s, %s, %s)
                           ON CONFLICT (election_id, candidate_name)
                           DO UPDATE SET party_name = EXCLUDED.party_name
                           RETURNING candidate_id""",
                        (election_id, str(row["candidate_name"]),
                         None if pd.isna(row.get("party_name")) else str(row["party_name"])),
                    )
                    candidate_id = cur.fetchone()[0]

                    def optional_integer(field: str):
                        value = row.get(field)
                        return None if value is None or pd.isna(value) else int(value)

                    def optional_rate(field: str):
                        value = row.get(field)
                        return None if value is None or pd.isna(value) else float(value)

                    cur.execute(
                        """INSERT INTO election_results
                           (election_id, district_id, candidate_id, votes,
                            valid_votes, invalid_votes, turnout_rate, source_id)
                           VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                           ON CONFLICT (election_id, district_id, candidate_id)
                           DO UPDATE SET votes = EXCLUDED.votes,
                             valid_votes = EXCLUDED.valid_votes,
                             invalid_votes = EXCLUDED.invalid_votes,
                             turnout_rate = EXCLUDED.turnout_rate,
                             source_id = EXCLUDED.source_id""",
                        (
                            election_id, district_id, candidate_id, int(row["votes"]),
                            optional_integer("valid_votes"), optional_integer("invalid_votes"),
                            optional_rate("turnout_rate"), source_id,
                        ),
                    )
    print(f"Imported {len(frame):,} candidate-district result rows.")


if __name__ == "__main__":
    main()
