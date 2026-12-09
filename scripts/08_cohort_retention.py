from pathlib import Path
import duckdb
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

con = duckdb.connect("database/hm_retail.duckdb")

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

print("========== 1. BUILD COHORT TABLES ==========")

con.execute("BEGIN TRANSACTION")

try:
    sql = Path("sql/05_cohort_retention.sql").read_text()

    for statement in sql.split(";"):
        if statement.strip():
            con.execute(statement)
            print("PASS:", statement.strip().splitlines()[0])

    print("\n========== 2. DATA VALIDATION ==========")

    customers = con.execute("""
        SELECT SUM(cohort_customers)
        FROM analytics.cohort_sizes
    """).fetchone()[0]

    assert customers == 1362281
    print(f"PASS: Cohort customers = {customers:,}")

    records = con.execute("""
        SELECT SUM(purchase_records)
        FROM analytics.customer_monthly_activity
    """).fetchone()[0]

    assert records == 31788324
    print(f"PASS: Purchase records = {records:,}")

    invalid = con.execute("""
        SELECT COUNT(*)
        FROM analytics.cohort_retention
        WHERE retention_rate_pct NOT BETWEEN 0 AND 100
           OR active_customers > cohort_customers
           OR month_number < 0
           OR activity_month > DATE '2020-08-01'
           OR (
               month_number = 0
               AND active_customers <> cohort_customers
           )
    """).fetchone()[0]

    assert invalid == 0
    print("PASS: Retention rates and Month 0")

    cells = con.execute("""
        SELECT COUNT(*)
        FROM analytics.cohort_retention
    """).fetchone()[0]

    assert cells == 276
    print(f"PASS: Cohort matrix cells = {cells}")

    expected_records = con.execute("""
        SELECT SUM(a.purchase_records)
        FROM analytics.customer_monthly_activity a
        JOIN analytics.customer_cohorts c
            USING (customer_key)
        WHERE c.cohort_month BETWEEN
            DATE '2018-10-01' AND DATE '2020-08-01'
          AND a.activity_month BETWEEN
            DATE '2018-10-01' AND DATE '2020-08-01'
    """).fetchone()[0]

    actual_records = con.execute("""
        SELECT SUM(purchase_records)
        FROM analytics.cohort_retention
    """).fetchone()[0]

    assert actual_records == expected_records
    print("PASS: Cohort purchase reconciliation")

    windows = con.execute("""
        SELECT *
        FROM analytics.repeat_purchase_windows
        ORDER BY window_days
    """).fetchdf()

    assert len(windows) == 3
    assert windows["eligible_customers"].nunique() == 1
    assert windows["eligible_customers"].iloc[0] > 0
    assert windows["repeat_customers"].is_monotonic_increasing
    assert windows["repeat_rate_pct"].between(0, 100).all()

    print("PASS: Repeat purchase window validation")

    con.execute("COMMIT")

except Exception:
    con.execute("ROLLBACK")
    raise

print("\n========== 3. RETENTION SUMMARY ==========")

curve = con.execute("""
    SELECT *
    FROM analytics.retention_curve
    ORDER BY month_number
""").fetchdf()

print(
    curve.loc[
        curve["month_number"].isin([0, 1, 3, 6, 12])
    ].round(4).to_string(index=False)
)

print("\n========== 4. REPEAT PURCHASE WINDOWS ==========")
print(windows.round(4).to_string(index=False))

print("\n========== 5. COHORT VISUALIZATION ==========")

cohort = con.execute("""
    SELECT *
    FROM analytics.cohort_retention
    ORDER BY cohort_month, month_number
""").fetchdf()

cohort["cohort_month"] = (
    cohort["cohort_month"].dt.strftime("%Y-%m")
)

matrix = cohort.pivot(
    index="cohort_month",
    columns="month_number",
    values="retention_rate_pct"
).sort_index()

output = Path("data/processed")
figures = Path("reports/figures")

output.mkdir(parents=True, exist_ok=True)
figures.mkdir(parents=True, exist_ok=True)

cohort.to_csv(
    output / "cohort_retention.csv",
    index=False
)

curve.to_csv(
    output / "retention_curve.csv",
    index=False
)

windows.to_csv(
    output / "repeat_purchase_windows.csv",
    index=False
)

matrix.to_csv(
    output / "cohort_retention_matrix.csv"
)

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

fig, ax = plt.subplots(figsize=(16, 11))

values = np.ma.masked_invalid(
    matrix.to_numpy(dtype=float)
)

cmap = plt.get_cmap("Reds").copy()
cmap.set_bad("#F1F3F5")

image = ax.imshow(
    values,
    aspect="auto",
    cmap=cmap,
    vmin=0,
    vmax=100
)

ax.set_xticks(range(len(matrix.columns)))
ax.set_xticklabels(matrix.columns)

ax.set_yticks(range(len(matrix.index)))
ax.set_yticklabels(matrix.index)

for i in range(matrix.shape[0]):
    for j in range(matrix.shape[1]):
        v = matrix.iloc[i, j]

        if np.isfinite(v):
            ax.text(
                j, i, f"{v:.0f}%",
                ha="center",
                va="center",
                fontsize=7,
                color="white" if v >= 60 else "#343434"
            )

ax.set_title("Monthly Customer Cohort Retention")
ax.set_xlabel("Months Since First Observed Purchase")
ax.set_ylabel("Customer Cohort")

fig.colorbar(
    image,
    ax=ax,
    label="Retention Rate (%)"
)

save(fig, "12_cohort_retention_heatmap")

fig, ax = plt.subplots(figsize=(11, 5.5))

ax.plot(
    curve["month_number"],
    curve["weighted_retention_pct"],
    color="#CC1734",
    marker="o",
    linewidth=2
)

ax.set_title("Weighted Monthly Customer Retention")
ax.set_xlabel("Months Since First Observed Purchase")
ax.set_ylabel("Retention Rate")
ax.yaxis.set_major_formatter(PercentFormatter(100))
ax.set_ylim(0, 105)
ax.grid(axis="y", alpha=0.2)

save(fig, "13_customer_retention_curve")

fig, ax = plt.subplots(figsize=(9, 5.5))

bars = ax.bar(
    windows["window_days"].astype(str),
    windows["repeat_rate_pct"],
    color="#CC1734",
    width=0.5
)

ax.bar_label(bars, fmt="%.2f%%", padding=5)
ax.set_title("Cumulative Repeat Purchase Rate")
ax.set_xlabel("Days After First Observed Purchase")
ax.set_ylabel("Repeat Customer Rate")
ax.yaxis.set_major_formatter(PercentFormatter(100))
ax.set_ylim(0, 105)

save(fig, "14_repeat_purchase_windows")

con.execute("CHECKPOINT")
con.close()

print("\n========== ALL COHORT CHECKS PASSED ==========")
