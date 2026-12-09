from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard/data"
APP = ROOT / "app/app.py"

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
    "recommendation_metrics",
]

PAGES = [
    "Executive Overview",
    "Sales & Channel",
    "Customer Intelligence",
    "Cohort & Retention",
    "Product Intelligence",
    "Recommendation",
    "Business Insights",
]


def load(name):
    return pd.read_csv(DATA / f"{name}.csv")


@pytest.mark.parametrize("name", TABLES)
def test_dashboard_data(name):
    df = load(name)

    assert not df.empty
    assert not df.duplicated().any()

    forbidden = {
        "customer_id",
        "customer_key",
        "article_id",
        "article_key",
    }

    assert not forbidden.intersection(df.columns)


def test_business_kpis():
    kpi = load("kpi_summary").iloc[0]

    assert kpi["purchase_records"] == 31_788_324
    assert kpi["registered_customers"] == 1_371_980
    assert kpi["purchasing_customers"] == 1_362_281
    assert kpi["purchased_articles"] == 104_547
    assert kpi["repeat_customers"] == 914_308

    expected = (
        kpi["repeat_customers"]
        / kpi["purchasing_customers"] * 100
    )

    assert kpi["repeat_customer_rate_pct"] == pytest.approx(
        expected, abs=0.01
    )


def test_purchase_reconciliation():
    expected = 31_788_324

    for name in [
        "monthly_performance",
        "channel_performance",
        "category_performance",
        "abc_summary",
        "rfm_segment_summary",
    ]:
        assert load(name)["purchase_records"].sum() == expected


def test_customer_segmentation():
    rfm = load("rfm_segment_summary")

    assert rfm["customers"].sum() == 1_362_281

    assert rfm["customer_share_pct"].sum() == pytest.approx(
        100, abs=0.1
    )

    assert rfm["value_share_pct"].sum() == pytest.approx(
        100, abs=0.1
    )

    champions = rfm[
        rfm["customer_segment"] == "Champions"
    ].iloc[0]

    assert champions["customers"] == 333_372
    assert champions["value_share_pct"] == pytest.approx(
        66.19, abs=0.02
    )


def test_cohort_retention():
    cohort = load("cohort_retention")
    retention = load("retention_curve")
    windows = load("repeat_purchase_windows")

    assert cohort["retention_rate_pct"].between(
        0, 100.000001
    ).all()

    assert retention["weighted_retention_pct"].between(
        0, 100.000001
    ).all()

    assert windows["repeat_rate_pct"].between(
        0, 100
    ).all()

    assert set(windows["window_days"]) == {30, 60, 90}


def test_recommendation_metrics():
    df = load("recommendation_metrics")

    assert len(df) == 18

    assert not df.duplicated(
        ["model", "split", "population"]
    ).any()

    assert set(df["split"]) == {"Validation", "Test"}

    assert set(df["model"]) == {
        "Popularity",
        "Category Affinity",
        "Hybrid",
    }

    for metric in [
        "map_at_12",
        "hit_rate_at_12",
        "precision_at_12",
        "recall_at_12",
    ]:
        assert df[metric].between(0, 1).all()

    test = df[
        (df["split"] == "Test")
        & (df["population"] == "All Customers")
    ].set_index("model")

    assert test["customers"].eq(20_000).all()

    assert test.loc["Hybrid", "map_at_12"] > \
        test.loc["Popularity", "map_at_12"]

    assert test.loc["Hybrid", "map_at_12"] == pytest.approx(
        0.0215510713
    )


def test_existing_artifacts():
    files = [
        ROOT / "database/hm_retail.duckdb",
        ROOT / "reports/excel/HM_Business_Analytics_Report.xlsx",
        ROOT / "dashboard/powerbi/HM_PowerBI_Data.xlsx",
    ]

    for path in files:
        assert path.is_file()
        assert path.stat().st_size > 0


def open_page(page):
    at = AppTest.from_file(
        str(APP),
        default_timeout=60
    ).run()

    assert not at.exception

    at.sidebar.radio[0].set_value(page).run()

    assert not at.exception

    return at


@pytest.mark.parametrize("page", PAGES)
def test_streamlit_page(page):
    at = open_page(page)

    assert not at.exception
    assert len(at.title) >= 1
    assert at.sidebar.radio[0].value == page


@pytest.mark.parametrize("split", ["Test", "Validation"])
@pytest.mark.parametrize("population", [
    "All Customers",
    "Recent History",
    "No Recent History",
])
def test_recommendation_filters(split, population):
    at = open_page("Recommendation")

    at.selectbox[0].set_value(split)
    at.selectbox[1].set_value(population)
    at.run()

    assert not at.exception

    data = load("recommendation_metrics")

    expected = data[
        (data["split"] == split)
        & (data["population"] == population)
        & (data["model"] == "Hybrid")
    ].iloc[0]

    displayed = {
        metric.label: metric.value
        for metric in at.metric
    }

    assert displayed["Evaluated Customers"] == (
        f"{int(expected['customers']):,}"
    )

    assert displayed["Hybrid MAP@12"] == (
        f"{expected['map_at_12']:.6f}"
    )
