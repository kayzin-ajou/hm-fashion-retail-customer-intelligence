from pathlib import Path
from datetime import date, timedelta
import duckdb
import pandas as pd
import numpy as np
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

DB = "database/hm_retail.duckdb"
OUTPUT = Path("reports/recommendation")
FIGURES = Path("reports/figures")

OUTPUT.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

K = 12
SAMPLE_SIZE = 20000

con = duckdb.connect(DB, read_only=True)

con.execute("SET memory_limit = '2GB'")
con.execute("SET threads = 2")
con.execute("SET temp_directory = 'database/temp'")
con.execute("SET preserve_insertion_order = false")

def evaluate(split, start, end):
    print(f"\n========== {split.upper()} ==========")

    cutoff = date.fromisoformat(start)
    history_start = cutoff - timedelta(days=90)
    popularity_start = cutoff - timedelta(days=14)

    print(f"History: {history_start} to {cutoff - timedelta(days=1)}")
    print(f"Evaluation: {start} to {end}")

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE eval_users AS
        SELECT DISTINCT customer_key
        FROM analytics.fact_transactions
        WHERE transaction_date BETWEEN
            DATE '{start}' AND DATE '{end}'
        ORDER BY HASH(customer_key), customer_key
        LIMIT {SAMPLE_SIZE}
    """)

    n_users = con.execute("""
        SELECT COUNT(*) FROM eval_users
    """).fetchone()[0]

    assert n_users > 0

    print(f"Evaluation customers: {n_users:,}")

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE truth AS
        SELECT DISTINCT f.customer_key, f.article_key
        FROM analytics.fact_transactions f
        JOIN eval_users u USING (customer_key)
        WHERE f.transaction_date BETWEEN
            DATE '{start}' AND DATE '{end}'
    """)

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE history AS
        SELECT
            f.customer_key,
            f.article_key,
            COUNT(*) AS records,
            MAX(f.transaction_date) AS last_purchase
        FROM analytics.fact_transactions f
        JOIN eval_users u USING (customer_key)
        WHERE f.transaction_date >= DATE '{history_start}'
          AND f.transaction_date < DATE '{start}'
        GROUP BY f.customer_key, f.article_key
    """)

    con.execute("""
        CREATE OR REPLACE TEMP TABLE user_groups AS
        SELECT
            u.customer_key,
            CASE
                WHEN h.customer_key IS NULL
                    THEN 'No Recent History'
                ELSE 'Recent History'
            END AS history_group
        FROM eval_users u
        LEFT JOIN (
            SELECT DISTINCT customer_key
            FROM history
        ) h USING (customer_key)
    """)

    print("PASS: Historical customer features")

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE recent_items AS
        SELECT
            f.article_key,
            COALESCE(a.product_type, 'Unknown') AS product_type,
            COUNT(*) AS popularity
        FROM analytics.fact_transactions f
        JOIN analytics.dim_article a USING (article_key)
        WHERE f.transaction_date >= DATE '{popularity_start}'
          AND f.transaction_date < DATE '{start}'
        GROUP BY f.article_key, a.product_type
    """)

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE global_top AS
        SELECT
            article_key,
            ROW_NUMBER() OVER (
                ORDER BY popularity DESC, article_key
            ) AS pos
        FROM recent_items
        QUALIFY pos <= {K}
    """)

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE category_top AS
        SELECT
            article_key,
            product_type,
            ROW_NUMBER() OVER (
                PARTITION BY product_type
                ORDER BY popularity DESC, article_key
            ) AS pos
        FROM recent_items
        QUALIFY pos <= {K}
    """)

    con.execute("""
        CREATE OR REPLACE TEMP TABLE customer_preferences AS
        WITH preferences AS (
            SELECT
                h.customer_key,
                COALESCE(a.product_type, 'Unknown')
                    AS product_type,
                SUM(h.records) AS records,
                MAX(h.last_purchase) AS last_purchase
            FROM history h
            JOIN analytics.dim_article a USING (article_key)
            GROUP BY h.customer_key, a.product_type
        )
        SELECT
            *,
            ROW_NUMBER() OVER (
                PARTITION BY customer_key
                ORDER BY records DESC,
                    last_purchase DESC,
                    product_type
            ) AS preference_rank
        FROM preferences
        QUALIFY preference_rank <= 3
    """)

    print("PASS: Popularity and category features")

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE repeat_top AS
        SELECT
            customer_key,
            article_key,
            ROW_NUMBER() OVER (
                PARTITION BY customer_key
                ORDER BY last_purchase DESC,
                    records DESC,
                    article_key
            ) AS pos
        FROM history
        QUALIFY pos <= {K}
    """)

    con.execute("""
        CREATE OR REPLACE TEMP TABLE candidates AS

        SELECT
            u.customer_key,
            g.article_key,
            'global' AS source,
            0.05 / g.pos AS score
        FROM eval_users u
        CROSS JOIN global_top g

        UNION ALL

        SELECT
            p.customer_key,
            c.article_key,
            'category' AS source,
            1.0 / (p.preference_rank * c.pos) AS score
        FROM customer_preferences p
        JOIN category_top c USING (product_type)

        UNION ALL

        SELECT
            customer_key,
            article_key,
            'repeat' AS source,
            1.2 / pos AS score
        FROM repeat_top
    """)

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE recommendations AS
        WITH scored AS (
            SELECT
                c.customer_key,
                c.article_key,
                m.model,
                SUM(
                    CASE
                        WHEN m.model = 'Popularity'
                             AND c.source = 'global'
                            THEN c.score
                        WHEN m.model = 'Category Affinity'
                             AND c.source IN ('global', 'category')
                            THEN c.score
                        WHEN m.model = 'Hybrid'
                            THEN c.score
                        ELSE 0
                    END
                ) AS score
            FROM candidates c
            CROSS JOIN (
                VALUES
                    ('Popularity'),
                    ('Category Affinity'),
                    ('Hybrid')
            ) AS m(model)
            GROUP BY c.customer_key, c.article_key, m.model
        )
        SELECT
            customer_key,
            article_key,
            model,
            ROW_NUMBER() OVER (
                PARTITION BY customer_key, model
                ORDER BY score DESC, article_key
            ) AS pos
        FROM scored
        WHERE score > 0
        QUALIFY pos <= {K}
    """)

    print("PASS: Three recommendation strategies")

    invalid = con.execute(f"""
        SELECT COUNT(*)
        FROM (
            SELECT customer_key, model
            FROM recommendations
            GROUP BY customer_key, model
            HAVING COUNT(*) <> {K}
                OR COUNT(DISTINCT article_key) <> {K}
        )
    """).fetchone()[0]

    total_recs = con.execute("""
        SELECT COUNT(*) FROM recommendations
    """).fetchone()[0]

    assert invalid == 0
    assert total_recs == n_users * K * 3

    print(f"PASS: Recommendation rows = {total_recs:,}")

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE customer_metrics AS
        WITH hits AS (
            SELECT
                r.*,
                CASE
                    WHEN t.article_key IS NOT NULL THEN 1
                    ELSE 0
                END AS hit
            FROM recommendations r
            LEFT JOIN truth t
                ON r.customer_key = t.customer_key
               AND r.article_key = t.article_key
        ),
        precision AS (
            SELECT
                *,
                SUM(hit) OVER (
                    PARTITION BY customer_key, model
                    ORDER BY pos
                    ROWS BETWEEN UNBOUNDED PRECEDING
                        AND CURRENT ROW
                ) * 1.0 / pos AS precision_at_pos
            FROM hits
        ),
        truth_count AS (
            SELECT
                customer_key,
                COUNT(*) AS relevant_articles
            FROM truth
            GROUP BY customer_key
        )
        SELECT
            p.customer_key,
            p.model,
            SUM(p.hit) * 1.0 /
                LEAST(MAX(t.relevant_articles), {K})
                AS normalized_hits,
            SUM(p.hit) * 1.0 /
                MAX(t.relevant_articles) AS recall_at_12,
            SUM(p.hit) * 1.0 / {K}
                AS precision_at_12,
            MAX(p.hit) AS hit_rate_at_12,
            SUM(p.precision_at_pos * p.hit) /
                LEAST(MAX(t.relevant_articles), {K})
                AS map_at_12
        FROM precision p
        JOIN truth_count t USING (customer_key)
        GROUP BY p.customer_key, p.model
    """)

    metrics = con.execute("""
        WITH grouped AS (
            SELECT
                model,
                'All Customers' AS population,
                COUNT(*) AS customers,
                AVG(map_at_12) AS map_at_12,
                AVG(recall_at_12) AS recall_at_12,
                AVG(precision_at_12) AS precision_at_12,
                AVG(hit_rate_at_12) AS hit_rate_at_12
            FROM customer_metrics
            GROUP BY model

            UNION ALL

            SELECT
                m.model,
                g.history_group AS population,
                COUNT(*) AS customers,
                AVG(m.map_at_12) AS map_at_12,
                AVG(m.recall_at_12) AS recall_at_12,
                AVG(m.precision_at_12) AS precision_at_12,
                AVG(m.hit_rate_at_12) AS hit_rate_at_12
            FROM customer_metrics m
            JOIN user_groups g USING (customer_key)
            GROUP BY m.model, g.history_group
        )
        SELECT *
        FROM grouped
        ORDER BY population, model
    """).fetchdf()

    metrics.insert(0, "split", split)

    all_users = metrics[
        metrics["population"] == "All Customers"
    ]

    assert len(all_users) == 3
    assert (all_users["customers"] == n_users).all()

    for col in [
        "map_at_12",
        "recall_at_12",
        "precision_at_12",
        "hit_rate_at_12",
    ]:
        assert metrics[col].between(0, 1).all()

    coverage = con.execute("""
        SELECT
            model,
            COUNT(DISTINCT article_key)
                AS unique_recommended_articles
        FROM recommendations
        GROUP BY model
    """).fetchdf()

    coverage.insert(0, "split", split)

    print("\n========== MODEL PERFORMANCE ==========")
    print(metrics.round(6).to_string(index=False))

    print("\n========== RECOMMENDATION DIVERSITY ==========")
    print(coverage.to_string(index=False))

    return metrics, coverage


validation, validation_coverage = evaluate(
    "Validation",
    "2020-09-09",
    "2020-09-15"
)

test, test_coverage = evaluate(
    "Test",
    "2020-09-16",
    "2020-09-22"
)

results = pd.concat(
    [validation, test],
    ignore_index=True
)

coverage = pd.concat(
    [validation_coverage, test_coverage],
    ignore_index=True
)

results.to_csv(
    OUTPUT / "recommendation_metrics.csv",
    index=False
)

coverage.to_csv(
    OUTPUT / "recommendation_coverage.csv",
    index=False
)

best_validation = validation.loc[
    validation["population"] == "All Customers"
].sort_values(
    ["map_at_12", "model"],
    ascending=[False, True]
).iloc[0]["model"]

selected_test = test.loc[
    (test["population"] == "All Customers")
    & (test["model"] == best_validation)
]

selected_test.to_csv(
    OUTPUT / "selected_model_test.csv",
    index=False
)

print("\n========== VALIDATION-BASED MODEL SELECTION ==========")
print(f"Selected model: {best_validation}")
print(selected_test.round(6).to_string(index=False))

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
    path = FIGURES / f"{name}.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    assert path.stat().st_size > 0
    print(f"PASS: {path.name}")

comparison = results[
    results["population"] == "All Customers"
].pivot(
    index="model",
    columns="split",
    values="map_at_12"
)

fig, ax = plt.subplots(figsize=(10, 5.5))

x = np.arange(len(comparison))
width = 0.35

b1 = ax.bar(
    x - width / 2,
    comparison["Validation"],
    width,
    label="Validation",
    color=GRAY
)

b2 = ax.bar(
    x + width / 2,
    comparison["Test"],
    width,
    label="Test",
    color=RED
)

ax.bar_label(b1, fmt="%.4f", padding=4)
ax.bar_label(b2, fmt="%.4f", padding=4)
ax.set_xticks(x, comparison.index)
ax.set_title("Recommendation Performance Comparison")
ax.set_ylabel("MAP@12")
ax.set_ylim(0, comparison.max().max() * 1.3)
ax.legend(frameon=False)

save(fig, "15_recommendation_model_comparison")

test_all = test[
    test["population"] == "All Customers"
].set_index("model")

fig, ax = plt.subplots(figsize=(11, 5.5))

test_all[[
    "recall_at_12",
    "hit_rate_at_12"
]].plot.bar(
    ax=ax,
    color=[GRAY, RED],
    rot=0
)

ax.set_title("Held-out Test Recommendation Performance")
ax.set_ylabel("Score")
ax.legend(
    ["Recall@12", "Hit Rate@12"],
    frameon=False
)

save(fig, "16_recommendation_test_metrics")

test_coverage = test_coverage.sort_values(
    "unique_recommended_articles"
)

fig, ax = plt.subplots(figsize=(10, 5.5))

bars = ax.barh(
    test_coverage["model"],
    test_coverage["unique_recommended_articles"],
    color=RED
)

ax.bar_label(bars, fmt="%.0f", padding=4)
ax.set_xlim(
    0,
    test_coverage["unique_recommended_articles"].max() * 1.25
)

ax.set_title("Recommendation Catalog Diversity")
ax.set_xlabel("Unique Recommended Articles")

save(fig, "17_recommendation_diversity")

con.close()

print("\n========== ALL RECOMMENDATION CHECKS PASSED ==========")
