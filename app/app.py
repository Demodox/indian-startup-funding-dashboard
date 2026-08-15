"""
Indian Startup Funding / VC Deal Flow Analytics Dashboard
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Indian Startup Funding Dashboard", layout="wide")

DATA_DIR = Path("data/processed")


@st.cache_data
def load(name: str) -> pd.DataFrame:
    path = DATA_DIR / f"{name}.parquet"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_parquet(path)


st.title("Indian startup funding & VC deal flow")
st.caption("2015–2024 · cleaned via ETL pipeline · analysis pre-computed in PostgreSQL")

kpi = load("kpi_summary")
yoy = load("yoy_sector_growth")
investors = load("top_investors")
cities = load("city_concentration")
stages = load("round_stage_distribution")
outliers = load("mega_deal_outliers")

if kpi.empty:
    st.warning(
        "No analysis cache found. Run the pipeline first:\n\n"
        "```\npython etl/clean_data.py\npython etl/load_to_db.py\npython analysis/run_analysis.py\n```"
    )
    st.stop()

# KPI cards 
row = kpi.iloc[0]
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total funding", f"${row['total_funding']:,.0f}")
c2.metric("Total deals", f"{row['total_deals']:,.0f}")
c3.metric("Avg ticket size", f"${row['avg_ticket_size']:,.0f}")
c4.metric("Unique startups", f"{row['unique_startups']:,.0f}")

st.divider()

# Sidebar filters (applied to the sector trend chart)
st.sidebar.header("Filters")
if not yoy.empty:
    sector_options = sorted(yoy["sector_name"].dropna().unique())
    selected_sectors = st.sidebar.multiselect("Sectors", sector_options, default=sector_options[:5])
else:
    selected_sectors = []

# Sector funding trend 
st.subheader("Funding trend by sector")
if not yoy.empty and selected_sectors:
    filtered = yoy[yoy["sector_name"].isin(selected_sectors)]
    fig = px.line(
        filtered, x="year", y="total_funding", color="sector_name",
        markers=True, labels={"total_funding": "Total funding (USD)", "year": "Year"},
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("Select at least one sector in the sidebar.")

left, right = st.columns(2)

with left:
    st.subheader("Top investors by capital deployed")
    if not investors.empty:
        fig = px.bar(
            investors.head(15).sort_values("total_deployed"),
            x="total_deployed", y="investor_name", orientation="h",
            labels={"total_deployed": "Total deployed (USD)", "investor_name": ""},
        )
        st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("City-wise funding concentration")
    if not cities.empty:
        fig = px.pie(
            cities.head(10), names="city_name", values="total_funding", hole=0.4,
        )
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Funding stage distribution")
if not stages.empty:
    fig = px.bar(
        stages, x="round_type", y="total_funding",
        labels={"round_type": "Round type", "total_funding": "Total funding (USD)"},
    )
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Mega-deal outliers")
st.caption("Rounds beyond 1.5× IQR above the 75th percentile of deal size.")
if not outliers.empty:
    st.dataframe(outliers, use_container_width=True, hide_index=True)
else:
    st.info("No outlier data available.")
