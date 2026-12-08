import tempfile
from datetime import datetime, timezone
from pathlib import Path

from forex_pytory.core.export import export_events
from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.indicators import IndicatorRegistry
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.surprise import compute_historical_surprise_stats

reg = IndicatorRegistry()
res = reg.resolve("Core CPI m/m")
print(f"Resolved: {res.indicator_id} (status={res.status})")

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "intel.sqlite"
    t1 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2025, 1, 6, 13, 35, tzinfo=timezone.utc)
    export_events(
        [
            EconomicEvent(
                ID="10",
                Source="forex",
                Time="06/01/2025 13:30",
                Currency="USD",
                Event="Core CPI m/m",
                Forecast="0.3%",
                Actual="n/a",
                Impact="high",
                FetchedAt=t1,
            )
        ],
        db,
    )
    export_events(
        [
            EconomicEvent(
                ID="10",
                Source="forex",
                Time="06/01/2025 13:30",
                Currency="USD",
                Event="Core CPI m/m",
                Forecast="0.3%",
                Actual="0.4%",
                Impact="high",
                FetchedAt=t2,
            )
        ],
        db,
    )
    engine = HistoricalQueryEngine(db)
    pit = engine.get_event_as_of("forex|10", datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc))
    print(f"Point-in-time (12:00 UTC) actual: {pit['actual'] if pit else None}")

stats = compute_historical_surprise_stats(
    "0.4%", "0.1%", [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")], higher_is_better=True
)
print(f"Surprise stats: mean={stats.mean}, std_dev={stats.std_dev}, z_score={stats.z_score}")
