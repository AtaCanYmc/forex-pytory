# forex-pytory documentation

`forex-pytory` reads the economic calendars published by ForexFactory, CryptoCraft, EnergyExch and MetalsMine, and returns every release in one typed shape. Use it as a Python library, a terminal command, or an MCP server for AI assistants.

## Start here

- [Getting started](getting-started.md): install the package and fetch your first calendar.
- [Data model and time](data-model.md): what each field holds, and how timestamps behave. Read this before you act on a release time.

## Guides

- [Command line](usage/cli.md): every `forex-scraper` flag, with examples for exports, alerts and polling.
- [Python library](usage/library.md): sync and async clients, caching, export, backfill and errors.
- [MCP server](usage/mcp.md): connect Claude Desktop, LangChain or n8n.
- [History and surprise](intelligence.md): ask what was known at a given moment, and measure actual against forecast.

## Reference

- [Sources](scrapers.md): the four calendars, URL building, retries and rate limits.
- [Running a collector](operations.md): scheduled collection, dataset integrity and backups.
- [Contributing](contributing.md): local setup and the checks a pull request must pass.
