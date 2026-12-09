from pathlib import Path
from math import isclose
import duckdb

con = duckdb.connect("database/hm_retail.duckdb")

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

print("========== 1. BUILD STAR SCHEMA ==========")

con.execute("BEGIN TRANSACTION")

try:
    con.execute(
        Path("sql/01_star_schema.sql").read_text()
    )

    print("PASS: Star Schema created")

    print("\n========== 2. TABLE VALIDATION ==========")

    expected = {
        "dim_customer": 1371980,
        "dim_article": 105542,
        "dim_date": 734,
        "dim_channel": 2,
        "fact_transactions": 31788324,
    }

    for table, expected_count in expected.items():
        count = con.execute(
            f"SELECT COUNT(*) FROM analytics.{table}"
        ).fetchone()[0]

        assert count == expected_count, (
            f"Row count mismatch: {table}: {count}"
        )

        print(f"PASS: {table}: {count:,}")

    print("\n========== 3. FOREIGN KEY VALIDATION ==========")

    missing = con.execute("""
        SELECT
            COUNT(*) FILTER (
                WHERE customer_key IS NULL
            ),
            COUNT(*) FILTER (
                WHERE article_key IS NULL
            ),
            COUNT(*) FILTER (
                WHERE transaction_date IS NULL
            ),
            COUNT(*) FILTER (
                WHERE sales_channel_id IS NULL
                   OR sales_channel_id NOT IN (1, 2)
            )
        FROM analytics.fact_transactions
    """).fetchone()

    for key, count in zip(
        ["Customer", "Article", "Date", "Channel"],
        missing
    ):
        print(f"{key} invalid keys: {count:,}")
        assert count == 0

    print("\n========== 4. PRIMARY KEY VALIDATION ==========")

    keys = {
        "dim_customer": "customer_key",
        "dim_article": "article_key",
        "dim_date": "date_key",
        "dim_channel": "sales_channel_id",
    }

    for table, key in keys.items():
        total, unique = con.execute(f"""
            SELECT COUNT(*), COUNT(DISTINCT {key})
            FROM analytics.{table}
        """).fetchone()

        assert total == unique
        print(f"PASS: {table} primary key")

    print("\n========== 5. PRICE RECONCILIATION ==========")

    raw_sum = con.execute("""
        SELECT SUM(price)
        FROM raw.transactions
    """).fetchone()[0]

    fact_sum = con.execute("""
        SELECT SUM(price)
        FROM analytics.fact_transactions
    """).fetchone()[0]

    print(f"Raw price total: {raw_sum:,.6f}")
    print(f"Fact price total: {fact_sum:,.6f}")

    assert isclose(
        raw_sum, fact_sum,
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    print("PASS: Price reconciliation")

    print("\n========== 6. CUSTOMER AGE GROUPS ==========")

    for group, count in con.execute("""
        SELECT age_group, COUNT(*)
        FROM analytics.dim_customer
        GROUP BY age_group
        ORDER BY age_group
    """).fetchall():
        print(f"{group}: {count:,}")

    print("\n========== 7. CHANNEL RECONCILIATION ==========")

    raw_channels = con.execute("""
        SELECT sales_channel_id, COUNT(*)
        FROM raw.transactions
        GROUP BY sales_channel_id
        ORDER BY sales_channel_id
    """).fetchall()

    fact_channels = con.execute("""
        SELECT sales_channel_id, COUNT(*)
        FROM analytics.fact_transactions
        GROUP BY sales_channel_id
        ORDER BY sales_channel_id
    """).fetchall()

    assert raw_channels == fact_channels

    for channel, count in fact_channels:
        print(f"Channel {channel}: {count:,}")

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

con.execute("CHECKPOINT")
con.close()

print("\n========== ALL CHECKS PASSED ==========")
