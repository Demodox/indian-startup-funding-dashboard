-- Star schema for Indian startup funding analytics

DROP TABLE IF EXISTS round_investors CASCADE;
DROP TABLE IF EXISTS funding_rounds CASCADE;
DROP TABLE IF EXISTS startups CASCADE;
DROP TABLE IF EXISTS investors CASCADE;
DROP TABLE IF EXISTS sectors CASCADE;
DROP TABLE IF EXISTS cities CASCADE;

CREATE TABLE sectors (
    sector_id   SERIAL PRIMARY KEY,
    sector_name TEXT UNIQUE NOT NULL
);

CREATE TABLE cities (
    city_id   SERIAL PRIMARY KEY,
    city_name TEXT UNIQUE NOT NULL
);

CREATE TABLE investors (
    investor_id   SERIAL PRIMARY KEY,
    investor_name TEXT UNIQUE NOT NULL
);

CREATE TABLE startups (
    startup_id   SERIAL PRIMARY KEY,
    startup_name TEXT NOT NULL,
    sector_id    INT REFERENCES sectors(sector_id),
    city_id      INT REFERENCES cities(city_id),
    UNIQUE (startup_name, sector_id, city_id)
);

CREATE TABLE funding_rounds (
    round_id    SERIAL PRIMARY KEY,
    startup_id  INT NOT NULL REFERENCES startups(startup_id),
    round_type  TEXT,               -- e.g. Seed, Series A, Debt
    amount_usd  NUMERIC(16, 2),
    round_date  DATE,
    year        INT GENERATED ALWAYS AS (EXTRACT(YEAR FROM round_date)::INT) STORED
);

CREATE TABLE round_investors (
    round_id    INT NOT NULL REFERENCES funding_rounds(round_id),
    investor_id INT NOT NULL REFERENCES investors(investor_id),
    PRIMARY KEY (round_id, investor_id)
);

CREATE INDEX idx_funding_rounds_year ON funding_rounds(year);
CREATE INDEX idx_funding_rounds_startup ON funding_rounds(startup_id);
CREATE INDEX idx_startups_sector ON startups(sector_id);
CREATE INDEX idx_startups_city ON startups(city_id);
