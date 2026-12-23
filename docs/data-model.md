# Data model and time

Every source returns a list of `EconomicEvent`, a Pydantic v2 model.

## Fields

Attributes are lowercase in Python. JSON output uses the aliases.

| Attribute | JSON key | Type | Meaning |
| :--- | :--- | :--- | :--- |
| `id` | `ID` | `str` or `None` | The portal's event identifier. |
| `time` | `Time` | `str` or `None` | Release time as `DD/MM/YYYY HH:MM`. |
| `currency` | `Currency` | `str` or `None` | Currency or asset code, such as `USD`. |
| `event` | `Event` | `str` or `None` | Release name, such as `Core CPI m/m`. |
| `forecast` | `Forecast` | `str` or `None` | Consensus estimate. |
| `actual` | `Actual` | `str` or `None` | Published figure. |
| `previous` | `Previous` | `str` or `None` | Prior figure, which may be revised later. |
| `impact` | `Impact` | `str` or `None` | `high`, `medium`, `low`, or `n/a`. |
| `source` | `Source` | `str` or `None` | Set by `run_backfill()`. Empty on a direct fetch. |
| `scheduled_at` | `ScheduledAt` | `datetime` or `None` | Reserved. The scrapers do not fill it. |
| `fetched_at` | `FetchedAt` | `datetime` or `None` | When you observed the event. Set it yourself, or let SQLite export use the current time. |
| `timezone` | `Timezone` | `str` or `None` | Reserved. The scrapers do not fill it. |
| `status` | `Status` | `str` or `None` | Reserved. The scrapers do not fill it. |

Figures stay as text, exactly as the portal prints them: `0.3%`, `227K`, `49.3`. Empty cells come back as `n/a`. Use [`parse_economic_value()`](intelligence.md#measure-a-surprise) when you need numbers.

## How timestamps behave

Set a timezone whenever you store, compare or schedule on release times.

- The portals show times in the visitor's timezone, which they infer from the request. A machine in Istanbul and a server in Virginia can receive different clock times for the same release.
- With `--timezone` or `timezone=`, the package reads the zone stated on the page and converts from it. US CPI, released at 08:30 in New York, returns `13:30` in winter for `UTC` wherever you run it.
- Without a timezone option, `time` holds the portal's clock time unchanged, so the result depends on your connection.

All-day events are recorded at `00:00` on their calendar date and are never shifted. Tentative events have no time of their own and take the time of the row above them.

If the page does not state its zone, or the zone you ask for is invalid, the request fails with a `ValueError`. It does not return a guess.

### Data collected with version 0.5.0 or earlier

Those versions treated the portal's clock time as UTC, so stored times are wrong unless the portal served your request in UTC. Collect the affected dates again to correct them. Events are updated in place, and the change is recorded as a new snapshot. `run_backfill()` skips a range it has already completed, so use a new database for that.
