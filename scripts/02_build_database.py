from pathlib import Path
from tempfile import TemporaryDirectory
import duckdb

DB_PATH = Path("database/hm_retail.duckdb")
OUTPUT = Path("data/processed")

con = duckdb.connect(str(DB_PATH))

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

con.execute("CREATE SCHEMA IF NOT EXISTS raw")
con.execute("CREATE SCHEMA IF NOT EXISTS clean")
con.execute("CREATE SCHEMA IF NOT EXISTS analytics")

print("========== 1. IMPORT ARTICLES ==========")

con.execute("""
    CREATE OR REPLACE TABLE raw.articles AS
    SELECT *
    FROM read_csv_auto(
        'data/raw/articles.csv',
        all_varchar = true,
        header = true
    )
""")

print("PASS: Articles imported")

print("\n========== 2. IMPORT CUSTOMERS ==========")

con.execute("""
    CREATE OR REPLACE TABLE raw.customers AS
    SELECT *
    FROM read_csv_auto(
        'data/raw/customers.csv',
        all_varchar = true,
        header = true
    )
""")

print("PASS: Customers imported")

print("\n========== 3. IMPORT TRANSACTIONS ==========")

con.execute("""
    CREATE OR REPLACE TABLE raw.transactions AS
    SELECT
        CAST(t_dat AS DATE) AS t_dat,
        customer_id,
        article_id,
        CAST(price AS DOUBLE) AS price,
        CAST(sales_channel_id AS SMALLINT)
            AS sales_channel_id
    FROM read_csv_auto(
        'data/raw/transactions_train.csv',
        all_varchar = true,
        header = true
    )
""")

print("PASS: Transactions imported")

print("\n========== 4. DATABASE VALIDATION ==========")

expected = {
    "articles": 105542,
    "customers": 1371980,
    "transactions": 31788324,
}

for table, expected_count in expected.items():
    count = con.execute(
        f"SELECT COUNT(*) FROM raw.{table}"
    ).fetchone()[0]

    assert count == expected_count, (
        f"Row count mismatch: {table}"
    )

    print(f"PASS: raw.{table} = {count:,}")

print("\n========== 5. PARQUET EXPORT ==========")

with TemporaryDirectory(dir=OUTPUT) as temp:
    temp_path = Path(temp)

    for table, expected_count in expected.items():
        path = temp_path / f"{table}.parquet"

        con.execute(f"""
            COPY raw.{table}
            TO '{path.as_posix()}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        count = con.execute(f"""
            SELECT COUNT(*)
            FROM read_parquet('{path.as_posix()}')
        """).fetchone()[0]

        assert count == expected_count

        print(
            f"PASS: {table}.parquet | "
            f"{count:,} rows | "
            f"{path.stat().st_size / 1024**2:,.2f} MB"
        )

    for table in expected:
        filename = f"{table}.parquet"
        (temp_path / filename).replace(
            OUTPUT / filename
        )

print("\n========== 6. DATABASE SCHEMAS ==========")

for row in con.execute("""
    SELECT schema_name
    FROM information_schema.schemata
    WHERE schema_name IN ('raw', 'clean', 'analytics')
    ORDER BY schema_name
""").fetchall():
    print(row[0])

con.execute("CHECKPOINT")
con.close()

print("\n========== 7. FILE SIZES ==========")

print(
    f"DuckDB: "
    f"{DB_PATH.stat().st_size / 1024**2:,.2f} MB"
)

for path in sorted(OUTPUT.glob("*.parquet")):
    print(
        f"{path.name}: "
        f"{path.stat().st_size / 1024**2:,.2f} MB"
    )

print("\n========== ALL CHECKS PASSED ==========")
