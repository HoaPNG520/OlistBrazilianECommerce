# Power BI & Excel Integration Guide

This guide shows how to use `processed/master_orders.csv` in Power BI and Excel
to build management dashboards and PivotTables — exactly the tools mentioned in
the BI analyst intern job description.

---

## 1. Import into Power BI

### Step 1: Load the data
1. Open Power BI Desktop.
2. **Home → Get Data → Text/CSV**.
3. Browse to `processed/master_orders.csv` and click **Open**.
4. In the preview window, verify columns look correct.
5. Click **Load** (not Transform, unless you need extra cleaning).

### Step 2: Set data types
Power BI may guess some types incorrectly. Verify:
| Column | Expected Type |
|--------|--------------|
| `order_purchase_timestamp` | Date/Time |
| `order_delivered_customer_date` | Date/Time |
| `order_value` | Decimal Number |
| `freight_value` | Decimal Number |
| `review_score` | Decimal Number |
| `delivery_delay_days` | Decimal Number |
| `delivery_days` | Decimal Number |
| `freight_ratio` | Decimal Number |
| `payment_installments` | Whole Number |
| `n_items` | Whole Number |
| `purchase_year` | Whole Number |
| `purchase_month` | Whole Number |
| `purchase_weekday` | Whole Number |
| `purchase_hour` | Whole Number |

### Step 3: Create date table (for time intelligence)
```dax
Date Table = CALENDAR(MIN('master_orders'[order_purchase_timestamp]), MAX('master_orders'[order_purchase_timestamp]))
```
Add columns: `Year`, `Month`, `MonthName`, `Quarter`, `Weekday`.

Mark this table as **Date Table** (Modeling → Mark as Date Table).

### Step 4: DAX Measures

Create these measures in the `master_orders` table:

```dax
Total GMV = SUM('master_orders'[order_value])
Total Orders = COUNTROWS('master_orders')
Avg Order Value = AVERAGE('master_orders'[order_value])
Avg Review Score = AVERAGE('master_orders'[review_score])
Avg Delivery Days = AVERAGE('master_orders'[delivery_days])
Late Delivery % = DIVIDE(CALCULATE(COUNTROWS('master_orders'), 'master_orders'[delivery_delay_days] > 0), COUNTROWS('master_orders'))
Avg Freight Ratio = AVERAGE('master_orders'[freight_ratio])
Total Freight = SUM('master_orders'[freight_value])
```

### Step 5: Build Executive Dashboard

**Page 1: Executive Summary**
- KPI cards: Total GMV, Total Orders, Avg Order Value, Avg Review Score, Late Delivery %
- Line chart: GMV over time (using Date table)
- Bar chart: Orders by state
- Slicer: Date range, customer_state, category_english

**Page 2: Product Performance**
- Bar chart: Top categories by GMV
- Table: Category, Orders, GMV, AOV, Avg Review
- Slicer: category_english

**Page 3: Delivery Performance**
- Bar chart: Avg delivery days by state
- Matrix: Delay bucket vs avg review score
- KPI: On-time delivery rate

---

## 2. Excel PivotTables (Power Pivot)

### Step 1: Load data
1. Open `processed/master_orders.xlsx` in Excel.
2. Select any cell inside the data.
3. **Insert → PivotTable → From Table/Range**.
4. Place it in a new worksheet.

### Step 2: Build weekly sales PivotTable
| Area | Field |
|------|-------|
| Rows | `order_purchase_timestamp` (group by Months) |
| Columns | `customer_state` |
| Values | `order_value` (Sum) |
| Values | `order_id` (Count) |
| Values | `order_value` (Average, show as % of Column Total for share analysis) |

### Step 3: Build category performance PivotTable
| Area | Field |
|------|-------|
| Rows | `category_english` |
| Columns | `purchase_year` |
| Values | `order_value` (Sum) |
| Values | `order_value` (Average) |
| Values | `review_score` (Average) |

### Step 4: Build delivery KPI PivotTable
| Area | Field |
|------|-------|
| Rows | `customer_state` |
| Values | `delivery_delay_days` (Average) |
| Values | `review_score` (Average) |
| Values | `order_id` (Count) |

### Step 5: Add slicers
Insert slicers for:
- `purchase_year`
- `category_english`
- `customer_state`
- `payment_type`

Link all slicers to all PivotTables (Report Connections).

---

## 3. Power Query Equivalent Transformations

The ETL steps in Notebook 01 map directly to Power Query:

| Notebook 01 Step | Power Query Equivalent |
|------------------|------------------------|
| Load 9 CSVs | Home → Get Data → CSV (repeat 9×) |
| Parse timestamps | Transform → Data Type → Date/Time |
| Translate categories | Merge Queries (categories table) |
| Aggregate items | Group By (order_id, sum price, sum freight) |
| Aggregate payments | Group By (order_id, sum payment_value) |
| Join to customers | Merge Queries (customer_id) |
| Join to products | Merge Queries (product_id) |
| Add derived columns | Add Column → Custom Column |
| Filter to delivered | Keep Rows → Keep Errors / Keep Rows where... |
| Save to CSV | Home → Close & Load To → Only Create Connection |

---

## 4. Weekly / Monthly Reporting Cycle

### Weekly (every Monday)
```bash
uv python main.py weekly
```
Open `outputs/weekly_report_YYYY-MM-DD.xlsx` and:
1. Check daily GMV trend against previous week
2. Review top categories for any anomalies
3. Monitor states with declining order volume

### Monthly (1st of month)
```bash
uv python main.py monthly
uv python main.py campaign
uv python main.py product
```
Review:
1. KPI dashboard (GMV, orders, AOV, review score, late delivery %)
2. Category performance vs previous month
3. Geographic performance and freight burden
4. Delivery delay impact on customer satisfaction

---

## 5. Ad Hoc Request Template

When stakeholders ask for one-off analysis, run:
```bash
uv python main.py adhoc
```

The output `outputs/ad_hoc_report_NAME.csv` contains:
- Summary statistics (total orders, GMV, AOV, review score, late delivery %)
- Top 10 categories by GMV
- Top 10 states by GMV
- Monthly trend
- Payment method breakdown

Copy the `reports/ad_hoc.py` template and modify the `run_ad_hoc_analysis` function
to filter by specific dates, states, or categories as requested.

---

## 6. Key Metrics Cheat Sheet

| Metric | DAX | Excel PivotTable |
|--------|-----|------------------|
| Total GMV | `SUM('master_orders'[order_value])` | Sum of order_value |
| Avg Order Value | `AVERAGE('master_orders'[order_value])` | Average of order_value |
| Late Delivery % | `DIVIDE(CALCULATE(COUNTROWS('master_orders'), 'master_orders'[delivery_delay_days] > 0), COUNTROWS('master_orders'))` | Count of orders where delivery_delay_days > 0 / Count of order_id |
| Avg Review Score | `AVERAGE('master_orders'[review_score])` | Average of review_score |
| Freight Ratio | `AVERAGE('master_orders'[freight_ratio])` | Average of freight_ratio |
| 1-Star Rate | `DIVIDE(CALCULATE(COUNTROWS('master_orders'), 'master_orders'[review_score] = 1), COUNTROWS('master_orders'))` | Count where review_score = 1 / Count of order_id |

---

## 7. Refresh Strategy

| Report | Refresh Frequency | Trigger |
|--------|------------------|---------|
| Weekly Excel | Every Monday | `uv python main.py weekly` |
| Monthly Executive | 1st of month | `uv python main.py monthly` |
| Campaign Monitor | Every Monday | `uv python main.py campaign` |
| Product Listing | Every Monday | `uv python main.py product` |
| Power BI Dashboard | Daily | Power BI Service scheduled refresh |

For production deployment:
1. Schedule `main.py` via Windows Task Scheduler or cron.
2. Connect Power BI to the CSV folder or use Power BI Service with gateway.
3. Set up email subscriptions for the monthly executive report.
