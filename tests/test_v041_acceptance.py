import contextlib
import importlib.util
import sqlite3
from datetime import date
from pathlib import Path
from unittest.mock import patch

from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent

_SPEC = importlib.util.spec_from_file_location(
    "generate_web_data",
    Path(__file__).resolve().parent.parent / "scripts" / "generate_web_data.py",
)
assert _SPEC and _SPEC.loader
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)
generate_dataset = _MOD.generate_dataset


def test_wal_safe_sqlite_backup_and_restore(tmp_path):
    src_db = tmp_path / "history.sqlite"
    bak_db = tmp_path / "history.backup.sqlite"

    ev = EconomicEvent(
        ID="500",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI m/m",
        Actual="0.4%",
    )
    export_events([ev], src_db)

    with (
        contextlib.closing(sqlite3.connect(src_db)) as src_conn,
        contextlib.closing(sqlite3.connect(bak_db)) as dst_conn,
    ):
        src_conn.backup(dst_conn)

    with contextlib.closing(sqlite3.connect(bak_db)) as conn:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        rows = conn.execute("SELECT event_key, actual FROM economic_events").fetchall()

    assert integrity == "ok"
    assert rows == [("forex|500", "0.4%")]


def test_empty_calendar_is_success_not_failed(tmp_path):
    empty_scraper = type(
        "EMPTY",
        (),
        {
            "get_url": staticmethod(lambda **kw: "https://ex"),
            "get_records": staticmethod(lambda url, timezone=None: []),
        },
    )()
    with patch.object(_MOD, "_SCRAPERS", {"forex": empty_scraper}):
        manifest = generate_dataset(
            tmp_path, providers=["forex"], target_date=date(2025, 1, 5)
        )
    assert manifest["collection_outcome"] == "SUCCESS"
    assert manifest["record_count"] == 0
    assert manifest["stale"] is False
