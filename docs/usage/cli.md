# Command Line Interface (CLI)

The `forex-scraper` utility provides terminal access to all supported economic calendars.

---

## Command Syntax

```bash
forex-scraper [--source SOURCE] [--date DATE | --start-date START --end-date END] [--delay SECONDS] [--timezone TZ] [--format FORMAT]
```

---

## Options & Arguments

| Flag | Type | Allowed Values | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `--source` | String | `forex`, `crypto`, `energy`, `metals` | `forex` | Financial market calendar to query. |
| `--date` | String | `YYYY-MM-DD` | Today | Specific calendar date to query. |
| `--start-date` | String | `YYYY-MM-DD` | `None` | Start date for historical range scraping (requires `--end-date`). |
| `--end-date` | String | `YYYY-MM-DD` | `None` | End date for historical range scraping (requires `--start-date`). |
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
| `--format` | String | `json`, `table` | `json` | Output formatting style. |
| `-h`, `--help` | Flag | N/A | N/A | Print command line help and options. |

---

## Usage Examples

### 1. Color-Coded Table View

Render high, medium, and low impact events with distinct terminal colors powered by `Rich`:

```bash
forex-scraper --source forex --format table
```

### 2. JSON Output for Pipelines

Output raw JSON to standard output, suitable for redirection or piping into `jq`:

```bash
forex-scraper --source crypto --format json | jq '.[] | select(.impact == "high")'
```

### 3. Historical Date & Range Scraping

Fetch calendar data for a specific historical date or a date range with rate-limit throttling:

```bash
forex-scraper --source energy --date 2026-09-15 --format table
forex-scraper --source forex --start-date 2026-09-14 --end-date 2026-09-16 --delay 1.5 --timezone UTC --format table
```

### 4. Timezone Localization

Normalize timestamps into `UTC`, `local`, or any IANA timezone:

```bash
forex-scraper --source forex --timezone America/New_York --format table
```
