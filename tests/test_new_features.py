import asyncio
import sys
from datetime import date, datetime
from unittest.mock import MagicMock, patch

import pytest

from forex_pytory.cli.main import main as cli_main
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper import (
    AsyncCalendarClient,
    get_records_range,
    iter_date_range,
    normalize_timezone,
)


def test_normalize_timezone_none_returns_unchanged():
    dt = datetime(2025, 1, 6, 14, 30)
    assert normalize_timezone(dt, None) == dt


def test_normalize_timezone_utc_and_iana():
    dt = datetime(2025, 1, 6, 12, 0)
    utc_dt = normalize_timezone(dt, "UTC")
    assert utc_dt.hour == 12
    assert utc_dt.tzinfo is not None

    ist_dt = normalize_timezone(dt, "Europe/Istanbul")
    assert ist_dt.hour == 15
    assert ist_dt.minute == 0


def test_normalize_timezone_local():
    dt = datetime(2025, 1, 6, 12, 0)
    local_dt = normalize_timezone(dt, "local")
    assert local_dt.tzinfo is not None


def test_normalize_timezone_invalid_raises():
    dt = datetime(2025, 1, 6, 12, 0)
    with pytest.raises(ValueError, match="Invalid timezone"):
        normalize_timezone(dt, "Mars/Olympus_Mons")


def test_iter_date_range_and_invalid_order():
    days = list(iter_date_range(date(2025, 1, 6), date(2025, 1, 8)))
    assert days == [date(2025, 1, 6), date(2025, 1, 7), date(2025, 1, 8)]

    with pytest.raises(ValueError):
        list(iter_date_range(date(2025, 1, 8), date(2025, 1, 6)))


def test_get_records_range_throttling():
    mock_scraper = MagicMock()
    mock_scraper.get_url.side_effect = lambda day, month, year, timeline: (
        f"https://example.com/{year}-{month}-{day}"
    )
    mock_scraper.get_records.return_value = [
        EconomicEvent(ID="1", Time="06/01/2025 12:00", Currency="USD", Event="CPI")
    ]

    with patch("forex_pytory.core.scraper.common.time.sleep") as mock_sleep:
        records = get_records_range(
            mock_scraper,
            start_date=date(2025, 1, 6),
            end_date=date(2025, 1, 8),
            delay=0.5,
            timezone="UTC",
        )

    assert len(records) == 3
    assert mock_scraper.get_records.call_count == 3
    # 3 dates -> 2 sleeps between requests
    assert mock_sleep.call_count == 2
    mock_sleep.assert_called_with(0.5)


def test_async_calendar_client_single_and_range():
    client = AsyncCalendarClient(max_concurrency=2)
    sample_event = EconomicEvent(
        ID="42", Time="06/01/2025 15:00", Currency="EUR", Event="PMI"
    )

    async def _run():
        with (
            patch(
                "forex_pytory.core.scraper.forex_factory_scraper.get_records",
                return_value=[sample_event],
            ) as mock_get,
            patch(
                "forex_pytory.core.scraper.async_client.asyncio.sleep"
            ) as mock_sleep,
        ):
            single = await client.get_records(
                source="forex", target_date=date(2025, 1, 6), timezone="UTC"
            )
            ranged = await client.get_records_range(
                source="forex",
                start_date=date(2025, 1, 6),
                end_date=date(2025, 1, 7),
                delay=0.25,
                timezone="Europe/Istanbul",
            )
            return single, ranged, mock_get.call_count, mock_sleep.call_count

    single, ranged, get_calls, sleep_calls = asyncio.run(_run())
    assert len(single) == 1
    assert len(ranged) == 2
    assert get_calls == 3
    assert sleep_calls == 1


def test_cli_mutually_exclusive_date_and_range(capsys):
    with patch.object(
        sys,
        "argv",
        [
            "forex-scraper",
            "--date",
            "2025-01-06",
            "--start-date",
            "2025-01-06",
            "--end-date",
            "2025-01-07",
        ],
    ):
        with pytest.raises(SystemExit) as exc:
            cli_main()
        assert exc.value.code == 1
    captured = capsys.readouterr()
    assert "cannot be combined" in captured.err
