CREATE OR REPLACE VIEW clean.customers AS
SELECT
    customer_id,
    TRY_CAST(FN AS INTEGER) AS fashion_news_flag,
    TRY_CAST(Active AS INTEGER) AS active_flag,
    COALESCE(NULLIF(TRIM(club_member_status), ''), 'Unknown')
        AS membership_status,
    COALESCE(NULLIF(TRIM(fashion_news_frequency), ''), 'Unknown')
        AS news_frequency,
    TRY_CAST(age AS INTEGER) AS age
FROM raw.customers;

CREATE OR REPLACE VIEW clean.articles AS
SELECT
    article_id,
    product_code,
    TRIM(prod_name) AS product_name,
    product_type_name AS product_type,
    product_group_name AS product_group,
    graphical_appearance_name AS graphical_appearance,
    colour_group_name AS colour_group,
    department_name AS department,
    index_name,
    index_group_name AS index_group,
    section_name AS section,
    garment_group_name AS garment_group
FROM raw.articles;

CREATE OR REPLACE VIEW clean.transactions AS
SELECT
    t_dat AS transaction_date,
    customer_id,
    article_id,
    price,
    sales_channel_id
FROM raw.transactions;

CREATE OR REPLACE TABLE analytics.dim_customer AS
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY customer_id) AS INTEGER)
        AS customer_key,
    customer_id,
    age,
    CASE
        WHEN age IS NULL THEN 'Unknown'
        WHEN age < 20 THEN 'Under 20'
        WHEN age < 30 THEN '20-29'
        WHEN age < 40 THEN '30-39'
        WHEN age < 50 THEN '40-49'
        WHEN age < 60 THEN '50-59'
        ELSE '60+'
    END AS age_group,
    membership_status,
    news_frequency,
    fashion_news_flag,
    active_flag
FROM clean.customers;

CREATE OR REPLACE TABLE analytics.dim_article AS
SELECT
    CAST(ROW_NUMBER() OVER (ORDER BY article_id) AS INTEGER)
        AS article_key,
    *
FROM clean.articles;

CREATE OR REPLACE TABLE analytics.dim_date AS
WITH dates AS (
    SELECT UNNEST(
        GENERATE_SERIES(
            MIN(t_dat),
            MAX(t_dat),
            INTERVAL 1 DAY
        )
    ) AS d
    FROM raw.transactions
)
SELECT
    CAST(d AS DATE) AS date_key,
    YEAR(d) AS year,
    QUARTER(d) AS quarter,
    MONTH(d) AS month_number,
    MONTHNAME(d) AS month_name,
    STRFTIME(d, '%Y-%m') AS year_month,
    CAST(DATE_TRUNC('month', d) AS DATE) AS month_start,
    DAY(d) AS day_of_month,
    DAYNAME(d) AS weekday,
    ISODOW(d) AS weekday_number,
    WEEK(d) AS week_number,
    CASE
        WHEN ISODOW(d) IN (6, 7) THEN TRUE
        ELSE FALSE
    END AS is_weekend
FROM dates;

CREATE OR REPLACE TABLE analytics.dim_channel AS
SELECT
    CAST(channel_id AS SMALLINT) AS sales_channel_id,
    channel_name
FROM (
    VALUES
        (1, 'Channel 1'),
        (2, 'Channel 2')
) AS t(channel_id, channel_name);

CREATE OR REPLACE TABLE analytics.fact_transactions AS
SELECT
    t.transaction_date,
    c.customer_key,
    a.article_key,
    t.sales_channel_id,
    t.price
FROM clean.transactions t
LEFT JOIN analytics.dim_customer c
    ON t.customer_id = c.customer_id
LEFT JOIN analytics.dim_article a
    ON t.article_id = a.article_id;
