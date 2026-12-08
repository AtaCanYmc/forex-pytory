import argparse
import asyncio
import json
import sys
from datetime import datetime

from ..core.daemon import poll_and_notify
from ..core.export import export_events
from ..core.scraper import (
    forex_factory_scraper,
    crypto_craft_scraper,
    energy_exch_scraper,
    metals_mine_scraper,
)
from ..core.scraper.common import filter_events, get_records_range
from ..core.webhook import dispatch_webhook


def main():
    parser = argparse.ArgumentParser(description="Scrape economic events.")
    parser.add_argument(
        "--source",
        type=str,
        choices=["forex", "crypto", "energy", "metals"],
        default="forex",
        help="Source to scrape",
    )
    parser.add_argument(
        "--date", type=str, help="Date to scrape in YYYY-MM-DD format (default: today)"
    )
    parser.add_argument(
        "--start-date",
        type=str,
        help="Start date for range scraping in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--end-date",
        type=str,
        help="End date for range scraping in YYYY-MM-DD format",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Delay in seconds between consecutive date requests (default: 1.0)",
    )
    parser.add_argument(
        "--timezone",
        type=str,
        default=None,
        help="Target timezone for event timestamps (e.g. UTC, local, America/New_York)",
    )
    parser.add_argument(
        "--currency",
        type=str,
        default=None,
        help="Comma-separated currency filter (e.g. USD,EUR)",
    )
    parser.add_argument(
        "--impact",
        type=str,
        default=None,
        help="Comma-separated impact filter (e.g. high,medium)",
    )
    parser.add_argument(
        "--keyword",
        type=str,
        default=None,
        help="Comma-separated event keyword filter (e.g. CPI,FOMC)",
    )
    parser.add_argument(
        "--webhook-url",
        type=str,
        default=None,
        help="Webhook URL to push filtered events",
    )
    parser.add_argument(
        "--webhook-provider",
        type=str,
        choices=["generic", "slack", "discord", "telegram"],
        default="generic",
        help="Webhook payload format provider (default: generic)",
    )
    parser.add_argument(
        "--telegram-chat-id",
        type=str,
        default=None,
        help="Telegram chat_id when using --webhook-provider telegram",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="File path to export events (csv, parquet, sqlite)",
    )
    parser.add_argument(
        "--export-format",
        type=str,
        choices=["csv", "parquet", "sqlite"],
        default=None,
        help="Explicit export format (inferred from --output extension if omitted)",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Run in background polling mode and dispatch webhook alerts on diffs",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=60.0,
        help="Polling interval in seconds when --watch is enabled (default: 60.0)",
    )
    parser.add_argument(
        "--format",
        type=str,
        choices=["json", "table"],
        default="json",
        help="Output format",
    )

    args = parser.parse_args()

    if args.date and (args.start_date or args.end_date):
        print(
            "Error: --date cannot be combined with --start-date or --end-date.",
            file=sys.stderr,
        )
        sys.exit(1)

    if bool(args.start_date) != bool(args.end_date):
        print(
            "Error: --start-date and --end-date must be provided together.",
            file=sys.stderr,
        )
        sys.exit(1)

    scrapers = {
        "forex": forex_factory_scraper,
        "crypto": crypto_craft_scraper,
        "energy": energy_exch_scraper,
        "metals": metals_mine_scraper,
    }
    scraper = scrapers[args.source]

    currencies = args.currency.split(",") if args.currency else None
    impacts = args.impact.split(",") if args.impact else None
    keywords = args.keyword.split(",") if args.keyword else None

    if args.watch:
        target_dt = (
            datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else None
        )
        try:
            asyncio.run(
                poll_and_notify(
                    source=args.source,
                    target_date=target_dt,
                    timezone=args.timezone,
                    currencies=currencies,
                    impacts=impacts,
                    keywords=keywords,
                    webhook_url=args.webhook_url,
                    webhook_provider=args.webhook_provider,
                    telegram_chat_id=args.telegram_chat_id,
                    interval_seconds=args.interval,
                )
            )
        except KeyboardInterrupt:
            return
        return

    if args.start_date and args.end_date:
        try:
            start_dt = datetime.strptime(args.start_date, "%Y-%m-%d").date()
            end_dt = datetime.strptime(args.end_date, "%Y-%m-%d").date()
        except ValueError:
            print("Error: Invalid date format. Please use YYYY-MM-DD.")
            sys.exit(1)

        try:
            records = get_records_range(
                scraper,
                start_date=start_dt,
                end_date=end_dt,
                delay=args.delay,
                timezone=args.timezone,
            )
        except Exception as e:
            print(f"Error scraping data: {e}", file=sys.stderr)
            sys.exit(1)
        date_label = f"{args.start_date} to {args.end_date}"
    else:
        if args.date:
            try:
                dt = datetime.strptime(args.date, "%Y-%m-%d")
                day, month, year = dt.day, dt.month, dt.year
            except ValueError:
                print("Error: Invalid date format. Please use YYYY-MM-DD.")
                sys.exit(1)
        else:
            dt = datetime.now()
            day, month, year = dt.day, dt.month, dt.year

        url = scraper.get_url(day=day, month=month, year=year, timeline="day")

        try:
            records = scraper.get_records(url, timezone=args.timezone)
        except Exception as e:
            print(f"Error scraping data: {e}", file=sys.stderr)
            sys.exit(1)
        date_label = args.date or "Today"

    if args.currency or args.impact or args.keyword:
        records = filter_events(
            records, currencies=currencies, impacts=impacts, keywords=keywords
        )

    if args.output:
        export_events(records, args.output, fmt=args.export_format)

    if args.webhook_url and records:
        try:
            dispatch_webhook(
                args.webhook_url,
                records,
                provider=args.webhook_provider,
                chat_id=args.telegram_chat_id,
            )
        except Exception as e:
            print(f"Error dispatching webhook: {e}", file=sys.stderr)
            sys.exit(1)

    if args.format == "json":
        print(json.dumps([r.model_dump(by_alias=True) for r in records], indent=2))
    else:
        from rich.console import Console
        from rich.table import Table
        from rich.panel import Panel

        console = Console()
        if not records:
            console.print(
                Panel("[yellow]No records found.[/yellow]", title="Economic Events")
            )
            return

        table = Table(title=f"Economic Events ({args.source.title()}) - {date_label}")
        table.add_column("ID", style="dim", no_wrap=True)
        table.add_column("Time", style="cyan", no_wrap=True)
        table.add_column("Currency", style="magenta", no_wrap=True)
        table.add_column("Event", style="green")
        table.add_column("Impact")
        table.add_column("Forecast")
        table.add_column("Actual", justify="right")
        table.add_column("Previous", justify="right")

        for r in records:
            impact_style = "default"
            if r.impact == "high":
                impact_style = "bold red"
            elif r.impact == "medium":
                impact_style = "bold yellow"
            elif r.impact == "low":
                impact_style = "yellow"

            table.add_row(
                r.id or "",
                r.time or "",
                r.currency or "",
                r.event or "",
                f"[{impact_style}]{r.impact or ''}[/]",
                r.forecast or "",
                r.actual or "",
                r.previous or "",
            )

        console.print(table)


if __name__ == "__main__":
    main()
