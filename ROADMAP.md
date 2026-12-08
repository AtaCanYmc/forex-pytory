# Project Roadmap

This roadmap documents completed milestones and upcoming technical priorities for `forex-pytory`.

---

## Current Release: v0.2.0 <!-- x-release-please-version -->

- [x] Multi-source economic calendar extraction (ForexFactory, CryptoCraft, EnergyExch, MetalsMine).
- [x] Standardized Pydantic v2 data model (`EconomicEvent`).
- [x] Cloudflare challenge bypass via `cloudscraper`.
- [x] CLI utility with table and JSON output modes (`forex-scraper`).
- [x] Model Context Protocol (MCP) server implementation (`forex-mcp`).
- [x] MkDocs Material documentation hosted on GitHub Pages.
- [x] Release Please automated release management and CHANGELOG tracking.

---

## Upcoming Milestones

### v0.2.0 (Target: Q1 2027)

- [x] **Custom Timezone Localization**: Add explicit `--timezone` flag and SDK parameter to normalize portal timestamps into local or UTC timezones.
- [x] **Historical Date Range Scraping**: Enable date ranges (e.g. `--start-date` and `--end-date`) with automatic rate-limit throttling across consecutive dates.
- [x] **Async SDK Support**: Provide native `asyncio` client interface for non-blocking calendar querying.

### v0.3.0 (Target: Q2 2027)

- [x] **Filter Presets**: Add filtering capabilities for currency pairs (e.g. `USD`, `EUR`), impact levels (`high`, `medium`), and event keywords.
- [x] **Event Impact Notification Webhook**: Lightweight webhook dispatcher to push scheduled high-impact events to external endpoints (Slack, Discord, Telegram).

### v0.4.0 — MCP Parity & Agent Ecosystem (Target: Q3 2027)

- [ ] **Async MCP Server Upgrade**: Migrate `forex-mcp` to `AsyncCalendarClient` with `timezone`, `start_date`/`end_date`, `currency`, `impact`, and `keyword` parameters.
- [ ] **MCP Resources & Configurable Namespace**: Expose structured `calendar://{source}/{date}` MCP resources and configurable tool/resource prefix (e.g. `PYTORY_MCP_NAMESPACE`).
- [ ] **Agent & Automation Templates**: Ready-to-use configuration recipes for Claude Desktop, LangChain, and n8n workflows.

### v0.5.0 — Premium Data & Reliability (Target: Q4 2027)

- [ ] **TTL Response Caching**: In-memory/disk cache layer to reduce redundant portal requests and improve latency for repeated queries.
- [ ] **Export & Storage Adapters**: Built-in CSV, Parquet, and SQLite export helpers for quantitative backtesting pipelines.
- [ ] **Scheduled Daemon & Diff Alerts**: Background polling mode that detects newly released `Actual` values or revised `Previous` figures and triggers webhook alerts.
