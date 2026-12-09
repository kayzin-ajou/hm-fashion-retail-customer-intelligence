# RFM Customer Segmentation

Reference date: 2020-09-23

Population: Customers with observed purchase activity.

## Features

- Recency: Days since the last observed purchase.
- Frequency: Number of distinct purchase dates.
- Monetary: Sum of recorded purchase prices.

## Scoring

Each feature receives a score from 1 to 5 using
empirical quintile thresholds.

Lower recency and higher frequency or monetary
values receive better scores.

Identical feature values receive identical scores.
Therefore, score groups may not have equal sizes.

## Business Actions

| Segment | Proposed Action |
|---|---|
| Champions | Loyalty rewards and early product access |
| Loyal Customers | Cross-selling and loyalty programs |
| At Risk | Targeted reactivation campaigns |
| Hibernating | Low-cost re-engagement experiments |
| Recent Customers | Follow-up product recommendations |
| Potential Loyalists | Encourage continued purchasing |
| Needs Attention | Test personalized engagement |

## Limitations

Segment rules are analytical heuristics, not official
H&M customer classifications.

Recent customers are not necessarily newly acquired
customers.

Recorded monetary values are not verified currency
amounts or customer profitability.

Proposed actions require prospective validation
and controlled marketing experiments.
