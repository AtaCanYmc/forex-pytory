# Sources

The four calendars share one page structure, so they share one parser and return the same [data model](data-model.md).

| Source | Portal | Covers | Module in `forex_pytory.core.scraper` |
| :--- | :--- | :--- | :--- |
| `forex` | [ForexFactory](https://www.forexfactory.com/calendar) | Major economies and currencies | `forex_factory_scraper` |
| `crypto` | [CryptoCraft](https://www.cryptocraft.com/calendar) | Crypto assets | `crypto_craft_scraper` |
| `energy` | [EnergyExch](https://www.energyexch.com/calendar) | Oil, gas and power | `energy_exch_scraper` |
| `metals` | [MetalsMine](https://www.metalsmine.com/calendar) | Gold, silver and industrial metals | `metals_mine_scraper` |

## Build a URL

Every module has `get_url()` and `get_records()`:

```python
from forex_pytory.core.scraper import forex_factory_scraper

url = forex_factory_scraper.get_url(day=15, month=9, year=2026, timeline="day")
events = forex_factory_scraper.get_records(url)
```

`timeline` also builds `week` and `month` URLs, but the parser reads a single start date per page. To cover several days, use [`get_records_range()`](usage/library.md#fetch-a-date-range), which requests one day at a time.

## Retries

A request is retried up to three times on network errors and on HTTP 429, 500, 502, 503 and 504. The wait grows with each attempt and follows `Retry-After`, up to 60 seconds. Other 4xx responses fail at once.

## Blocked requests

Requests go through `cloudscraper`, which handles some Cloudflare checks but not all. A `403 Forbidden` is not retried. When you see one:

- Wait and try again. Blocks are often brief.
- Lower your request rate: raise `--delay`, or [cache responses](usage/library.md#cache-responses).
- Expect more blocks from cloud and CI addresses than from a home connection.

## Use the portals responsibly

This project is not affiliated with the portals. Read their terms before you collect or republish data, keep request rates low, and see the [disclaimer](https://github.com/AtaCanYmc/forex-pytory/blob/main/DISCLAIMER.md).

## When a portal changes its markup

Override the CSS classes with environment variables while you wait for a fix: `PYTORY_TIME_CLASS`, `PYTORY_CURRENCY_CLASS`, `PYTORY_EVENT_CLASS`, `PYTORY_IMPACT_CLASS`, `PYTORY_FORECAST_CLASS`, `PYTORY_ACTUAL_CLASS`, `PYTORY_PREVIOUS_CLASS` and `PYTORY_ROW_ID_ATTR`.
