# Indian Startup Funding / VC Deal Flow Analytics Dashboard

An end-to-end analytics project on Indian startup funding data (2015–2023): cleaning
messy real-world data, modeling it in PostgreSQL, writing SQL analysis (window functions,
CTEs, outlier detection), and shipping an interactive Streamlit dashboard.

## Architecture

```
Raw CSVs  →  ETL (clean/normalize)  →  PostgreSQL  →  SQL analysis  →  Streamlit dashboard
```

See `ARCHITECTURE.md` for the full breakdown of each layer.

## Project structure

```
startup-funding-dashboard/
├── data/
│   ├── raw/              # original Kaggle CSV goes here
│   └── processed/        # cleaned output (parquet/csv), git-ignored
├── db/
│   └── schema.sql        # star-schema table definitions
├── etl/
│   ├── clean_data.py     # cleaning + normalization
│   └── load_to_db.py     # loads cleaned data into Postgres
├── analysis/
│   ├── queries.sql       # reusable SQL: YoY growth, top investors, etc.
│   └── run_analysis.py   # runs queries.sql, caches results as parquet
├── app/
│   └── app.py            # Streamlit dashboard
├── docker-compose.yml     # Postgres + app services
├── requirements.txt
├── .env.example
└── ARCHITECTURE.md
```

## Setup

### 1. Get the data

This project uses `cleaned_indian_startup_funding.csv` (2020–2024 Indian startup
funding rounds — startup, sector, city, investors, round type, amount, date).
Place it at:

```
data/raw/cleaned_indian_startup_funding.csv
```

Since this file is already clean (no missing values, consistent formats),
`etl/clean_data.py` just renames columns and splits the investors string into a
list — no messy-data handling needed. If you swap in a different/raw dataset later,
you'll want a more defensive cleaning step (see the note at the bottom of this file).

### 2. Start Postgres

```bash
cp .env.example .env
docker compose up -d db
```

### 3. Install Python deps

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Run the pipeline

```bash
# Clean raw data
python etl/clean_data.py

# Create tables
psql "$DATABASE_URL" -f db/schema.sql
# or: docker compose exec -T db psql -U postgres -d startup_funding -f - < db/schema.sql

# Load cleaned data into Postgres
python etl/load_to_db.py

# Pre-compute analysis results (optional but recommended — keeps the dashboard fast)
python analysis/run_analysis.py
```

### 5. Launch the dashboard

```bash
streamlit run app/app.py
```

Or run everything in Docker:

```bash
docker compose up --build
```

## What this project demonstrates

- **Data engineering**: deduplication, currency/format normalization, entity resolution
  on messy startup/investor names
- **SQL**: CTEs, window functions (`RANK`, `LAG` for YoY growth), aggregate pivots
- **Statistics**: IQR-based outlier detection for mega-deals, correlation analysis
- **Dashboarding**: interactive filters, KPI cards, drill-down tables (Streamlit + Plotly)
- **Engineering practice**: Dockerized Postgres, reproducible ETL, cached analysis layer

## Next steps / stretch goals

- Investor co-investment network graph (NetworkX + Plotly)
- Sector funding forecasting (ties into your time-series project)
- Deploy to Hugging Face Spaces (same pattern as MedLex QA)

## Note on data cleaning

`etl/clean_data.py` is intentionally simple because the source CSV is already
clean. If you later swap in a rawer dataset (missing amounts, inconsistent
sector names, duplicate rows, etc.), you'd want to add back: text normalization,
sector/city alias mapping, amount parsing (strip currency symbols/handle
"Undisclosed"), and deduplication — before the load step.
