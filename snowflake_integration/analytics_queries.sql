-- =====================================================================
-- Stage 4: Snowflake Analytical Queries & Data Validation
-- =====================================================================

USE WAREHOUSE COMPUTE_WH;
USE DATABASE RETAIL_DW;
USE SCHEMA ANALYTICS;

-- 1. Data validation row counts
SELECT 'STORES' AS table_name, COUNT(*) AS row_count FROM RETAIL_DW.RAW.STORES
UNION ALL
SELECT 'SALES', COUNT(*) FROM RETAIL_DW.RAW.SALES
UNION ALL
SELECT 'TRANSACTIONS', COUNT(*) FROM RETAIL_DW.RAW.TRANSACTIONS
UNION ALL
SELECT 'OIL', COUNT(*) FROM RETAIL_DW.RAW.OIL;

-- 2. Daily sales trend
SELECT * FROM ANALYTICS.V_DAILY_SALES ORDER BY date DESC LIMIT 30;

-- 3. Monthly sales trend
SELECT
    DATE_TRUNC('MONTH', date) AS sales_month,
    ROUND(SUM(sales), 2) AS monthly_sales
FROM RETAIL_DW.RAW.SALES
GROUP BY 1
ORDER BY 1;

-- 4. Store performance ranking
SELECT
    store_nbr,
    city,
    state,
    ROUND(total_revenue, 2) AS total_revenue,
    RANK() OVER (ORDER BY total_revenue DESC) AS revenue_rank
FROM ANALYTICS.V_STORE_PERFORMANCE
ORDER BY revenue_rank;

-- 5. Product family performance
SELECT
    family,
    ROUND(SUM(sales), 2) AS total_sales,
    ROUND(AVG(sales), 2) AS avg_sales
FROM RETAIL_DW.RAW.SALES
GROUP BY family
ORDER BY total_sales DESC;
