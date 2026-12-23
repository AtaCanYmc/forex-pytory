# History and surprise

A calendar shows the latest figures. Research needs the figures as they stood at the time. This page covers storing observations, asking what was known at a given moment, and measuring actual against forecast.

![Terminal recording: point-in-time queries and surprise statistics on example data](images/demos/intelligence-demo.gif)

## Store observations

SQLite export writes two tables. `economic_events` holds the latest version of each release. `event_snapshots` gains a row whenever a figure changes, so revisions are kept.

```python
from forex_pytory.core.export import export_events

export_events(events, "out/history.sqlite")
```

Exporting the same figures twice adds nothing.

### Event keys

Each event is stored under an `event_key`. When `source` is set, as `run_backfill()` does, the key is `source|id`, for example `forex|101`. On a direct export the key is only the portal's ID, so keep each source in its own database.

## Ask what was known at a given moment

```python
from datetime import datetime, timezone

from forex_pytory.core.history import HistoricalQueryEngine

engine = HistoricalQueryEngine("out/history.sqlite")
moment = datetime(2025, 1, 6, 13, 0, tzinfo=timezone.utc)

engine.get_event_as_of("forex|101", moment)
engine.query_events(currency="USD", impact="high", as_of=moment)
```

| Method | Returns |
| :--- | :--- |
| `query_events(currency, impact, indicator_id, as_of)` | Matching events, optionally as they stood at `as_of`. |
| `get_event_as_of(event_key, as_of)` | The latest snapshot observed at or before `as_of`. |
| `get_revisions(event_key, as_of)` | Every snapshot, oldest first. |
| `get_first_observation(event_key)` | The earliest snapshot in your database. |
| `get_original_release(event_key)` | Always `None`: the portals do not prove what was first published. |

**History starts when you start collecting.** `as_of` compares against the time you observed a figure, not the time it was released. A backfill run today is dated today, so an `as_of` in the past returns nothing for it. Collect on a schedule to build real point-in-time history.

## Match names to series

`IndicatorRegistry` maps a release name to a stable ID. Matching ignores case but is otherwise exact, so an unknown name is reported as `unresolved` and never guessed.

```python
from forex_pytory.core.indicators import IndicatorRegistry

result = IndicatorRegistry().resolve("Core CPI m/m")
print(result.status, result.indicator_id)  # resolved CORE_CPI_MOM
```

| Group | Built-in IDs |
| :--- | :--- |
| Prices | `CPI_MOM`, `CPI_YOY`, `CORE_CPI_MOM`, `PPI_MOM`, `CORE_PPI_MOM` |
| Growth and rates | `GDP_QOQ`, `INTEREST_RATE` |
| Labour | `NFP`, `UNEMPLOYMENT_RATE`, `INITIAL_JOBLESS_CLAIMS` |
| Consumption | `RETAIL_SALES_MOM`, `CORE_RETAIL_SALES_MOM` |
| Surveys | `ISM_MANUFACTURING_PMI`, `FLASH_MANUFACTURING_PMI`, `SERVICES_PMI` |

Add your own with `registry.register(IndicatorMetadata(...))`.

## Measure a surprise

Figures are parsed into `Decimal`, and `K`, `M` and `B` are scaled, so `1000K` equals `1M`.

```python
from forex_pytory.core.surprise import compute_surprise, parse_economic_value

parse_economic_value("-250K")  # value=Decimal('-250'), unit='K', status='ok'

surprise = compute_surprise("0.4%", "0.2%", higher_is_better=True)
print(surprise.absolute, surprise.relative, surprise.directional)  # 0.2 1 positive
```

- `absolute` is `actual - forecast`.
- `relative` is `(actual - forecast) / |forecast|`. It is `None`, with status `zero_forecast`, when the forecast is zero.
- `directional` needs `higher_is_better`, because a higher reading is good for growth and bad for unemployment.

Check `status` before using a result. The other values are `missing_input`, `non_numeric` and `unit_mismatch`.

## Compare with past surprises

```python
from forex_pytory.core.surprise import compute_historical_surprise_stats

stats = compute_historical_surprise_stats(
    "0.4%",
    "0.1%",
    [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")],
    higher_is_better=True,
)
print(stats.mean, stats.std_dev, stats.z_score, stats.percentile)  # 0.2 0.1 1 100
```

`std_dev` is the sample deviation (`n - 1`). `percentile` is the share of past surprises at or below the current one. With fewer than two usable pairs, the status is `insufficient_samples`.
