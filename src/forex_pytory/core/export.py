import contextlib
import csv
import hashlib
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

import pandas as pd

from .models import EconomicEvent

_COLUMNS = [
    "ID",
    "Time",
    "Currency",
    "Event",
    "Forecast",
    "Actual",
    "Previous",
    "Impact",
]


def _compute_event_key(row: dict, source: Optional[str] = None) -> str:
    src = source or row.get("Source")
    prefix = f"{src}|" if src else ""
    if row.get("ID"):
        return f"{prefix}{row['ID']}"
    raw = f"{prefix}{row.get('Time', '')}|{row.get('Currency', '')}|{row.get('Event', '')}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def export_events(
    events: List[EconomicEvent],
    path: str | Path,
    fmt: Optional[str] = None,
    table_name: str = "economic_events",
) -> Path:
    """Export EconomicEvent records to CSV, Parquet, or idempotent SQLite."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    target_fmt = (fmt or out_path.suffix.lstrip(".")).strip().lower()
    rows = [{col: getattr(e, col.lower()) for col in _COLUMNS} for e in events]

    if target_fmt == "csv":
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        return out_path

    if target_fmt == "sqlite":
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
            raise ValueError(f"Invalid SQLite table name: {table_name!r}")
        now_iso = datetime.now(timezone.utc).isoformat()
        with contextlib.closing(sqlite3.connect(out_path, timeout=30.0)) as conn, conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    event_key TEXT PRIMARY KEY,
                    id TEXT,
                    time TEXT,
                    currency TEXT,
                    event TEXT,
                    forecast TEXT,
                    actual TEXT,
                    previous TEXT,
                    impact TEXT,
                    updated_at TEXT
                )
                """)  # nosec B608
            existing_cols = {
                r[1]
                for r in conn.execute(
                    f"PRAGMA table_info({table_name})"  # nosec B608
                ).fetchall()
            }
            if "event_key" not in existing_cols:
                conn.execute(
                    f"ALTER TABLE {table_name} ADD COLUMN event_key TEXT"  # nosec B608
                )
                legacy_rows = conn.execute(
                    f"SELECT rowid, id, time, currency, event FROM {table_name}"  # nosec B608
                ).fetchall()
                for rowid, eid, etime, ecurr, eevent in legacy_rows:
                    ek = _compute_event_key(
                        {
                            "ID": eid,
                            "Time": etime,
                            "Currency": ecurr,
                            "Event": eevent,
                        }
                    )
                    conn.execute(
                        f"UPDATE {table_name} SET event_key = ? WHERE rowid = ?",  # nosec B608
                        (ek, rowid),
                    )
                try:
                    conn.execute(
                        f"CREATE UNIQUE INDEX IF NOT EXISTS "  # nosec B608
                        f"idx_{table_name}_event_key ON {table_name}(event_key)"
                    )
                except sqlite3.IntegrityError as exc:
                    raise RuntimeError(
                        f"Cannot migrate {table_name!r}: duplicate legacy events detected."
                    ) from exc
            if "updated_at" not in existing_cols:
                conn.execute(
                    f"ALTER TABLE {table_name} ADD COLUMN updated_at TEXT"  # nosec B608
                )
            conn.execute("""
                CREATE TABLE IF NOT EXISTS event_snapshots (
                    snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_key TEXT NOT NULL,
                    fetched_at TEXT NOT NULL,
                    source TEXT,
                    currency TEXT,
                    time TEXT,
                    event TEXT,
                    forecast TEXT,
                    actual TEXT,
                    previous TEXT,
                    impact TEXT
                )
                """)
            snap_cols = {
                r[1]
                for r in conn.execute("PRAGMA table_info(event_snapshots)").fetchall()
            }
            if "source" not in snap_cols:
                conn.execute("ALTER TABLE event_snapshots ADD COLUMN source TEXT")
            if "currency" not in snap_cols:
                conn.execute("ALTER TABLE event_snapshots ADD COLUMN currency TEXT")
            if "time" not in snap_cols:
                conn.execute("ALTER TABLE event_snapshots ADD COLUMN time TEXT")
            if "event" not in snap_cols:
                conn.execute("ALTER TABLE event_snapshots ADD COLUMN event TEXT")
            for ev_obj, row in zip(events, rows):
                ek = _compute_event_key(row, source=ev_obj.source)
                if ev_obj.fetched_at is not None:
                    f_dt = ev_obj.fetched_at
                    if f_dt.tzinfo is None:
                        f_dt = f_dt.replace(tzinfo=timezone.utc)
                    else:
                        f_dt = f_dt.astimezone(timezone.utc)
                    obs_iso = f_dt.isoformat()
                else:
                    obs_iso = now_iso
                conn.execute(
                    f"""
                    INSERT INTO {table_name}
                    (event_key, id, time, currency, event, forecast, actual, previous, impact, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(event_key) DO UPDATE SET
                        time = excluded.time,
                        currency = excluded.currency,
                        event = excluded.event,
                        forecast = excluded.forecast,
                        actual = excluded.actual,
                        previous = excluded.previous,
                        impact = excluded.impact,
                        updated_at = excluded.updated_at
                    WHERE {table_name}.updated_at IS NULL
                       OR excluded.updated_at >= {table_name}.updated_at
                    """,  # nosec B608
                    (
                        ek,
                        row.get("ID"),
                        row.get("Time"),
                        row.get("Currency"),
                        row.get("Event"),
                        row.get("Forecast"),
                        row.get("Actual"),
                        row.get("Previous"),
                        row.get("Impact"),
                        obs_iso,
                    ),
                )
                last = conn.execute(
                    """
                    SELECT source, currency, time, event, forecast, actual, previous, impact
                    FROM event_snapshots
                    WHERE event_key = ? AND fetched_at <= ?
                    ORDER BY fetched_at DESC, snapshot_id DESC LIMIT 1
                    """,
                    (ek, obs_iso),
                ).fetchone()
                current_vals = (
                    ev_obj.source,
                    row.get("Currency"),
                    row.get("Time"),
                    row.get("Event"),
                    row.get("Forecast"),
                    row.get("Actual"),
                    row.get("Previous"),
                    row.get("Impact"),
                )
                if last != current_vals:
                    conn.execute(
                        """
                        INSERT INTO event_snapshots
                        (event_key, fetched_at, source, currency, time, event, forecast, actual, previous, impact)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (ek, obs_iso, *current_vals),
                    )
        return out_path

    if target_fmt == "parquet":
        df = pd.DataFrame(rows, columns=_COLUMNS)
        try:
            df.to_parquet(out_path, index=False)
        except ImportError as exc:
            raise RuntimeError(
                'Parquet export requires pyarrow. Install with: pip install "forex-pytory[parquet]"'
            ) from exc
        return out_path

    raise ValueError(
        f"Unsupported export format {target_fmt!r}. Expected: csv, parquet, sqlite."
    )
