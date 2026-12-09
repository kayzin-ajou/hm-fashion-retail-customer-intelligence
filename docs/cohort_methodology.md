# Customer Cohort and Retention Analysis

## Cohort Definition

Customers are grouped by the month of their first
observed purchase within the dataset.

Monthly retention is calculated as the number of
cohort customers purchasing in a given month divided
by the original cohort size.

## Observation Period

Complete months from October 2018 to August 2020
are included in monthly retention analysis.

September 2018 and September 2020 are excluded
because they are incomplete months.

Unobservable future cohort periods are left missing,
rather than treated as zero retention.

## Weighted Retention

Retention is weighted by eligible cohort sizes.
The eligible population changes across month offsets.

## Repeat Purchase Windows

30, 60 and 90-day repeat rates use the same customer
population with at least 90 days of available follow-up.

Repeat purchases must occur on a different date
from the first observed purchase.

## Limitations

First observed purchase does not necessarily represent
the customer's first-ever purchase.

Monthly retention is not continuous survival or
a direct measure of customer churn.

Recent cohorts have shorter observation periods.
Monthly retention does not need to decrease monotonically.

Results describe historical purchase behaviour and
do not establish causal marketing effects.
