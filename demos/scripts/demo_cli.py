import json
import tempfile
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.scraper.common import filter_events

console = Console()

console.print(
    Panel.fit(
        "[bold #10B981]forex-pytory[/bold #10B981]  •  Economic Data Infrastructure Toolkit\n"
        "[dim]Offline Demonstration Harness (Synthetic Data)[/dim]",
        border_style="#10B981",
    )
)
time.sleep(2.2)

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

all_table = Table(title="1. Collected Calendar Events (All Currencies)")
for col in ("ID", "Time (UTC)", "Currency", "Event", "Impact", "Actual", "Forecast"):
    all_table.add_column(col)
for ev in events:
    all_table.add_row(
        ev.id or "",
        ev.time or "",
        ev.currency or "",
        ev.event or "",
        ev.impact or "",
        ev.actual or "",
        ev.forecast or "",
    )
console.print(all_table)
time.sleep(2.8)

filtered = filter_events(events, currencies=["USD"], impacts=["high"])
filtered_table = Table(title="2. Filtered: currency=USD, impact=high")
for col in ("ID", "Time (UTC)", "Currency", "Event", "Impact", "Actual", "Forecast"):
    filtered_table.add_column(col)
for ev in filtered:
    filtered_table.add_row(
        ev.id or "",
        ev.time or "",
        ev.currency or "",
        ev.event or "",
        ev.impact or "",
        ev.actual or "",
        ev.forecast or "",
    )
console.print(filtered_table)
time.sleep(2.8)

console.print("[bold #10B981]3. Structured JSON Output (first event):[/bold #10B981]")
console.print_json(json.dumps(filtered[0].model_dump(by_alias=True, exclude_none=True)))
time.sleep(2.5)

with tempfile.TemporaryDirectory() as tmp:
    out = export_events(filtered, Path(tmp) / "events.sqlite")
    console.print(f"\n[bold #10B981]4. SQLite Export:[/bold #10B981] Persisted {len(filtered)} observations -> {out.name}")
time.sleep(2.0)

console.print("\n[dim]Docs: https://atacanymc.com.tr/forex-pytory/[/dim]")
time.sleep(2.5)
