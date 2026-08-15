# Indian Startup Funding Dashboard

An end-to-end analytics project on Indian startup funding data (2020–2024): loading
data into PostgreSQL, writing SQL analysis (window functions, CTEs, outlier detection),
and shipping an interactive Streamlit dashboard.

**Live demo:** https://india-vc-deal-flow.streamlit.app/

## Architecture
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

### 2. Install Python deps

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\Activate
pip install -r requirements.txt
```

### 3. Set up Postgres

If you already have PostgreSQL installed locally, just create the database:

```bash
psql -U postgres -c "CREATE DATABASE startup_funding;"
```

Copy the env template and update it with your own credentials:

```bash
cp .env.example .env
```

(No local Postgres? `docker compose up -d db` spins one up instead — see `docker-compose.yml`.)

### 4. Run the pipeline

```bash
# Create tables
psql -U postgres -d startup_funding -f db/schema.sql

# Clean raw data
python etl/clean_data.py

# Load cleaned data into Postgres
python etl/load_to_db.py

# Pre-compute analysis results (keeps the dashboard fast)
python analysis/run_analysis.py
```

### 5. Launch the dashboard

```bash
streamlit run app/app.py
```

## What this project demonstrates

- **Data engineering**: ETL pipeline turning a raw CSV into a normalized relational schema
- **SQL**: CTEs, window functions (`LAG` for YoY growth), `PERCENTILE_CONT` for outlier detection
- **Database design**: star schema (fact table + dimension tables) instead of a flat CSV
- **Statistics**: IQR-based outlier detection for mega-deals
- **Dashboarding**: interactive filters, KPI cards, drill-down tables (Streamlit + Plotly)
- **Engineering practice**: reproducible pipeline, cached analysis layer, Dockerized setup

## Next steps / stretch goals

- Investor co-investment network graph (NetworkX + Plotly)
- Sector funding forecasting
- Deploy to Streamlit Community Cloud with a hosted Postgres instance (Neon)