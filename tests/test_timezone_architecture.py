from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from forex_pytory.core.scraper._constants import SOURCE_TIMEZONES
from forex_pytory.core.scraper._time import normalize_timezone
from forex_pytory.core.scraper.common import parse_calendar_from_html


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


def _calendar_html(rows, zone="Europe/Istanbul (GMT +3)"):
    body = "".join(f"""
        <tr class="calendar__row" data-event-id="{i}">
          <td class="calendar__time">{time}</td>
          <td class="calendar__currency">USD</td>
          <td class="calendar__event">{name}</td>
        </tr>""" for i, (time, name) in enumerate(rows))
    footer = f"<div>Calendar Time Zone: {zone}</div>" if zone else ""
    return f"""<html><body><table class="calendar__table"><tbody>
        <tr class="calendar__row calendar__row--new-day">
          <td class="calendar__date"><span class="date">Thu Dec 10</span></td>
        </tr>{body}</tbody></table>{footer}</body></html>"""


def _times(html, timezone):
    url = "https://www.forexfactory.com/calendar?day=Dec10.2026"
    return [e.time for e in parse_calendar_from_html(html, url, timezone=timezone)]


@pytest.mark.parametrize(
    "zone, shown",
    [
        ("Europe/Istanbul (GMT +3)", "4:30pm"),
        ("America/New_York (GMT -5)", "8:30am"),
        ("UTC (GMT +0)", "1:30pm"),
    ],
)
def test_same_release_converts_alike_from_any_portal_zone(zone, shown):
    # US CPI, 10 December 2026: 08:30 in New York, 13:30 UTC.
    html = _calendar_html([(shown, "CPI m/m"), ("", "Core CPI m/m")], zone)
    assert _times(html, "UTC") == ["10/12/2026 13:30"] * 2
    assert _times(html, "America/New_York") == ["10/12/2026 08:30"] * 2


def test_conversion_crosses_midnight_but_all_day_events_keep_their_date():
    html = _calendar_html(
        [
            ("All Day", "Bank Holiday"),
            ("", "Second Holiday"),
            ("1:00am", "PPI y/y"),
            ("All Day", "Meetings"),
        ]
    )
    assert _times(html, "UTC") == [
        "10/12/2026 00:00",
        "10/12/2026 00:00",
        "09/12/2026 22:00",
        "10/12/2026 00:00",
    ]


def test_without_timezone_the_portal_clock_time_is_unchanged():
    assert _times(_calendar_html([("4:30pm", "CPI m/m")]), None) == ["10/12/2026 16:30"]
    assert _times(_calendar_html([("4:30pm", "CPI m/m")], zone=None), None) == [
        "10/12/2026 16:30"
    ]


def test_conversion_fails_loudly_instead_of_guessing():
    with pytest.raises(ValueError, match="does not state its calendar time zone"):
        _times(_calendar_html([("4:30pm", "CPI m/m")], zone=None), "UTC")
    with pytest.raises(ValueError, match="Invalid timezone"):
        _times(_calendar_html([("4:30pm", "CPI m/m")]), "Mars/Olympus_Mons")
