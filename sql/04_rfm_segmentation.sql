CREATE OR REPLACE TABLE analytics.rfm_features AS
SELECT
    customer_key,
    DATE_DIFF(
        'day',
        last_observed_purchase,
        DATE '2020-09-23'
    ) AS recency_days,
    purchase_days AS frequency,
    recorded_purchase_value AS monetary,
    purchase_records,
    first_observed_purchase,
    last_observed_purchase
FROM analytics.customer_activity;

CREATE OR REPLACE TABLE analytics.rfm_thresholds AS
SELECT
    QUANTILE_DISC(recency_days, 0.2) AS r20,
    QUANTILE_DISC(recency_days, 0.4) AS r40,
    QUANTILE_DISC(recency_days, 0.6) AS r60,
    QUANTILE_DISC(recency_days, 0.8) AS r80,
    QUANTILE_DISC(frequency, 0.2) AS f20,
    QUANTILE_DISC(frequency, 0.4) AS f40,
    QUANTILE_DISC(frequency, 0.6) AS f60,
    QUANTILE_DISC(frequency, 0.8) AS f80,
    QUANTILE_CONT(monetary, 0.2) AS m20,
    QUANTILE_CONT(monetary, 0.4) AS m40,
    QUANTILE_CONT(monetary, 0.6) AS m60,
    QUANTILE_CONT(monetary, 0.8) AS m80
FROM analytics.rfm_features;

CREATE OR REPLACE TABLE analytics.rfm_customer_segments AS
WITH scored AS (
    SELECT
        f.*,
        CASE
            WHEN recency_days <= r20 THEN 5
            WHEN recency_days <= r40 THEN 4
            WHEN recency_days <= r60 THEN 3
            WHEN recency_days <= r80 THEN 2
            ELSE 1
        END AS r_score,
        CASE
            WHEN frequency <= f20 THEN 1
            WHEN frequency <= f40 THEN 2
            WHEN frequency <= f60 THEN 3
            WHEN frequency <= f80 THEN 4
            ELSE 5
        END AS f_score,
        CASE
            WHEN monetary <= m20 THEN 1
            WHEN monetary <= m40 THEN 2
            WHEN monetary <= m60 THEN 3
            WHEN monetary <= m80 THEN 4
            ELSE 5
        END AS m_score
    FROM analytics.rfm_features f
    CROSS JOIN analytics.rfm_thresholds
)
SELECT
    *,
    r_score + f_score + m_score AS rfm_total,
    CONCAT(r_score, f_score, m_score) AS rfm_code,
    CASE
        WHEN r_score >= 4 AND f_score >= 4
            AND m_score >= 4
            THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 4
            THEN 'Loyal Customers'
        WHEN r_score <= 2
            AND (f_score >= 4 OR m_score >= 4)
            THEN 'At Risk'
        WHEN r_score <= 2 AND f_score <= 2
            THEN 'Hibernating'
        WHEN r_score >= 4 AND f_score <= 2
            THEN 'Recent Customers'
        WHEN r_score >= 3 AND f_score >= 3
            THEN 'Potential Loyalists'
        ELSE 'Needs Attention'
    END AS customer_segment
FROM scored;

CREATE OR REPLACE TABLE analytics.rfm_segment_summary AS
SELECT
    customer_segment,
    COUNT(*) AS customers,
    SUM(purchase_records) AS purchase_records,
    SUM(monetary) AS recorded_purchase_value,
    AVG(recency_days) AS avg_recency_days,
    AVG(frequency) AS avg_purchase_days,
    AVG(monetary) AS avg_recorded_value,
    AVG(rfm_total) AS avg_rfm_score,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()
        AS customer_share_pct,
    SUM(monetary) * 100.0
        / SUM(SUM(monetary)) OVER ()
        AS value_share_pct
FROM analytics.rfm_customer_segments
GROUP BY customer_segment;

CREATE OR REPLACE TABLE analytics.rfm_age_segments AS
SELECT
    c.age_group,
    r.customer_segment,
    COUNT(*) AS customers,
    SUM(r.purchase_records) AS purchase_records,
    SUM(r.monetary) AS recorded_purchase_value
FROM analytics.rfm_customer_segments r
JOIN analytics.dim_customer c
    ON r.customer_key = c.customer_key
GROUP BY c.age_group, r.customer_segment;
