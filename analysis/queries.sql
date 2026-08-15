-- name: yoy_sector_growth
-- Year-over-year funding growth by sector, using a window function (LAG)
SELECT
    s.sector_name,
    fr.year,
    SUM(fr.amount_usd) AS total_funding,
    LAG(SUM(fr.amount_usd)) OVER (PARTITION BY s.sector_name ORDER BY fr.year) AS prev_year_funding,
    ROUND(
        (SUM(fr.amount_usd) - LAG(SUM(fr.amount_usd)) OVER (PARTITION BY s.sector_name ORDER BY fr.year))
        / NULLIF(LAG(SUM(fr.amount_usd)) OVER (PARTITION BY s.sector_name ORDER BY fr.year), 0) * 100,
        1
    ) AS yoy_growth_pct
FROM funding_rounds fr
JOIN startups st ON st.startup_id = fr.startup_id
JOIN sectors s ON s.sector_id = st.sector_id
WHERE fr.amount_usd IS NOT NULL
GROUP BY s.sector_name, fr.year
ORDER BY s.sector_name, fr.year;


-- name: top_investors
-- Top investors by deal count and total capital deployed
SELECT
    i.investor_name,
    COUNT(DISTINCT ri.round_id) AS deal_count,
    SUM(fr.amount_usd) AS total_deployed
FROM round_investors ri
JOIN investors i ON i.investor_id = ri.investor_id
JOIN funding_rounds fr ON fr.round_id = ri.round_id
WHERE fr.amount_usd IS NOT NULL
GROUP BY i.investor_name
ORDER BY total_deployed DESC
LIMIT 25;


-- name: city_concentration
-- City-wise share of total funding
SELECT
    c.city_name,
    SUM(fr.amount_usd) AS total_funding,
    COUNT(DISTINCT fr.round_id) AS deal_count,
    ROUND(100.0 * SUM(fr.amount_usd) / SUM(SUM(fr.amount_usd)) OVER (), 1) AS pct_of_total
FROM funding_rounds fr
JOIN startups st ON st.startup_id = fr.startup_id
JOIN cities c ON c.city_id = st.city_id
WHERE fr.amount_usd IS NOT NULL
GROUP BY c.city_name
ORDER BY total_funding DESC;


-- name: round_stage_distribution
-- Deal count and capital by funding stage
SELECT
    round_type,
    COUNT(*) AS deal_count,
    SUM(amount_usd) AS total_funding,
    ROUND(AVG(amount_usd), 0) AS avg_ticket_size
FROM funding_rounds
WHERE amount_usd IS NOT NULL AND round_type IS NOT NULL
GROUP BY round_type
ORDER BY total_funding DESC;


-- name: mega_deal_outliers
-- Rounds beyond 1.5x IQR above Q3 — flagged as mega-deal outliers
WITH stats AS (
    SELECT
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY amount_usd) AS q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY amount_usd) AS q3
    FROM funding_rounds
    WHERE amount_usd IS NOT NULL
)
SELECT
    st.startup_name,
    fr.round_type,
    fr.amount_usd,
    fr.round_date
FROM funding_rounds fr
JOIN startups st ON st.startup_id = fr.startup_id
CROSS JOIN stats
WHERE fr.amount_usd > stats.q3 + 1.5 * (stats.q3 - stats.q1)
ORDER BY fr.amount_usd DESC;


-- name: kpi_summary
-- Top-line KPI numbers for dashboard header cards
SELECT
    SUM(amount_usd) AS total_funding,
    COUNT(*) AS total_deals,
    ROUND(AVG(amount_usd), 0) AS avg_ticket_size,
    COUNT(DISTINCT startup_id) AS unique_startups
FROM funding_rounds
WHERE amount_usd IS NOT NULL;
