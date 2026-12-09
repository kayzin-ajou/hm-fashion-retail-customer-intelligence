from pathlib import Path
from math import isclose
import duckdb

con = duckdb.connect("database/hm_retail.duckdb")

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

print("========== 1. ADVANCED SQL ==========")

con.execute("BEGIN TRANSACTION")

try:
    sql = Path("sql/03_advanced_analytics.sql").read_text()

    for statement in sql.split(";"):
        if statement.strip():
            con.execute(statement)
            print("PASS:", statement.strip().splitlines()[0])

    print("\n========== 2. DATA VALIDATION ==========")

    expected_records = 31788324

    for table in [
        "article_concentration",
        "abc_summary",
        "channel_customer_overlap",
        "category_channel_performance",
    ]:
        count = con.execute(f"""
            SELECT SUM(purchase_records)
            FROM analytics.{table}
        """).fetchone()[0]

        assert count == expected_records, table
        print(f"PASS: {table}")

    expected_complete = con.execute("""
        SELECT SUM(purchase_records)
        FROM analytics.monthly_performance
        WHERE NOT is_partial_month
    """).fetchone()[0]

    for table in [
        "monthly_growth",
        "seasonal_performance"
    ]:
        count = con.execute(f"""
            SELECT SUM(purchase_records)
            FROM analytics.{table}
        """).fetchone()[0]

        assert count == expected_complete
        print(f"PASS: {table}")

    assert con.execute("""
        SELECT SUM(customers)
        FROM analytics.channel_customer_overlap
    """).fetchone()[0] == 1362281

    assert con.execute("""
        SELECT SUM(articles)
        FROM analytics.abc_summary
    """).fetchone()[0] == 104547

    assert con.execute("""
        SELECT COUNT(*)
        FROM analytics.monthly_growth
    """).fetchone()[0] == 23

    cumulative = con.execute("""
        SELECT MAX(cumulative_share_pct)
        FROM analytics.article_concentration
    """).fetchone()[0]

    assert isclose(cumulative, 100.0)

    print("PASS: Customer and article reconciliation")
    print("PASS: Growth period validation")
    print("PASS: Product concentration")

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

def show(title, sql):
    print(f"\n========== {title} ==========")
    result = con.execute(sql)
    print(" | ".join(c[0] for c in result.description))

    for row in result.fetchall():
        print(" | ".join(
            f"{v:,.4f}" if isinstance(v, float)
            else f"{v:,}" if isinstance(v, int)
            else str(v)
            for v in row
        ))

show("3. ABC ANALYSIS", """
    SELECT *
    FROM analytics.abc_summary
    ORDER BY abc_class
""")

show("4. CHANNEL OVERLAP", """
    SELECT *
    FROM analytics.channel_customer_overlap
    ORDER BY customers DESC
""")

show("5. SEASONAL PERFORMANCE", """
    SELECT
        month_name,
        observed_months,
        avg_daily_records
    FROM analytics.seasonal_performance
    ORDER BY avg_daily_records DESC
""")

show("6. TOP 10 ARTICLES", """
    SELECT
        product_rank,
        article_id,
        product_name,
        purchase_records,
        abc_class
    FROM analytics.article_concentration
    ORDER BY product_rank
    LIMIT 10
""")

show("7. PRODUCT CONCENTRATION", """
    SELECT
        SUM(purchase_records) FILTER (
            WHERE product_rank <= 100
        ) * 100.0 / SUM(purchase_records)
            AS top_100_share_pct,
        SUM(purchase_records) FILTER (
            WHERE product_rank <= 1000
        ) * 100.0 / SUM(purchase_records)
            AS top_1000_share_pct,
        SUM(purchase_records) FILTER (
            WHERE product_rank <= 10000
        ) * 100.0 / SUM(purchase_records)
            AS top_10000_share_pct
    FROM analytics.article_concentration
""")

show("8. MONTHLY GROWTH", """
    SELECT
        year_month,
        purchase_records,
        mom_growth_pct,
        yoy_growth_pct
    FROM analytics.monthly_growth
    ORDER BY month_start
""")

con.execute("CHECKPOINT")
con.close()

print("\n========== ALL ADVANCED SQL CHECKS PASSED ==========")
