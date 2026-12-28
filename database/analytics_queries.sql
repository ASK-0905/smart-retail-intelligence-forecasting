-- =====================================================================
-- Stage 3: Example Analytical SQL Queries (PostgreSQL)
-- Demonstrates JOINs, Aggregations, Subqueries, and Window Functions
-- =====================================================================

-- 1. Total sales by store with store metadata (JOIN + GROUP BY)
SELECT
    st.store_nbr,
    st.city,
    st.state,
    st.store_type,
    ROUND(SUM(s.sales), 2) AS total_sales,
    COUNT(*) AS record_count
FROM sales s
JOIN stores st ON s.store_nbr = st.store_nbr
GROUP BY st.store_nbr, st.city, st.state, st.store_type
ORDER BY total_sales DESC
LIMIT 10;

-- 2. Top 10 best-selling product families (JOIN + AGGREGATION)
SELECT
    p.family,
    ROUND(SUM(s.sales), 2) AS total_sales,
    ROUND(AVG(s.sales), 2) AS avg_daily_sales
FROM sales s
JOIN products p ON s.product_id = p.product_id
GROUP BY p.family
ORDER BY total_sales DESC
LIMIT 10;

-- 3. Stores performing above the average store revenue (SUBQUERY)
SELECT
    store_nbr,
    ROUND(total_sales, 2) AS total_sales
FROM (
    SELECT store_nbr, SUM(sales) AS total_sales
    FROM sales
    GROUP BY store_nbr
) store_totals
WHERE total_sales > (
    SELECT AVG(total_sales)
    FROM (
        SELECT SUM(sales) AS total_sales
        FROM sales
        GROUP BY store_nbr
    ) avg_sub
)
ORDER BY total_sales DESC;

-- 4. Monthly sales with Month-over-Month change and Rank (WINDOW FUNCTIONS)
WITH monthly AS (
    SELECT
        DATE_TRUNC('month', date)::DATE AS sales_month,
        SUM(sales) AS monthly_sales
    FROM sales
    GROUP BY 1
)
SELECT
    sales_month,
    ROUND(monthly_sales, 2) AS monthly_sales,
    ROUND(LAG(monthly_sales) OVER (ORDER BY sales_month), 2) AS prev_month_sales,
    ROUND(
        100.0 * (monthly_sales - LAG(monthly_sales) OVER (ORDER BY sales_month))
        / NULLIF(LAG(monthly_sales) OVER (ORDER BY sales_month), 0),
        2
    ) AS mom_growth_pct,
    RANK() OVER (ORDER BY monthly_sales DESC) AS revenue_rank
FROM monthly
ORDER BY sales_month;
