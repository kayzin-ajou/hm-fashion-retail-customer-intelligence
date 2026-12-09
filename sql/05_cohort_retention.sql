CREATE OR REPLACE TABLE analytics.customer_monthly_activity AS
SELECT
    customer_key,
    CAST(DATE_TRUNC('month', transaction_date) AS DATE)
        AS activity_month,
    COUNT(*) AS purchase_records,
    SUM(price) AS recorded_purchase_value
FROM analytics.fact_transactions
GROUP BY customer_key, activity_month;

CREATE OR REPLACE TABLE analytics.customer_cohorts AS
SELECT
    customer_key,
    CAST(DATE_TRUNC(
        'month', first_observed_purchase
    ) AS DATE) AS cohort_month,
    first_observed_purchase
FROM analytics.customer_activity;

CREATE OR REPLACE TABLE analytics.cohort_sizes AS
SELECT
    cohort_month,
    COUNT(*) AS cohort_customers
FROM analytics.customer_cohorts
GROUP BY cohort_month;

CREATE OR REPLACE TABLE analytics.cohort_retention AS
WITH activity AS (
    SELECT
        c.cohort_month,
        a.activity_month,
        COUNT(*) AS active_customers,
        SUM(a.purchase_records) AS purchase_records,
        SUM(a.recorded_purchase_value)
            AS recorded_purchase_value
    FROM analytics.customer_monthly_activity a
    JOIN analytics.customer_cohorts c
        ON a.customer_key = c.customer_key
    WHERE c.cohort_month BETWEEN
        DATE '2018-10-01' AND DATE '2020-08-01'
      AND a.activity_month BETWEEN
        DATE '2018-10-01' AND DATE '2020-08-01'
    GROUP BY c.cohort_month, a.activity_month
),
calendar AS (
    SELECT DISTINCT month_start
    FROM analytics.dim_date
    WHERE month_start BETWEEN
        DATE '2018-10-01' AND DATE '2020-08-01'
)
SELECT
    s.cohort_month,
    m.month_start AS activity_month,
    DATE_DIFF(
        'month', s.cohort_month, m.month_start
    ) AS month_number,
    s.cohort_customers,
    COALESCE(a.active_customers, 0)
        AS active_customers,
    COALESCE(a.purchase_records, 0)
        AS purchase_records,
    COALESCE(a.recorded_purchase_value, 0)
        AS recorded_purchase_value,
    COALESCE(a.active_customers, 0) * 100.0
        / s.cohort_customers AS retention_rate_pct
FROM analytics.cohort_sizes s
JOIN calendar m
    ON m.month_start >= s.cohort_month
LEFT JOIN activity a
    ON s.cohort_month = a.cohort_month
   AND m.month_start = a.activity_month
WHERE s.cohort_month BETWEEN
    DATE '2018-10-01' AND DATE '2020-08-01';

CREATE OR REPLACE TABLE analytics.retention_curve AS
SELECT
    month_number,
    COUNT(*) AS eligible_cohorts,
    SUM(cohort_customers) AS eligible_customers,
    SUM(active_customers) AS retained_customers,
    SUM(active_customers) * 100.0
        / SUM(cohort_customers)
        AS weighted_retention_pct
FROM analytics.cohort_retention
GROUP BY month_number
ORDER BY month_number;

CREATE OR REPLACE TABLE analytics.customer_first_repeat AS
SELECT
    c.customer_key,
    c.first_observed_purchase,
    MIN(f.transaction_date) FILTER (
        WHERE f.transaction_date >
              c.first_observed_purchase
    ) AS second_purchase_date
FROM analytics.customer_activity c
JOIN analytics.fact_transactions f
    ON c.customer_key = f.customer_key
WHERE c.first_observed_purchase >= DATE '2018-10-01'
  AND c.first_observed_purchase <=
      DATE '2020-09-22' - INTERVAL 90 DAY
GROUP BY c.customer_key, c.first_observed_purchase;

CREATE OR REPLACE TABLE analytics.repeat_purchase_windows AS
WITH intervals AS (
    SELECT
        customer_key,
        DATE_DIFF(
            'day',
            first_observed_purchase,
            second_purchase_date
        ) AS days_to_repeat
    FROM analytics.customer_first_repeat
),
windows AS (
    SELECT *
    FROM (VALUES (30), (60), (90)) AS t(window_days)
)
SELECT
    w.window_days,
    COUNT(*) AS eligible_customers,
    COUNT(*) FILTER (
        WHERE i.days_to_repeat <= w.window_days
    ) AS repeat_customers,
    COUNT(*) FILTER (
        WHERE i.days_to_repeat <= w.window_days
    ) * 100.0 / COUNT(*) AS repeat_rate_pct
FROM intervals i
CROSS JOIN windows w
GROUP BY w.window_days
ORDER BY w.window_days;
