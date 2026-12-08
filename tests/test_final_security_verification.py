import contextlib
import sqlite3
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

import pytest

from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper._http import _retry_delay
from forex_pytory.core.webhook import _SafeRedirectHandler


def test_webhook_blocks_https_to_http_downgrade_redirect():
    handler = _SafeRedirectHandler(allow_private=False)
    req = urllib.request.Request("https://public.example.com/hook", method="POST")
    with pytest.raises(ValueError, match="Blocked insecure redirect"):
        handler.redirect_request(
            req, None, 302, "Found", {}, "http://public.example.com/hook"
        )


def test_sqlite_legacy_backfill_and_duplicate_diagnostic(tmp_path):
    db_path = tmp_path / "legacy_dup.sqlite"
    with contextlib.closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("""
            CREATE TABLE economic_events (
                id TEXT, time TEXT, currency TEXT, event TEXT,
                forecast TEXT, actual TEXT, previous TEXT, impact TEXT
            )
            """)
        conn.execute(
            "INSERT INTO economic_events VALUES ('1', '06/01/2025 13:30', 'USD', 'CPI', '0.3%', 'n/a', '0.2%', 'high')"
        )
        conn.execute(
            "INSERT INTO economic_events VALUES ('1', '06/01/2025 13:30', 'USD', 'CPI', '0.3%', 'n/a', '0.2%', 'high')"
        )

    ev = EconomicEvent(ID="1", Time="06/01/2025 13:30", Currency="USD", Event="CPI")
    with pytest.raises(RuntimeError, match="duplicate legacy events detected"):
        export_events([ev], db_path)


def test_http_retry_after_http_date_and_negative_values():
    assert _retry_delay(0, 0.5, "-5") == 0.0
    assert _retry_delay(0, 0.5, "not-a-date") >= 0.5

    past = format_datetime(datetime.now(timezone.utc) - timedelta(seconds=30))
    assert _retry_delay(0, 0.5, past) == 0.0

    future = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=120))
    assert _retry_delay(0, 0.5, future) == 60.0
