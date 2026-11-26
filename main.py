"""
Olist BI Reporting Engine
=========================
Entry point for generating BI-ready reports.

Usage:
    python main.py weekly             # Generate weekly sales report (Excel)
    python main.py monthly         # Generate monthly executive report (Excel)
    python main.py campaign        # Monitor product/campaign performance
    python main.py adhoc           # Run ad hoc analysis template
    python main.py all             # Run all reports

All outputs are saved to the outputs/ directory.
"""

import sys
import argparse
from pathlib import Path

from reports import (
    generate_weekly_report,
    generate_monthly_executive_report,
    monitor_campaign_performance,
    update_product_listing_analysis,
    run_ad_hoc_analysis,
)


def main():
    parser = argparse.ArgumentParser(description="Olist BI Reporting Engine")
    parser.add_argument(
        "report",
        choices=["weekly", "monthly", "campaign", "product", "adhoc", "all"],
        help="Report type to generate",
    )
    parser.add_argument("--data", default="processed/master_orders.csv", help="Path to master_orders.csv")
    parser.add_argument("--output", default="outputs", help="Output directory")
    parser.add_argument("--as-of", default="2018-08-19",
                        help="Report date. Default: last complete week before the extract cut-off (orders drop "
                             "to near zero from 2018-08-22, see notebook 04)")

    args = parser.parse_args()
    Path(args.output).mkdir(exist_ok=True)

    # Reports only see orders up to the as-of date; the monthly report uses the last complete month
    import pandas as pd
    as_of = pd.Timestamp(args.as_of) + pd.Timedelta(hours=23, minutes=59, seconds=59)
    month_end = as_of if (as_of + pd.Timedelta(days=1)).day == 1 else as_of.normalize().replace(day=1) - pd.Timedelta(seconds=1)
    master = pd.read_csv(args.data, parse_dates=["order_purchase_timestamp"])
    Path("processed").mkdir(exist_ok=True)
    data_asof, data_month = "processed/_master_asof.csv", "processed/_master_month.csv"
    master[master["order_purchase_timestamp"] <= as_of].to_csv(data_asof, index=False)
    master[master["order_purchase_timestamp"] <= month_end].to_csv(data_month, index=False)
    print(f"As of {as_of:%Y-%m-%d}; monthly report for {month_end:%B %Y}\n")
    args.data = data_asof

    if args.report == "weekly":
        generate_weekly_report(args.data, args.output)
    elif args.report == "monthly":
        generate_monthly_executive_report(data_month, args.output)
    elif args.report == "campaign":
        monitor_campaign_performance(args.data, args.output)
    elif args.report == "product":
        update_product_listing_analysis(args.data, args.output)
    elif args.report == "adhoc":
        run_ad_hoc_analysis(args.data, args.output)
    elif args.report == "all":
        print("Generating all reports...\n")
        generate_weekly_report(args.data, args.output)
        generate_monthly_executive_report(data_month, args.output)
        monitor_campaign_performance(args.data, args.output)
        update_product_listing_analysis(args.data, args.output)
        run_ad_hoc_analysis(args.data, args.output)
        print("\nAll reports generated successfully.")


if __name__ == "__main__":
    main()
