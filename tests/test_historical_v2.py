import contextlib
import sqlite3
import threading
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from forex_pytory.core.backfill import run_backfill
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.surprise import compute_surprise, parse_economic_value


def test_identity_stability_and_revision_history_on_title_and_time_change(tmp_path):
    db_path = tmp_path / "revisions.sqlite"
    ev1 = EconomicEvent(
        ID="400",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI m/m",
        Forecast="0.3%",
        Actual="n/a",
    )
    ev2 = EconomicEvent(
        ID="400",
        Source="forex",
        Time="06/01/2025 14:00",
        Currency="USD",
        Event="Core CPI m/m",
        Forecast="0.3%",
        Actual="0.4%",
    )
    export_events([ev1], db_path)
    export_events([ev1], db_path)  # duplicate observation -> no new snapshot
    export_events([ev2], db_path)

    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT event_key, event, time, actual FROM economic_events"
        ).fetchall()
        snaps = conn.execute(
            "SELECT time, event, actual FROM event_snapshots ORDER BY snapshot_id"
        ).fetchall()

    assert rows == [("forex|400", "Core CPI m/m", "06/01/2025 14:00", "0.4%")]
    assert snaps == [
        ("06/01/2025 13:30", "CPI m/m", "n/a"),
        ("06/01/2025 14:00", "Core CPI m/m", "0.4%"),
    ]


def test_backfill_interruption_recovery_and_cancellation(tmp_path):
    db_path = tmp_path / "backfill.sqlite"
    mock_scraper = MagicMock()
    mock_scraper.get_url.side_effect = (
        lambda day, month, year, timeline: f"https://ex/{year}-{month}-{day}"
    )

    call_count = 0

    def _get_records(url, timezone=None):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise RuntimeError("transient network error")
        return [
            EconomicEvent(
                ID=str(call_count),
                Time="06/01/2025 13:30",
                Currency="USD",
                Event="CPI",
            )
        ]

    mock_scraper.get_records.side_effect = _get_records

    with pytest.raises(RuntimeError, match="transient network error"):
        run_backfill(
            mock_scraper,
            source="forex",
            start_date=date(2025, 1, 6),
            end_date=date(2025, 1, 8),
            db_path=db_path,
            delay=0,
        )

    # Resume from failed day (2025-01-07)
    res = run_backfill(
        mock_scraper,
        source="forex",
        start_date=date(2025, 1, 6),
        end_date=date(2025, 1, 8),
        db_path=db_path,
        delay=0,
    )
    assert res["status"] == "completed"
    assert res["processed"] == 2

    # Cancellation
    cancel = threading.Event()
    cancel.set()
    res_cancel = run_backfill(
        mock_scraper,
        source="forex",
        start_date=date(2025, 1, 10),
        end_date=date(2025, 1, 12),
        db_path=db_path,
        delay=0,
        cancel_event=cancel,
    )
    assert res_cancel["status"] == "cancelled"


def test_decimal_value_normalization_and_surprise():
    assert parse_economic_value("0.3%").value == parse_economic_value(" 0.3% ").value
    v_k = parse_economic_value("-250K")
    assert v_k.value == Decimal("-250")
    assert v_k.unit == "K"
    assert parse_economic_value("$1.5B").unit == "$B"
    assert parse_economic_value("1.2-1.5%").status == "range"
    assert parse_economic_value("Hawkish").status == "qualitative"
    assert parse_economic_value("n/a").status == "missing"

    s1 = compute_surprise("0.4%", "0.2%", higher_is_better=True)
    assert s1.status == "ok"
    assert s1.absolute == Decimal("0.2")
    assert s1.relative == Decimal("1")
    assert s1.directional == "positive"

    s_zero = compute_surprise("0.2%", "0.0%", higher_is_better=False)
    assert s_zero.status == "zero_forecast"
    assert s_zero.directional == "negative"

    assert compute_surprise("250K", "0.2%").status == "unit_mismatch"
