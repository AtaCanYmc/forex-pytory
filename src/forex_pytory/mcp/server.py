import asyncio
import json
import logging
import os
from datetime import date, datetime
from urllib.parse import urlparse

try:
    import mcp.server.stdio
    import mcp.types as types
    from mcp.server import NotificationOptions, Server
    from mcp.server.models import InitializationOptions
except ImportError as exc:
    raise RuntimeError(
        'MCP server requires optional dependencies. Install with: pip install "forex-pytory[mcp]"'
    ) from exc

from .. import __version__
from ..core.scraper import AsyncCalendarClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("forex-pytory-mcp")

server = Server("forex-pytory")
_client = AsyncCalendarClient()

_VALID_SOURCES = ("forex", "crypto", "energy", "metals")


def _tool_name() -> str:
    ns = os.getenv("PYTORY_MCP_NAMESPACE", "").strip().strip("_")
    return f"{ns}_fetch_economic_events" if ns else "fetch_economic_events"


def _parse_date(date_str: str) -> date:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Invalid date format. Please use YYYY-MM-DD.") from exc


@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name=_tool_name(),
            description=(
                "Fetch economic calendar events from ForexFactory, CryptoCraft, "
                "EnergyExch, or MetalsMine with optional timezone, date range, and filters."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "source": {
                        "type": "string",
                        "description": "Source to scrape",
                        "enum": list(_VALID_SOURCES),
                    },
                    "date": {
                        "type": "string",
                        "description": "Single date in YYYY-MM-DD format (default: today).",
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Range start date in YYYY-MM-DD format (requires end_date).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Range end date in YYYY-MM-DD format (requires start_date).",
                    },
                    "delay": {
                        "type": "number",
                        "description": "Seconds between consecutive date requests (default: 1.0).",
                    },
                    "timezone": {
                        "type": "string",
                        "description": "Target timezone (e.g. UTC, local, America/New_York).",
                    },
                    "currency": {
                        "type": "string",
                        "description": "Comma-separated currency filter (e.g. USD,EUR).",
                    },
                    "impact": {
                        "type": "string",
                        "description": "Comma-separated impact filter (e.g. high,medium).",
                    },
                    "keyword": {
                        "type": "string",
                        "description": "Comma-separated event keyword filter (e.g. CPI,FOMC).",
                    },
                },
                "required": ["source"],
            },
        )
    ]


@server.list_resource_templates()
async def handle_list_resource_templates() -> list[types.ResourceTemplate]:
    return [
        types.ResourceTemplate(
            uriTemplate="calendar://{source}/{date}",
            name="Economic Calendar",
            description="Economic events for a market source and date (YYYY-MM-DD or 'today').",
            mimeType="application/json",
        )
    ]


@server.read_resource()
async def handle_read_resource(uri: types.AnyUrl) -> str:
    parsed = urlparse(str(uri))
    if parsed.scheme != "calendar":
        raise ValueError(f"Unsupported resource scheme: {parsed.scheme!r}")

    source = parsed.netloc.lower()
    if source not in _VALID_SOURCES:
        raise ValueError(f"Invalid source in URI: {source!r}")

    date_part = parsed.path.lstrip("/") or "today"
    target_date = date.today() if date_part == "today" else _parse_date(date_part)
    records = await _client.get_records(source=source, target_date=target_date)
    return json.dumps([r.model_dump(by_alias=True) for r in records], indent=2)


@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent | types.ImageContent | types.EmbeddedResource]:
    if name != _tool_name():
        raise ValueError(f"Unknown tool: {name}")

    if not arguments:
        raise ValueError("Missing arguments")

    source = arguments.get("source")
    if source not in _VALID_SOURCES:
        raise ValueError(f"Invalid source: {source}")

    date_str = arguments.get("date")
    start_str = arguments.get("start_date")
    end_str = arguments.get("end_date")

    if date_str and (start_str or end_str):
        raise ValueError("date cannot be combined with start_date or end_date.")
    if bool(start_str) != bool(end_str):
        raise ValueError("start_date and end_date must be provided together.")

    timezone = arguments.get("timezone")
    currencies = arguments["currency"].split(",") if arguments.get("currency") else None
    impacts = arguments["impact"].split(",") if arguments.get("impact") else None
    keywords = arguments["keyword"].split(",") if arguments.get("keyword") else None

    try:
        if start_str and end_str:
            delay = float(arguments.get("delay", 1.0))
            records = await _client.get_records_range(
                source=source,
                start_date=_parse_date(start_str),
                end_date=_parse_date(end_str),
                delay=delay,
                timezone=timezone,
                currencies=currencies,
                impacts=impacts,
                keywords=keywords,
            )
        else:
            target_date = _parse_date(date_str) if date_str else date.today()
            records = await _client.get_records(
                source=source,
                target_date=target_date,
                timezone=timezone,
                currencies=currencies,
                impacts=impacts,
                keywords=keywords,
            )
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
        return [types.TextContent(type="text", text=f"Error scraping data: {e}")]

    result_json = json.dumps([r.model_dump(by_alias=True) for r in records], indent=2)
    return [types.TextContent(type="text", text=result_json)]


async def run_server():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="forex-pytory",
                server_version=__version__,
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )


def main():
    asyncio.run(run_server())


if __name__ == "__main__":
    main()
