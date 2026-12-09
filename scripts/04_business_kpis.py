from pathlib import Path
from math import isclose
import duckdb

con = duckdb.connect("database/hm_retail.duckdb")

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

print("========== 1. BUILD BUSINESS KPI TABLES ==========")

sql = Path("sql/02_business_kpis.sql").read_text()

con.execute("BEGIN TRANSACTION")

try:
    for statement in sql.split(";"):
        if statement.strip():
            con.execute(statement)
            print(
                "PASS:",
                statement.strip().splitlines()[0]
            )

    print("\n========== 2. KPI VALIDATION ==========")

    tables = [
        "customer_activity",
        "monthly_performance",
        "channel_performance",
        "product_performance",
        "category_performance",
        "age_group_performance",
    ]

    expected_records = 31788324

    expected_value = con.execute("""
        SELECT SUM(price)
        FROM analytics.fact_transactions
    """).fetchone()[0]

    for table in tables:
        records, value = con.execute(f"""
            SELECT
                SUM(purchase_records),
                SUM(recorded_purchase_value)
            FROM analytics.{table}
        """).fetchone()

        assert records == expected_records, table

        assert isclose(
            value, expected_value,
            rel_tol=1e-9,
            abs_tol=1e-6
        ), table

        print(f"PASS: {table}")

    assert con.execute("""
        SELECT COUNT(*)
        FROM analytics.customer_activity
    """).fetchone()[0] == 1362281

    assert con.execute("""
        SELECT COUNT(*)
        FROM analytics.monthly_performance
    """).fetchone()[0] == 25

    assert con.execute("""
        SELECT COUNT(*)
        FROM analytics.product_performance
    """).fetchone()[0] == 104547

    assert con.execute("""
        SELECT SUM(registered_customers)
        FROM analytics.age_group_performance
    """).fetchone()[0] == 1371980

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

print("\n========== 3. CORE BUSINESS KPIS ==========")

result = con.execute("""
    SELECT * FROM analytics.kpi_summary
""")

columns = [col[0] for col in result.description]

for key, value in zip(columns, result.fetchone()):
    if isinstance(value, float):
        print(f"{key}: {value:,.4f}")
    elif isinstance(value, int):
        print(f"{key}: {value:,}")
    else:
        print(f"{key}: {value}")

print("\n========== 4. TOP 10 PRODUCT GROUPS ==========")

for name, records, share in con.execute("""
    SELECT
        product_group,
        purchase_records,
        purchase_share_pct
    FROM analytics.category_performance
    ORDER BY purchase_records DESC
    LIMIT 10
""").fetchall():
    print(f"{name}: {records:,} ({share:.2f}%)")

print("\n========== 5. CUSTOMER AGE PERFORMANCE ==========")

for group, customers, records, rate in con.execute("""
    SELECT
        age_group,
        purchasing_customers,
        purchase_records,
        repeat_customer_rate_pct
    FROM analytics.age_group_performance
    ORDER BY purchase_records DESC
""").fetchall():
    print(
        f"{group}: "
        f"Customers={customers:,} | "
        f"Records={records:,} | "
        f"Repeat={rate:.2f}%"
    )

print("\n========== 6. TOP 5 COMPLETE MONTHS ==========")

for month, records in con.execute("""
    SELECT year_month, purchase_records
    FROM analytics.monthly_performance
    WHERE NOT is_partial_month
    ORDER BY purchase_records DESC
    LIMIT 5
""").fetchall():
    print(f"{month}: {records:,}")

con.execute("CHECKPOINT")
con.close()

print("\n========== ALL KPI CHECKS PASSED ==========")
