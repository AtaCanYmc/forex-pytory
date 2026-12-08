# Python SDK Usage

![forex-pytory Developer CLI Demonstration](../images/demos/developer-demo.gif)

`forex-pytory` can be imported into Python projects, automated trading pipelines, and analytical notebooks.

---

## Basic Scraping Workflow

Every market has a dedicated scraper module under `forex_pytory.core.scraper`:

```python
from datetime import datetime
from forex_pytory.core.scraper import (
    forex_factory_scraper,
    crypto_craft_scraper,
    energy_exch_scraper,
    metals_mine_scraper,
)

# 1. Choose date
now = datetime.now()

# 2. Build target URL
url = forex_factory_scraper.get_url(day=now.day, month=now.month, year=now.year, timeline="day")

# 3. Fetch and parse records (with optional timezone localization)
events = forex_factory_scraper.get_records(url, timezone="UTC")

# 4. Iterate over typed EconomicEvent objects
for event in events:
    print(f"[{event.time}] {event.currency} - {event.event} (Impact: {event.impact})")
```

---

## Historical Date Range Scraping

Use `get_records_range()` to scrape consecutive dates with automatic rate-limit throttling:

```python
from datetime import date
from forex_pytory.core.scraper import forex_factory_scraper, get_records_range

events = get_records_range(
    forex_factory_scraper,
    start_date=date(2026, 9, 14),
    end_date=date(2026, 9, 16),
    delay=1.0,
    timezone="Europe/Istanbul",
)
```

---

## Async SDK (`AsyncCalendarClient`)

Use `AsyncCalendarClient` for non-blocking `asyncio` calendar queries:

```python
import asyncio
from datetime import date
from forex_pytory.core.scraper import AsyncCalendarClient


async def main():
    client = AsyncCalendarClient(max_concurrency=4)
    events = await client.get_records(source="forex", timezone="UTC")
    range_events = await client.get_records_range(
        source="crypto",
        start_date=date(2026, 9, 14),
        end_date=date(2026, 9, 16),
        delay=1.0,
        timezone="local",
    )
    print(f"Today: {len(events)}, Range: {len(range_events)}")


asyncio.run(main())
```

---

## TTL Response Caching

Pass `cache_ttl` (and optional `cache_dir` for disk persistence) to `AsyncCalendarClient` to avoid redundant portal requests:

```python
from pathlib import Path
from forex_pytory.core.scraper import AsyncCalendarClient

client = AsyncCalendarClient(cache_ttl=300, cache_dir=Path(".cache/forex"))
# Inspect cache metrics: client._cache.stats() -> {"hits": ..., "misses": ..., "evictions": ..., "expired": ..., "size": ...}
```

---

## Export & Storage Adapters (CSV, Parquet, SQLite)

Use `export_events()` to persist scraped `EconomicEvent` lists for quantitative backtesting:

```python
from forex_pytory.core.export import export_events

export_events(events, "out/events.csv")
export_events(events, "out/events.parquet")
export_events(events, "out/events.sqlite")
```

---

## Scheduled Daemon & Diff Alerts

Use `poll_and_notify()` to poll for newly released `Actual` values or revised `Previous` figures and dispatch webhook alerts:

```python
import asyncio
from forex_pytory.core.daemon import poll_and_notify

asyncio.run(
    poll_and_notify(
        source="forex",
        currencies=["USD", "EUR"],
        impacts=["high"],
        webhook_url="https://hooks.slack.com/services/T00/B00/XXX",
        webhook_provider="slack",
        interval_seconds=60.0,
    )
)
```

---

## Resumable Backfill Engine

Use `run_backfill()` to ingest historical date ranges into SQLite with automatic checkpointing (`backfill_jobs`), revision snapshots (`event_snapshots`), and cancellation support:

```python
from datetime import date
from forex_pytory.core.backfill import run_backfill
from forex_pytory.core.scraper import forex_factory_scraper

result = run_backfill(
    forex_factory_scraper,
    source="forex",
    start_date=date(2025, 1, 6),
    end_date=date(2025, 1, 10),
    db_path="out/history.sqlite",
    delay=1.0,
    timezone="UTC",
)
```

---

## Economic Value Normalization & Surprise

Use `parse_economic_value()` and `compute_surprise()` for `Decimal`-backed financial value parsing and surprise calculation:

```python
from forex_pytory.core.surprise import compute_surprise, parse_economic_value

val = parse_economic_value("-250K")  # Decimal('-250'), unit='K', status='ok'
surprise = compute_surprise("0.4%", "0.2%", higher_is_better=True)
print(surprise.absolute, surprise.relative, surprise.directional)
```

---

## EconomicEvent Data Model

Each event returned by `get_records()` is an instance of the `EconomicEvent` Pydantic model:

```python
from pydantic import BaseModel, Field
from typing import Optional

class EconomicEvent(BaseModel):
    id: Optional[str] = Field(default=None, alias="ID")
    time: Optional[str] = Field(default=None, alias="Time")
    currency: Optional[str] = Field(default=None, alias="Currency")
    event: Optional[str] = Field(default=None, alias="Event")
    forecast: Optional[str] = Field(default=None, alias="Forecast")
    actual: Optional[str] = Field(default=None, alias="Actual")
    previous: Optional[str] = Field(default=None, alias="Previous")
    impact: Optional[str] = Field(default=None, alias="Impact")
```

### Exporting to Pandas DataFrame

Because `EconomicEvent` is a standard Pydantic model, converting scraped results to a Pandas DataFrame requires a single line:

```python
import pandas as pd

df = pd.DataFrame([e.model_dump(by_alias=True) for e in events])
print(df.head())
```

---

## Error Handling

When scraping remote endpoints, handle network exceptions and parse errors cleanly:

```python
try:
    events = forex_factory_scraper.get_records(url)
except Exception as exc:
    print(f"Failed to scrape calendar: {exc}")
```
