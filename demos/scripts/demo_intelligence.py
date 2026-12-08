import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forex_pytory.core.export import export_events
from forex_pytory.core.history import HistoricalQueryEngine
from forex_pytory.core.indicators import IndicatorRegistry
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.surprise import compute_historical_surprise_stats

console = Console()

console.print(
    Panel.fit(
        "[bold #10B981]Beyond the Calendar[/bold #10B981]  •  Point-in-Time & Surprise Analytics\n"
        "[dim]Synthetic Demonstration Observations (SQLite + HistoricalQueryEngine)[/dim]",
        border_style="#10B981",
    )
)
time.sleep(2.2)

reg = IndicatorRegistry()
res = reg.resolve("Core CPI m/m")
console.print(f"[bold #10B981]1. Indicator Scheduled:[/bold #10B981] {res.indicator_id} (status={res.status})")
time.sleep(2.0)

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "intel.sqlite"
    t1 = datetime(2025, 1, 6, 10, 0, tzinfo=timezone.utc)
    t2 = datetime(2025, 1, 6, 13, 35, tzinfo=timezone.utc)
    t3 = datetime(2025, 1, 6, 14, 15, tzinfo=timezone.utc)

    timeline = Table(title="2. Observation Lifecycle (Synthetic Data)")
    for col in ("Stage", "FetchedAt (UTC)", "Forecast", "Actual", "Previous"):
        timeline.add_column(col)

    stages = [
        ("Forecast Available", t1, "0.3%", "n/a", "0.2%"),
        ("Actual Collected", t2, "0.3%", "0.4%", "0.2%"),
        ("Revision Observed", t3, "0.3%", "0.5%", "0.2%"),
    ]
    for stage, ts, fc, act, prev in stages:
        export_events(
            [
                EconomicEvent(
                    ID="10",
                    Source="forex",
                    Time="06/01/2025 13:30",
                    Currency="USD",
                    Event="Core CPI m/m",
                    Forecast=fc,
                    Actual=act,
                    Previous=prev,
                    Impact="high",
                    FetchedAt=ts,
                )
            ],
            db,
        )
        timeline.add_row(stage, ts.strftime("%H:%M UTC"), fc, act, prev)

    console.print(timeline)
    time.sleep(3.5)

    engine = HistoricalQueryEngine(db)
    pit_early = engine.get_event_as_of("forex|10", datetime(2025, 1, 6, 12, 0, tzinfo=timezone.utc))
    pit_release = engine.get_event_as_of("forex|10", datetime(2025, 1, 6, 13, 45, tzinfo=timezone.utc))

    pit_table = Table(title="3. Point-in-Time Queries (No Look-Ahead Bias)")
    pit_table.add_column("Query Timestamp")
    pit_table.add_column("Known Actual")
    pit_table.add_column("Known Forecast")
    pit_table.add_row("12:00 UTC (pre-release)", pit_early["actual"] if pit_early else "None", pit_early["forecast"] if pit_early else "None")
    pit_table.add_row("13:45 UTC (post-release)", pit_release["actual"] if pit_release else "None", pit_release["forecast"] if pit_release else "None")
    console.print(pit_table)
    time.sleep(3.5)

stats = compute_historical_surprise_stats(
    "0.4%",
    "0.1%",
    [("0.2%", "0.1%"), ("0.3%", "0.1%"), ("0.4%", "0.1%")],
    higher_is_better=True,
)
console.print(
    f"\n[bold #10B981]4. Surprise Statistics (n=3 sample):[/bold #10B981] "
    f"mean={stats.mean}, std_dev={stats.std_dev}, z_score={stats.z_score}"
)
time.sleep(3.5)
