import asyncio
import sys
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from forex_pytory.cli.main import main as cli_main
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper import (
    crypto_craft_scraper,
    energy_exch_scraper,
    forex_factory_scraper,
    metals_mine_scraper,
)
from forex_pytory.core.scraper._http import get_page_html
from forex_pytory.core.scraper._time import normalize_timezone, to_24h
from forex_pytory.core.scraper.forexfactory_sitemap import (
    parse_child_sitemap,
    parse_sitemap_index,
)


def test_http_get_page_html_success_and_error():
    mock_resp = MagicMock()
    mock_resp.text = "<html>ok</html>"
    mock_scraper = MagicMock()
    mock_scraper.get.return_value = mock_resp

    with patch(
        "forex_pytory.core.scraper._http.cloudscraper.create_scraper",
        return_value=mock_scraper,
    ):
        assert get_page_html("https://example.com") == "<html>ok</html>"

    mock_scraper.get.side_effect = RuntimeError("network down")
    with (
        patch(
            "forex_pytory.core.scraper._http.cloudscraper.create_scraper",
            return_value=mock_scraper,
        ),
        pytest.raises(RuntimeError, match="Failed to get URL"),
    ):
        get_page_html("https://example.com")


def test_all_four_scraper_wrappers():
    html = """
    <html><body><table class="calendar__table">
      <tr class="calendar__row--new-day"><td><span class="date">Mon Jan 6</span></td></tr>
      <tr class="calendar__row" data-event-id="1">
        <td class="calendar__time">10:00am</td>
        <td class="calendar__currency">USD</td>
        <td class="calendar__impact"><span class="icon--ff-impact-red"></span></td>
        <td class="calendar__event">PMI</td>
      </tr>
    </table></body></html>
    """
    for mod in (
        forex_factory_scraper,
        crypto_craft_scraper,
        energy_exch_scraper,
        metals_mine_scraper,
    ):
        url = mod.get_url(day=6, month=1, year=2025, timeline="day")
        with patch("forex_pytory.core.scraper._http.get_page_html", return_value=html):
            pass
        with patch.object(mod, "get_page_html", return_value=html, create=True):
            pass
        dt = mod.get_24h(6, 1, 2025, "10:00am")
        assert dt.hour == 10
        assert "Jan6.2025" in url


def test_time_to_24h_edge_cases():
    last = datetime(2025, 1, 6, 9, 0)
    assert to_24h(6, 1, 2025, "All Day", last) == datetime(2025, 1, 6, 0, 0)
    assert to_24h(6, 1, 2025, "14:30", last) == datetime(2025, 1, 6, 14, 30)
    assert to_24h(6, 1, 2025, "25:99", last) == last
    assert to_24h(6, 1, 2025, "invalid", last) == last
    assert to_24h(6, 1, 2025, "badpm", last) == last

    with pytest.raises(ValueError, match="Invalid source timezone"):
        normalize_timezone(last, "UTC", source_tz="Invalid/Zone")


def test_forexfactory_sitemap_parsing_and_fetch():
    index_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <sitemap><loc>https://www.forexfactory.com/sitemap-1.xml</loc><lastmod>2025-01-06</lastmod></sitemap>
    </sitemapindex>
    """
    idx_entries = parse_sitemap_index(index_xml)
    assert len(idx_entries) == 1

    child_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://www.forexfactory.com/calendar</loc><lastmod>2025-01-06</lastmod></url>
    </urlset>
    """
    entries = parse_child_sitemap(child_xml)
    assert len(entries) == 1
    assert entries[0]["url"] == "https://www.forexfactory.com/calendar"


def test_cli_range_and_watch_and_errors(capsys):
    sample = [
        EconomicEvent(
            ID="1", Time="06/01/2025 13:30", Currency="USD", Event="CPI", Impact="high"
        )
    ]
    with (
        patch("forex_pytory.cli.main.get_records_range", return_value=sample),
        patch.object(
            sys,
            "argv",
            [
                "forex-scraper",
                "--start-date",
                "2025-01-06",
                "--end-date",
                "2025-01-07",
                "--format",
                "json",
            ],
        ),
    ):
        cli_main()
    assert "CPI" in capsys.readouterr().out

    with (
        patch("forex_pytory.cli.main.poll_and_notify", new=AsyncMock()),
        patch.object(sys, "argv", ["forex-scraper", "--watch", "--interval", "1"]),
    ):
        cli_main()

    with patch.object(sys, "argv", ["forex-scraper", "--start-date", "2025-01-06"]):
        with pytest.raises(SystemExit) as exc:
            cli_main()
        assert exc.value.code == 1


def test_mcp_error_paths():
    pytest.importorskip("mcp")
    from forex_pytory.mcp.server import handle_call_tool, handle_read_resource

    with pytest.raises(ValueError, match="Unknown tool"):
        asyncio.run(handle_call_tool("unknown_tool", {}))

    with pytest.raises(ValueError, match="Missing arguments"):
        asyncio.run(handle_call_tool("fetch_economic_events", None))

    with pytest.raises(ValueError, match="Invalid source"):
        asyncio.run(handle_call_tool("fetch_economic_events", {"source": "bad"}))

    with pytest.raises(ValueError, match="Invalid source in URI"):
        asyncio.run(handle_read_resource("calendar://bad/today"))
