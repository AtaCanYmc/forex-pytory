<p align="center">
  <img src="https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/images/banner.png" alt="Forex-Pytory Banner" width="100%"> <!-- x-release-please-version -->
</p>

# forex-pytory

A Python library, CLI, and Model Context Protocol (MCP) server for extracting structured economic calendar events across Forex, Cryptocurrency, Energy, and Precious Metals markets.

[![CI Status](https://img.shields.io/github/actions/workflow/status/AtaCanYmc/forex-pytory/ci.yml?branch=main&style=flat-square)](https://github.com/AtaCanYmc/forex-pytory/actions/workflows/ci.yml)
[![PyPI Version](https://img.shields.io/pypi/v/forex-pytory.svg?style=flat-square)](https://pypi.org/project/forex-pytory/)
[![Documentation](https://img.shields.io/badge/docs-website-10b981?style=flat-square)](https://atacanymc.com.tr/forex-pytory/)
[![Python Version](https://img.shields.io/badge/python-3.11%20|%203.12%20|%203.13-blue?style=flat-square&logo=python)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-green.svg?style=flat-square)](https://github.com/AtaCanYmc/forex-pytory/blob/main/LICENSE)
[![MCP Optional](https://img.shields.io/badge/MCP-Optional-orange?style=flat-square)](https://github.com/AtaCanYmc/forex-pytory/blob/main/docs/usage/mcp.md)
[![Homebrew](https://img.shields.io/badge/Homebrew-Tap-FBB040?style=flat-square&logo=homebrew&logoColor=white)](https://github.com/AtaCanYmc/homebrew-tap)

![forex-pytory CLI Demonstration](https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/docs/images/demos/cli-demo.gif) <!-- x-release-please-version -->

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Supported Markets](#supported-markets)
- [Installation](#installation)
- [Quick Start](#quick-start)
  - [1. Python SDK](#1-python-sdk)
  - [2. Command Line Interface](#2-command-line-interface)
  - [3. Model Context Protocol (MCP) Server](#3-model-context-protocol-mcp-server)
- [CLI Reference](#cli-reference)
- [Data Schema](#data-schema)
- [Development & Testing](#development--testing)
- [Technical FAQ](#technical-faq)
- [Governance & Security](#governance--security)
- [License & Disclaimer](#license--disclaimer)

---

## Overview

`forex-pytory` extracts and normalizes macroeconomic calendar releases from the financial portal network consisting of ForexFactory, CryptoCraft, EnergyExch, and MetalsMine.

Key characteristics:
- **Unified Model Output**: All sources map to a single Pydantic v2 schema (`EconomicEvent`).
- **Cloudflare Handling**: Requests use `cloudscraper` to resolve anti-bot JavaScript challenges.
- **Three Operational Interfaces**: Usable as a standard Python package, a standalone terminal CLI, or an MCP server for AI assistants.

---

## Architecture

The following diagram illustrates data flow from upstream financial portals to consumers:

![Architecture: portals to HTTP engine, parser, validation, then CLI, SDK and MCP](https://raw.githubusercontent.com/AtaCanYmc/forex-pytory/v0.5.0/docs/images/architecture.svg) <!-- x-release-please-version -->

---

## Supported Markets

All target endpoints share identical table structures, parsed through specialized scraper modules:

| Market | Source Portal | Python Module | CLI Flag |
| :--- | :--- | :--- | :--- |
| **Forex** | [ForexFactory](https://www.forexfactory.com/calendar) | `forex_pytory.core.scraper.forex_factory_scraper` | `--source forex` |
| **Crypto** | [CryptoCraft](https://www.cryptocraft.com/calendar) | `forex_pytory.core.scraper.crypto_craft_scraper` | `--source crypto` |
| **Energy** | [EnergyExch](https://www.energyexch.com/calendar) | `forex_pytory.core.scraper.energy_exch_scraper` | `--source energy` |
| **Metals** | [MetalsMine](https://www.metalsmine.com/calendar) | `forex_pytory.core.scraper.metals_mine_scraper` | `--source metals` |

---

## Installation

### Prerequisites

- Python 3.11 or higher (for SDK usage)

### Install via Homebrew (macOS / Linux CLI)

Install the standalone CLI and MCP server tools via the official tap:

```bash
brew tap AtaCanYmc/tap
brew install forex-pytory
```

### Install via pip (Python SDK)

Install the latest release directly from PyPI:

```bash
# Base installation
pip install forex-pytory

# Optional extras
pip install "forex-pytory[parquet]"
pip install "forex-pytory[mcp]"
pip install "forex-pytory[dev]"

# Homebrew (core CLI)
brew install atacanymc/tap/forex-pytory
```

To include development or documentation tooling:

```bash
pip install "forex-pytory[dev,docs]"
```

### Install from Source (Development)

Clone the repository and install in editable mode:

```bash
git clone https://github.com/AtaCanYmc/forex-pytory.git
cd forex-pytory
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,docs]"
```

---

## Quick Start

### 1. Python SDK

Import a scraper module, construct the target URL for a date, and parse the events:

```python
from datetime import datetime
from forex_pytory.core.scraper import forex_factory_scraper

# Build URL for current date
now = datetime.now()
url = forex_factory_scraper.get_url(day=now.day, month=now.month, year=now.year, timeline="day")

# Fetch and validate records
events = forex_factory_scraper.get_records(url)

# Access typed attributes
for event in events[:5]:
    print(f"{event.time} | {event.currency} | {event.event} | Impact: {event.impact}")
```

### 2. Command Line Interface

After installation, the `forex-scraper` binary is available in your shell environment:

```bash
# Output JSON to stdout (default)
forex-scraper --source forex --format json

# Display color-coded table in terminal
forex-scraper --source crypto --format table

# Query a historical or specific target date
forex-scraper --source energy --date 2026-09-15 --format table
```

### 3. Model Context Protocol (MCP) Server

`forex-pytory` ships with a stdio MCP server (`forex-mcp`) enabling LLM assistants such as Claude Desktop or Cursor to query calendar releases.

#### Register with Claude Desktop

Add the following block to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "forex-pytory": {
      "command": "/path/to/forex-pytory/.venv/bin/forex-mcp",
      "args": [],
      "env": {
        "PYTORY_MCP_NAMESPACE": "ffcal"
      }
    }
  }
}
```

The server exposes:
- **Tool** `fetch_economic_events` (or `{PYTORY_MCP_NAMESPACE}_fetch_economic_events`): Powered by `AsyncCalendarClient`, accepting `source` (`forex`, `crypto`, `energy`, `metals`), `date`, `start_date`/`end_date`, `delay`, `timezone`, `currency`, `impact`, and `keyword`.
- **Resource Template** `calendar://{source}/{date}`: Read structured JSON events directly for a market source and date (`YYYY-MM-DD` or `today`).

See [docs/usage/mcp.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/docs/usage/mcp.md) for LangChain and n8n integration templates.

---

## CLI Reference

The `forex-scraper` command accepts the following arguments:

| Flag | Type | Allowed Values | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `--source` | String | `forex`, `crypto`, `energy`, `metals` | `forex` | Target financial calendar to scrape. |
| `--date` | String | Format: `YYYY-MM-DD` | Today | Specific calendar date to query. |
| `--start-date` | String | Format: `YYYY-MM-DD` | `None` | Start date for historical range scraping (requires `--end-date`). |
| `--end-date` | String | Format: `YYYY-MM-DD` | `None` | End date for historical range scraping (requires `--start-date`). |
| `--delay` | Float | `>= 0` | `1.0` | Delay in seconds between consecutive date requests. |
| `--timezone` | String | `UTC`, `local`, IANA name | `None` | Normalize event timestamps into the target timezone. |
| `--currency` | String | Comma-separated codes | `None` | Filter events by currency (e.g. `USD,EUR`). |
| `--impact` | String | `high`, `medium`, `low`, `holiday` | `None` | Filter events by impact level. |
| `--keyword` | String | Comma-separated terms | `None` | Filter events by keyword in event title. |
| `--webhook-url` | String | HTTP/HTTPS URL | `None` | Push filtered events to a webhook endpoint. |
| `--webhook-provider` | String | `generic`, `slack`, `discord`, `telegram` | `generic` | Webhook payload format. |
| `--telegram-chat-id` | String | Chat ID | `None` | Telegram `chat_id` for `telegram` provider. |
| `--output` | String | File path | `None` | Export events to `csv`, `parquet`, or `sqlite`. |
| `--export-format` | String | `csv`, `parquet`, `sqlite` | Inferred | Explicit export format override. |
| `--watch` | Flag | N/A | `False` | Poll continuously and dispatch webhook alerts on diffs. |
| `--interval` | Float | `> 0` | `60.0` | Polling interval in seconds when `--watch` is enabled. |
| `--format` | String | `json`, `table` | `json` | Output formatting engine. |
| `-h`, `--help` | Flag | N/A | N/A | Display flag documentation. |

---

## Data Schema

Every event is validated through the `EconomicEvent` Pydantic model:

```python
class EconomicEvent(BaseModel):
    id: Optional[str]        # Calendar event identifier
    time: Optional[str]      # Release timestamp (e.g. '8:30am', 'All Day')
    currency: Optional[str]  # Currency or asset denomination (e.g. 'USD', 'EUR', 'BTC')
    event: Optional[str]     # Title of macroeconomic release
    forecast: Optional[str]  # Market consensus estimate
    actual: Optional[str]    # Published actual value
    previous: Optional[str]  # Previous release value
    impact: Optional[str]    # Impact tier: 'high', 'medium', 'low', or None
```

---

## Development & Testing

Use the repository `Makefile` to trigger standardized workflows:

```bash
# Install package with all development dependencies
make install-dev

# Run static code analysis and formatting checks
make lint

# Automatically format codebase with Black
make format

# Execute test suite
make test

# Build documentation locally
make docs-serve

# Clean build artifacts and bytecode caches
make clean
```

---

## Technical FAQ

#### How does the scraper handle Cloudflare anti-bot checks?
Requests route through `cloudscraper`, an automated Python wrapper around Python `requests` designed to negotiate Cloudflare anti-bot challenges and JavaScript evaluation hurdles without running a headless browser.

#### Are time zones normalized across scrapers?
The source portals display timestamps according to the session timezone cookie. By default, unauthenticated HTTP requests return timestamps in EST/EDT (New York time). When constructing timestamps for automated trade execution, verify local offsets.

#### How does the MCP server communicate with AI agents?
`forex-mcp` implements the standard Model Context Protocol over `stdio`. The agent sends JSON-RPC requests via stdin and receives validated JSON responses via stdout. Logging is redirected to `stderr` to avoid corrupting protocol streams.

---

## Governance & Security

- **Contributing**: Review [CONTRIBUTING.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/CONTRIBUTING.md) for Conventional Commits standards, branch rules, and verification checklists.
- **Security Policy**: For vulnerability reporting workflows and response SLAs, see [SECURITY.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/SECURITY.md).
- **Roadmap**: Track completed features and future technical milestones in [ROADMAP.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/ROADMAP.md).

---

## License & Disclaimer

- **License**: Apache License 2.0. See [LICENSE](https://github.com/AtaCanYmc/forex-pytory/blob/main/LICENSE) for details.
- **Disclaimer**: The data extracted by this tool is for informational purposes only. See [DISCLAIMER.md](https://github.com/AtaCanYmc/forex-pytory/blob/main/DISCLAIMER.md) for full legal disclosures.
