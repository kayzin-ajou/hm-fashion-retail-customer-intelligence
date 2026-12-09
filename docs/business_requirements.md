# H&M Fashion Retail & Customer Intelligence

## Business Objective

Analyze historical fashion purchase behavior to support
customer segmentation, product assortment, marketing,
channel strategy, and personalized recommendations.

## Business Questions

1. How does purchase activity change over time?
2. Which product categories generate the most activity?
3. How does purchasing behavior differ across customers?
4. How frequently do customers return to purchase?
5. How does purchasing behavior differ across channels?
6. Which customer segments offer retention opportunities?
7. Which products are relevant for personalized recommendations?

## KPI Definitions

| KPI | Definition |
|---|---|
| Purchase Records | Number of transaction rows |
| Registered Customers | Number of customers in the customer dataset |
| Purchasing Customers | Distinct customers with purchase records |
| Customer Activation Rate | Purchasing customers / registered customers |
| Purchased Articles | Distinct articles appearing in purchase records |
| Total Recorded Purchase Value | Sum of recorded price |
| Average Recorded Price | Average price per purchase record |
| Average Purchase Frequency | Purchase records / purchasing customers |
| Repeat Purchasing Customers | Customers purchasing on at least two distinct dates |
| Repeat Customer Rate | Repeat purchasing customers / purchasing customers |
| Channel Share | Channel purchase records / total purchase records |

## Limitations

- The dataset does not contain order identifiers.
- Purchase records must not be interpreted as orders.
- Recorded prices are retained in their original units.
- Recorded purchase value is not verified company revenue.
- Sales channel labels remain unchanged until verified.
- Customer age may be missing.
- First observed purchase is not necessarily first-ever purchase.
- September 2018 and September 2020 are partial months.
- Historical associations do not establish causality.

## Deliverables

- DuckDB analytical data warehouse
- SQL analytical queries
- Python exploratory analysis
- Customer segmentation and retention analysis
- Recommendation evaluation
- Excel business report
- Power BI interactive report
- Streamlit analytics application
- GitHub documentation

## Data Source

H&M Personalized Fashion Recommendations, Kaggle.

https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations
