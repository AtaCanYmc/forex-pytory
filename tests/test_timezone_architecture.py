from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from forex_pytory.core.scraper._constants import SOURCE_TIMEZONES
from forex_pytory.core.scraper._time import normalize_timezone


def test_source_timezones_registry():
    assert SOURCE_TIMEZONES["forex_factory"] == "America/New_York"
    assert SOURCE_TIMEZONES["crypto_craft"] == "America/New_York"
    assert SOURCE_TIMEZONES["energy_exch"] == "America/New_York"
    assert SOURCE_TIMEZONES["metals_mine"] == "America/New_York"


def test_est_and_edt_to_utc():
    # EST (winter, UTC-5): Jan 15 10:00 -> 15:00 UTC
    est_dt = datetime(2025, 1, 15, 10, 0)
    assert normalize_timezone(est_dt, "UTC", source_tz="America/New_York") == datetime(
        2025, 1, 15, 15, 0, tzinfo=ZoneInfo("UTC")
    )

    # EDT (summer, UTC-4): Jul 15 10:00 -> 14:00 UTC
    edt_dt = datetime(2025, 7, 15, 10, 0)
    assert normalize_timezone(edt_dt, "UTC", source_tz="America/New_York") == datetime(
        2025, 7, 15, 14, 0, tzinfo=ZoneInfo("UTC")
    )


def test_utc_to_europe_istanbul():
    utc_dt = datetime(2025, 1, 15, 12, 0, tzinfo=ZoneInfo("UTC"))
    ist_dt = normalize_timezone(utc_dt, "Europe/Istanbul")
    assert ist_dt.hour == 15
    assert ist_dt.tzinfo == ZoneInfo("Europe/Istanbul")


def test_dst_transition_ambiguous_and_nonexistent_times():
    # Fall-back ambiguous time: 2025-11-02 01:30 America/New_York
    ambig = datetime(2025, 11, 2, 1, 30)
    utc_fold0 = normalize_timezone(ambig, "UTC", source_tz="America/New_York")
    assert utc_fold0.hour == 5

    # Spring-forward nonexistent time: 2025-03-09 02:30 America/New_York
    nonexist = datetime(2025, 3, 9, 2, 30)
    res = normalize_timezone(nonexist, "UTC", source_tz="America/New_York")
    assert res.tzinfo == ZoneInfo("UTC")


def test_midnight_date_boundary_conversion():
    # 2025-01-15 22:00 EST -> 2025-01-16 03:00 UTC
    late_est = datetime(2025, 1, 15, 22, 0)
    utc_dt = normalize_timezone(late_est, "UTC", source_tz="America/New_York")
    assert utc_dt.day == 16
    assert utc_dt.hour == 3


def test_invalid_timezone_and_naive_datetime():
    naive = datetime(2025, 1, 15, 12, 0)
    assert normalize_timezone(naive, None) == naive
    with pytest.raises(ValueError, match="Invalid timezone"):
        normalize_timezone(naive, "Invalid/Timezone")
