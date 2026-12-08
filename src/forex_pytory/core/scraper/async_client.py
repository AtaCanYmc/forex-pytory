import asyncio
from datetime import date
from pathlib import Path
from typing import List, Optional

from ..cache import TTLCache
from ..models import EconomicEvent
from . import (
    crypto_craft_scraper,
    energy_exch_scraper,
    forex_factory_scraper,
    metals_mine_scraper,
)
from .common import filter_events, iter_date_range

_SCRAPERS = {
    "forex": forex_factory_scraper,
    "crypto": crypto_craft_scraper,
    "energy": energy_exch_scraper,
    "metals": metals_mine_scraper,
}


class AsyncCalendarClient:
    """Native asyncio client for non-blocking economic calendar queries."""

    def __init__(
        self,
        max_concurrency: int = 4,
        cache_ttl: Optional[int] = None,
        cache_dir: Optional[Path] = None,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be >= 1.")
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._cache = (
            TTLCache(ttl_seconds=cache_ttl, cache_dir=cache_dir)
            if cache_ttl is not None
            else None
        )

    @staticmethod
    def _resolve_scraper(source: str):
        scraper = _SCRAPERS.get(source.lower())
        if scraper is None:
            valid = ", ".join(sorted(_SCRAPERS))
            raise ValueError(f"Unknown source {source!r}. Expected one of: {valid}.")
        return scraper

    async def get_records(
        self,
        source: str = "forex",
        target_date: Optional[date] = None,
        timezone: Optional[str] = None,
        currencies: Optional[List[str]] = None,
        impacts: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None,
    ) -> List[EconomicEvent]:
        """Fetch and parse economic events for a single date without blocking."""
        scraper = self._resolve_scraper(source)
        dt = target_date or date.today()
        url = scraper.get_url(day=dt.day, month=dt.month, year=dt.year, timeline="day")
        cache_key = f"{url}|{timezone or ''}"
        records = self._cache.get(cache_key) if self._cache else None
        if records is None:
            async with self._semaphore:
                fetched: List[EconomicEvent] = await asyncio.to_thread(
                    scraper.get_records, url, timezone=timezone
                )
            if self._cache:
                self._cache.set(cache_key, fetched)
            records = fetched
        return filter_events(
            records, currencies=currencies, impacts=impacts, keywords=keywords
        )

    async def get_records_range(
        self,
        source: str,
        start_date: date,
        end_date: date,
        delay: float = 1.0,
        timezone: Optional[str] = None,
        currencies: Optional[List[str]] = None,
        impacts: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None,
    ) -> List[EconomicEvent]:
        """Fetch consecutive dates with automatic rate-limit throttling."""
        if delay < 0:
            raise ValueError("delay must be >= 0.")

        dates = list(iter_date_range(start_date, end_date))
        results: List[EconomicEvent] = []
        for idx, dt in enumerate(dates):
            day_records = await self.get_records(
                source=source,
                target_date=dt,
                timezone=timezone,
                currencies=currencies,
                impacts=impacts,
                keywords=keywords,
            )
            results.extend(day_records)
            if delay > 0 and idx < len(dates) - 1:
                await asyncio.sleep(delay)
        return results
