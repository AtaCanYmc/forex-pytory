import pytest

from forex_pytory.core.scraper.common import parse_calendar_from_html

# Synthetic test fixtures modeled after Fair Economy calendar table structure
_NORMAL_HTML = """
<html><body><table class="calendar__table"><tbody>
  <tr class="calendar__row calendar__row--new-day">
    <td class="calendar__date"><span class="date">Mon Jan 6</span></td>
  </tr>
  <tr class="calendar__row" data-event-id="501">
    <td class="calendar__time">1:30pm</td>
    <td class="calendar__currency">USD</td>
    <td class="calendar__impact"><span class="icon--ff-impact-red" title="High Impact Expected"></span></td>
    <td class="calendar__event">Core CPI m/m</td>
    <td class="calendar__actual">0.4%</td>
    <td class="calendar__forecast">0.3%</td>
    <td class="calendar__previous">0.2%</td>
  </tr>
  <tr class="calendar__row" data-event-id="502">
    <td class="calendar__time">2:00pm</td>
    <td class="calendar__currency">EUR</td>
    <td class="calendar__impact"><span class="icon--ff-impact-yel" title="Low Impact Expected"></span></td>
    <td class="calendar__event">Café Price Index (Ü)</td>
    <td class="calendar__actual"></td>
    <td class="calendar__forecast"></td>
    <td class="calendar__previous"></td>
  </tr>
</tbody></table><div>Calendar Time Zone: UTC (GMT +0)</div></body></html>
"""

_EMPTY_DAY_HTML = """
<html><body><table class="calendar__table"><tbody>
  <tr class="calendar__row calendar__row--new-day">
    <td class="calendar__date"><span class="date">Sun Jan 5</span></td>
  </tr>
</tbody></table></body></html>
"""


@pytest.mark.parametrize(
    "base_url",
    [
        "https://www.forexfactory.com/calendar?day=Jan6.2025",
        "https://www.cryptocraft.com/calendar?day=Jan6.2025",
        "https://www.energyexch.com/calendar?day=Jan6.2025",
        "https://www.metalsmine.com/calendar?day=Jan6.2025",
    ],
)
def test_all_four_providers_normal_empty_and_broken(base_url):
    # Normal + missing optional fields + non-English characters
    events = parse_calendar_from_html(_NORMAL_HTML, base_url, timezone="UTC")
    assert len(events) == 2
    assert events[0].id == "501"
    assert events[1].event == "Café Price Index (Ü)"
    assert events[1].actual == "n/a"

    # Legitimately empty day returns [] without raising
    empty_events = parse_calendar_from_html(_EMPTY_DAY_HTML, base_url)
    assert empty_events == []

    # Empty/broken HTML raises ValueError (distinguishable from empty day)
    with pytest.raises(ValueError, match="Calendar table not found"):
        parse_calendar_from_html("", base_url)
    with pytest.raises(ValueError, match="Calendar table not found"):
        parse_calendar_from_html(
            "<html><body><div>Changed layout</div></body></html>", base_url
        )
