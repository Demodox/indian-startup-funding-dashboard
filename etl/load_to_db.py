
# Load data/processed/funding_clean.parquet into the PostgreSQL star schema


import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/startup_funding"
)
CLEAN_PATH = Path("data/processed/funding_clean.parquet")


def get_or_create_ids(engine, table: str, id_col: str, name_col: str, values: set) -> dict:
    """Upsert distinct values into a dimension table, return {value: id} map."""
    values = {v for v in values if v}
    if not values:
        return {}
    with engine.begin() as conn:
        existing = pd.read_sql(text(f"SELECT {id_col}, {name_col} FROM {table}"), conn)
        existing_map = dict(zip(existing[name_col], existing[id_col]))

        new_values = values - set(existing_map.keys())
        if new_values:
            conn.execute(
                text(f"INSERT INTO {table} ({name_col}) VALUES (:v) ON CONFLICT DO NOTHING"),
                [{"v": v} for v in new_values],
            )
            refreshed = pd.read_sql(text(f"SELECT {id_col}, {name_col} FROM {table}"), conn)
            existing_map = dict(zip(refreshed[name_col], refreshed[id_col]))
    return existing_map


def main():
    if not CLEAN_PATH.exists():
        raise FileNotFoundError(f"{CLEAN_PATH} not found. Run etl/clean_data.py first.")

    df = pd.read_parquet(CLEAN_PATH)
    engine = create_engine(DATABASE_URL)

    print("Loading dimension tables...")
    sector_map = get_or_create_ids(engine, "sectors", "sector_id", "sector_name", set(df["sector"].dropna()))
    city_map = get_or_create_ids(engine, "cities", "city_id", "city_name", set(df["city"].dropna()))

    all_investors = {inv for lst in df["investors"] for inv in lst}
    investor_map = get_or_create_ids(engine, "investors", "investor_id", "investor_name", all_investors)

    print(f"  {len(sector_map)} sectors, {len(city_map)} cities, {len(investor_map)} investors")

    print("Loading startups...")
    startups_df = df[["startup_name", "sector", "city"]].drop_duplicates()
    startups_df = startups_df.assign(
        sector_id=startups_df["sector"].map(sector_map),
        city_id=startups_df["city"].map(city_map),
    )[["startup_name", "sector_id", "city_id"]]

    with engine.begin() as conn:
        startups_df.to_sql("_startups_staging", conn, if_exists="replace", index=False)
        conn.execute(text("""
            INSERT INTO startups (startup_name, sector_id, city_id)
            SELECT startup_name, sector_id, city_id FROM _startups_staging
            ON CONFLICT (startup_name, sector_id, city_id) DO NOTHING
        """))
        conn.execute(text("DROP TABLE _startups_staging"))
        startup_lookup = pd.read_sql(
            text("SELECT startup_id, startup_name, sector_id, city_id FROM startups"), conn
        )

    print(f"  {len(startup_lookup)} unique startups")

    print("Loading funding rounds...")
    merged = df.merge(
        startup_lookup,
        left_on=["startup_name", df["sector"].map(sector_map), df["city"].map(city_map)],
        right_on=["startup_name", "sector_id", "city_id"],
        how="left",
    )

    rounds_df = merged[["startup_id", "round_type", "amount_usd", "round_date"]].copy()
    rounds_df["round_date"] = pd.to_datetime(rounds_df["round_date"]).dt.date

    with engine.begin() as conn:
        rounds_df.to_sql("funding_rounds", conn, if_exists="append", index=False)

    print(f"  {len(rounds_df)} funding rounds loaded")

    print("Loading round <-> investor links...")
    # Re-fetch rounds with their generated IDs (assumes append order preserved;
    # for production use, add a natural key or return IDs from the insert instead)
    with engine.connect() as conn:
        loaded_rounds = pd.read_sql(text("SELECT round_id FROM funding_rounds ORDER BY round_id"), conn)

    links = []
    round_ids = loaded_rounds["round_id"].tail(len(merged)).reset_index(drop=True)
    for round_id, investors in zip(round_ids, merged["investors"]):
        for inv in investors:
            inv_id = investor_map.get(inv)
            if inv_id:
                links.append({"round_id": round_id, "investor_id": inv_id})

    if links:
        with engine.begin() as conn:
            conn.execute(
                text("INSERT INTO round_investors (round_id, investor_id) VALUES (:round_id, :investor_id) ON CONFLICT DO NOTHING"),
                links,
            )
    print(f"  {len(links)} round-investor links loaded")
    print("Done.")


if __name__ == "__main__":
    main()
