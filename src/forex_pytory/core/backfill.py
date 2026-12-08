import contextlib
import sqlite3
import threading
import time
from datetime import date, datetime, timedelta, timezone as dt_timezone
from pathlib import Path
from typing import Callable, Optional

from .export import export_events
from .scraper.common import iter_date_range


def _ensure_backfill_table(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS backfill_jobs (
            job_id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            start_date TEXT NOT NULL,
            end_date TEXT NOT NULL,
            last_completed_date TEXT,
            status TEXT NOT NULL,
            last_error TEXT,
            updated_at TEXT NOT NULL
        )
        """)


def run_backfill(
    scraper_module,
    source: str,
    start_date: date,
    end_date: date,
    db_path: str | Path,
    delay: float = 1.0,
    timezone: Optional[str] = None,
    on_progress: Optional[Callable[[date, int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> dict:
    """Run or resume a checkpointed date-range backfill into SQLite."""
    out_path = Path(db_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    job_id = f"{source}:{start_date.isoformat()}:{end_date.isoformat()}"
    all_dates = list(iter_date_range(start_date, end_date))
    total = len(all_dates)

    with contextlib.closing(sqlite3.connect(out_path)) as conn, conn:
        _ensure_backfill_table(conn)
        row = conn.execute(
            "SELECT last_completed_date, status FROM backfill_jobs WHERE job_id = ?",
            (job_id,),
        ).fetchone()
        if row and row[1] == "completed":
            return {"job_id": job_id, "status": "completed", "processed": 0}
        if row:
            resume_from = (
                date.fromisoformat(row[0]) + timedelta(days=1) if row[0] else start_date
            )
        else:
            resume_from = start_date
            conn.execute(
                """
                INSERT INTO backfill_jobs
                (job_id, source, start_date, end_date, last_completed_date, status, last_error, updated_at)
                VALUES (?, ?, ?, ?, NULL, 'running', NULL, ?)
                """,
                (
                    job_id,
                    source,
                    start_date.isoformat(),
                    end_date.isoformat(),
                    datetime.now(dt_timezone.utc).isoformat(),
                ),
            )

    pending = [d for d in all_dates if d >= resume_from]
    processed = 0
    for idx, dt in enumerate(pending):
        if cancel_event and cancel_event.is_set():
            with contextlib.closing(sqlite3.connect(out_path)) as conn, conn:
                conn.execute(
                    "UPDATE backfill_jobs SET status = 'cancelled', updated_at = ? WHERE job_id = ?",
                    (datetime.now(dt_timezone.utc).isoformat(), job_id),
                )
            return {"job_id": job_id, "status": "cancelled", "processed": processed}

        try:
            url = scraper_module.get_url(
                day=dt.day, month=dt.month, year=dt.year, timeline="day"
            )
            records = scraper_module.get_records(url, timezone=timezone)
            for rec in records:
                if rec.source is None:
                    rec.source = source
            export_events(records, out_path, fmt="sqlite")
        except Exception as exc:
            with contextlib.closing(sqlite3.connect(out_path)) as conn, conn:
                conn.execute(
                    "UPDATE backfill_jobs SET status = 'failed', last_error = ?, updated_at = ? WHERE job_id = ?",
                    (str(exc), datetime.now(dt_timezone.utc).isoformat(), job_id),
                )
            raise

        processed += 1
        with contextlib.closing(sqlite3.connect(out_path)) as conn, conn:
            conn.execute(
                "UPDATE backfill_jobs SET last_completed_date = ?, status = 'running', "
                "last_error = NULL, updated_at = ? WHERE job_id = ?",
                (dt.isoformat(), datetime.now(dt_timezone.utc).isoformat(), job_id),
            )
        if on_progress:
            on_progress(dt, processed, total)
        if delay > 0 and idx < len(pending) - 1:
            time.sleep(delay)

    with contextlib.closing(sqlite3.connect(out_path)) as conn, conn:
        conn.execute(
            "UPDATE backfill_jobs SET status = 'completed', updated_at = ? WHERE job_id = ?",
            (datetime.now(dt_timezone.utc).isoformat(), job_id),
        )
    return {"job_id": job_id, "status": "completed", "processed": processed}
