import time
from datetime import date, timedelta
from typing import Iterable, Iterator, List, Optional

from ..models import EconomicEvent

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


def filter_events(
    events: Iterable[EconomicEvent],
    currencies: Optional[Iterable[str]] = None,
    impacts: Optional[Iterable[str]] = None,
    keywords: Optional[Iterable[str]] = None,
) -> List[EconomicEvent]:
    """Filter EconomicEvent records by currency, impact level, and event keywords."""
    curr_set = (
        {c.strip().upper() for c in currencies if c.strip()} if currencies else None
    )
    imp_set = {i.strip().lower() for i in impacts if i.strip()} if impacts else None
    kw_list = [k.strip().lower() for k in keywords if k.strip()] if keywords else None

    filtered: List[EconomicEvent] = []
    for ev in events:
        if curr_set is not None:
            ev_curr = (ev.currency or "").strip().upper()
            if ev_curr not in curr_set:
                continue
        if imp_set is not None:
            ev_imp = (ev.impact or "").strip().lower()
            if ev_imp not in imp_set:
                continue
        if kw_list is not None:
            ev_name = (ev.event or "").lower()
            if not any(kw in ev_name for kw in kw_list):
                continue
        filtered.append(ev)
    return filtered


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
    "filter_events",
]
