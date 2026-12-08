import contextlib
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .indicators import IndicatorRegistry


class HistoricalQueryEngine:
    """Read-only query API over SQLite economic_events and event_snapshots."""

    def __init__(
        self,
        db_path: str | Path,
        registry: Optional[IndicatorRegistry] = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.registry = registry or IndicatorRegistry()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        return conn

    def get_revisions(
        self, event_key: str, as_of: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Return ordered revision snapshots for event_key, optionally bounded by as_of."""
        query = (
            "SELECT snapshot_id, event_key, fetched_at, time, event, "
            "forecast, actual, previous, impact "
            "FROM event_snapshots WHERE event_key = ?"
        )
        params: List[Any] = [event_key]
        if as_of is not None:
            query += " AND fetched_at <= ?"
            params.append(as_of.isoformat())
        query += " ORDER BY snapshot_id ASC"
        with contextlib.closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_first_release(self, event_key: str) -> Optional[Dict[str, Any]]:
        """Return the earliest observed snapshot for event_key."""
        revs = self.get_revisions(event_key)
        return revs[0] if revs else None

    def query_events(
        self,
        currency: Optional[str] = None,
        impact: Optional[str] = None,
        indicator_id: Optional[str] = None,
        as_of: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """Query latest (or point-in-time as_of) events with optional filters."""
        with contextlib.closing(self._connect()) as conn:
            if as_of is None:
                sql = "SELECT * FROM economic_events WHERE 1=1"
                params: List[Any] = []
                if currency:
                    sql += " AND UPPER(currency) = UPPER(?)"
                    params.append(currency)
                if impact:
                    sql += " AND LOWER(impact) = LOWER(?)"
                    params.append(impact)
                rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
            else:
                sql = """
                    SELECT s.*, e.currency
                    FROM event_snapshots s
                    JOIN economic_events e ON e.event_key = s.event_key
                    WHERE s.snapshot_id IN (
                        SELECT MAX(snapshot_id)
                        FROM event_snapshots
                        WHERE fetched_at <= ?
                        GROUP BY event_key
                    )
                """
                params = [as_of.isoformat()]
                if currency:
                    sql += " AND UPPER(e.currency) = UPPER(?)"
                    params.append(currency)
                if impact:
                    sql += " AND LOWER(s.impact) = LOWER(?)"
                    params.append(impact)
                rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        if indicator_id:
            filtered = []
            for row in rows:
                res = self.registry.resolve(
                    row.get("event") or "", currency=row.get("currency")
                )
                if res.status == "resolved" and res.indicator_id == indicator_id:
                    filtered.append(row)
            return filtered
        return rows
