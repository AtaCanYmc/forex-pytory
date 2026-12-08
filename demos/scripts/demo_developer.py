import asyncio
import tempfile
import time
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

from forex_pytory.core.async_client import AsyncCalendarClient
from forex_pytory.core.export import export_events
from forex_pytory.core.models import EconomicEvent

console = Console()

console.print(
    Panel.fit(
        "[bold #10B981]Built for Developers[/bold #10B981]  •  Typed SDK, Async Client & MCP\n"
        "[dim]Offline SDK Demonstration (Deterministic Fixtures)[/dim]",
        border_style="#10B981",
    )
)
time.sleep(2.2)

sdk_snippet = """from forex_pytory.core.models import EconomicEvent
from forex_pytory.core.async_client import AsyncCalendarClient
from forex_pytory.core.export import export_events"""
console.print("[bold #10B981]1. Python SDK Imports:[/bold #10B981]")
console.print(Syntax(sdk_snippet, "python", theme="monokai", background_color="#080A0C"))
time.sleep(2.5)

event = EconomicEvent(
    ID="201",
    Time="2025-01-06 13:30",
    Currency="USD",
    Event="Non-Farm Employment Change",
    Impact="high",
    Forecast="160K",
    Actual="256K",
)
console.print("[bold #10B981]2. Typed EconomicEvent Model:[/bold #10B981]")
console.print(f"   {event!r}")
time.sleep(2.5)


async def check_async_client() -> str:
    async with AsyncCalendarClient(timeout=10.0) as client:
        return f"AsyncCalendarClient(timeout={client.timeout})"


client_repr = asyncio.run(check_async_client())
console.print(f"\n[bold #10B981]3. Async Client Context:[/bold #10B981] {client_repr}")
time.sleep(2.0)

with tempfile.TemporaryDirectory() as tmp:
    csv_path = export_events([event], Path(tmp) / "events.csv")
    sqlite_path = export_events([event], Path(tmp) / "events.sqlite")
    console.print(f"[bold #10B981]4. Structured Export:[/bold #10B981] {csv_path.name}, {sqlite_path.name}")
time.sleep(2.2)

console.print('\n[bold #10B981]5. Optional MCP Server:[/bold #10B981] pip install "forex-pytory[mcp]"')
console.print("   Entry point: [cyan]forex-mcp[/cyan] (stdio MCP server)")
time.sleep(2.8)
