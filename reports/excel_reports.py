import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, LineChart, Reference


def _style_header(ws, fill_hex="1F4E79", font_hex="FFFFFF"):
    fill = PatternFill(start_color=fill_hex, end_color=fill_hex, fill_type="solid")
    font = Font(bold=True, color=font_hex, size=11)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _auto_width(ws):
    for col in ws.columns:
        max_length = 0
        column = None
        for cell in col:
            if hasattr(cell, "column_letter"):
                column = cell.column_letter
            try:
                if cell.value:
                    max_length = max(max_length, len(str(cell.value)))
            except Exception:
                pass
        if column:
            ws.column_dimensions[column].width = min(max_length + 2, 40)


def generate_weekly_report(master_path="processed/master_orders.csv", output_dir="outputs"):
    master = pd.read_csv(
        master_path,
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )

    delivered = master[master["order_status"] == "delivered"].copy()
    delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"])

    end_date = delivered["order_purchase_timestamp"].max()
    start_date = end_date - timedelta(days=7)

    weekly = delivered[
        (delivered["order_purchase_timestamp"] >= start_date)
        & (delivered["order_purchase_timestamp"] <= end_date)
    ].copy()

    if weekly.empty:
        weekly = delivered.tail(500).copy()

    Path(output_dir).mkdir(exist_ok=True)
    out_path = Path(output_dir) / f"weekly_report_{end_date.strftime('%Y-%m-%d')}.xlsx"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Weekly Sales Summary"

    ws.append(["Olist Weekly Sales Report"])
    ws.merge_cells("A1:F1")
    ws["A1"].font = Font(bold=True, size=14, color="1F4E79")
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.append([f"Period: {start_date.date()} to {end_date.date()}"])
    ws.merge_cells("A2:F2")
    ws["A2"].alignment = Alignment(horizontal="center")
    ws.append([])

    weekly["order_date"] = weekly["order_purchase_timestamp"].dt.date
    daily = (
        weekly.groupby("order_date")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
    )

    ws.append(["Daily Performance"])
    ws.merge_cells("A4:D4")
    ws["A4"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["Date", "Orders", "GMV (R$)", "Avg Order Value (R$)"])
    _style_header(ws)

    for _, row in daily.iterrows():
        ws.append([row["order_date"], row["orders"], round(row["gmv"], 2), round(row["avg_order_value"], 2)])

    ws.append([])
    ws.append(["Category Performance"])
    ws.merge_cells(f"A{ws.max_row}:D{ws.max_row}")
    ws[f"A{ws.max_row}"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["Category", "Orders", "GMV (R$)", "Avg Order Value (R$)"])
    _style_header(ws)

    cat_perf = (
        weekly.groupby("category_english")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
        .sort_values("gmv", ascending=False)
    )
    for _, row in cat_perf.iterrows():
        ws.append([row["category_english"], row["orders"], round(row["gmv"], 2), round(row["avg_order_value"], 2)])

    ws.append([])
    ws.append(["State Performance"])
    ws.merge_cells(f"A{ws.max_row}:D{ws.max_row}")
    ws[f"A{ws.max_row}"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["State", "Orders", "GMV (R$)", "Avg Order Value (R$)"])
    _style_header(ws)

    state_perf = (
        weekly.groupby("customer_state")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
        .sort_values("gmv", ascending=False)
    )
    for _, row in state_perf.iterrows():
        ws.append([row["customer_state"], row["orders"], round(row["gmv"], 2), round(row["avg_order_value"], 2)])

    _auto_width(ws)
    wb.save(out_path)
    print(f"Weekly report saved: {out_path}")
    return out_path


def generate_monthly_executive_report(master_path="processed/master_orders.csv", output_dir="outputs"):
    master = pd.read_csv(
        master_path,
        parse_dates=["order_purchase_timestamp", "order_delivered_customer_date"],
    )

    delivered = master[master["order_status"] == "delivered"].copy()
    delivered["order_purchase_timestamp"] = pd.to_datetime(delivered["order_purchase_timestamp"])

    report_month = delivered["order_purchase_timestamp"].max().to_period("M")
    monthly = delivered[delivered["order_purchase_timestamp"].dt.to_period("M") == report_month].copy()

    if monthly.empty:
        monthly = delivered.tail(2000).copy()

    Path(output_dir).mkdir(exist_ok=True)
    out_path = Path(output_dir) / f"monthly_executive_report_{report_month}.xlsx"

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Executive Summary"

    total_gmv = monthly["order_value"].sum()
    total_orders = len(monthly)
    avg_order_value = monthly["order_value"].mean()
    avg_review = monthly["review_score"].mean()
    late_delivery_pct = (monthly["delivery_delay_days"] > 0).mean() * 100

    ws.append(["Monthly Executive Report"])
    ws.merge_cells("A1:E1")
    ws["A1"].font = Font(bold=True, size=16, color="1F4E79")
    ws["A1"].alignment = Alignment(horizontal="center")
    ws.append([f"Reporting Period: {report_month}"])
    ws.merge_cells("A2:E2")
    ws["A2"].alignment = Alignment(horizontal="center")
    ws.append([])

    kpi_data = [
        ["Total GMV", f"R$ {total_gmv:,.2f}"],
        ["Total Orders", f"{total_orders:,}"],
        ["Avg Order Value", f"R$ {avg_order_value:,.2f}"],
        ["Avg Review Score", f"{avg_review:.2f}"],
        ["Late Delivery Rate", f"{late_delivery_pct:.1f}%"],
    ]
    ws.append(["KPI", "Value"])
    _style_header(ws)
    for kpi, val in kpi_data:
        ws.append([kpi, val])
    ws.append([])

    ws.append(["Top 10 Categories by GMV"])
    ws.merge_cells(f"A{ws.max_row}:D{ws.max_row}")
    ws[f"A{ws.max_row}"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["Category", "Orders", "GMV (R$)", "Avg Order Value (R$)"])
    _style_header(ws)

    top_cats = (
        monthly.groupby("category_english")
        .agg(orders=("order_id", "count"), gmv=("order_value", "sum"), avg_order_value=("order_value", "mean"))
        .reset_index()
        .sort_values("gmv", ascending=False)
        .head(10)
    )
    for _, row in top_cats.iterrows():
        ws.append([row["category_english"], row["orders"], round(row["gmv"], 2), round(row["avg_order_value"], 2)])

    ws.append([])
    ws.append(["Geographic Performance"])
    ws.merge_cells(f"A{ws.max_row}:D{ws.max_row}")
    ws[f"A{ws.max_row}"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["State", "Orders", "GMV (R$)", "Freight Ratio"])
    _style_header(ws)

    geo_perf = (
        monthly.groupby("customer_state")
        .agg(
            orders=("order_id", "count"),
            gmv=("order_value", "sum"),
            avg_freight=("freight_value", "mean"),
            avg_order_value=("order_value", "mean"),
        )
        .reset_index()
    )
    geo_perf["freight_ratio"] = (geo_perf["avg_freight"] / geo_perf["avg_order_value"]).round(4)
    geo_perf = geo_perf.sort_values("gmv", ascending=False)

    for _, row in geo_perf.iterrows():
        ws.append([row["customer_state"], row["orders"], round(row["gmv"], 2), round(row["freight_ratio"], 4)])

    ws.append([])
    ws.append(["Delivery Performance"])
    ws.merge_cells(f"A{ws.max_row}:D{ws.max_row}")
    ws[f"A{ws.max_row}"].font = Font(bold=True, size=12, color="1F4E79")
    ws.append(["Delay Bucket", "Orders", "Avg Review Score", "1-Star Rate"])
    _style_header(ws)

    monthly["delay_bucket"] = pd.cut(
        monthly["delivery_delay_days"],
        bins=[-999, -7, 0, 3, 7, 14, 999],
        labels=["Early >7d", "On time", "1-3d late", "4-7d late", "8-14d late", ">14d late"],
    )
    delay_stats = (
        monthly.groupby("delay_bucket", observed=True)
        .agg(orders=("order_id", "count"), avg_review=("review_score", "mean"))
        .reset_index()
    )
    delay_stats["1star_rate"] = monthly.groupby("delay_bucket", observed=True).apply(lambda x: (x["review_score"] == 1).mean() * 100).values
    delay_stats["1star_rate"] = delay_stats["1star_rate"].round(1)

    for _, row in delay_stats.iterrows():
        ws.append([str(row["delay_bucket"]), row["orders"], round(row["avg_review"], 2), f"{row['1star_rate']}%"])

    _auto_width(ws)
    wb.save(out_path)
    print(f"Monthly executive report saved: {out_path}")
    return out_path
