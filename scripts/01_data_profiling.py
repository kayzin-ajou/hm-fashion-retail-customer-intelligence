from pathlib import Path
import duckdb

con = duckdb.connect()

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 4")

datasets = {
    "articles": "articles.csv",
    "customers": "customers.csv",
    "transactions": "transactions_train.csv",
}

expected = {
    "articles": 105542,
    "customers": 1371980,
    "transactions": 31788324,
}

print("========== DATA PROFILING ==========")

for table, filename in datasets.items():
    path = Path("data/raw") / filename
    assert path.is_file(), f"Missing: {filename}"

    con.execute(f"""
        CREATE VIEW {table} AS
        SELECT *
        FROM read_csv_auto(
            '{path.as_posix()}',
            all_varchar = true,
            header = true
        )
    """)

    columns = con.execute(
        f"DESCRIBE {table}"
    ).fetchall()

    count = con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"\n========== {table.upper()} ==========")
    print(f"Rows: {count:,}")
    print(f"Columns: {len(columns)}")
    print(f"Expected rows: {expected[table]:,}")
    print("Row count:", "PASS" if count == expected[table] else "CHECK")

    for col in columns:
        print(f"  {col[0]}")

print("\n========== TRANSACTION PROFILE ==========")

result = con.execute("""
    SELECT
        MIN(TRY_CAST(t_dat AS DATE)) AS start_date,
        MAX(TRY_CAST(t_dat AS DATE)) AS end_date,
        COUNT(DISTINCT customer_id) AS purchasing_customers,
        COUNT(DISTINCT article_id) AS purchased_articles,
        MIN(TRY_CAST(price AS DOUBLE)) AS min_price,
        MAX(TRY_CAST(price AS DOUBLE)) AS max_price,
        COUNT(*) FILTER (
            WHERE TRY_CAST(price AS DOUBLE) IS NULL
        ) AS invalid_prices,
        COUNT(*) FILTER (
            WHERE TRY_CAST(t_dat AS DATE) IS NULL
        ) AS invalid_dates,
        COUNT(*) FILTER (
            WHERE customer_id IS NULL
               OR article_id IS NULL
        ) AS missing_keys
    FROM transactions
""")

names = [col[0] for col in result.description]
values = result.fetchone()

for name, value in zip(names, values):
    print(f"{name}: {value}")

print("\n========== CHANNEL DISTRIBUTION ==========")

for row in con.execute("""
    SELECT sales_channel_id, COUNT(*)
    FROM transactions
    GROUP BY sales_channel_id
    ORDER BY sales_channel_id
""").fetchall():
    print(row)

print("\n========== PRIMARY KEY VALIDATION ==========")

for table, key in [
    ("articles", "article_id"),
    ("customers", "customer_id"),
]:
    total, unique, missing = con.execute(f"""
        SELECT
            COUNT(*),
            COUNT(DISTINCT {key}),
            COUNT(*) FILTER (WHERE {key} IS NULL)
        FROM {table}
    """).fetchone()

    print(f"{table}:")
    print(f"  Total: {total:,}")
    print(f"  Unique: {unique:,}")
    print(f"  Missing: {missing:,}")
    print(f"  Duplicate non-null keys: {total - unique - missing:,}")

print("\n========== CUSTOMER DATA QUALITY ==========")

result = con.execute("""
    SELECT
        MIN(TRY_CAST(age AS INTEGER)) AS min_age,
        MAX(TRY_CAST(age AS INTEGER)) AS max_age,
        COUNT(*) FILTER (
            WHERE TRY_CAST(age AS INTEGER) IS NULL
        ) AS missing_or_invalid_age
    FROM customers
""")

for name, value in zip(
    [c[0] for c in result.description],
    result.fetchone()
):
    print(f"{name}: {value}")

con.close()

print("\n========== PROFILING COMPLETE ==========")
