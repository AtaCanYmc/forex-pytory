import sqlite3
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

from forex_pytory.core.cache import TTLCache
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper._http import get_page_html
from forex_pytory.core.webhook import dispatch_webhook


def _ev(eid="1", actual="0.3%"):
    return EconomicEvent(
        ID=eid,
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="Core CPI",
        Forecast="0.3%",
        Actual=actual,
        Previous="0.2%",
        Impact="high",
    )


def test_ttl_cache_lru_stats_invalidate_clear_and_corrupt_disk(tmp_path):
    cache = TTLCache(ttl_seconds=60, cache_dir=tmp_path, max_size=2)
    cache.set("k1", [_ev("1")])
    cache.set("k2", [_ev("2")])
    assert cache.get("k1") is not None
    cache.set("k3", [_ev("3")])  # evicts k2 (LRU)

    stats = cache.stats()
    assert stats["hits"] >= 1
    assert stats["evictions"] == 1
    assert stats["size"] == 2

    cache.invalidate("k1")
    assert cache.get("k1") is None
    cache.clear()
    assert cache.stats()["size"] == 0

    # Corrupted disk file is safely ignored and removed
    corrupt = tmp_path / f"{cache._key_hash('bad')}.json"
    corrupt.write_text("{not-json", encoding="utf-8")
    assert cache.get("bad") is None
    assert not corrupt.exists()


def test_sqlite_idempotent_upsert_and_snapshots(tmp_path):
    db_path = tmp_path / "events.sqlite"
    export_events([_ev("1", actual="n/a")], db_path)
    export_events([_ev("1", actual="n/a")], db_path)
    export_events([_ev("1", actual="0.4%")], db_path)

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT id, actual FROM economic_events").fetchall()
        snaps = conn.execute(
            "SELECT actual FROM event_snapshots ORDER BY snapshot_id"
        ).fetchall()

    assert rows == [("1", "0.4%")]
    assert snaps == [("n/a",), ("0.4%",)]


def test_http_retry_on_503_and_no_retry_on_404():
    resp_503 = MagicMock()
    resp_503.status_code = 503
    resp_503.headers = {"Retry-After": "0"}

    resp_200 = MagicMock()
    resp_200.status_code = 200
    resp_200.text = "<html>ok</html>"

    mock_scraper = MagicMock()
    mock_scraper.get.side_effect = [resp_503, resp_200]

    with (
        patch(
            "forex_pytory.core.scraper._http.cloudscraper.create_scraper",
            return_value=mock_scraper,
        ),
        patch("forex_pytory.core.scraper._http.time.sleep"),
    ):
        assert get_page_html("https://example.com", max_retries=2) == "<html>ok</html>"
    assert mock_scraper.get.call_count == 2

    err_404 = RuntimeError("Not Found")
    err_404.response = MagicMock(status_code=404)  # type: ignore[attr-defined]
    mock_scraper.get.side_effect = err_404
    with (
        patch(
            "forex_pytory.core.scraper._http.cloudscraper.create_scraper",
            return_value=mock_scraper,
        ),
        pytest.raises(RuntimeError),
    ):
        get_page_html("https://example.com", max_retries=2)
    assert mock_scraper.get.call_count == 3  # no extra retries for 404


def test_webhook_ssrf_protection_and_retry():
    for bad_url in (
        "http://localhost:8080/hook",
        "http://127.0.0.1/hook",
        "http://192.168.1.10/hook",
    ):
        with pytest.raises(ValueError, match="Blocked private"):
            dispatch_webhook(bad_url, [_ev()])

    mock_resp = MagicMock()
    mock_resp.status = 200
    mock_resp.__enter__.return_value = mock_resp

    mock_opener = MagicMock()
    mock_opener.open.side_effect = [urllib.error.URLError("temp"), mock_resp]

    with (
        patch(
            "forex_pytory.core.webhook.urllib.request.build_opener",
            return_value=mock_opener,
        ),
        patch(
            "forex_pytory.core.webhook.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("93.184.216.34", 443))],
        ),
        patch("forex_pytory.core.webhook.time.sleep"),
    ):
        status = dispatch_webhook(
            "https://hooks.slack.com/services/T/B/X",
            [_ev()],
            provider="slack",
            max_retries=1,
        )
    assert status == 200
    assert mock_opener.open.call_count == 2
