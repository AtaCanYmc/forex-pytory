import csv
import re
import sqlite3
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


def export_events(
    events: List[EconomicEvent],
    path: str | Path,
    fmt: Optional[str] = None,
    table_name: str = "economic_events",
) -> Path:
    """Export EconomicEvent records to CSV, Parquet, or SQLite."""
    out_path = Path(path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    target_fmt = (fmt or out_path.suffix.lstrip(".")).strip().lower()
    rows = [e.model_dump(by_alias=True) for e in events]

    if target_fmt == "csv":
        with out_path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=_COLUMNS)
            writer.writeheader()
            writer.writerows(rows)
        return out_path

    if target_fmt == "sqlite":
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", table_name):
            raise ValueError(f"Invalid SQLite table name: {table_name!r}")
        with sqlite3.connect(out_path) as conn:
            conn.execute(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id TEXT,
                    time TEXT,
                    currency TEXT,
                    event TEXT,
                    forecast TEXT,
                    actual TEXT,
                    previous TEXT,
                    impact TEXT
                )
                """)  # nosec B608
            conn.executemany(
                f"""
                INSERT INTO {table_name}
                (id, time, currency, event, forecast, actual, previous, impact)
                VALUES (:ID, :Time, :Currency, :Event, :Forecast, :Actual, :Previous, :Impact)
                """,  # nosec B608
                rows,
            )
        return out_path

    if target_fmt == "parquet":
        df = pd.DataFrame(rows, columns=_COLUMNS)
        df.to_parquet(out_path, index=False)
        return out_path

    raise ValueError(
        f"Unsupported export format {target_fmt!r}. Expected: csv, parquet, sqlite."
    )
