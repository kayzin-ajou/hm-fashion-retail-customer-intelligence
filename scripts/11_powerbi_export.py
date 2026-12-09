from pathlib import Path
import duckdb
import pandas as pd
from openpyxl import load_workbook

output = Path("dashboard/powerbi/HM_PowerBI_Data.xlsx")

con = duckdb.connect(
    "database/hm_retail.duckdb",
    read_only=True
)

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")

tables = {}

sources = {
    "KPI_Summary": "kpi_summary",
    "Monthly_Performance": "monthly_performance",
    "Monthly_Growth": "monthly_growth",
    "Seasonality": "seasonal_performance",
    "Channel_Performance": "channel_performance",
    "Channel_Overlap": "channel_customer_overlap",
    "Product_Groups": "category_performance",
    "ABC_Analysis": "abc_summary",
    "Age_Groups": "age_group_performance",
    "RFM_Segments": "rfm_segment_summary",
    "RFM_Age_Groups": "rfm_age_segments",
    "Cohort_Retention": "cohort_retention",
    "Retention_Curve": "retention_curve",
    "Repeat_Windows": "repeat_purchase_windows"
}

for name, source in sources.items():
    tables[name] = con.execute(
        f"SELECT * FROM analytics.{source}"
    ).fetchdf()

tables["Recommendation_Metrics"] = pd.read_csv(
    "reports/recommendation/recommendation_metrics.csv"
)

tables["Recommendation_Coverage"] = pd.read_csv(
    "reports/recommendation/recommendation_coverage.csv"
)

tables["Purchase_Frequency"] = pd.read_csv(
    "reports/eda/purchase_frequency.csv"
)

tables["Dim_Date"] = con.execute("""
    SELECT *
    FROM analytics.dim_date
    ORDER BY date_key
""").fetchdf()

tables["Dim_Product_Group"] = con.execute("""
    SELECT DISTINCT product_group
    FROM analytics.dim_article
    WHERE product_group IS NOT NULL
    ORDER BY product_group
""").fetchdf()

tables["Dim_Channel"] = con.execute("""
    SELECT *
    FROM analytics.dim_channel
""").fetchdf()

tables["Fact_Purchase_Daily"] = con.execute("""
    SELECT
        f.transaction_date AS date_key,
        a.product_group,
        f.sales_channel_id,
        COUNT(*) AS purchase_records,
        SUM(f.price) AS recorded_purchase_value
    FROM analytics.fact_transactions f
    JOIN analytics.dim_article a
        USING (article_key)
    GROUP BY ALL
    ORDER BY 1, 2, 3
""").fetchdf()

con.close()

assert (
    tables["Fact_Purchase_Daily"]["purchase_records"].sum()
    == 31788324
)

assert not tables["Fact_Purchase_Daily"][
    ["date_key", "product_group", "sales_channel_id"]
].isna().any().any()

assert len(tables["Dim_Date"]) == 734

with pd.ExcelWriter(
    output,
    engine="xlsxwriter",
    date_format="yyyy-mm-dd",
    datetime_format="yyyy-mm-dd"
) as writer:

    for name, df in tables.items():

        df.to_excel(
            writer,
            sheet_name=name,
            index=False,
            header=False,
            startrow=1
        )

        ws = writer.sheets[name]

        ws.add_table(
            0, 0,
            len(df), len(df.columns) - 1,
            {
                "name": name,
                "columns": [
                    {"header": str(c)}
                    for c in df.columns
                ],
                "style": "Table Style Medium 2"
            }
        )

        ws.freeze_panes(1, 0)
        ws.set_column(0, len(df.columns) - 1, 22)

        print(f"PASS: {name} | {len(df):,} rows")

wb = load_workbook(output)

assert len(wb.sheetnames) == len(tables)

for name, df in tables.items():
    assert name in wb[name].tables
    assert wb[name].max_row == len(df) + 1

wb.close()

print("\n========== POWER BI DATA READY ==========")
print(f"Tables: {len(tables)}")
print("Purchase records: 31,788,324")
print(f"File: {output}")
print(f"Size: {output.stat().st_size / 1024**2:.2f} MB")
print("ALL POWER BI EXPORT CHECKS PASSED")
