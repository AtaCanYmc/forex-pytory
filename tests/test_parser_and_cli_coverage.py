import json
import sys
from unittest.mock import patch

import pytest

from forex_pytory.cli.main import main as cli_main
from forex_pytory.core.cache import TTLCache
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper import AsyncCalendarClient
from forex_pytory.core.scraper.common import parse_calendar_from_html

SAMPLE_HTML = """
<html>
<body>
  <table class="calendar__table">
    <tbody>
      <tr class="calendar__row calendar__row--new-day">
        <td class="calendar__date"><span class="date">Mon Jan 6</span></td>
      </tr>
      <tr class="calendar__row" data-event-id="101">
        <td class="calendar__time">1:30pm</td>
        <td class="calendar__currency">USD</td>
        <td class="calendar__impact"><span class="icon--ff-impact-red" title="High Impact Expected"></span></td>
        <td class="calendar__event">Core CPI m/m</td>
        <td class="calendar__actual">0.4%</td>
        <td class="calendar__forecast">0.3%</td>
        <td class="calendar__previous">0.2%</td>
      </tr>
      <tr class="calendar__row" data-event-id="102">
        <td class="calendar__time">2:00pm</td>
        <td class="calendar__currency">EUR</td>
        <td class="calendar__impact"><span class="icon--ff-impact-ora" title="Medium Impact Expected"></span></td>
        <td class="calendar__event">Retail Sales m/m</td>
        <td class="calendar__actual"></td>
        <td class="calendar__forecast">0.1%</td>
        <td class="calendar__previous">-0.2%</td>
      </tr>
    </tbody>
  </table>
  <div>Calendar Time Zone: UTC (GMT +0)</div>
</body>
</html>
"""


def test_parse_calendar_from_html_and_timezone():
    events = parse_calendar_from_html(
        SAMPLE_HTML,
        "https://www.forexfactory.com/calendar?day=Jan6.2025",
        timezone="UTC",
    )
    assert len(events) == 2
    assert events[0].id == "101"
    assert events[0].currency == "USD"
    assert events[0].impact == "high"
    assert events[0].time == "06/01/2025 13:30"
    assert events[1].impact == "medium"

    with pytest.raises(ValueError, match="Calendar table not found"):
        parse_calendar_from_html(
            "<html><body><p>No table</p></body></html>", "https://example.com"
        )


def test_cli_json_table_and_export(tmp_path, capsys):
    sample = [
        EconomicEvent(
            ID="1",
            Time="06/01/2025 13:30",
            Currency="USD",
            Event="Core CPI",
            Impact="high",
            Forecast="0.3%",
            Actual="0.4%",
            Previous="0.2%",
        )
    ]
    out_csv = tmp_path / "out.csv"
    with (
        patch(
            "forex_pytory.cli.main.forex_factory_scraper.get_records",
            return_value=sample,
        ),
        patch.object(
            sys,
            "argv",
            [
                "forex-scraper",
                "--source",
                "forex",
                "--date",
                "2025-01-06",
                "--currency",
                "USD",
                "--impact",
                "high",
                "--output",
                str(out_csv),
                "--format",
                "json",
            ],
        ),
    ):
        cli_main()

    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert len(parsed) == 1
    assert out_csv.exists()

    with (
        patch(
            "forex_pytory.cli.main.forex_factory_scraper.get_records",
            return_value=sample,
        ),
        patch.object(
            sys,
            "argv",
            ["forex-scraper", "--source", "forex", "--format", "table"],
        ),
    ):
        cli_main()
    table_out = capsys.readouterr().out
    assert "Economic Events (Forex)" in table_out
    assert "USD" in table_out


def test_cache_and_export_edge_cases(tmp_path):
    zero_cache = TTLCache(ttl_seconds=0)
    zero_cache.set("k", [])
    assert zero_cache.get("k") is None

    with pytest.raises(ValueError, match="ttl_seconds must be >= 0"):
        TTLCache(ttl_seconds=-1)

    with pytest.raises(ValueError, match="Unsupported export format"):
        export_events([], tmp_path / "out.xml")

    client = AsyncCalendarClient(max_concurrency=1)
    with pytest.raises(ValueError, match="Unknown source"):
        client._resolve_scraper("unknown")
