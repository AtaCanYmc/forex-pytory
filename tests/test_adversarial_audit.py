import contextlib
import socket
import sqlite3
import threading
import urllib.request
from unittest.mock import patch

import pytest

from forex_pytory.core.cache import TTLCache
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper._http import _retry_delay
from forex_pytory.core.webhook import _SafeRedirectHandler, _validate_webhook_url


def test_webhook_ssrf_dns_ipv6_metadata_and_redirect():
    # Cloud metadata & IPv4-mapped IPv6
    for url in (
        "http://169.254.169.254/latest/meta-data/",
        "http://[::ffff:127.0.0.1]/hook",
    ):
        with pytest.raises(ValueError, match="Blocked private"):
            _validate_webhook_url(url)

    # DNS resolution returning loopback
    fake_addr = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))]
    with (
        patch("forex_pytory.core.webhook.socket.getaddrinfo", return_value=fake_addr),
        pytest.raises(ValueError, match="Blocked private/internal resolved IP"),
    ):
        _validate_webhook_url("https://rebind.example.com/hook")

    # Redirect to private IP blocked by _SafeRedirectHandler
    handler = _SafeRedirectHandler(allow_private=False)
    req = urllib.request.Request("https://public.example.com/hook", method="POST")
    with pytest.raises(ValueError, match="Blocked private"):
        handler.redirect_request(req, None, 302, "Found", {}, "https://127.0.0.1/admin")


def test_sqlite_legacy_schema_migration(tmp_path):
    db_path = tmp_path / "legacy.sqlite"
    with contextlib.closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
            CREATE TABLE economic_events (
                id TEXT, time TEXT, currency TEXT, event TEXT,
                forecast TEXT, actual TEXT, previous TEXT, impact TEXT
            )
            """)

    ev = EconomicEvent(
        ID="99",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="NFP",
        Actual="250K",
    )
    export_events([ev], db_path)
    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute("SELECT id, actual FROM economic_events").fetchall()
    assert rows == [("99", "250K")]


def test_ttl_cache_concurrent_threads(tmp_path):
    cache = TTLCache(ttl_seconds=60, cache_dir=tmp_path, max_size=5)
    ev = EconomicEvent(ID="1", Time="06/01/2025 13:30", Currency="USD", Event="CPI")
    errors = []

    def worker(tid: int):
        try:
            for i in range(20):
                key = f"k-{(tid + i) % 10}"
                cache.set(key, [ev])
                cache.get(key)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(t,)) for t in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    assert cache.stats()["size"] <= 5


def test_http_retry_delay_is_bounded():
    assert _retry_delay(0, 0.5, "999999") == 60.0
    assert _retry_delay(20, 1.0, None) == 60.0
