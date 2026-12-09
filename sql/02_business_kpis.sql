CREATE OR REPLACE TABLE analytics.customer_activity AS
SELECT
    customer_key,
    MIN(transaction_date) AS first_observed_purchase,
    MAX(transaction_date) AS last_observed_purchase,
    COUNT(*) AS purchase_records,
    COUNT(DISTINCT transaction_date) AS purchase_days,
    COUNT(DISTINCT article_key) AS distinct_articles,
    SUM(price) AS recorded_purchase_value,
    AVG(price) AS average_recorded_price
FROM analytics.fact_transactions
GROUP BY customer_key;

CREATE OR REPLACE TABLE analytics.kpi_summary AS
WITH customer_metrics AS (
    SELECT
        COUNT(*) AS purchasing_customers,
        COUNT(*) FILTER (
            WHERE purchase_days >= 2
        ) AS repeat_customers,
        SUM(purchase_records) AS purchase_records,
        SUM(recorded_purchase_value)
            AS total_recorded_purchase_value
    FROM analytics.customer_activity
),
customer_base AS (
    SELECT COUNT(*) AS registered_customers
    FROM analytics.dim_customer
),
product_metrics AS (
    SELECT COUNT(DISTINCT article_key)
        AS purchased_articles
    FROM analytics.fact_transactions
)
SELECT
    c.purchase_records,
    b.registered_customers,
    c.purchasing_customers,
    c.purchasing_customers * 100.0
        / NULLIF(b.registered_customers, 0)
        AS customer_activation_rate_pct,
    p.purchased_articles,
    c.total_recorded_purchase_value,
    c.total_recorded_purchase_value
        / NULLIF(c.purchase_records, 0)
        AS average_recorded_price,
    c.purchase_records * 1.0
        / NULLIF(c.purchasing_customers, 0)
        AS average_purchase_frequency,
    c.repeat_customers,
    c.repeat_customers * 100.0
        / NULLIF(c.purchasing_customers, 0)
        AS repeat_customer_rate_pct
FROM customer_metrics c
CROSS JOIN customer_base b
CROSS JOIN product_metrics p;

CREATE OR REPLACE TABLE analytics.monthly_performance AS
SELECT
    d.month_start,
    d.year_month,
    COUNT(*) AS purchase_records,
    COUNT(DISTINCT f.customer_key)
        AS purchasing_customers,
    COUNT(DISTINCT f.article_key)
        AS purchased_articles,
    SUM(f.price) AS recorded_purchase_value,
    AVG(f.price) AS average_recorded_price,
    CASE
        WHEN d.year_month IN ('2018-09', '2020-09')
        THEN TRUE
        ELSE FALSE
    END AS is_partial_month
FROM analytics.fact_transactions f
JOIN analytics.dim_date d
    ON f.transaction_date = d.date_key
GROUP BY d.month_start, d.year_month
ORDER BY d.month_start;

CREATE OR REPLACE TABLE analytics.channel_performance AS
SELECT
    c.sales_channel_id,
    c.channel_name,
    COUNT(*) AS purchase_records,
    COUNT(DISTINCT f.customer_key)
        AS purchasing_customers,
    SUM(f.price) AS recorded_purchase_value,
    AVG(f.price) AS average_recorded_price,
    COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER ()
        AS purchase_share_pct
FROM analytics.fact_transactions f
JOIN analytics.dim_channel c
    ON f.sales_channel_id = c.sales_channel_id
GROUP BY c.sales_channel_id, c.channel_name;

CREATE OR REPLACE TABLE analytics.product_performance AS
SELECT
    a.article_key,
    a.article_id,
    a.product_name,
    a.product_type,
    a.product_group,
    a.colour_group,
    a.department,
    COUNT(*) AS purchase_records,
    COUNT(DISTINCT f.customer_key)
        AS purchasing_customers,
    SUM(f.price) AS recorded_purchase_value,
    AVG(f.price) AS average_recorded_price
FROM analytics.fact_transactions f
JOIN analytics.dim_article a
    ON f.article_key = a.article_key
GROUP BY ALL;

CREATE OR REPLACE TABLE analytics.category_performance AS
SELECT
    a.product_group,
    COUNT(*) AS purchase_records,
    COUNT(DISTINCT f.customer_key)
        AS purchasing_customers,
    COUNT(DISTINCT f.article_key)
        AS purchased_articles,
    SUM(f.price) AS recorded_purchase_value,
    AVG(f.price) AS average_recorded_price,
    COUNT(*) * 100.0
        / SUM(COUNT(*)) OVER ()
        AS purchase_share_pct
FROM analytics.fact_transactions f
JOIN analytics.dim_article a
    ON f.article_key = a.article_key
GROUP BY a.product_group;

CREATE OR REPLACE TABLE analytics.age_group_performance AS
SELECT
    c.age_group,
    COUNT(*) AS registered_customers,
    COUNT(a.customer_key) AS purchasing_customers,
    COALESCE(SUM(a.purchase_records), 0)
        AS purchase_records,
    COALESCE(SUM(a.recorded_purchase_value), 0)
        AS recorded_purchase_value,
    COUNT(*) FILTER (
        WHERE a.purchase_days >= 2
    ) AS repeat_customers,
    COUNT(*) FILTER (
        WHERE a.purchase_days >= 2
    ) * 100.0
        / NULLIF(COUNT(a.customer_key), 0)
        AS repeat_customer_rate_pct
FROM analytics.dim_customer c
LEFT JOIN analytics.customer_activity a
    ON c.customer_key = a.customer_key
GROUP BY c.age_group;
