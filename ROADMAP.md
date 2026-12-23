# Project Roadmap

This roadmap documents completed milestones and upcoming technical priorities for `forex-pytory`.

---

## Current Release: v0.5.1 <!-- x-release-please-version -->

- [x] Multi-source economic calendar extraction (ForexFactory, CryptoCraft, EnergyExch, MetalsMine).
- [x] Standardized Pydantic v2 data model (`EconomicEvent`).
- [x] Cloudflare challenge bypass via `cloudscraper`.
- [x] CLI utility with table and JSON output modes (`forex-scraper`).
- [x] Model Context Protocol (MCP) server implementation (`forex-mcp`).
- [x] Documentation website built from `docs/` and hosted on GitHub Pages.
- [x] Release Please automated release management and CHANGELOG tracking.

---

## Completed Capabilities

- [x] **Custom Timezone Localization**: `--timezone` flag and SDK parameter (`UTC`, `local`, IANA `ZoneInfo`).
- [x] **Historical Date Range Scraping**: `--start-date` and `--end-date` with automatic rate-limit throttling.
- [x] **Async SDK Support**: `AsyncCalendarClient` with bounded concurrency and `TTLCache`.
- [x] **Filter Presets**: `--currency`, `--impact`, and `--keyword` filtering.
- [x] **Event Impact Notification Webhook**: `dispatch_webhook` for `generic`, `slack`, `discord`, and `telegram` with SSRF protections.
- [x] **Async MCP Server Upgrade**: `forex-mcp` migrated to `AsyncCalendarClient` with `calendar://{source}/{date}` resources and `PYTORY_MCP_NAMESPACE`.
- [x] **TTL Response Caching, Export Adapters & Daemon**: `TTLCache`, CSV/Parquet/SQLite (`ON CONFLICT` UPSERT + `event_snapshots`), and `poll_and_notify`.
- [x] **Economic Intelligence Foundation**: `IndicatorRegistry`, `Decimal` surprise math, `HistoricalQueryEngine` (`as_of` point-in-time), and resumable `run_backfill`.

### v0.6.0 — Quantitative & AI Intelligence (Target: Q1 2028)

- [ ] **Surprise Index & Volatility Scoring**: Compute normalized surprise ratios (`(Actual - Forecast) / |Forecast|`) and historical currency-pair volatility impact tags.
- [ ] **HTTP/SSE Remote MCP Transport**: Add Streamable HTTP / SSE transport to `forex-mcp` for cloud-hosted multi-agent deployments alongside `stdio`.
- [ ] **Natural-Language Query Tool**: Expose an MCP tool and CLI flag translating queries like `"high impact USD events this week"` into structured filter presets.

### v0.7.0 — Enterprise & Cloud-Native Distribution (Target: Q2 2028)

- [ ] **Multi-Proxy & Rotating User-Agent Pool**: Pluggable proxy rotation and circuit-breaker backoff for high-volume historical backfills.
- [ ] **Prometheus Metrics & OpenTelemetry**: Optional `/metrics` endpoint and structured traces for daemon polling latency, cache hit rate, and scrape errors.
- [ ] **Docker & Helm Chart**: Official distroless container image and Kubernetes CronJob/Deployment manifests for scheduled calendar ingestion.
