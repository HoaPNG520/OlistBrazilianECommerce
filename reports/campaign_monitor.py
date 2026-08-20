import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta


def monitor_campaign_performance(master_path="processed/master_orders.csv", output_dir="outputs"):
    master = pd.read_csv(
        master_path,
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )
    delivered = master[master["order_status"] == "delivered"].copy()
    delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"])
    delivered["purchase_date"] = delivered["order_purchase_timestamp"].dt.date

    latest_date = delivered["order_purchase_timestamp"].max().date()
    thirty_days_ago = latest_date - timedelta(days=30)
    sixty_days_ago = latest_date - timedelta(days=60)

    current_period = delivered[
        (delivered["purchase_date"] >= thirty_days_ago) & (delivered["purchase_date"] <= latest_date)
    ].copy()
    previous_period = delivered[
        (delivered["purchase_date"] >= sixty_days_ago) & (delivered["purchase_date"] < thirty_days_ago)
    ].copy()

    current_cat = (
        current_period.groupby("category_english")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
    )
    previous_cat = (
        previous_period.groupby("category_english")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
        .rename(columns={"orders": "prev_orders", "gmv": "prev_gmv", "avg_order_value": "prev_aov"})
    )

    campaign_df = current_cat.merge(previous_cat, on="category_english", how="outer").fillna(0)
    campaign_df["gmv_growth_pct"] = ((campaign_df["gmv"] - campaign_df["prev_gmv"]) / campaign_df["prev_gmv"].replace(0, np.nan) * 100).round(1)
    campaign_df["orders_growth_pct"] = ((campaign_df["orders"] - campaign_df["prev_orders"]) / campaign_df["prev_orders"].replace(0, np.nan) * 100).round(1)
    campaign_df = campaign_df.sort_values("gmv", ascending=False)

    Path(output_dir).mkdir(exist_ok=True)
    out_path = Path(output_dir) / f"campaign_performance_{latest_date}.csv"
    campaign_df.to_csv(out_path, index=False)
    print(f"Campaign performance saved: {out_path}")
    print(campaign_df.head(10).to_string(index=False))
    return campaign_df


def update_product_listing_analysis(master_path="processed/master_orders.csv", output_dir="outputs"):
    master = pd.read_csv(master_path)
    delivered = master[master["order_status"] == "delivered"].copy()

    product_analysis = (
        delivered.groupby("category_english")
        .agg(
            total_orders=("order_id", "count"),
            total_gmv=("order_value", "sum"),
            avg_order_value=("order_value", "mean"),
            avg_freight=("freight_value", "mean"),
            avg_review=("review_score", "mean"),
            late_delivery_rate=("delivery_delay_days", lambda x: (x > 0).mean() * 100),
        )
        .reset_index()
        .sort_values("total_gmv", ascending=False)
    )

    product_analysis["freight_ratio"] = (product_analysis["avg_freight"] / product_analysis["avg_order_value"]).round(4)
    product_analysis["gmv_share_pct"] = (product_analysis["total_gmv"] / product_analysis["total_gmv"].sum() * 100).round(2)

    Path(output_dir).mkdir(exist_ok=True)
    out_path = Path(output_dir) / "product_listing_analysis.csv"
    product_analysis.to_csv(out_path, index=False)
    print(f"Product listing analysis saved: {out_path}")
    print(product_analysis.head(10).to_string(index=False))
    return product_analysis
