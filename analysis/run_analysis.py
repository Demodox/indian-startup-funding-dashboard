
import os
import re
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://postgres:711303@localhost:5432/startup_funding"
)
QUERIES_PATH = Path("analysis/queries.sql")
OUT_DIR = Path("data/processed")


def parse_named_queries(sql_text: str) -> dict:
    """Split queries.sql into {name: query} using '-- name: X' markers."""
    blocks = re.split(r"-- name:\s*(\w+)", sql_text)
    # blocks[0] is preamble before first marker; then alternates name, query, name, query...
    queries = {}
    for i in range(1, len(blocks), 2):
        name = blocks[i].strip()
        query = blocks[i + 1].strip()
        queries[name] = query
    return queries


def main():
    sql_text = QUERIES_PATH.read_text()
    queries = parse_named_queries(sql_text)
    print(f"Found {len(queries)} named queries: {list(queries)}")

    engine = create_engine(DATABASE_URL)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    with engine.connect() as conn:
        for name, query in queries.items():
            df = pd.read_sql(text(query), conn)
            out_path = OUT_DIR / f"{name}.parquet"
            df.to_parquet(out_path, index=False)
            print(f"  {name}: {len(df)} rows -> {out_path}")

    print("Analysis cache refreshed.")


if __name__ == "__main__":
    main()
