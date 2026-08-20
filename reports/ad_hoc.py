import pandas as pd
import numpy as np
from pathlib import Path


def run_ad_hoc_analysis(master_path="processed/master_orders.csv", output_dir="outputs", analysis_name="ad_hoc"):
    master = pd.read_csv(
        master_path,
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )
    delivered = master[master["order_status"] == "delivered"].copy()

    summary = {
        "total_orders": len(delivered),
        "total_gmv": delivered["order_value"].sum(),
        "avg_order_value": delivered["order_value"].mean(),
        "avg_review_score": delivered["review_score"].mean(),
        "late_delivery_pct": (delivered["delivery_delay_days"] > 0).mean() * 100,
        "top_category": delivered.groupby("category_english")["order_value"].sum().idxmax(),
        "top_state": delivered.groupby("customer_state")["order_id"].count().idxmax(),
        "date_range": f"{delivered['order_purchase_timestamp'].min().date()} to {delivered['order_purchase_timestamp'].max().date()}",
    }

    top_categories = (
        delivered.groupby("category_english")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"))
        .reset_index()
        .sort_values("gmv", ascending=False)
        .head(10)
    )

    top_states = (
        delivered.groupby("customer_state")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"))
        .reset_index()
        .sort_values("gmv", ascending=False)
        .head(10)
    )

    monthly_trend = (
        delivered.set_index("order_purchase_timestamp")
        .resample("ME")["order_value"]
        .agg(["sum", "count"])
        .reset_index()
        .rename(columns={"sum": "gmv", "count": "orders"})
    )

    payment_analysis = (
        delivered.groupby("payment_type")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_installments=("payment_installments", "mean"))
        .reset_index()
        .sort_values("gmv", ascending=False)
    )

    Path(output_dir).mkdir(exist_ok=True)
    out_path = Path(output_dir) / f"{analysis_name}_report.csv"

    with open(out_path, "w") as f:
        f.write("=== AD HOC ANALYSIS SUMMARY ===\n")
        for k, v in summary.items():
            f.write(f"{k}: {v}\n")
        f.write("\n")

    with open(out_path, "a") as f:
        f.write("=== TOP 10 CATEGORIES ===\n")
        top_categories.to_csv(f, index=False)
        f.write("\n=== TOP 10 STATES ===\n")
        top_states.to_csv(f, index=False)
        f.write("\n=== MONTHLY TREND ===\n")
        monthly_trend.to_csv(f, index=False)
        f.write("\n=== PAYMENT ANALYSIS ===\n")
        payment_analysis.to_csv(f, index=False)

    print(f"Ad hoc analysis saved: {out_path}")
    print("\nSummary:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
    return summary
