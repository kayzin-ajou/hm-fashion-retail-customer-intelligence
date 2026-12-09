from pathlib import Path
from math import isclose
import duckdb
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

con = duckdb.connect("database/hm_retail.duckdb")

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

print("========== 1. BUILD RFM TABLES ==========")

con.execute("BEGIN TRANSACTION")

try:
    sql = Path("sql/04_rfm_segmentation.sql").read_text()

    for statement in sql.split(";"):
        if statement.strip():
            con.execute(statement)
            print("PASS:", statement.strip().splitlines()[0])

    print("\n========== 2. CUSTOMER VALIDATION ==========")

    count, unique, records, value = con.execute("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT customer_key),
            SUM(purchase_records),
            SUM(monetary)
        FROM analytics.rfm_customer_segments
    """).fetchone()

    assert count == unique == 1362281
    assert records == 31788324

    expected_value = con.execute("""
        SELECT SUM(price)
        FROM analytics.fact_transactions
    """).fetchone()[0]

    assert isclose(
        value,
        expected_value,
        rel_tol=1e-9,
        abs_tol=1e-6
    )

    print(f"PASS: Customers = {count:,}")
    print(f"PASS: Purchase records = {records:,}")
    print("PASS: Recorded value reconciliation")

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM analytics.rfm_customer_segments
        WHERE r_score NOT BETWEEN 1 AND 5
           OR f_score NOT BETWEEN 1 AND 5
           OR m_score NOT BETWEEN 1 AND 5
           OR rfm_total NOT BETWEEN 3 AND 15
           OR recency_days < 1
           OR frequency < 1
           OR monetary <= 0
           OR customer_segment IS NULL
           OR r_score IS NULL
           OR f_score IS NULL
           OR m_score IS NULL
    """).fetchone()[0]

    assert invalid == 0
    print("PASS: RFM score validation")

    for table in [
        "rfm_segment_summary",
        "rfm_age_segments",
    ]:
        n, records, total = con.execute(f"""
            SELECT
                SUM(customers),
                SUM(purchase_records),
                SUM(recorded_purchase_value)
            FROM analytics.{table}
        """).fetchone()

        assert n == count
        assert records == 31788324
        assert isclose(total, value, rel_tol=1e-9)

        print(f"PASS: {table}")

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

print("\n========== 3. RFM THRESHOLDS ==========")

thresholds = con.execute("""
    SELECT *
    FROM analytics.rfm_thresholds
""").fetchdf()

print(thresholds.T.to_string(header=False))

print("\n========== 4. CUSTOMER SEGMENTS ==========")

summary = con.execute("""
    SELECT *
    FROM analytics.rfm_segment_summary
    ORDER BY recorded_purchase_value DESC
""").fetchdf()

print(summary[[
    "customer_segment",
    "customers",
    "customer_share_pct",
    "value_share_pct",
    "avg_recency_days",
    "avg_purchase_days",
    "avg_rfm_score"
]].round(4).to_string(index=False))

assert np.isclose(summary["customer_share_pct"].sum(), 100)
assert np.isclose(summary["value_share_pct"].sum(), 100)

print("\n========== 5. EXPORT REPORTS ==========")

output = Path("data/processed")
figures = Path("reports/figures")

output.mkdir(parents=True, exist_ok=True)
figures.mkdir(parents=True, exist_ok=True)

summary.to_csv(
    output / "rfm_segment_summary.csv",
    index=False
)

thresholds.to_csv(
    output / "rfm_thresholds.csv",
    index=False
)

con.execute("""
    SELECT *
    FROM analytics.rfm_age_segments
""").fetchdf().to_csv(
    output / "rfm_age_segments.csv",
    index=False
)

print("PASS: RFM CSV reports")

RED = "#CC1734"
GRAY = "#A5ABB3"

plt.rcParams.update({
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "figure.facecolor": "white"
})

def save(fig, name):
    fig.tight_layout()
    path = figures / f"{name}.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    assert path.stat().st_size > 0
    print(f"PASS: {path.name}")

print("\n========== 6. VISUALIZATION ==========")

fig, ax = plt.subplots(figsize=(11, 6))

plot = summary.sort_values(
    "customer_share_pct",
    ascending=True
)

bars = ax.barh(
    plot["customer_segment"],
    plot["customer_share_pct"],
    color=RED
)

ax.bar_label(bars, fmt="%.1f%%", padding=4)
ax.set_xlim(0, plot["customer_share_pct"].max() * 1.25)
ax.set_title("RFM Customer Segment Distribution")
ax.set_xlabel("Customer Share (%)")

save(fig, "09_rfm_customer_segments")

fig, ax = plt.subplots(figsize=(11, 6))

y = np.arange(len(summary))
height = 0.36

ax.barh(
    y - height / 2,
    summary["customer_share_pct"],
    height,
    color=GRAY,
    label="Customer Share"
)

ax.barh(
    y + height / 2,
    summary["value_share_pct"],
    height,
    color=RED,
    label="Recorded Value Share"
)

ax.set_yticks(y, summary["customer_segment"])
ax.invert_yaxis()
ax.set_title("Customer Share vs. Recorded Purchase Value")
ax.set_xlabel("Share (%)")
ax.legend(frameon=False)

save(fig, "10_rfm_customer_value")

fig, ax = plt.subplots(figsize=(10, 6))

ax.scatter(
    summary["avg_recency_days"],
    summary["avg_purchase_days"],
    s=summary["customer_share_pct"] * 35 + 40,
    color=RED,
    alpha=0.65
)

for row in summary.itertuples():
    ax.annotate(
        row.customer_segment,
        (row.avg_recency_days, row.avg_purchase_days),
        xytext=(6, 6),
        textcoords="offset points",
        fontsize=8
    )

ax.set_title("RFM Segment Behaviour")
ax.set_xlabel("Average Recency (Days)")
ax.set_ylabel("Average Purchase Days")

save(fig, "11_rfm_segment_behaviour")

con.execute("CHECKPOINT")
con.close()

print("\n========== ALL RFM CHECKS PASSED ==========")
