CREATE OR REPLACE TABLE analytics.monthly_growth AS
WITH complete_months AS (
    SELECT *
    FROM analytics.monthly_performance
    WHERE NOT is_partial_month
),
growth AS (
    SELECT
        *,
        LAG(purchase_records, 1) OVER (
            ORDER BY month_start
        ) AS previous_month_records,
        LAG(purchase_records, 12) OVER (
            ORDER BY month_start
        ) AS previous_year_records
    FROM complete_months
)
SELECT
    *,
    100.0 * (
        purchase_records - previous_month_records
    ) / NULLIF(previous_month_records, 0)
        AS mom_growth_pct,
    100.0 * (
        purchase_records - previous_year_records
    ) / NULLIF(previous_year_records, 0)
        AS yoy_growth_pct
FROM growth;

CREATE OR REPLACE TABLE analytics.seasonal_performance AS
SELECT
    MONTH(month_start) AS month_number,
    MONTHNAME(month_start) AS month_name,
    COUNT(*) AS observed_months,
    SUM(purchase_records) AS purchase_records,
    AVG(purchase_records) AS avg_monthly_records,
    SUM(purchase_records) * 1.0
        / SUM(DAY(LAST_DAY(month_start)))
        AS avg_daily_records,
    AVG(recorded_purchase_value)
        AS avg_monthly_recorded_value
FROM analytics.monthly_performance
WHERE NOT is_partial_month
GROUP BY ALL
ORDER BY month_number;

CREATE OR REPLACE TABLE analytics.article_concentration AS
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            ORDER BY purchase_records DESC, article_key
        ) AS product_rank,
        SUM(purchase_records) OVER ()
            AS total_records,
        SUM(purchase_records) OVER (
            ORDER BY purchase_records DESC, article_key
            ROWS BETWEEN UNBOUNDED PRECEDING
                AND CURRENT ROW
        ) AS cumulative_records
    FROM analytics.product_performance
)
SELECT
    *,
    purchase_records * 100.0 / total_records
        AS purchase_share_pct,
    cumulative_records * 100.0 / total_records
        AS cumulative_share_pct,
    CASE
        WHEN (cumulative_records - purchase_records)
            * 100.0 / total_records < 80
            THEN 'A'
        WHEN (cumulative_records - purchase_records)
            * 100.0 / total_records < 95
            THEN 'B'
        ELSE 'C'
    END AS abc_class
FROM ranked;

CREATE OR REPLACE TABLE analytics.abc_summary AS
SELECT
    abc_class,
    COUNT(*) AS articles,
    SUM(purchase_records) AS purchase_records,
    SUM(recorded_purchase_value)
        AS recorded_purchase_value,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()
        AS article_share_pct,
    SUM(purchase_records) * 100.0
        / SUM(SUM(purchase_records)) OVER ()
        AS purchase_share_pct
FROM analytics.article_concentration
GROUP BY abc_class
ORDER BY abc_class;

CREATE OR REPLACE TABLE analytics.channel_customer_overlap AS
WITH customer_channels AS (
    SELECT
        customer_key,
        MIN(sales_channel_id) AS min_channel,
        MAX(sales_channel_id) AS max_channel,
        COUNT(*) AS purchase_records,
        SUM(price) AS recorded_purchase_value
    FROM analytics.fact_transactions
    GROUP BY customer_key
),
classified AS (
    SELECT
        *,
        CASE
            WHEN min_channel <> max_channel
                THEN 'Both Channels'
            WHEN min_channel = 1
                THEN 'Channel 1 Only'
            ELSE 'Channel 2 Only'
        END AS channel_segment
    FROM customer_channels
)
SELECT
    channel_segment,
    COUNT(*) AS customers,
    SUM(purchase_records) AS purchase_records,
    SUM(recorded_purchase_value)
        AS recorded_purchase_value,
    AVG(purchase_records)
        AS avg_records_per_customer,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()
        AS customer_share_pct
FROM classified
GROUP BY channel_segment;

CREATE OR REPLACE TABLE analytics.category_channel_performance AS
SELECT
    a.product_group,
    f.sales_channel_id,
    COUNT(*) AS purchase_records,
    SUM(f.price) AS recorded_purchase_value,
    AVG(f.price) AS average_recorded_price,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (
        PARTITION BY a.product_group
    ) AS channel_share_within_category_pct
FROM analytics.fact_transactions f
JOIN analytics.dim_article a
    ON f.article_key = a.article_key
GROUP BY a.product_group, f.sales_channel_id;
