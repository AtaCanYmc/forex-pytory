# Getting started

Install the package, fetch a calendar from the terminal, then do the same from Python.

## Requirements

Python 3.11.5 or newer. Homebrew installs its own Python.

## Install

### With pip

```bash
pip install forex-pytory
```

Add an extra when you need it:

| Extra | Adds | Install |
| :--- | :--- | :--- |
| `mcp` | The `forex-mcp` server | `pip install "forex-pytory[mcp]"` |
| `parquet` | Parquet export through `pyarrow` | `pip install "forex-pytory[parquet]"` |

### With Homebrew

The formula installs both commands, including the MCP server.

```bash
brew install atacanymc/tap/forex-pytory
```

### From source

```bash
git clone https://github.com/AtaCanYmc/forex-pytory.git
cd forex-pytory
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,mcp]"
```

## Fetch a calendar in the terminal

```bash
forex-scraper --source forex --timezone UTC --format table
```

This prints today's ForexFactory calendar in UTC. Narrow it with filters:

```bash
forex-scraper --source forex --currency USD,EUR --impact high --format table
```

## Fetch a calendar in Python

```python
from datetime import date

from forex_pytory.core.scraper import filter_events, forex_factory_scraper

today = date.today()
url = forex_factory_scraper.get_url(day=today.day, month=today.month, year=today.year)
events = forex_factory_scraper.get_records(url, timezone="UTC")

for event in filter_events(events, currencies=["USD"], impacts=["high"]):
    print(event.time, event.event, event.actual, event.forecast)
```

## If the request fails

`403 Client Error: Forbidden` means the portal's Cloudflare check rejected the request. It is often temporary: wait a few seconds and run the command again. If it persists, see [Sources](scrapers.md#blocked-requests).

## Next steps

- [Data model and time](data-model.md) explains the fields and how to read timestamps.
- [Command line](usage/cli.md) covers exports, webhooks and polling.
- [Python library](usage/library.md) covers async use, caching and backfills.
