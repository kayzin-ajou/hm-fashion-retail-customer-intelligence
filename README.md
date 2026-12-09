# H&M Fashion Retail & Customer Intelligence

End-to-end retail analytics project exploring customer behavior,
purchase patterns, product performance, retention, and
personalized recommendation strategies using historical H&M data.

## Live Project

- [Streamlit Dashboard](https://hm-kayzin.streamlit.app)
- [Power BI Report (PDF)](https://github.com/kayzin-ajou/hm-fashion-retail-customer-intelligence/blob/main/dashboard/powerbi/HM_PowerBI_Report.pdf)
- [GitHub Repository](https://github.com/kayzin-ajou/hm-fashion-retail-customer-intelligence)

## Project Overview

| Metric | Value |
|---|---:|
| Purchase Records | 31,788,324 |
| Registered Customers | 1,371,980 |
| Purchasing Customers | 1,362,281 |
| Catalog Articles | 105,542 |
| Purchased Articles | 104,547 |
| Repeat Customers | 914,308 |
| Repeat Customer Rate | 67.12% |
| Observation Period | September 2018 - September 2020 |

## Technology Stack

- Python, SQL, DuckDB, Parquet
- Pandas, NumPy, SciPy
- Excel, Power BI, Streamlit, Plotly
- Pytest, Git, GitHub

## Analytics Pipeline

Kaggle Dataset
-> Data Profiling
-> Data Cleaning
-> DuckDB Star Schema
-> SQL & Python Analytics
-> Business Intelligence
-> Recommendation Evaluation
-> Interactive Dashboard

## Analytical Modules

- Retail performance and growth analysis
- Sales channel intelligence
- Product category and ABC analysis
- RFM customer segmentation
- Cohort retention and repeat purchase analysis
- Statistical analysis
- Personalized recommendation evaluation

## Key Findings

- Channel 2 accounts for 70.40% of purchase records.
- Champions represent 24.47% of purchasing customers
  and contribute 66.19% of recorded purchase value.
- The 90-day repeat purchase rate is approximately 44.34%.
- The weighted month-one retention rate is approximately 21.37%.

## Recommendation Performance

Offline test evaluation on 20,000 customers.

| Model | MAP@12 | Hit Rate@12 |
|---|---:|---:|
| Popularity | 0.006927 | 6.14% |
| Category Affinity | 0.007239 | 5.29% |
| Hybrid | 0.021551 | 9.17% |

The hybrid strategy achieved approximately 211.1%
relative improvement in MAP@12 over the popularity baseline.

These results represent offline evaluation,
not production conversion or revenue improvement.

## Business Intelligence

### Power BI

Three analytical report pages:

1. Executive Overview
2. Customer Intelligence
3. Product & Recommendation

### Streamlit

Seven interactive analytical pages:

1. Executive Overview
2. Sales & Channel
3. Customer Intelligence
4. Cohort & Retention
5. Product Intelligence
6. Recommendation
7. Business Insights

## Project Structure

    project7/
    ├── app/
    ├── dashboard/
    ├── data/
    ├── database/
    ├── docs/
    ├── notebooks/
    ├── reports/
    ├── scripts/
    ├── sql/
    ├── tests/
    ├── requirements.txt
    ├── requirements-dev.txt
    └── README.md

## Local Setup

Install dependencies:

    python -m pip install -r requirements-dev.txt

After obtaining the authorized dataset and completing
the data processing and analytics pipeline:

    python scripts/12_dashboard_export.py
    python -m streamlit run app/app.py

Run tests after generating the required local artifacts:

    python -m pytest tests/ -v

## Data Source

[H&M Personalized Fashion Recommendations - Kaggle](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations)

Dataset access and use are subject to the original
competition rules.

## Limitations

- Purchase records are item-level observations, not unique orders.
- Recorded prices do not have a verified currency unit.
- Recorded purchase value is not audited company revenue.
- First observed purchases may not be first lifetime purchases.
- Recommendation performance is based on offline evaluation.

## Author

**Kay Zin**

Independent educational data analytics portfolio project.
Not affiliated with or endorsed by H&M.
