import asyncio
import sqlite3
from unittest.mock import AsyncMock, MagicMock, patch

from forex_pytory.core.cache import TTLCache
from forex_pytory.core.daemon import detect_event_diffs, poll_and_notify
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent


def _sample_events():
    return [
        EconomicEvent(
            ID="1",
            Time="06/01/2025 13:30",
            Currency="USD",
            Event="Core CPI",
            Forecast="0.3%",
            Actual="n/a",
            Previous="0.2%",
            Impact="high",
        )
    ]


def test_ttl_cache_memory_and_disk(tmp_path):
    events = _sample_events()
    cache = TTLCache(ttl_seconds=60, cache_dir=tmp_path)
    assert cache.get("k1") is None

    cache.set("k1", events)
    assert cache.get("k1") == events

    # New instance reads from disk
    cache2 = TTLCache(ttl_seconds=60, cache_dir=tmp_path)
    loaded = cache2.get("k1")
    assert loaded is not None and loaded[0].event == "Core CPI"


def test_export_csv_and_sqlite(tmp_path):
    events = _sample_events()
    csv_path = export_events(events, tmp_path / "events.csv")
    assert csv_path.exists()
    assert "Core CPI" in csv_path.read_text(encoding="utf-8")

    db_path = export_events(events, tmp_path / "events.sqlite")
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT currency, event FROM economic_events").fetchall()
    assert rows == [("USD", "Core CPI")]


def test_detect_event_diffs_and_poll_and_notify():
    before = _sample_events()
    after = [
        EconomicEvent(
            ID="1",
            Time="06/01/2025 13:30",
            Currency="USD",
            Event="Core CPI",
            Forecast="0.3%",
            Actual="0.4%",
            Previous="0.2%",
            Impact="high",
        )
    ]
    diffs = detect_event_diffs(before, after)
    assert len(diffs) == 1
    assert diffs[0].actual == "0.4%"

    mock_client = MagicMock()
    mock_client.get_records = AsyncMock(side_effect=[before, after])

    with (
        patch("forex_pytory.core.daemon.dispatch_webhook") as mock_hook,
        patch("forex_pytory.core.daemon.asyncio.sleep", new=AsyncMock()),
    ):
        found = asyncio.run(
            poll_and_notify(
                source="forex",
                webhook_url="https://hooks.slack.com/services/T/B/X",
                webhook_provider="slack",
                interval_seconds=0.1,
                max_iterations=2,
                client=mock_client,
            )
        )
    assert len(found) == 1
    mock_hook.assert_called_once()
