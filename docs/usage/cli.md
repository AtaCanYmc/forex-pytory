# Command line

`forex-scraper` fetches one calendar, filters it, and prints, exports or forwards the result.

```bash
forex-scraper --source forex --currency USD,EUR --impact high --format table
```

![Terminal recording: filtering events and exporting them to SQLite, on example data](../images/demos/cli-demo.gif)

## Options

### Choose what to fetch

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--source` | `forex` | `forex`, `crypto`, `energy` or `metals`. |
| `--date` | Today | One day, as `YYYY-MM-DD`. |
| `--start-date`, `--end-date` | None | An inclusive range. Use both together, without `--date`. |
| `--delay` | `1.0` | Seconds to wait between days in a range. |
| `--timezone` | None | `UTC`, `local` or an IANA name. Without it, times depend on your connection. See [how timestamps behave](../data-model.md#how-timestamps-behave). |

### Filter

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--currency` | None | Comma-separated codes, such as `USD,EUR`. |
| `--impact` | None | Comma-separated levels: `high`, `medium`, `low`. |
| `--keyword` | None | Comma-separated words to find in the event name. |

An event must pass every filter you set. Within one filter, any value may match.

### Output

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--format` | `json` | `json` or `table`, printed to the terminal. |
| `--output` | None | Also write a `.csv`, `.parquet` or `.sqlite` file. |
| `--export-format` | From the file name | `csv`, `parquet` or `sqlite`. |

### Send alerts

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--webhook-url` | None | Where to send the filtered events. |
| `--webhook-provider` | `generic` | `generic`, `slack`, `discord` or `telegram`. |
| `--telegram-chat-id` | None | Chat to post to, for `telegram`. |
| `--watch` | Off | Keep polling, and alert only when a figure changes. |
| `--interval` | `60.0` | Seconds between polls with `--watch`. |

## Examples

### Pipe JSON into jq

```bash
forex-scraper --source crypto | jq '.[] | select(.Impact == "high") | .Event'
```

### Save a date range to SQLite

```bash
forex-scraper --start-date 2026-09-14 --end-date 2026-09-16 --delay 1.5 --output out/forex.sqlite
```

Running it again updates changed figures and does not duplicate events. Parquet needs the `parquet` extra.

### Alert Slack when a figure is published

```bash
forex-scraper --currency USD --impact high --watch --interval 60 \
  --webhook-provider slack --webhook-url "$SLACK_WEBHOOK_URL"
```

The first poll sets a baseline. Later polls send an alert when an actual figure appears or a previous figure is revised. `--watch` does not use `--output`, and it stops if a fetch fails, so run it under a process manager.

Webhook addresses that resolve to private or loopback networks are refused.

## Exit codes

`0` means success, including when no events match. `1` means a failed fetch, a failed webhook or an invalid date. `2` means an unknown flag or value.
