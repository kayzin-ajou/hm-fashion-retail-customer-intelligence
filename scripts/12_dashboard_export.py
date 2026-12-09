from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "database/hm_retail.duckdb"
OUTPUT = ROOT / "dashboard/data"

OUTPUT.mkdir(parents=True, exist_ok=True)

TABLES = [
    "kpi_summary",
    "monthly_performance",
    "monthly_growth",
    "seasonal_performance",
    "channel_performance",
    "channel_customer_overlap",
    "category_performance",
    "category_channel_performance",
    "abc_summary",
    "age_group_performance",
    "rfm_segment_summary",
    "rfm_age_segments",
    "cohort_retention",
    "cohort_sizes",
    "retention_curve",
    "repeat_purchase_windows",
]

print("========== DASHBOARD DATA EXPORT ==========")

with duckdb.connect(str(DATABASE), read_only=True) as con:

    for table in TABLES:
        df = con.execute(
            f"SELECT * FROM analytics.{table}"
        ).df()

        forbidden = {
            "customer_id",
            "customer_key",
            "article_id",
            "article_key",
        }

        assert not forbidden.intersection(df.columns), table
        assert not df.empty, table

        target = OUTPUT / f"{table}.csv"
        df.to_csv(target, index=False)

        print(
            f"PASS: {table:<32}"
            f"{len(df):>6,} rows | "
            f"{target.stat().st_size / 1024:,.1f} KB"
        )

print("\n========== RECOMMENDATION EXPORT ==========")

source = (
    ROOT / "reports/recommendation"
    / "recommendation_metrics.csv"
)

metrics = pd.read_csv(source)

required = [
    "model",
    "split",
    "population",
    "customers",
    "map_at_12",
    "hit_rate_at_12",
    "precision_at_12",
    "recall_at_12",
]

missing = set(required) - set(metrics.columns)
assert not missing, f"Missing columns: {missing}"

metrics[required].to_csv(
    OUTPUT / "recommendation_metrics.csv",
    index=False
)

print(f"PASS: recommendation_metrics | {len(metrics)} rows")

print("\n========== KPI VALIDATION ==========")

kpi = pd.read_csv(
    OUTPUT / "kpi_summary.csv"
).iloc[0]

assert int(kpi["purchase_records"]) == 31_788_324
assert int(kpi["registered_customers"]) == 1_371_980
assert int(kpi["purchasing_customers"]) == 1_362_281
assert int(kpi["purchased_articles"]) == 104_547
assert int(kpi["repeat_customers"]) == 914_308

print(f"Purchase records: {kpi['purchase_records']:,.0f}")
print(f"Registered customers: {kpi['registered_customers']:,.0f}")
print(f"Purchasing customers: {kpi['purchasing_customers']:,.0f}")
print(f"Purchased articles: {kpi['purchased_articles']:,.0f}")
print(f"Repeat customers: {kpi['repeat_customers']:,.0f}")
print(f"Repeat rate: {kpi['repeat_customer_rate_pct']:.2f}%")

print("\n========== ADDITIONAL REPORT SCHEMAS ==========")

for relative in [
    "reports/eda/purchase_frequency.csv",
    "reports/eda/statistical_results.csv",
    "reports/recommendation/recommendation_coverage.csv",
    "reports/recommendation/selected_model_test.csv",
]:
    path = ROOT / relative
    frame = pd.read_csv(path, nrows=0)
    print(f"\n{relative}")
    print(", ".join(frame.columns))

print("\n========== EXPORTED DATA SIZE ==========")

files = list(OUTPUT.glob("*.csv"))
total = sum(p.stat().st_size for p in files)

print(f"CSV files: {len(files)}")
print(f"Total size: {total / 1024:,.2f} KB")

print("\nSUCCESS: Dashboard data export completed.")
