from pathlib import Path
from datetime import date, datetime
from numbers import Integral, Real

import duckdb
import pandas as pd
import xlsxwriter
from openpyxl import load_workbook

OUTPUT = Path("reports/excel/HM_Business_Analytics_Report.xlsx")
OUTPUT.parent.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(
    "database/hm_retail.duckdb",
    read_only=True
)

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")

def query(sql):
    return con.execute(sql).fetchdf()

def table(name, order=""):
    return query(f"SELECT * FROM analytics.{name} {order}")

print("========== 1. COLLECT ANALYTICAL DATA ==========")

kpi = table("kpi_summary")

kpi_definitions = [
    ("Purchase Records", "purchase_records", "Records"),
    ("Customers in Dataset", "registered_customers", "Customers"),
    ("Purchasing Customers", "purchasing_customers", "Customers"),
    ("Observed Buyer Share", "customer_activation_rate_pct", "%"),
    ("Purchased Articles", "purchased_articles", "Articles"),
    ("Recorded Purchase Value", "total_recorded_purchase_value", "Source units"),
    ("Average Recorded Price", "average_recorded_price", "Source units"),
    ("Records per Purchasing Customer", "average_purchase_frequency", "Records"),
    ("Repeat Customers", "repeat_customers", "Customers"),
    ("Repeat Customer Rate", "repeat_customer_rate_pct", "%"),
]

rows = []

for label, field, unit in kpi_definitions:
    value = kpi.iloc[0][field]

    if unit == "%":
        value /= 100

    rows.append({
        "metric": label,
        "value": value,
        "unit": unit
    })

summary = pd.DataFrame(rows)

recommendation = pd.read_csv(
    "reports/recommendation/recommendation_metrics.csv"
)

coverage = pd.read_csv(
    "reports/recommendation/recommendation_coverage.csv"
)

test_models = recommendation.loc[
    (recommendation["split"] == "Test")
    & (recommendation["population"] == "All Customers")
].copy()

test_models = test_models.merge(
    coverage.loc[coverage["split"] == "Test"],
    on=["split", "model"],
    validate="one_to_one"
).sort_values("map_at_12", ascending=False)

selected = pd.read_csv(
    "reports/recommendation/selected_model_test.csv"
)

methodology = pd.DataFrame([
    ("Data Source", "H&M Personalized Fashion Recommendations, Kaggle"),
    ("Source URL", "https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data"),
    ("Observation Period", "2018-09-20 to 2020-09-22"),
    ("Purchase Records", "One row per recorded purchase entry; not an order."),
    ("Price", "Original source units; not verified currency or company revenue."),
    ("Customers", "Customer population supplied in the dataset."),
    ("Repeat Customer", "Purchases on at least two distinct dates."),
    ("Channel", "Original sales channel identifiers retained."),
    ("ABC Analysis", "Purchase-volume-based cumulative 80%, 95%, and 100% thresholds."),
    ("Growth Analysis", "Incomplete September 2018 and September 2020 excluded."),
    ("Seasonality", "Complete observed months only; limited historical coverage."),
    ("RFM Reference", "2020-09-23"),
    ("RFM Frequency", "Distinct observed purchase dates."),
    ("RFM Monetary", "Sum of recorded purchase prices."),
    ("RFM Scores", "Empirical quintiles; identical values receive identical scores."),
    ("Cohort Definition", "Month of first observed purchase."),
    ("Retention", "Active cohort customers divided by original cohort size."),
    ("Repeat Windows", "Common eligible population with 90 days of follow-up."),
    ("Statistical Test", "Chi-square independence test; unknown ages excluded."),
    ("Effect Size", "Cramer's V measures association strength."),
    ("Recommendation Validation", "2020-09-09 to 2020-09-15"),
    ("Recommendation Test", "2020-09-16 to 2020-09-22"),
    ("Recommendation Sample", "20,000 purchasing customers per period."),
    ("Selected Strategy", str(selected.iloc[0]["model"])),
    ("Recommendation Limitation", "Heuristic ranking; not verified causal uplift."),
    ("Product Availability", "Inventory, stock and marketing exposure unavailable."),
    ("Data Restrictions", "Raw competition data is not included in this workbook."),
    ("Project Type", "Independent portfolio analysis using historical public competition data.")
], columns=["topic", "definition"])

sheets = {
    "KPI Summary": summary,
    "Monthly Performance": table(
        "monthly_performance",
        "ORDER BY month_start"
    ),
    "Monthly Growth": table(
        "monthly_growth",
        "ORDER BY month_start"
    ),
    "Seasonality": table(
        "seasonal_performance",
        "ORDER BY month_number"
    ),
    "Channel Performance": table(
        "channel_performance",
        "ORDER BY sales_channel_id"
    ),
    "Channel Overlap": table(
        "channel_customer_overlap",
        "ORDER BY customers DESC"
    ),
    "Product Groups": table(
        "category_performance",
        "ORDER BY purchase_records DESC"
    ),
    "Category Channels": table(
        "category_channel_performance",
        "ORDER BY product_group, sales_channel_id"
    ),
    "Top Articles": query("""
        SELECT
            product_rank,
            article_id,
            product_name,
            product_type,
            product_group,
            colour_group,
            purchase_records,
            purchasing_customers,
            recorded_purchase_value,
            purchase_share_pct,
            cumulative_share_pct,
            abc_class
        FROM analytics.article_concentration
        ORDER BY product_rank
        LIMIT 1000
    """),
    "ABC Analysis": table(
        "abc_summary",
        "ORDER BY abc_class"
    ),
    "Age Groups": table(
        "age_group_performance",
        "ORDER BY purchase_records DESC"
    ),
    "Purchase Frequency": pd.read_csv(
        "reports/eda/purchase_frequency.csv"
    ),
    "Customer Activity": pd.read_csv(
        "reports/eda/customer_activity_summary.csv"
    ),
    "Statistical Results": pd.read_csv(
        "reports/eda/statistical_results.csv"
    ),
    "RFM Segments": table(
        "rfm_segment_summary",
        "ORDER BY recorded_purchase_value DESC"
    ),
    "RFM Age Groups": table(
        "rfm_age_segments",
        "ORDER BY age_group, customer_segment"
    ),
    "RFM Thresholds": table("rfm_thresholds"),
    "Cohort Retention": table(
        "cohort_retention",
        "ORDER BY cohort_month, month_number"
    ),
    "Retention Curve": table(
        "retention_curve",
        "ORDER BY month_number"
    ),
    "Repeat Windows": table(
        "repeat_purchase_windows",
        "ORDER BY window_days"
    ),
    "Recommendation Metrics": recommendation,
    "Recommendation Test": test_models,
    "Methodology": methodology,
}

con.close()

assert len(sheets) == 23

print(f"PASS: {len(sheets)} analytical worksheets")

print("\n========== 2. CREATE EXCEL WORKBOOK ==========")

workbook = xlsxwriter.Workbook(str(OUTPUT))

workbook.set_properties({
    "title": "H&M Fashion Retail & Customer Intelligence",
    "author": "Kay Zin",
    "subject": "Independent Retail Analytics Portfolio",
    "comments": "Historical dataset analysis"
})

NAVY = "#17365D"
RED = "#CC1734"
GRAY = "#A5ABB3"

base = {
    "font_name": "Calibri",
    "font_size": 11,
    "font_color": "#263238",
    "valign": "vcenter"
}

header = workbook.add_format({
    **base,
    "bold": True,
    "bg_color": NAVY,
    "font_color": "#FFFFFF",
    "text_wrap": True
})

formats = {}

number_formats = {
    "text": "General",
    "integer": "#,##0",
    "decimal": "#,##0.00",
    "precise": "#,##0.0000",
    "percent": "0.00%",
    "date": "yyyy-mm-dd",
    "scientific": "0.000E+00"
}

for band, color in enumerate(["#FFFFFF", "#F0F5FA"]):
    for kind, number_format in number_formats.items():
        formats[(band, kind)] = workbook.add_format({
            **base,
            "bg_color": color,
            "num_format": number_format,
            "text_wrap": kind == "text"
        })

ratio_columns = {
    "map_at_12",
    "recall_at_12",
    "precision_at_12",
    "hit_rate_at_12"
}

def classify(column, value):
    if isinstance(value, (pd.Timestamp, date, datetime)):
        return "date", value

    if isinstance(value, bool):
        return "text", str(value)

    if column.endswith("_pct"):
        return "percent", float(value) / 100

    if column in ratio_columns:
        return "precise", float(value)

    if column == "p_value":
        return "scientific", float(value)

    if isinstance(value, Integral):
        return "integer", int(value)

    if isinstance(value, Real):
        if any(x in column for x in [
            "price", "value", "monetary", "cramers_v"
        ]):
            return "precise", float(value)

        if float(value).is_integer():
            return "integer", int(value)

        return "decimal", float(value)

    return "text", str(value)

def write_sheet(name, df):
    ws = workbook.add_worksheet(name)

    ws.hide_gridlines(2)
    ws.freeze_panes(1, 1)
    ws.set_default_row(19)
    ws.set_row(0, 32)
    ws.set_tab_color(NAVY)

    columns = list(df.columns)

    for j, column in enumerate(columns):
        label = column.replace("_", " ").title()
        ws.write_string(0, j, label, header)

        values = df[column].dropna().astype(str)

        width = max(
            len(label) + 3,
            int(values.str.len().max()) + 3
            if len(values) else 12
        )

        ws.set_column(j, j, min(max(width, 13), 42))

    for i, row in enumerate(df.itertuples(
        index=False,
        name=None
    ), start=1):

        band = (i - 1) % 2

        for j, (column, value) in enumerate(zip(columns, row)):

            if pd.isna(value):
                ws.write_blank(
                    i, j, None,
                    formats[(band, "text")]
                )
                continue

            if name == "KPI Summary" and column == "value":
                unit = row[2]

                if unit == "%":
                    kind, value = "percent", float(value)
                elif unit in {"Customers", "Articles"}:
                    kind, value = "integer", int(value)
                elif row[0] == "Purchase Records":
                    kind, value = "integer", int(value)
                elif unit == "Source units":
                    kind, value = "precise", float(value)
                else:
                    kind, value = "decimal", float(value)
            else:
                kind, value = classify(column, value)

            fmt = formats[(band, kind)]

            if kind == "date":
                ws.write_datetime(i, j, value, fmt)
            elif kind == "text":
                ws.write_string(i, j, str(value), fmt)
            else:
                ws.write_number(i, j, float(value), fmt)

    ws.autofilter(
        0, 0, len(df), len(columns) - 1
    )

    if name == "Methodology":
        ws.set_column("A:A", 31)
        ws.set_column("B:B", 90)

        for i in range(1, len(df) + 1):
            ws.set_row(i, 32)

    if name == "KPI Summary":
        ws.set_column("A:A", 36)
        ws.set_column("B:B", 22)
        ws.set_column("C:C", 20)

    print(f"PASS: {name} | {len(df):,} rows")

    return ws

worksheets = {
    name: write_sheet(name, df)
    for name, df in sheets.items()
}

print("\n========== 3. CREATE EXCEL CHARTS ==========")

def add_chart(
    sheet,
    chart_type,
    category,
    values,
    title,
    y_title,
    percent=False
):
    df = sheets[sheet]
    ws = worksheets[sheet]
    columns = list(df.columns)

    chart = workbook.add_chart({
        "type": chart_type
    })

    category_col = columns.index(category)

    for index, value in enumerate(values):

        value_col = columns.index(value)

        series = {
            "name": value.replace("_", " ").title(),
            "categories": [
                sheet, 1, category_col,
                len(df), category_col
            ],
            "values": [
                sheet, 1, value_col,
                len(df), value_col
            ]
        }

        color = [RED, GRAY, NAVY][index % 3]

        if chart_type == "line":
            series["line"] = {
                "color": color,
                "width": 2.25
            }
        else:
            series["fill"] = {"color": color}
            series["border"] = {"none": True}

        chart.add_series(series)

    chart.set_title({"name": title})

    chart.set_y_axis({
        "name": y_title,
        "num_format": (
            "0%" if percent else "#,##0"
        ),
        "major_gridlines": {
            "visible": True,
            "line": {"color": "#E5E7EB"}
        }
    })

    chart.set_legend({
        "none": len(values) == 1,
        "position": "bottom"
    })

    chart.set_chartarea({
        "border": {"none": True},
        "fill": {"color": "#FFFFFF"}
    })

    chart.set_size({
        "width": 760,
        "height": 380
    })

    ws.insert_chart(
        1,
        len(columns) + 1,
        chart
    )

    print(f"PASS: {title}")

add_chart(
    "Monthly Performance",
    "line",
    "year_month",
    ["purchase_records"],
    "Monthly Purchase Activity",
    "Purchase Records"
)

add_chart(
    "ABC Analysis",
    "column",
    "abc_class",
    ["article_share_pct", "purchase_share_pct"],
    "ABC Product Concentration",
    "Share",
    percent=True
)

add_chart(
    "RFM Segments",
    "column",
    "customer_segment",
    ["customer_share_pct", "value_share_pct"],
    "Customer Share vs. Recorded Value",
    "Share",
    percent=True
)

add_chart(
    "Repeat Windows",
    "column",
    "window_days",
    ["repeat_rate_pct"],
    "Cumulative Repeat Purchase Rate",
    "Repeat Rate",
    percent=True
)

add_chart(
    "Retention Curve",
    "line",
    "month_number",
    ["weighted_retention_pct"],
    "Monthly Customer Retention",
    "Retention Rate",
    percent=True
)

workbook.close()

print("\n========== 4. VERIFY EXCEL WORKBOOK ==========")

wb = load_workbook(
    OUTPUT,
    read_only=True,
    data_only=True
)

assert len(wb.sheetnames) == 23

for name, df in sheets.items():

    ws = wb[name]

    assert ws.max_row == len(df) + 1
    assert ws.max_column == len(df.columns)

    print(f"PASS: {name} integrity")

kpi_values = {
    row[0]: row[1]
    for row in wb["KPI Summary"].iter_rows(
        min_row=2,
        values_only=True
    )
}

assert kpi_values["Purchase Records"] == 31788324
assert kpi_values["Purchasing Customers"] == 1362281
assert kpi_values["Repeat Customers"] == 914308

assert abs(
    kpi_values["Repeat Customer Rate"]
    - 914308 / 1362281
) < 1e-8

assert test_models.iloc[0]["model"] == "Hybrid"

wb.close()

from zipfile import ZipFile

with ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None

    charts = [
        name for name in archive.namelist()
        if name.startswith("xl/charts/chart")
        and name.endswith(".xml")
    ]

    assert len(charts) == 5

print("PASS: Core KPI reconciliation")
print("PASS: Excel archive integrity")
print("PASS: 5 Excel charts")

print("\n========== FINAL EXCEL REPORT ==========")

print(f"File: {OUTPUT}")
print(f"Worksheets: {len(sheets)}")
print(f"Charts: {len(charts)}")
print(f"Size: {OUTPUT.stat().st_size / 1024:.2f} KB")

print("\n========== ALL EXCEL CHECKS PASSED ==========")
