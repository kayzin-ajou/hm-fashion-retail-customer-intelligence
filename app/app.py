from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dashboard" / "data"

RED = "#CC071E"
BLACK = "#252525"
GRAY = "#A0A4AB"
PALETTE = [
    RED, BLACK, "#E87583", "#737983",
    "#B83B50", "#BFC4CB", "#58798C",
    "#DA9B65", "#6A8E7F", "#936E9B"
]

st.set_page_config(
    page_title="H&M | Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1600px;
}
[data-testid="stSidebar"] {
    background-color: #F4F5F7;
}
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 12px;
    padding: 18px;
}
[data-testid="stMetricValue"] {
    font-size: 28px;
    font-weight: 650;
}
h1, h2, h3 {
    letter-spacing: -0.025em;
}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load(name):
    return pd.read_csv(DATA / f"{name}.csv")


def chart(fig, height=360, key=None):
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=20, r=20, t=55, b=25),
        font=dict(size=12, color=BLACK),
        title_font=dict(size=17),
        colorway=PALETTE,
        legend_title_text="",
        paper_bgcolor="white",
        plot_bgcolor="white",
        hoverlabel=dict(bgcolor="white"),
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#ECEEF1")
    st.plotly_chart(
        fig,
        use_container_width=True,
        key=key,
    )


def bar(
    df, category, value, title,
    horizontal=False, percentage=False
):
    if horizontal:
        df = df.sort_values(value)
        fig = px.bar(
            df, x=value, y=category,
            orientation="h",
            title=title,
            color_discrete_sequence=[RED],
        )
        if percentage:
            fig.update_xaxes(ticksuffix="%")
    else:
        fig = px.bar(
            df, x=category, y=value,
            title=title,
            color_discrete_sequence=[RED],
        )
        if percentage:
            fig.update_yaxes(ticksuffix="%")

    return fig


def line(df, x, y, title, percentage=False):
    fig = px.line(
        df.sort_values(x),
        x=x,
        y=y,
        markers=True,
        title=title,
        color_discrete_sequence=[RED],
    )
    fig.update_traces(line_width=3)

    if percentage:
        fig.update_yaxes(ticksuffix="%")

    return fig


def table(df, name):
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
    )

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"hm_{name}.csv",
        mime="text/csv",
        key=f"download_{name}",
    )


def heading(number, title, description):
    st.title(title)
    st.caption(description)
    st.divider()


def number(value):
    return f"{int(value):,}"


def percent(value):
    return f"{float(value):.2f}%"


PAGES = [
    "Executive Overview",
    "Sales & Channel",
    "Customer Intelligence",
    "Cohort & Retention",
    "Product Intelligence",
    "Recommendation",
    "Business Insights",
]

with st.sidebar:
    st.subheader("H&M Analytics")

    page = st.radio("Navigation", PAGES)

    st.divider()

    st.markdown("**Dataset**")
    st.write("H&M Personalized Fashion Recommendations")

    st.markdown("**Period**")
    st.write("September 2018 – September 2020")

    st.divider()

    st.markdown(
        "[Power BI Report (PDF)](https://github.com/kayzin-ajou/hm-fashion-retail-customer-intelligence/blob/main/dashboard/powerbi/HM_PowerBI_Report.pdf)"
    )

    st.markdown(
        "[GitHub Repository](https://github.com/kayzin-ajou/hm-fashion-retail-customer-intelligence)"
    )


kpi = load("kpi_summary").iloc[0]


# =========================================================
# 01. EXECUTIVE OVERVIEW
# =========================================================

if page == "Executive Overview":

    heading(
        "01",
        "Executive Overview",
        "Retail performance, customer behavior and business intelligence."
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Purchase Records",
        number(kpi["purchase_records"])
    )
    b.metric(
        "Purchasing Customers",
        number(kpi["purchasing_customers"])
    )
    c.metric(
        "Purchased Articles",
        number(kpi["purchased_articles"])
    )
    d.metric(
        "Repeat Customer Rate",
        percent(kpi["repeat_customer_rate_pct"])
    )

    st.markdown("### Business Performance")

    monthly = load("monthly_performance")
    channels = load("channel_performance")

    left, right = st.columns([2, 1])

    with left:
        chart(line(
            monthly,
            "month_start",
            "purchase_records",
            "Monthly Purchase Trend",
        ))

    with right:
        fig = px.pie(
            channels,
            names="channel_name",
            values="purchase_records",
            hole=0.65,
            title="Purchase Distribution by Channel",
            color_discrete_sequence=[RED, BLACK],
        )
        fig.update_traces(textinfo="percent+label")
        chart(fig)

    category = load("category_performance")

    chart(bar(
        category.nlargest(10, "purchase_records"),
        "product_group",
        "purchase_records",
        "Top 10 Product Groups by Purchase Volume",
        horizontal=True,
    ), height=420)

    st.markdown("### Key Business Insights")

    a, b, c = st.columns(3)

    with a:
        st.subheader("Customer Engagement")
        st.write(
            "67.12% of observed purchasing customers "
            "made purchases on multiple dates."
        )

    with b:
        st.subheader("Customer Value")
        st.write(
            "Champions represent 24.47% of purchasing "
            "customers and contribute 66.19% of "
            "recorded purchase value."
        )

    with c:
        st.subheader("Channel Concentration")
        st.write(
            "Channel 2 accounts for approximately "
            "70.40% of purchase records."
        )

    st.caption(
        "Purchase records are item-level observations, "
        "not unique orders. The first and last months "
        "contain partial observations."
    )


# =========================================================
# 02. SALES & CHANNEL
# =========================================================

elif page == "Sales & Channel":

    heading(
        "02",
        "Sales & Channel Intelligence",
        "Explore historical demand, growth, seasonality and channel behavior."
    )

    monthly = load("monthly_growth")

    months = sorted(monthly["year_month"].unique())

    period = st.select_slider(
        "Monthly observation range",
        options=months,
        value=(months[0], months[-1]),
    )

    filtered = monthly[
        monthly["year_month"].between(*period)
    ]

    st.caption(
        "The selected period applies to monthly charts only. "
        "Channel and seasonality summaries cover the full dataset."
    )

    a, b, c = st.columns(3)

    a.metric(
        "Selected Purchase Records",
        number(filtered["purchase_records"].sum())
    )
    b.metric(
        "Recorded Purchase Value",
        f"{filtered['recorded_purchase_value'].sum():,.2f}"
    )
    c.metric(
        "Observed Months",
        len(filtered)
    )

    chart(line(
        filtered,
        "month_start",
        "purchase_records",
        "Monthly Purchase Volume",
    ))

    left, right = st.columns(2)

    growth = filtered[
        filtered["is_partial_month"].astype(str)
        .str.lower().eq("false")
    ]

    with left:
        chart(line(
            growth,
            "month_start",
            "mom_growth_pct",
            "Month-over-Month Growth",
            percentage=True,
        ))

    with right:
        chart(line(
            growth,
            "month_start",
            "yoy_growth_pct",
            "Year-over-Year Growth",
            percentage=True,
        ))

    st.markdown("### Full-Period Channel Analysis")

    channels = load("channel_performance")
    overlap = load("channel_customer_overlap")
    season = load("seasonal_performance")

    left, right = st.columns(2)

    with left:
        chart(bar(
            channels,
            "channel_name",
            "purchase_records",
            "Purchase Volume by Channel",
        ))

    with right:
        chart(bar(
            overlap,
            "channel_segment",
            "customers",
            "Customer Channel Overlap",
        ))

    chart(line(
        season,
        "month_number",
        "avg_daily_records",
        "Seasonal Average Daily Purchase Records",
    ))

    st.markdown("### Monthly Performance Data")

    table(filtered, "monthly_performance")


# =========================================================
# 03. CUSTOMER INTELLIGENCE
# =========================================================

elif page == "Customer Intelligence":

    heading(
        "03",
        "Customer Intelligence",
        "RFM segmentation, customer value and demographic behavior."
    )

    rfm = load("rfm_segment_summary")
    ages = load("age_group_performance")

    champions = rfm[
        rfm["customer_segment"].eq("Champions")
    ].iloc[0]

    a, b, c, d = st.columns(4)

    a.metric(
        "Purchasing Customers",
        number(kpi["purchasing_customers"])
    )
    b.metric(
        "Repeat Customers",
        number(kpi["repeat_customers"])
    )
    c.metric(
        "Champions",
        number(champions["customers"])
    )
    d.metric(
        "Champions Value Share",
        percent(champions["value_share_pct"])
    )

    st.markdown("### RFM Customer Segmentation")

    left, right = st.columns(2)

    with left:
        chart(bar(
            rfm,
            "customer_segment",
            "customers",
            "Customer Distribution by Segment",
            horizontal=True,
        ), height=420)

    with right:
        chart(bar(
            rfm,
            "customer_segment",
            "value_share_pct",
            "Recorded Value Share by Segment",
            horizontal=True,
            percentage=True,
        ), height=420)

    fig = px.scatter(
        rfm,
        x="avg_recency_days",
        y="avg_purchase_days",
        size="customers",
        color="customer_segment",
        hover_name="customer_segment",
        title="RFM Segment Behavior",
        labels={
            "avg_recency_days": "Average Recency (Days)",
            "avg_purchase_days": "Average Purchase Days",
        },
        color_discrete_sequence=PALETTE,
        size_max=65,
    )

    chart(fig, height=430)

    st.markdown("### Age Group Intelligence")

    left, right = st.columns(2)

    with left:
        chart(bar(
            ages,
            "age_group",
            "purchasing_customers",
            "Purchasing Customers by Age Group",
        ))

    with right:
        chart(bar(
            ages,
            "age_group",
            "repeat_customer_rate_pct",
            "Repeat Customer Rate by Age",
            percentage=True,
        ))

    cross = load("rfm_age_segments")

    selected = st.multiselect(
        "Select customer segments",
        options=sorted(cross["customer_segment"].unique()),
        default=sorted(cross["customer_segment"].unique()),
    )

    cross = cross[
        cross["customer_segment"].isin(selected)
    ]

    if not cross.empty:
        fig = px.bar(
            cross,
            x="age_group",
            y="customers",
            color="customer_segment",
            title="RFM Segments across Age Groups",
            barmode="stack",
            color_discrete_sequence=PALETTE,
        )
        chart(fig, height=420)
    else:
        st.warning("Select at least one customer segment.")

    st.markdown("### Customer Segment Data")

    table(rfm, "rfm_segments")


# =========================================================
# 04. COHORT & RETENTION
# =========================================================

elif page == "Cohort & Retention":

    heading(
        "04",
        "Cohort & Retention Analysis",
        "Observed repeat purchasing and customer lifecycle performance."
    )

    retention = load("retention_curve")
    windows = load("repeat_purchase_windows")
    cohorts = load("cohort_retention")

    cols = st.columns(4)

    first = retention.loc[
        retention["month_number"].eq(1),
        "weighted_retention_pct",
    ].iloc[0]

    cols[0].metric(
        "Month 1 Retention",
        percent(first)
    )

    for col, days in zip(cols[1:], [30, 60, 90]):
        value = windows.loc[
            windows["window_days"].eq(days),
            "repeat_rate_pct",
        ].iloc[0]

        col.metric(
            f"{days}-Day Repeat Rate",
            percent(value)
        )

    st.markdown("### Weighted Retention Curve")

    chart(line(
        retention,
        "month_number",
        "weighted_retention_pct",
        "Customer Retention by Months since First Purchase",
        percentage=True,
    ), height=400)

    max_available = int(cohorts["month_number"].max())

    maximum = st.slider(
        "Maximum cohort age (months)",
        min_value=3,
        max_value=max_available,
        value=min(12, max_available),
    )

    pivot = cohorts[
        cohorts["month_number"].le(maximum)
    ].pivot(
        index="cohort_month",
        columns="month_number",
        values="retention_rate_pct",
    ).sort_index()

    fig = px.imshow(
        pivot,
        text_auto=".1f",
        aspect="auto",
        color_continuous_scale=[
            "#FFF5F6", "#F4A4AE", RED, "#780313"
        ],
        zmin=0,
        zmax=100,
        title="Monthly Cohort Retention Heatmap (%)",
        labels={
            "x": "Months since first observed purchase",
            "y": "Cohort Month",
            "color": "Retention %",
        },
    )

    fig.update_traces(hoverongaps=False)
    chart(fig, height=650)

    chart(bar(
        windows,
        "window_days",
        "repeat_rate_pct",
        "Repeat Purchase Windows",
        percentage=True,
    ))

    st.caption(
        "Cohorts use the first observed purchase, not "
        "necessarily the customer's first lifetime purchase. "
        "Blank heatmap cells indicate unavailable observations."
    )

    table(retention, "retention_curve")


# =========================================================
# 05. PRODUCT INTELLIGENCE
# =========================================================

elif page == "Product Intelligence":

    heading(
        "05",
        "Product Intelligence",
        "Assortment performance, product concentration and channel mix."
    )

    products = load("category_performance")
    abc = load("abc_summary")
    category_channel = load("category_channel_performance")

    metric = st.selectbox(
        "Select product performance metric",
        [
            "purchase_records",
            "recorded_purchase_value",
            "purchasing_customers",
            "purchased_articles",
        ],
        format_func=lambda x: x.replace("_", " ").title(),
    )

    top_n = st.slider(
        "Number of product groups",
        min_value=3,
        max_value=len(products),
        value=min(10, len(products)),
    )

    chart(bar(
        products.nlargest(top_n, metric),
        "product_group",
        metric,
        f"Product Group Performance: {metric.replace('_', ' ').title()}",
        horizontal=True,
    ), height=500)

    st.markdown("### ABC Product Concentration")

    left, right = st.columns(2)

    with left:
        chart(bar(
            abc,
            "abc_class",
            "article_share_pct",
            "Article Share by ABC Class",
            percentage=True,
        ))

    with right:
        chart(bar(
            abc,
            "abc_class",
            "purchase_share_pct",
            "Purchase Record Share by ABC Class",
            percentage=True,
        ))

    chart(bar(
        abc,
        "abc_class",
        "recorded_purchase_value",
        "Recorded Purchase Value by ABC Class",
    ))

    st.caption(
        "ABC classification is based on cumulative "
        "purchase-record contribution, not actual revenue."
    )

    st.markdown("### Product and Channel Intelligence")

    groups = sorted(
        category_channel["product_group"].unique()
    )

    selected = st.multiselect(
        "Product groups",
        options=groups,
        default=groups,
    )

    subset = category_channel[
        category_channel["product_group"].isin(selected)
    ].copy()

    subset["channel"] = (
        "Channel " + subset["sales_channel_id"].astype(str)
    )

    if not subset.empty:
        fig = px.bar(
            subset,
            x="product_group",
            y="purchase_records",
            color="channel",
            barmode="group",
            title="Product Group Purchase Volume by Channel",
            color_discrete_sequence=[RED, BLACK],
        )
        chart(fig, height=450)
    else:
        st.warning("Select at least one product group.")

    table(products, "product_groups")


# =========================================================
# 06. RECOMMENDATION INTELLIGENCE
# =========================================================

elif page == "Recommendation":

    heading(
        "06",
        "Recommendation Intelligence",
        "Offline evaluation of three recommendation strategies."
    )

    metrics = load("recommendation_metrics")

    a, b = st.columns(2)

    with a:
        split = st.selectbox(
            "Evaluation dataset",
            ["Test", "Validation"],
        )

    with b:
        population = st.selectbox(
            "Customer population",
            [
                "All Customers",
                "Recent History",
                "No Recent History",
            ],
        )

    subset = metrics[
        metrics["split"].eq(split)
        & metrics["population"].eq(population)
    ].copy()

    hybrid = subset[
        subset["model"].eq("Hybrid")
    ].iloc[0]

    baseline = subset[
        subset["model"].eq("Popularity")
    ].iloc[0]

    improvement = (
        hybrid["map_at_12"] / baseline["map_at_12"] - 1
    ) * 100

    if abs(improvement) < 1e-8:
        improvement = 0.0

    a, b, c, d = st.columns(4)

    a.metric(
        "Evaluated Customers",
        number(hybrid["customers"])
    )
    b.metric(
        "Hybrid MAP@12",
        f"{hybrid['map_at_12']:.6f}"
    )
    c.metric(
        "Hybrid Hit Rate@12",
        percent(hybrid["hit_rate_at_12"] * 100)
    )
    d.metric(
        "MAP Lift vs. Popularity",
        f"{improvement:+.2f}%"
    )

    subset["Hit Rate (%)"] = (
        subset["hit_rate_at_12"] * 100
    )
    subset["Precision (%)"] = (
        subset["precision_at_12"] * 100
    )
    subset["Recall (%)"] = (
        subset["recall_at_12"] * 100
    )

    labels = [
        ("map_at_12", "Mean Average Precision (MAP@12)"),
        ("Hit Rate (%)", "Hit Rate@12"),
        ("Precision (%)", "Precision@12"),
        ("Recall (%)", "Recall@12"),
    ]

    colors = {
        "Hybrid": RED,
        "Popularity": BLACK,
        "Category Affinity": GRAY,
    }

    for start in [0, 2]:
        columns = st.columns(2)

        for col, (metric, title) in zip(
            columns, labels[start:start + 2]
        ):
            with col:
                fig = px.bar(
                    subset,
                    x="model",
                    y=metric,
                    color="model",
                    color_discrete_map=colors,
                    title=title,
                )

                fig.update_layout(showlegend=False)

                if metric == "map_at_12":
                    fig.update_yaxes(tickformat=".4f")
                else:
                    fig.update_yaxes(ticksuffix="%")

                chart(fig)

    st.markdown("### Model Interpretation")

    st.write(
        "The hybrid strategy combines behavioral signals "
        "with popularity-based recommendations. Offline "
        "performance is compared against popularity and "
        "category affinity baselines."
    )

    st.write(
        "Customers without recent history receive a "
        "popularity-based fallback. Similar performance "
        "across models is therefore expected for this group."
    )

    st.caption(
        "These metrics describe historical offline evaluation. "
        "They do not establish production conversion lift, "
        "commercial revenue impact or causal improvement."
    )

    table(subset, "recommendation_metrics")


# =========================================================
# 07. BUSINESS INSIGHTS
# =========================================================

elif page == "Business Insights":

    heading(
        "07",
        "Business Insights & Methodology",
        "From analytical evidence to practical business decisions."
    )

    st.markdown("""
### 01. Customer Relationship Management

**Finding:** Champions contribute 66.19% of recorded
purchase value while representing 24.47% of purchasing
customers.

**Potential action:** Evaluate targeted loyalty benefits,
personalized campaigns and retention programs.

**Measurement:** Incremental repeat purchases, retention
and campaign cost-effectiveness.

---

### 02. Customer Reactivation

**Finding:** Hibernating customers form a substantial
segment of the observed customer base.

**Potential action:** Test selective reactivation campaigns
rather than blanket discounting.

**Measurement:** Reactivation rate and incremental value
against a randomized control group.

---

### 03. Channel Strategy

**Finding:** Channel 2 accounts for approximately
70.40% of observed purchase records.

**Potential action:** Investigate category-specific channel
behavior and customer channel overlap.

**Measurement:** Customer engagement, purchase frequency
and operational efficiency.

---

### 04. Product Assortment

**Finding:** Purchase activity is concentrated within
different product groups and ABC classes.

**Potential action:** Prioritize demand monitoring and
assortment review for high-contribution products.

**Measurement:** Product availability, sell-through and
stockout rates, if additional inventory data becomes available.

---

### 05. Recommendation Strategy

**Finding:** The hybrid model achieved a test MAP@12 of
approximately 0.021551, compared with 0.006927 for the
popularity baseline.

**Potential action:** Test personalized recommendations for
customers with recent purchase history and retain a
popularity fallback for other customers.

**Measurement:** Offline ranking metrics followed by
controlled online experiments.
""")

    st.divider()

    st.markdown("### Analytical Methodology")

    methodology = pd.DataFrame([
        ["Data Engineering", "CSV, Parquet, DuckDB"],
        ["Data Modeling", "Star schema and analytical tables"],
        ["Customer Analysis", "RFM segmentation"],
        ["Retention Analysis", "Observed monthly cohorts"],
        ["Product Analysis", "Purchase-based ABC classification"],
        ["Recommendation", "Popularity, affinity and hybrid ranking"],
        ["Evaluation", "Historical validation and test samples"],
        ["Business Reporting", "Excel, Power BI and Streamlit"],
    ], columns=["Component", "Method"])

    st.dataframe(
        methodology,
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("""
### Data Limitations

- Purchase records represent item-level observations,
  not confirmed individual orders.
- Recorded prices have no verified currency unit.
  Recorded purchase value is not audited company revenue.
- The dataset covers September 2018 to September 2020.
- The boundary months contain partial observations.
- First observed purchases may not be first lifetime purchases.
- Unknown customer ages are retained.
- Recommendation metrics are offline estimates.
- No causal conclusions or production business outcomes
  are established by this project.
- The public dataset's applicable usage and redistribution
  conditions must be respected.

### Data Source

[H&M Personalized Fashion Recommendations — Kaggle](
https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations
)

Independent educational analytics project.
Not affiliated with or endorsed by H&M.
""")


