# Technical notes

How the notebooks, scripts and dashboard fit together, what each one reads and writes, and the decisions behind them.

## Pipeline

```
rawdata/ (8 Kaggle CSVs)
   └─ 01_ingestion_and_cleaning ─► processed/master_orders.csv (+ .xlsx)   one row per order, validated
         ├─ 02_eda                  charts and findings only
         ├─ 03_repeat_purchase   ─► repeat_customers, repeat_by_cohort, repeat_drivers, repeat_model_metrics
         ├─ 04_demand_forecasting ► demand_forecasts, forecast_metrics
         ├─ 05_segmentation      ─► customer_segments, segment_summary
         ├─ main.py (reports/)   ─► outputs/*.xlsx, *.csv
         └─ app.py               ─► Dash dashboard on http://localhost:8050 (reads 01, 03, 04, 05 outputs)
```

Run the notebooks in order (Kernel → Restart & Run All). Each one reads only `processed/master_orders.csv`, so
02–05 can be re-run independently once 01 has run.

## 01 · Ingestion and cleaning

- Checks the grain of every table before joining. Items, payments and reviews all have several rows for some orders.
- Reduces each to one row per order: items are summed (category and seller come from the first item), payments are
  summed (payment type = the method that paid the most), and **reviews keep the latest review per order**.
- Every join uses `validate=` (`one_to_one`, `many_to_one`), so a duplicate key raises an error instead of silently
  multiplying rows.
- Keeps `customer_unique_id`. Olist issues a new `customer_id` per order; the person is `customer_unique_id`.
- Validation checks raise an error, so the file is never saved if one fails.

Key columns of `master_orders.csv`:

| Column | Meaning |
|---|---|
| `order_id` | Primary key, one row per order |
| `customer_unique_id` | The person; use this for anything customer-level |
| `order_status` | delivered, shipped, canceled, unavailable, ... |
| `order_value`, `freight_value` | Sum of item prices and of freight for the order (R$) |
| `n_items`, `n_sellers` | Items and distinct sellers in the order |
| `category_english`, `seller_id` | Of the first item |
| `payment_value`, `payment_type`, `payment_installments` | Total paid, main method, max instalments |
| `review_score` | Latest review for the order (1–5) |
| `delivery_days` | Purchase to delivery, days |
| `delivery_delay_days`, `is_late` | Delivery minus promised date (positive = late) |
| `freight_ratio` | Freight ÷ item value |
| `purchase_year/month/weekday/hour` | Time features |

## 02 · EDA

Month-level comparisons use January 2017 – August 2018: the data starts with a handful of orders in late 2016 and
thins out after August 2018. Findings are printed from the computed numbers, so they stay correct if the data changes.

## 03 · Repeat purchases

- Customer = `customer_unique_id`. A return is an order placed at least one day after the first order; same-day
  extra orders are split baskets.
- The 180-day return rate is measured only on customers whose first order leaves a full 180-day window.
- Rates by first-order attribute include 95% Wilson confidence intervals.
- The model check uses a time-based split (first orders before / after 1 Oct 2017) and no oversampling. It reports
  ROC-AUC, PR-AUC and lift in the top 10% against the real base rate.

This replaces an earlier churn model. That model used `customer_id`, so its "retained" customers were orders duplicated
by the reviews join in 01, and its 0.998 cross-validation AUC came from cross-validating on SMOTE-oversampled data.

## 04 · Demand forecasting

- Weekly orders (Monday–Sunday) of non-cancelled orders for the top 5 categories and in total.
- The series ends with the week ending 2018-08-19, because orders drop to near zero from 2018-08-22 when the extract
  was taken.
- 12-week holdout. Models: naive (last week), 4-week mean, Prophet (trend + Black Friday week; no yearly seasonality
  with under two years of history). Metrics: MAE and WAPE on the same series for every model.

## 05 · Segmentation

Rule-based RFM on `customer_unique_id` (97% of customers bought once, so clustering mostly rediscovers recency and
spend cut-offs):

| Segment | Rule |
|---|---|
| Repeat customers | 2+ delivered orders |
| Recent, high / low value | 1 order within 180 days; spend ≥ / < median single-order spend |
| Lapsed, high / low value | 1 order over 180 days ago; spend ≥ / < median |

## Reports (`main.py`)

```
python main.py all                    # weekly, monthly, campaign, product, ad hoc
python main.py weekly --as-of 2018-08-12
```

`--as-of` defaults to 2018-08-19, the last complete week. The monthly report covers the last complete month before
that date.

## Troubleshooting

| Problem | Fix |
|---|---|
| `FileNotFoundError: processed/...` | Run notebook 01 (and 03–05 for the dashboard) first |
| `MergeError` in notebook 01 | A source table gained duplicate keys; check the grain table in section 2 |
| `ValueError: Validation failed` | A check in section 6 failed; the message names it |
| Charts don't appear as images | Static export needs Google Chrome for kaleido; charts fall back to interactive |
| Kaggle download fails | Download the dataset manually and unzip the CSVs into `rawdata/` |
