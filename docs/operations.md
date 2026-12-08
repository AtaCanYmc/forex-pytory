# Data Collection & Operations

## Local Persistent Collector

Use `scripts/generate_web_data.py` with `--db-path` for durable local SQLite persistence and static JSON dataset generation:

```bash
python scripts/generate_web_data.py \
  --providers forex \
  --db-path data/history.sqlite \
  --output-dir site/data
```

- **Advisory Locking**: Uses `fcntl.flock` on `<db_path>.lock` (POSIX: macOS, Linux, Raspberry Pi) covering the entire collection, SQLite persistence, dataset write, manifest write, and retention cleanup lifecycle.
- **Manifest Commit Point**: `site/data/manifest.json` is written atomically after `site/data/calendar/events-<generation_id>.json` and includes `dataset_checksum` (SHA-256), `collection_outcome` (`SUCCESS`, `PARTIAL_SUCCESS`, `FAILED`, `DISABLED`, `INVALID_CONFIGURATION`), and `last_successful_collection`.
- **GitHub Actions Limitation**: `actions/cache@v4` in `.github/workflows/collect-data.yml` is **best-effort only** (evictable, not durable storage), and live provider collection is disabled by default (`PYTORY_ENABLED_PROVIDERS=""`).

---

## SQLite WAL Backup & Restore

Use SQLite's online backup API to safely back up a WAL-mode database:

```bash
sqlite3 data/history.sqlite ".backup data/history.backup.sqlite"
sqlite3 data/history.backup.sqlite "PRAGMA integrity_check;"
```

To restore, stop the collector and replace `data/history.sqlite` with the verified backup.
