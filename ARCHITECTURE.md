# Architecture

## 1. Raw data sources
Kaggle "Indian Startup Funding" CSV(s), 2015–2024. Optionally add a second source later
for wider investor/sector coverage.

## 2. Ingestion & cleaning (`etl/clean_data.py`)
- Load raw CSV with pandas
- Parse funding amounts (strip currency symbols, handle "Undisclosed", convert to a
  single numeric column in INR or USD)
- Normalize sector names via a mapping dict (fuzzy-matched variants → canonical name)
- Normalize city names (typos, alternate spellings)
- Deduplicate rows (same startup + round + date)
- Split multi-investor strings into a normalized investor list
- Output: `data/processed/funding_clean.parquet`

## 3. Storage layer (`db/schema.sql`)
PostgreSQL star schema:
- `startups` — dimension: startup name, sector_id, city_id
- `sectors`, `cities`, `investors` — dimension tables
- `funding_rounds` — fact table: startup_id, round_type, amount_usd, date
- `round_investors` — bridge table (many-to-many rounds ↔ investors)

This normalization is what makes the SQL analysis layer (joins, window functions)
actually meaningful instead of just grouping a flat CSV.

## 4. Analysis layer (`analysis/queries.sql`, `analysis/run_analysis.py`)
Pre-written SQL covering:
- YoY funding growth by sector (window function: `LAG() OVER (PARTITION BY sector ORDER BY year)`)
- Top investors by deal count and total capital deployed
- City-wise funding concentration (% of total)
- Round-stage funding distribution (seed → Series A → ... )
- Mega-deal outliers via IQR on `amount_usd`

`run_analysis.py` executes these against Postgres and caches results as parquet in
`data/processed/`, so the Streamlit app never runs expensive queries live.

## 5. Dashboard layer (`app/app.py`)
Streamlit + Plotly, reading from cached analysis parquet files (falls back to live
Postgres queries if cache is missing):
- Sidebar filters: year range, sector, city, funding stage
- KPI cards: total funding, deal count, avg ticket size, YoY growth %
- Sector funding trend line, city bubble chart, top-investors bar chart
- Searchable drill-down table of individual rounds

## Why this shape (vs. a single notebook)
Separating ETL → storage → analysis → dashboard means each stage is independently
testable and re-runnable, the dashboard stays fast (no live heavy joins per click),
and the project reads as production-shaped rather than a one-off notebook — the same
pattern used in FraudShield's FastAPI/Docker/CI setup, adapted for analytics instead
of model serving.
