
# Prepares the raw CSV for loading into Postgres.

from pathlib import Path

import pandas as pd

RAW_PATH = Path("data/raw/cleaned_indian_startup_funding.csv")
OUT_PATH = Path("data/processed/funding_clean.parquet")


def split_investors(value):
    if pd.isna(value):
        return []
    return [name.strip() for name in value.split(",") if name.strip()]


def main():
    df = pd.read_csv(RAW_PATH)

    df_clean = pd.DataFrame({
        "startup_name": df["Startup"],
        "sector": df["Industry"],
        "city": df["City"],
        "round_type": df["InvestmentType"],
        "amount_usd": df["InvestmentAmount_USD"],
        "round_date": pd.to_datetime(df["Date"]),
        "investors": df["Investors"].apply(split_investors),
    })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_parquet(OUT_PATH, index=False)
    print(f"Wrote {len(df_clean)} rows to {OUT_PATH}")


if __name__ == "__main__":
    main()
