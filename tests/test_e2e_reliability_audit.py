import contextlib
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal

from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper.common import parse_calendar_from_html
from forex_pytory.core.surprise import compute_surprise, parse_economic_value

_E2E_HTML = """
<html><body><table class="calendar__table"><tbody>
  <tr class="calendar__row calendar__row--new-day">
    <td class="calendar__date"><span class="date">Mon Jan 6</span></td>
  </tr>
  <tr class="calendar__row" data-event-id="777">
    <td class="calendar__time">1:30pm</td>
    <td class="calendar__currency">USD</td>
    <td class="calendar__impact"><span class="icon--ff-impact-red"></span></td>
    <td class="calendar__event">Core CPI m/m</td>
    <td class="calendar__actual">0.4%</td>
    <td class="calendar__forecast">0.3%</td>
    <td class="calendar__previous">0.2%</td>
  </tr>
</tbody></table><div>Calendar Time Zone: UTC (GMT +0)</div></body></html>
"""


def test_e2e_pipeline_html_to_sqlite_and_snapshots(tmp_path):
    db_path = tmp_path / "e2e.sqlite"
    events = parse_calendar_from_html(
        _E2E_HTML,
        "https://www.forexfactory.com/calendar?day=Jan6.2025",
        timezone="UTC",
    )
    for ev in events:
        ev.source = "forex"

    export_events(events, db_path)
    export_events(events, db_path)  # idempotent repeat

    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        rows = conn.execute("SELECT event_key, actual FROM economic_events").fetchall()
        snaps = conn.execute("SELECT COUNT(*) FROM event_snapshots").fetchone()[0]
    assert rows == [("forex|777", "0.4%")]
    assert snaps == 1


def test_out_of_order_observation_does_not_regress_current_state(tmp_path):
    db_path = tmp_path / "ooo.sqlite"
    t1000 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t1005 = datetime(2025, 1, 6, 10, 5, tzinfo=timezone.utc)

    obs_a = EconomicEvent(
        ID="888",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Forecast="0.2%",
        FetchedAt=t1000,
    )
    obs_b = EconomicEvent(
        ID="888",
        Source="forex",
        Time="06/01/2025 13:30",
        Currency="USD",
        Event="CPI",
        Forecast="0.4%",
        FetchedAt=t1005,
    )

    export_events([obs_a], db_path)
    export_events([obs_b], db_path)
    export_events([obs_a], db_path)  # delayed replay of 10:00 observation

    with contextlib.closing(sqlite3.connect(db_path)) as conn:
        forecast = conn.execute(
            "SELECT forecast FROM economic_events WHERE event_key = 'forex|888'"
        ).fetchone()[0]
    assert forecast == "0.4%"


def test_adversarial_value_parser_and_negative_surprise():
    assert parse_economic_value("1,234.56").value == Decimal("1234.56")
    assert parse_economic_value("1.234,56").status == "unknown"  # ambiguous locale
    assert parse_economic_value("1.2 to 1.5").status == "range"
    assert parse_economic_value("\u22120.3%").value == Decimal("-0.3")
    assert parse_economic_value("--").status == "missing"

    # Negative actual and negative forecast
    res = compute_surprise("-0.2%", "-0.5%", higher_is_better=True)
    assert res.status == "ok"
    assert res.absolute == Decimal("0.3")
    assert res.relative == Decimal("0.6")
    assert res.directional == "positive"
