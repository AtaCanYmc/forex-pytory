import contextlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from .indicators import IndicatorRegistry


def _to_utc_iso(dt: datetime) -> str:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc).isoformat()
    return dt.astimezone(timezone.utc).isoformat()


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
        """Return chronologically ordered snapshots for event_key."""
        query = (
            "SELECT snapshot_id, event_key, fetched_at, source, currency, time, event, "
            "forecast, actual, previous, impact "
            "FROM event_snapshots WHERE event_key = ?"
        )
        params: List[Any] = [event_key]
        if as_of is not None:
            query += " AND fetched_at <= ?"
            params.append(_to_utc_iso(as_of))
        query += " ORDER BY fetched_at ASC, snapshot_id ASC"
        with contextlib.closing(self._connect()) as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_first_observation(self, event_key: str) -> Optional[Dict[str, Any]]:
        """Return the earliest observation known to this system."""
        revs = self.get_revisions(event_key)
        return revs[0] if revs else None

    def get_first_release(self, event_key: str) -> Optional[Dict[str, Any]]:
        """Deprecated alias for get_first_observation()."""
        return self.get_first_observation(event_key)

    def get_original_release(self, event_key: str) -> Optional[Dict[str, Any]]:
        """Return original release if provider-verified; None when provenance is unknown."""
        return None

    def get_event_as_of(
        self, event_key: str, as_of: datetime
    ) -> Optional[Dict[str, Any]]:
        """Return the latest snapshot for event_key observed at or before as_of."""
        revs = self.get_revisions(event_key, as_of=as_of)
        return revs[-1] if revs else None

    def query_events(
        self,
        currency: Optional[str] = None,
        impact: Optional[str] = None,
        indicator_id: Optional[str] = None,
        as_of: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """Query latest (or point-in-time as_of) events without future leakage."""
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
                    WITH ranked AS (
                        SELECT
                            snapshot_id, event_key, fetched_at, source, currency,
                            time, event, forecast, actual, previous, impact,
                            ROW_NUMBER() OVER (
                                PARTITION BY event_key
                                ORDER BY fetched_at DESC, snapshot_id DESC
                            ) AS rn
                        FROM event_snapshots
                        WHERE fetched_at <= ?
                    )
                    SELECT
                        snapshot_id, event_key, fetched_at, source, currency,
                        time, event, forecast, actual, previous, impact
                    FROM ranked
                    WHERE rn = 1
                """
                params = [_to_utc_iso(as_of)]
                if currency:
                    sql += " AND UPPER(currency) = UPPER(?)"
                    params.append(currency)
                if impact:
                    sql += " AND LOWER(impact) = LOWER(?)"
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
