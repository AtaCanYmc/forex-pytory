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

Check timestamps against a known release before you schedule or trade on them.

- The portals show times in the visitor's timezone, which they infer from the request. A machine in Istanbul and a server in Virginia can receive different clock times for the same release.
- Without a timezone option, `time` holds that clock time unchanged.
- With `--timezone` or `timezone=`, the package treats the portal's clock time as UTC and converts from there. The result is correct only when the portal served your request in UTC.

For example, US CPI is released at 08:30 in New York. Fetched from a UTC+3 connection, it arrives as `16:30`. Asking for `UTC` still returns `16:30`, although the correct value is `13:30`.

### Convert reliably

Fetch without a timezone option, find the offset your connection receives by checking one release you know, then convert:

```python
from datetime import datetime
from zoneinfo import ZoneInfo

PORTAL_TZ = ZoneInfo("Europe/Istanbul")  # what the portal served to this machine

local = datetime.strptime(event.time, "%d/%m/%Y %H:%M").replace(tzinfo=PORTAL_TZ)
print(local.astimezone(ZoneInfo("UTC")))
```

All-day events are recorded at `00:00`.
