# Olist E-Commerce Analytics

End-to-end analysis of ~100k real orders from Olist, a Brazilian e-commerce marketplace (2016–2018): a validated
data model, EDA with written findings, repeat-purchase analysis, weekly demand forecasting, customer segmentation,
automated Excel reports and a Dash dashboard.

**Dataset:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(Kaggle, CC BY-NC-SA 4.0) · **Stack:** pandas · scikit-learn · statsmodels · Prophet · Plotly · Dash · openpyxl ·
Power BI / Excel

![Dashboard](docs/img/dashboard_overview.png)

---

## Key findings

**Growth and revenue** (delivered orders, Jan 2017 – Aug 2018)
- Jan–Aug 2018 GMV was R$ 7.22M, **+141%** on Jan–Aug 2017, but monthly GMV flattened in 2018 at R$ 0.83–0.98M.
- Black Friday 2017 produced 1,176 orders in a day, **7.2x** the median day of the previous four weeks.
- The top three categories (health & beauty, watches & gifts, bed/bath/table) bring 26% of GMV.

**Delivery drives satisfaction**
- 93.3% of reviewed orders arrive by the promised date. On-time orders average **4.29 stars**; 4–7 days late, **2.10**.
- The 1-star rate rises from 7% on time to **71%** at 8–14 days late. Arriving early adds little; being late is what hurts.
- Median delivery time ranges from 7 days (SP) to 25 days (RR), and freight costs 14% of item value in SP but 28% in RR.

**Customers rarely come back**
- Only **2.1%** of 93,358 customers ever ordered again on a later day; **2.0%** within 180 days, for every monthly
  cohort from 2017 to 2018.
- First-order data barely predicts who returns: ROC-AUC **0.56**, top-decile lift 1.5x. A churn model isn't worth
  deploying here.
- Single-purchase customers with above-median spend are 49% of customers and **79% of revenue**; 26,612 of them
  have not bought in 180+ days, the most valuable win-back list.

**Sellers**
- Among sellers with 10+ reviewed orders, the bottom 5% handle 3.6% of orders but receive **10.1% of 1-star
  reviews**, and deliver late twice as often as the typical seller.

**Forecasting**
- On a 12-week holdout, a 4-week moving average (WAPE 18.4%) beat Prophet (26.5%) on total weekly orders; Prophet won
  in only 2 of 5 top categories. With under two years of history, a simple baseline is the operating forecast.

---

## Notebooks

| # | Notebook | What it does |
|---|---|---|
| 01 | [Ingestion and cleaning](01_ingestion_and_cleaning.ipynb) | Checks the grain of every table, builds one row per order with validated joins, refuses to save if a check fails |
| 02 | [EDA](02_eda.ipynb) | Growth, categories, timing, delivery vs reviews, geography, seller quality, each with a written finding |
| 03 | [Repeat purchases](03_repeat_purchase.ipynb) | Return rates by cohort and first-order attributes (with confidence intervals), and an honest test of predictability |
| 04 | [Demand forecasting](04_demand_forecasting.ipynb) | Weekly Prophet vs naive and 4-week-mean baselines on the same holdout, MAE and WAPE |
| 05 | [Segmentation](05_segmentation.ipynb) | Rule-based RFM segments with revenue share and suggested actions |

Technical details: [MODULES.md](MODULES.md). Power BI and Excel: [POWER_BI_GUIDE.md](POWER_BI_GUIDE.md).

## Corrections (November 2026)

An audit of the first version of this project found three errors, now fixed:

1. **Duplicated orders.** Reviews were joined without checking their grain; 547 orders have more than one review, so
   99,441 orders became 99,992 rows and GMV was overstated. Notebook 01 now keeps the latest review per order, every
   join declares its expected relationship (`validate=`), and validation failures stop the save.
2. **A churn model that learned the join bug.** It grouped by `customer_id`, which Olist issues per order, so its
   439 "retained" customers were exactly those duplicated orders. Its 0.998 cross-validation AUC came from
   cross-validating on SMOTE-oversampled data. It is replaced by the repeat-purchase analysis in notebook 03, which
   uses `customer_unique_id`.
3. **A mismatched forecast comparison.** The original "MAPE 52.5% vs 73.2% baseline" compared one category's Prophet
   forecast with the all-categories baseline, on a holdout that ran into the extract cut-off. Notebook 04 compares
   all models on the same weekly series and stops at the last complete week.

## Dashboard and reports

```bash
python app.py                # Dash dashboard: overview, repeat purchases, segments, forecasting → localhost:8050
python main.py all           # weekly + monthly Excel reports, campaign, product and ad hoc CSVs → outputs/
```

| Report | Output | Contents |
|---|---|---|
| Weekly sales | `outputs/weekly_report_YYYY-MM-DD.xlsx` | Daily GMV, orders, category and state breakdown |
| Monthly executive | `outputs/monthly_executive_report_YYYY-MM.xlsx` | KPIs, top categories, states, delivery metrics |
| Campaign monitor | `outputs/campaign_performance_DATE.csv` | Category GMV and orders, last 30 days vs previous 30 |
| Product listing | `outputs/product_listing_analysis.csv` | Category GMV, AOV, freight ratio, reviews, late rate |
| Ad hoc | `outputs/ad_hoc_report.csv` | Template for one-off stakeholder questions |

Reports run as of 2018-08-19 by default, the last complete week before the extract cut-off (`--as-of` to change it).

![Repeat purchases](docs/img/dashboard_repeat.png)

## Quick start

```bash
git clone https://github.com/HoaPNG520/OlistBrazilianECommerce.git
cd OlistBrazilianECommerce
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Put the dataset's CSV files in `rawdata/`: download them from Kaggle and unzip, or let notebook 01 download them if
you have a [Kaggle API token](https://www.kaggle.com/docs/api). Then run notebooks 01 → 05 in order, and the
dashboard and reports above.

## Project structure

```
01_ingestion_and_cleaning.ipynb   ETL and validation → processed/master_orders.csv (+ .xlsx)
02_eda.ipynb                      exploratory analysis with findings
03_repeat_purchase.ipynb          repeat-purchase analysis
04_demand_forecasting.ipynb       weekly forecasting
05_segmentation.ipynb             RFM segmentation
app.py                            Dash dashboard
main.py, reports/                 Excel and CSV report generators
docs/img/                         screenshots
processed/, outputs/, rawdata/    generated or downloaded (git-ignored)
```

## License

Code: MIT. Data: Olist dataset under CC BY-NC-SA 4.0, not redistributed here.
