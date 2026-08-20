"""
Olist BI Reporting Engine
=========================
Entry point for generating BI-ready reports.

Usage:
    uv python main.py weekly          # Generate weekly sales report (Excel)
    uv python main.py monthly         # Generate monthly executive report (Excel)
    uv python main.py campaign        # Monitor product/campaign performance
    uv python main.py adhoc           # Run ad hoc analysis template
    uv python main.py all             # Run all reports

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

    args = parser.parse_args()
    Path(args.output).mkdir(exist_ok=True)

    if args.report == "weekly":
        generate_weekly_report(args.data, args.output)
    elif args.report == "monthly":
        generate_monthly_executive_report(args.data, args.output)
    elif args.report == "campaign":
        monitor_campaign_performance(args.data, args.output)
    elif args.report == "product":
        update_product_listing_analysis(args.data, args.output)
    elif args.report == "adhoc":
        run_ad_hoc_analysis(args.data, args.output)
    elif args.report == "all":
        print("Generating all reports...\n")
        generate_weekly_report(args.data, args.output)
        generate_monthly_executive_report(args.data, args.output)
        monitor_campaign_performance(args.data, args.output)
        update_product_listing_analysis(args.data, args.output)
        run_ad_hoc_analysis(args.data, args.output)
        print("\nAll reports generated successfully.")


if __name__ == "__main__":
    main()
