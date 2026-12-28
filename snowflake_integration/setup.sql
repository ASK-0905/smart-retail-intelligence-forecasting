-- =====================================================================
-- Stage 4: Snowflake Data Warehouse Setup (30-day trial friendly)
-- Uses XSMALL warehouse with AUTO_SUSPEND=60 to conserve credits.
-- =====================================================================

CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE;

CREATE DATABASE IF NOT EXISTS RETAIL_DW;

CREATE SCHEMA IF NOT EXISTS RETAIL_DW.RAW;
CREATE SCHEMA IF NOT EXISTS RETAIL_DW.ANALYTICS;

USE WAREHOUSE COMPUTE_WH;
USE DATABASE RETAIL_DW;
USE SCHEMA RAW;

-- Reusable CSV file format
CREATE OR REPLACE FILE FORMAT RETAIL_CSV_FORMAT
    TYPE = 'CSV'
    FIELD_OPTIONALLY_ENCLOSED_BY = '"'
    SKIP_HEADER = 1
    NULL_IF = ('NULL', 'null', '');

-- Internal stage for PUT + COPY INTO
CREATE STAGE IF NOT EXISTS RETAIL_STAGE
    FILE_FORMAT = RETAIL_CSV_FORMAT;

-- Raw warehouse tables
CREATE TABLE IF NOT EXISTS RAW.STORES (
    store_nbr   INTEGER,
    city        VARCHAR(100),
    state       VARCHAR(100),
    type        CHAR(1),
    cluster     INTEGER
);

CREATE TABLE IF NOT EXISTS RAW.SALES (
    id          BIGINT,
    date        DATE,
    store_nbr   INTEGER,
    family      VARCHAR(100),
    sales       FLOAT,
    onpromotion INTEGER
);

CREATE TABLE IF NOT EXISTS RAW.TRANSACTIONS (
    date         DATE,
    store_nbr    INTEGER,
    transactions INTEGER
);

CREATE TABLE IF NOT EXISTS RAW.OIL (
    date       DATE,
    dcoilwtico FLOAT
);

-- Curated analytics views/tables
USE SCHEMA ANALYTICS;

CREATE OR REPLACE VIEW ANALYTICS.V_DAILY_SALES AS
SELECT
    s.date,
    SUM(s.sales) AS total_sales,
    SUM(s.onpromotion) AS total_promoted_items,
    COUNT(DISTINCT s.store_nbr) AS active_stores
FROM RETAIL_DW.RAW.SALES s
GROUP BY s.date
ORDER BY s.date;

CREATE OR REPLACE VIEW ANALYTICS.V_STORE_PERFORMANCE AS
SELECT
    st.store_nbr,
    st.city,
    st.state,
    st.type AS store_type,
    st.cluster,
    SUM(s.sales) AS total_revenue,
    AVG(s.sales) AS avg_daily_sales
FROM RETAIL_DW.RAW.SALES s
JOIN RETAIL_DW.RAW.STORES st ON s.store_nbr = st.store_nbr
GROUP BY st.store_nbr, st.city, st.state, st.type, st.cluster;
