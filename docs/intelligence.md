# Economic Intelligence

![forex-pytory Economic Intelligence Demonstration](images/demos/intelligence-demo.gif)

`forex-pytory` provides point-in-time historical queries, indicator normalization, and `Decimal` surprise statistics.

`forex-pytory` separates raw calendar extraction from canonical indicator resolution, `Decimal`-backed surprise math, and point-in-time historical queries.

---

## Indicator Registry (`IndicatorRegistry`)

`IndicatorRegistry` maps provider event names to canonical series IDs using exact case-insensitive alias matching (never silent fuzzy matching):

- `CPI_MOM`, `CPI_YOY`, `CORE_CPI_MOM`, `PPI_MOM`, `CORE_PPI_MOM`
- `GDP_QOQ`, `NFP`, `UNEMPLOYMENT_RATE`, `INTEREST_RATE`
- `RETAIL_SALES_MOM`, `CORE_RETAIL_SALES_MOM`, `INITIAL_JOBLESS_CLAIMS`
- `ISM_MANUFACTURING_PMI`, `FLASH_MANUFACTURING_PMI`, `SERVICES_PMI`

```python
from forex_pytory.core.indicators import IndicatorRegistry

reg = IndicatorRegistry()
res = reg.resolve("Core CPI m/m")
assert res.status == "resolved"
assert res.indicator_id == "CORE_CPI_MOM"
```

---

## Decimal Surprise & Historical Statistics

All numeric normalization uses `decimal.Decimal` (never binary `float`) and normalizes `K`/`M`/`B` scale differences (`1000K == 1M`):

- **Absolute surprise**: `actual - forecast`
- **Relative surprise**: `(actual - forecast) / |forecast|` (returns `status="zero_forecast"` when `forecast == 0`)
- **Historical stats**: `mean`, sample `std_dev` (`n - 1`), `z_score`, and empirical `percentile`

```python
from forex_pytory.core.surprise import compute_historical_surprise_stats

stats = compute_historical_surprise_stats(
    "0.4%",
    "0.1%",
    [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")],
    higher_is_better=True,
)
print(stats.mean, stats.std_dev, stats.z_score, stats.percentile)
```

---

## Point-in-Time Queries (`HistoricalQueryEngine`)

`HistoricalQueryEngine` queries `economic_events` and `event_snapshots` without joining future state into historical `as_of` queries:

- `get_first_observation(event_key)`: Earliest observation recorded by this system.
- `get_original_release(event_key)`: Returns `None` when provider-verified initial-publication provenance is unavailable.
- `get_event_as_of(event_key, as_of)`: Latest snapshot with `fetched_at <= as_of` ordered by `(fetched_at DESC, snapshot_id DESC)`.
