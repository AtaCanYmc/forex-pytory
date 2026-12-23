# Running a collector

`scripts/generate_web_data.py` collects calendars on a schedule, stores every observation in SQLite, and writes a static JSON dataset. It ships with the repository, not the PyPI package.

## Collect

```bash
python scripts/generate_web_data.py \
  --providers forex \
  --db-path data/history.sqlite \
  --output-dir site/data
```

Pass several providers as a comma-separated list. Use `--demo` to write the example dataset without network access.

A lock file next to the database stops two runs from overlapping. It relies on `fcntl`, so the collector runs on macOS and Linux but not on Windows.

## Dataset files

Each run writes `calendar/events-<generation_id>.json`, then replaces `manifest.json`. Because the manifest is written last, a reader never sees a half-finished dataset.

| Manifest field | Use |
| :--- | :--- |
| `dataset_path` | The data file to read. |
| `dataset_checksum` | SHA-256 of that file. |
| `record_count` | Expected number of records. |
| `collection_outcome` | `SUCCESS`, `PARTIAL_SUCCESS`, `FAILED`, `DISABLED` or `INVALID_CONFIGURATION`. |
| `stale` | `true` when the last run failed and older data is still being served. |
| `last_successful_collection` | When the data was last refreshed. |

## GitHub Actions

`.github/workflows/collect-data.yml` runs hourly, but live collection is off unless you start it by hand with a provider list. Its SQLite cache can be evicted at any time. Run the collector on your own machine if the history matters.

## Back up and restore

The database uses write-ahead logging, so copying the file directly can miss recent writes. Use SQLite's backup command:

```bash
sqlite3 data/history.sqlite ".backup data/history.backup.sqlite"
sqlite3 data/history.backup.sqlite "PRAGMA integrity_check;"
```

To restore, stop the collector, delete `history.sqlite-wal` and `history.sqlite-shm` if they exist, and replace `history.sqlite` with the checked backup.
