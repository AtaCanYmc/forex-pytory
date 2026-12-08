# forex-pytory Documentation

An open-source economic data infrastructure toolkit for economic calendar collection, historical observations, point-in-time analysis, financial research, and AI integrations.

---

## Sections

- [Getting Started](getting-started.md) — Installation, Python compatibility, extras (`mcp`, `parquet`, `dev`), and quick start.
- [Python SDK](usage/library.md) — Synchronous scrapers, `AsyncCalendarClient`, `TTLCache`, `export_events`, `run_backfill`, and `poll_and_notify`.
- [CLI Reference](usage/cli.md) — Complete `forex-scraper` flags, date ranges, timezones, filters, exports, and watch mode.
- [Economic Intelligence](intelligence.md) — `IndicatorRegistry`, `Decimal` surprise calculations, `HistoricalQueryEngine`, and point-in-time `as_of` semantics.
- [Operations & Collector](operations.md) — Persistent local collector (`generate_web_data.py`), `fcntl.flock`, SQLite WAL backup/restore, and manifest integrity.
- [MCP Integration](usage/mcp.md) — `forex-mcp` server, `calendar://{source}/{date}` resources, and Claude Desktop / LangChain / n8n recipes.
- [Supported Scrapers](scrapers.md) — ForexFactory, CryptoCraft, EnergyExch, MetalsMine, and timezone registry.
- [Contributing](contributing.md) — Development setup, testing, and release process.
