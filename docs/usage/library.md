# Python library

Import a source, build a URL, and read typed events.

![Terminal recording: the command line options](../images/demos/developer-demo.gif)

## Fetch one day

```python
from forex_pytory.core.scraper import forex_factory_scraper

url = forex_factory_scraper.get_url(day=15, month=9, year=2026)
events = forex_factory_scraper.get_records(url)

for event in events:
    print(event.time, event.currency, event.event, event.impact)
```

The other sources are `crypto_craft_scraper`, `energy_exch_scraper` and `metals_mine_scraper`. Each returns a list of [`EconomicEvent`](../data-model.md).

## Fetch a date range

```python
from datetime import date

from forex_pytory.core.scraper import forex_factory_scraper, get_records_range

events = get_records_range(
    forex_factory_scraper,
    start_date=date(2026, 9, 14),
    end_date=date(2026, 9, 16),
    delay=1.0,
)
```

Both dates are included. `delay` is the wait between days, in seconds.

## Filter events

```python
from forex_pytory.core.scraper import filter_events

major = filter_events(events, currencies=["USD", "EUR"], impacts=["high"], keywords=["CPI"])
```

## Use it with asyncio

`AsyncCalendarClient` runs requests in worker threads, so your event loop stays free.

```python
import asyncio

from forex_pytory.core.scraper import AsyncCalendarClient


async def main():
    client = AsyncCalendarClient(max_concurrency=4)
    forex, crypto = await asyncio.gather(
        client.get_records(source="forex", impacts=["high"]),
        client.get_records(source="crypto"),
    )
    print(len(forex), len(crypto))


asyncio.run(main())
```

`client.get_records_range()` takes the same dates and delay as the function above.

## Cache responses

```python
from pathlib import Path

client = AsyncCalendarClient(cache_ttl=300, cache_dir=Path(".cache/forex"))
```

`cache_ttl` is in seconds. Leave out `cache_dir` to cache in memory only.

## Export

The format follows the file name. Parquet needs the `parquet` extra.

```python
from forex_pytory.core.export import export_events

export_events(events, "out/events.csv")
export_events(events, "out/events.parquet")
export_events(events, "out/events.sqlite")
```

SQLite export keeps [a history of revisions](../intelligence.md#store-observations). For pandas:

```python
import pandas as pd

frame = pd.DataFrame([event.model_dump() for event in events])
```

## Backfill a long range

`run_backfill()` saves progress after each day. If it stops, call it again with the same arguments to continue.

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
    on_progress=lambda day, done, total: print(day, f"{done}/{total}"),
)
print(result["status"], result["processed"])
```

Pass a `threading.Event` as `cancel_event` to stop it cleanly between days.

## Send alerts

`poll_and_notify()` checks a calendar on an interval and posts to a webhook when an actual figure appears or a previous figure is revised.

```python
import asyncio
import os

from forex_pytory.core.daemon import poll_and_notify

asyncio.run(
    poll_and_notify(
        source="forex",
        currencies=["USD", "EUR"],
        impacts=["high"],
        webhook_url=os.environ["SLACK_WEBHOOK_URL"],
        webhook_provider="slack",
        interval_seconds=60.0,
    )
)
```

It runs until cancelled, unless you set `max_iterations`.

## Handle errors

| Exception | Raised when |
| :--- | :--- |
| `RuntimeError` | The page could not be fetched after retries, or was blocked. |
| `ValueError` | The page had no calendar, or an argument such as the timezone was invalid. |

```python
try:
    events = forex_factory_scraper.get_records(url)
except RuntimeError as exc:
    print(f"Could not reach the calendar: {exc}")
except ValueError as exc:
    print(f"Could not read the calendar: {exc}")
```

A single row that cannot be parsed is logged and skipped, so the other events still come back.
