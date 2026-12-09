# %% [markdown]
# # H&M Fashion Retail & Customer Intelligence
# Exploratory Data Analysis and Statistical Analysis

# %%
from pathlib import Path
import duckdb
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import chi2_contingency
from matplotlib.ticker import StrMethodFormatter

ROOT = Path.cwd()
FIGURES = ROOT / "reports/figures"
EDA = ROOT / "reports/eda"

FIGURES.mkdir(parents=True, exist_ok=True)
EDA.mkdir(parents=True, exist_ok=True)

con = duckdb.connect(
    str(ROOT / "database/hm_retail.duckdb"),
    read_only=True
)

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")

RED = "#CC1734"
DARK = "#343434"
GRAY = "#A5ABB3"

plt.rcParams.update({
    "figure.figsize": (11, 5.5),
    "figure.dpi": 120,
    "font.size": 10,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.labelcolor": DARK,
    "text.color": DARK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

def query(sql):
    return con.execute(sql).fetchdf()

def save(fig, name):
    fig.tight_layout()
    fig.savefig(
        FIGURES / f"{name}.png",
        dpi=180,
        bbox_inches="tight"
    )
    plt.show()
    plt.close(fig)
    print(f"PASS: {name}.png")

# %% [markdown]
# ## 1. Monthly Purchase Trends

# %%
monthly = query("""
    SELECT *
    FROM analytics.monthly_growth
    ORDER BY month_start
""")

monthly["month_start"] = pd.to_datetime(
    monthly["month_start"]
)

fig, ax = plt.subplots()

ax.plot(
    monthly["month_start"],
    monthly["purchase_records"],
    color=RED,
    marker="o",
    linewidth=2
)

ax.set_title("Monthly Purchase Activity")
ax.set_ylabel("Purchase Records")
ax.yaxis.set_major_formatter(
    StrMethodFormatter("{x:,.0f}")
)
ax.grid(axis="y", alpha=0.2)

save(fig, "01_monthly_purchase_trends")

# %% [markdown]
# ## 2. Year-over-Year Growth

# %%
growth = monthly.dropna(
    subset=["yoy_growth_pct"]
)

fig, ax = plt.subplots()

ax.bar(
    growth["year_month"],
    growth["yoy_growth_pct"],
    color=[
        RED if x < 0 else "#357A65"
        for x in growth["yoy_growth_pct"]
    ]
)

ax.axhline(0, color=DARK, linewidth=0.8)
ax.set_title("Year-over-Year Purchase Growth")
ax.set_ylabel("Growth (%)")
ax.tick_params(axis="x", rotation=45)

save(fig, "02_yoy_growth")

# %% [markdown]
# ## 3. Product Category Performance

# %%
categories = query("""
    SELECT *
    FROM analytics.category_performance
    ORDER BY purchase_records DESC
    LIMIT 10
""")

fig, ax = plt.subplots()

ax.barh(
    categories["product_group"],
    categories["purchase_records"],
    color=RED
)

ax.invert_yaxis()
ax.set_title("Top Product Groups by Purchase Activity")
ax.set_xlabel("Purchase Records")
ax.xaxis.set_major_formatter(
    StrMethodFormatter("{x:,.0f}")
)

save(fig, "03_product_categories")

# %% [markdown]
# ## 4. Customer Age and Repeat Purchasing

# %%
age = query("""
    SELECT *
    FROM analytics.age_group_performance
    ORDER BY CASE age_group
        WHEN 'Under 20' THEN 1
        WHEN '20-29' THEN 2
        WHEN '30-39' THEN 3
        WHEN '40-49' THEN 4
        WHEN '50-59' THEN 5
        WHEN '60+' THEN 6
        ELSE 7
    END
""")

fig, ax = plt.subplots()

bars = ax.bar(
    age["age_group"],
    age["repeat_customer_rate_pct"],
    color=[
        GRAY if x == "Unknown" else RED
        for x in age["age_group"]
    ]
)

ax.bar_label(bars, fmt="%.1f%%", padding=4)
ax.set_title("Repeat Customer Rate by Age Group")
ax.set_ylabel("Repeat Customer Rate (%)")
ax.set_ylim(0, 85)

save(fig, "04_age_group_repeat_rate")

# %% [markdown]
# ## 5. Channel Customer Behaviour

# %%
channel = query("""
    SELECT *
    FROM analytics.channel_customer_overlap
    ORDER BY avg_records_per_customer DESC
""")

fig, ax = plt.subplots()

bars = ax.bar(
    channel["channel_segment"],
    channel["avg_records_per_customer"],
    color=[RED, GRAY, GRAY]
)

ax.bar_label(bars, fmt="%.2f", padding=4)
ax.set_title("Purchase Activity by Channel Segment")
ax.set_ylabel("Average Records per Customer")
ax.set_ylim(
    0, channel["avg_records_per_customer"].max() * 1.2
)

save(fig, "05_channel_customer_behaviour")

# %% [markdown]
# ## 6. ABC Product Concentration

# %%
abc = query("""
    SELECT *
    FROM analytics.abc_summary
    ORDER BY abc_class
""")

fig, ax = plt.subplots()

x = np.arange(len(abc))
width = 0.35

b1 = ax.bar(
    x - width / 2,
    abc["article_share_pct"],
    width,
    label="Article Share",
    color=GRAY
)

b2 = ax.bar(
    x + width / 2,
    abc["purchase_share_pct"],
    width,
    label="Purchase Share",
    color=RED
)

ax.bar_label(b1, fmt="%.1f%%", padding=3)
ax.bar_label(b2, fmt="%.1f%%", padding=3)

ax.set_xticks(x, abc["abc_class"])
ax.set_title("ABC Product Concentration")
ax.set_ylabel("Share (%)")
ax.set_ylim(0, 95)
ax.legend(frameon=False)

save(fig, "06_abc_product_analysis")

# %% [markdown]
# ## 7. Customer Purchase Distribution

# %%
frequency = query("""
    WITH grouped AS (
        SELECT
            *,
            CASE
                WHEN purchase_records = 1 THEN 1
                WHEN purchase_records <= 5 THEN 2
                WHEN purchase_records <= 10 THEN 3
                WHEN purchase_records <= 25 THEN 4
                WHEN purchase_records <= 50 THEN 5
                WHEN purchase_records <= 100 THEN 6
                ELSE 7
            END AS group_order
        FROM analytics.customer_activity
    )
    SELECT
        group_order,
        CASE group_order
            WHEN 1 THEN '1'
            WHEN 2 THEN '2-5'
            WHEN 3 THEN '6-10'
            WHEN 4 THEN '11-25'
            WHEN 5 THEN '26-50'
            WHEN 6 THEN '51-100'
            ELSE '101+'
        END AS purchase_group,
        COUNT(*) AS customers,
        SUM(purchase_records) AS purchase_records,
        COUNT(*) * 100.0 / SUM(COUNT(*)) OVER ()
            AS customer_share_pct
    FROM grouped
    GROUP BY group_order
    ORDER BY group_order
""")

assert frequency["customers"].sum() == 1362281
assert frequency["purchase_records"].sum() == 31788324

fig, ax = plt.subplots()

bars = ax.bar(
    frequency["purchase_group"],
    frequency["customer_share_pct"],
    color=RED
)

ax.bar_label(bars, fmt="%.1f%%", padding=3)
ax.set_title("Customer Purchase Record Distribution")
ax.set_xlabel("Purchase Records per Customer")
ax.set_ylabel("Customer Share (%)")
ax.set_ylim(
    0, frequency["customer_share_pct"].max() * 1.2
)

save(fig, "07_customer_purchase_distribution")

frequency.to_csv(
    EDA / "purchase_frequency.csv",
    index=False
)

# %% [markdown]
# ## 8. Seasonal Purchase Patterns

# %%
season = query("""
    SELECT *
    FROM analytics.seasonal_performance
    ORDER BY month_number
""")

fig, ax = plt.subplots()

ax.bar(
    season["month_name"].str[:3],
    season["avg_daily_records"],
    color=[
        RED if x == "June" else GRAY
        for x in season["month_name"]
    ]
)

ax.set_title("Seasonal Purchase Activity")
ax.set_ylabel("Average Daily Purchase Records")
ax.yaxis.set_major_formatter(
    StrMethodFormatter("{x:,.0f}")
)

save(fig, "08_seasonal_purchase_patterns")

# %% [markdown]
# ## 9. Statistical Analysis
# Chi-square test of association between age group
# and repeat purchasing status.
#
# Customers with unknown age are excluded.
# Each customer contributes one observation.
# Cramer's V measures association strength.

# %%
known_age = age.loc[
    age["age_group"] != "Unknown"
].copy()

known_age["non_repeat_customers"] = (
    known_age["purchasing_customers"]
    - known_age["repeat_customers"]
)

observed = known_age[
    ["repeat_customers", "non_repeat_customers"]
].to_numpy(dtype=np.int64)

chi2, p_value, dof, expected = chi2_contingency(
    observed,
    correction=False
)

n = observed.sum()

cramers_v = np.sqrt(
    chi2 / (
        n * min(
            observed.shape[0] - 1,
            observed.shape[1] - 1
        )
    )
)

assert n == 1346520
assert expected.min() >= 5
assert 0 <= cramers_v <= 1

stats = pd.DataFrame([{
    "test": "Chi-square independence",
    "variables": "Age group and repeat purchasing",
    "observations": int(n),
    "chi_square": chi2,
    "degrees_of_freedom": dof,
    "p_value": p_value,
    "p_value_note": (
        "Below floating-point resolution"
        if p_value == 0 else "Computed p-value"
    ),
    "cramers_v": cramers_v,
    "minimum_expected_count": expected.min(),
    "significant_at_005": p_value < 0.05,
}])

stats.to_csv(
    EDA / "statistical_results.csv",
    index=False
)

known_age.to_csv(
    EDA / "age_repeat_contingency.csv",
    index=False
)

print("\n========== STATISTICAL RESULTS ==========")
print(stats.to_string(index=False))

print("\n========== PURCHASE DISTRIBUTION ==========")
print(frequency.to_string(index=False))

# %% [markdown]
# ## 10. Customer Activity Summary

# %%
summary = query("""
    SELECT
        COUNT(*) AS purchasing_customers,
        AVG(purchase_records) AS mean_records,
        MEDIAN(purchase_records) AS median_records,
        QUANTILE_CONT(purchase_records, 0.25) AS p25,
        QUANTILE_CONT(purchase_records, 0.75) AS p75,
        QUANTILE_CONT(purchase_records, 0.90) AS p90,
        QUANTILE_CONT(purchase_records, 0.95) AS p95,
        QUANTILE_CONT(purchase_records, 0.99) AS p99,
        MAX(purchase_records) AS max_records,
        AVG(purchase_days) AS mean_purchase_days,
        MEDIAN(purchase_days) AS median_purchase_days
    FROM analytics.customer_activity
""")

summary.to_csv(
    EDA / "customer_activity_summary.csv",
    index=False
)

print("\n========== CUSTOMER ACTIVITY SUMMARY ==========")
print(summary.to_string(index=False))

con.close()

print("\n========== ALL EDA CHECKS PASSED ==========")
