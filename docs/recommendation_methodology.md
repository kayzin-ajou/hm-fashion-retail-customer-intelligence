# Product Recommendation System

## Objective

Evaluate personalized fashion recommendations against
a non-personalized popularity baseline.

## Recommendation Strategies

1. Popularity: most frequently purchased recent articles.
2. Category Affinity: recent popular articles from the
   customer's preferred product types.
3. Hybrid: category affinity, repeat-purchase history,
   and global popularity.

## Evaluation Design

- Temporal validation: September 9-15, 2020.
- Held-out test: September 16-22, 2020.
- Customer history window: 90 days.
- Product popularity window: 14 days.
- Evaluation sample: up to 20,000 purchasing customers
  per evaluation period.
- Sampling: deterministic customer-key hashing.
- Recommendation list length: 12 unique articles.

All features are calculated before the beginning of
each evaluation period.

The test period uses updated historical information
available before the test begins.

Scoring weights are predefined heuristics.
The preferred strategy is selected using validation MAP@12,
and its performance is subsequently reported on the test set.

## Evaluation Metrics

- MAP@12
- Recall@12
- Precision@12
- Hit Rate@12
- Unique recommended articles

## Limitations

The evaluation population consists of customers with
observed purchases during the target period.

Results do not measure customer purchase probability,
recommendation-induced revenue, or causal uplift.

Customers without recent purchase history receive
popularity-based fallback recommendations.

The models are heuristic ranking strategies rather than
trained collaborative-filtering or deep-learning models.

Product inventory, availability, and marketing exposure
are not observed.

The evaluation is an independent portfolio experiment
and is not an official Kaggle leaderboard submission.
