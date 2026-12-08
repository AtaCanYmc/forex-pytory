import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest

pytest.importorskip("mcp")

from forex_pytory.core.models import EconomicEvent  # noqa: E402
from forex_pytory.mcp.server import (  # noqa: E402
    handle_call_tool,
    handle_list_resource_templates,
    handle_list_tools,
    handle_read_resource,
)


def test_mcp_list_tools_and_namespace(monkeypatch):
    tools = asyncio.run(handle_list_tools())
    assert tools[0].name == "fetch_economic_events"
    props = tools[0].inputSchema["properties"]
    for key in ("timezone", "start_date", "end_date", "currency", "impact", "keyword"):
        assert key in props

    monkeypatch.setenv("PYTORY_MCP_NAMESPACE", "ffcal")
    namespaced_tools = asyncio.run(handle_list_tools())
    assert namespaced_tools[0].name == "ffcal_fetch_economic_events"


def test_mcp_call_tool_single_and_range():
    sample = [
        EconomicEvent(
            ID="1",
            Time="06/01/2025 15:00",
            Currency="USD",
            Event="Core CPI",
            Impact="high",
        )
    ]

    with (
        patch(
            "forex_pytory.mcp.server._client.get_records",
            new=AsyncMock(return_value=sample),
        ) as mock_single,
        patch(
            "forex_pytory.mcp.server._client.get_records_range",
            new=AsyncMock(return_value=sample),
        ) as mock_range,
    ):
        res_single = asyncio.run(
            handle_call_tool(
                "fetch_economic_events",
                {
                    "source": "forex",
                    "date": "2025-01-06",
                    "timezone": "UTC",
                    "currency": "USD",
                    "impact": "high",
                },
            )
        )
        assert json.loads(res_single[0].text)[0]["Currency"] == "USD"
        mock_single.assert_awaited_once()

        res_range = asyncio.run(
            handle_call_tool(
                "fetch_economic_events",
                {
                    "source": "forex",
                    "start_date": "2025-01-06",
                    "end_date": "2025-01-07",
                    "keyword": "CPI",
                },
            )
        )
        assert len(json.loads(res_range[0].text)) == 1
        mock_range.assert_awaited_once()


def test_mcp_resource_templates_and_read():
    templates = asyncio.run(handle_list_resource_templates())
    assert templates[0].uriTemplate == "calendar://{source}/{date}"

    sample = [
        EconomicEvent(
            ID="9", Time="06/01/2025 12:00", Currency="EUR", Event="PMI", Impact="low"
        )
    ]
    with patch(
        "forex_pytory.mcp.server._client.get_records",
        new=AsyncMock(return_value=sample),
    ):
        raw = asyncio.run(handle_read_resource("calendar://forex/2025-01-06"))
    data = json.loads(raw)
    assert data[0]["Event"] == "PMI"

    with pytest.raises(ValueError, match="Unsupported resource scheme"):
        asyncio.run(handle_read_resource("http://forex/today"))
