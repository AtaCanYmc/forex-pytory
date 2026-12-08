import time
from datetime import date, timedelta
from typing import Iterator, Optional

from ._constants import BASE_MONTH_NAMES, BASE_MONTH_NUMBERS, DEFAULT_HOUR_OFFSET
from ._utils import build_url
from ._http import get_page_html
from ._time import normalize_timezone, to_24h
from ._parser import parse_calendar_from_html


def iter_date_range(start_date: date, end_date: date) -> Iterator[date]:
    """Yield consecutive dates from start_date to end_date inclusive."""
    if start_date > end_date:
        raise ValueError(
            f"start_date ({start_date}) must be on or before end_date ({end_date})."
        )
    current = start_date
    while current <= end_date:
        yield current
        current += timedelta(days=1)


def get_records_range(
    scraper_module,
    start_date: date,
    end_date: date,
    delay: float = 1.0,
    timezone: Optional[str] = None,
):
    """Scrape consecutive dates from start_date to end_date with rate-limit throttling."""
    if delay < 0:
        raise ValueError("delay must be >= 0.")

    dates = list(iter_date_range(start_date, end_date))
    all_records = []
    for idx, dt in enumerate(dates):
        url = scraper_module.get_url(
            day=dt.day, month=dt.month, year=dt.year, timeline="day"
        )
        all_records.extend(scraper_module.get_records(url, timezone=timezone))
        if delay > 0 and idx < len(dates) - 1:
            time.sleep(delay)
    return all_records


# Re-export names expected by existing scrapers
__all__ = [
    "BASE_MONTH_NAMES",
    "BASE_MONTH_NUMBERS",
    "DEFAULT_HOUR_OFFSET",
    "build_url",
    "get_page_html",
    "to_24h",
    "normalize_timezone",
    "parse_calendar_from_html",
    "iter_date_range",
    "get_records_range",
]
