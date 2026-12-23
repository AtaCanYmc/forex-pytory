<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/images/banner.png" alt="forex-pytory" width="100%"> <!-- x-release-please-version -->
</p>

# forex-pytory

Economic calendar data for Python, the terminal and AI assistants. `forex-pytory` reads ForexFactory, CryptoCraft, EnergyExch and MetalsMine, returns every release in one typed shape, and can record how figures change over time.

[![CI](https://img.shields.io/github/actions/workflow/status/AtaCanYmc/forex-pytory/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/AtaCanYmc/forex-pytory/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/forex-pytory.svg?style=flat-square)](https://pypi.org/project/forex-pytory/)
[![Python](https://img.shields.io/badge/python-3.11%20|%203.12%20|%203.13-blue?style=flat-square)](https://pypi.org/project/forex-pytory/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue?style=flat-square)](https://github.com/AtaCanYmc/forex-pytory/blob/main/LICENSE)

[Website](https://atacanymc.com.tr/forex-pytory/) | [Documentation](https://atacanymc.com.tr/forex-pytory/docs/) | [Changelog](https://github.com/AtaCanYmc/forex-pytory/blob/main/CHANGELOG.md) | [Roadmap](https://github.com/AtaCanYmc/forex-pytory/blob/main/ROADMAP.md)

![Terminal recording: filtering events and exporting them to SQLite, on example data](https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/docs/images/demos/cli-demo.gif) <!-- x-release-please-version -->

## What it does

- **Reads four calendars through one interface.** Forex, crypto, energy and metals releases share a single Pydantic model.
- **Keeps revisions.** SQLite export stores a snapshot whenever a figure changes, so you can query what you knew at a given moment.
- **Measures surprise exactly.** Actual against forecast uses `Decimal`, with z-scores and percentiles over past releases.
- **Sends alerts.** Poll a calendar and notify Slack, Discord, Telegram or any webhook when a figure is published.
- **Exports** to CSV, Parquet and SQLite, with backfills that resume where they stopped.
- **Connects to AI assistants** through an optional MCP server.

## Install

Requires Python 3.11.5 or newer.

```bash
pip install forex-pytory
```

Add `"forex-pytory[mcp]"` for the MCP server or `"forex-pytory[parquet]"` for Parquet export. Homebrew installs the command line tool and the MCP server together:

```bash
brew install atacanymc/tap/forex-pytory
```

## Quick start

### Terminal

```bash
# Today's high-impact USD and EUR releases
forex-scraper --source forex --currency USD,EUR --impact high --format table

# Save a date range to SQLite
forex-scraper --start-date 2026-09-14 --end-date 2026-09-16 --output events.sqlite
```

[All command line options](https://atacanymc.com.tr/forex-pytory/docs/usage/cli.html)

### Python

```python
from datetime import date

from forex_pytory.core.scraper import filter_events, forex_factory_scraper

today = date.today()
url = forex_factory_scraper.get_url(day=today.day, month=today.month, year=today.year)
events = forex_factory_scraper.get_records(url)

for event in filter_events(events, currencies=["USD"], impacts=["high"]):
    print(event.time, event.event, event.actual, event.forecast)
```

[Async client, caching, export and backfill](https://atacanymc.com.tr/forex-pytory/docs/usage/library.html)

### Claude Desktop and other MCP clients

With [uv](https://docs.astral.sh/uv/) installed, add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "forex-pytory": {
      "command": "uvx",
      "args": ["--python", "3.12", "--from", "forex-pytory[mcp]", "forex-mcp"]
    }
  }
}
```

[MCP parameters, LangChain and n8n](https://atacanymc.com.tr/forex-pytory/docs/usage/mcp.html)

## Sources

| `--source` | Portal | Covers |
| :--- | :--- | :--- |
| `forex` | [ForexFactory](https://www.forexfactory.com/calendar) | Major economies and currencies |
| `crypto` | [CryptoCraft](https://www.cryptocraft.com/calendar) | Crypto assets |
| `energy` | [EnergyExch](https://www.energyexch.com/calendar) | Oil, gas and power |
| `metals` | [MetalsMine](https://www.metalsmine.com/calendar) | Gold, silver and industrial metals |

## How it works

![Architecture: portals to HTTP engine, parser and validation, then the CLI, Python library and MCP server](https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/docs/images/architecture.svg) <!-- x-release-please-version -->

## Before you rely on it

- **Check release times.** Portals show times in the visitor's timezone, and `--timezone` assumes they are UTC. Compare one known release first. See [how timestamps behave](https://atacanymc.com.tr/forex-pytory/docs/data-model.html#how-timestamps-behave).
- **Expect some blocked requests.** Cloudflare can answer with `403`, more often from cloud servers. See [blocked requests](https://atacanymc.com.tr/forex-pytory/docs/scrapers.html#blocked-requests).
- **History starts when you start collecting.** Point-in-time queries use the time you observed a figure, not the time it was released.
- **This is not financial advice.** The project is not affiliated with the portals. Read their terms and the [disclaimer](https://github.com/AtaCanYmc/forex-pytory/blob/main/DISCLAIMER.md).

## Contributing

```bash
git clone https://github.com/AtaCanYmc/forex-pytory.git
cd forex-pytory
uv sync --all-extras
source .venv/bin/activate
make check
```

Read [CONTRIBUTING.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/CONTRIBUTING.md) before you open a pull request. Report vulnerabilities privately, as described in [SECURITY.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/SECURITY.md).

## License

[Apache License 2.0](https://github.com/AtaCanYmc/forex-pytory/blob/main/LICENSE)
