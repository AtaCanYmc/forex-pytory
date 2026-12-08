import tempfile
from pathlib import Path
from rich.console import Console
from rich.table import Table

from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper.common import filter_events

console = Console()
events = [
    EconomicEvent(
        ID="101",
        Time="2025-01-06 13:30",
        Currency="USD",
        Event="Core CPI m/m",
        Impact="high",
        Forecast="0.3%",
        Actual="0.4%",
        Previous="0.2%",
    ),
    EconomicEvent(
        ID="102",
        Time="2025-01-06 15:00",
        Currency="USD",
        Event="ISM Manufacturing PMI",
        Impact="high",
        Forecast="48.4",
        Actual="49.3",
        Previous="48.4",
    ),
    EconomicEvent(
        ID="103",
        Time="2025-01-06 16:00",
        Currency="EUR",
        Event="Retail Sales m/m",
        Impact="medium",
        Forecast="0.2%",
        Actual="0.1%",
        Previous="-0.3%",
    ),
]

filtered = filter_events(events, currencies=["USD"], impacts=["high"])
table = Table(title="Economic Events (USD, High Impact) [DEMONSTRATION DATA]")
for col in ("ID", "Time (UTC)", "Currency", "Event", "Impact", "Actual", "Forecast"):
    table.add_column(col)
for ev in filtered:
    table.add_row(
        ev.id or "",
        ev.time or "",
        ev.currency or "",
        ev.event or "",
        ev.impact or "",
        ev.actual or "",
        ev.forecast or "",
    )
console.print(table)

with tempfile.TemporaryDirectory() as tmp:
    out = export_events(filtered, Path(tmp) / "events.sqlite")
    console.print(f"[green]Exported {len(filtered)} events to SQLite: {out.name}[/green]")
