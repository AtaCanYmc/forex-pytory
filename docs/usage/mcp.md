# Model Context Protocol (MCP) Server

`forex-pytory` includes a native `stdio` MCP server (`forex-mcp`) powered by `AsyncCalendarClient`.

---

## Exposed Tools & Resources

### Tool: `fetch_economic_events` (or `{PYTORY_MCP_NAMESPACE}_fetch_economic_events`)

| Parameter | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `source` | String | Yes | `forex`, `crypto`, `energy`, or `metals`. |
| `date` | String | No | Single date in `YYYY-MM-DD` format (default: today). |
| `start_date` | String | No | Range start date in `YYYY-MM-DD` format (requires `end_date`). |
| `end_date` | String | No | Range end date in `YYYY-MM-DD` format (requires `start_date`). |
| `delay` | Number | No | Seconds between consecutive date requests (default: `1.0`). |
| `timezone` | String | No | Target timezone (`UTC`, `local`, or IANA name). |
| `currency` | String | No | Comma-separated currency filter (e.g. `USD,EUR`). |
| `impact` | String | No | Comma-separated impact filter (e.g. `high,medium`). |
| `keyword` | String | No | Comma-separated event keyword filter (e.g. `CPI,FOMC`). |

### Resource Template: `calendar://{source}/{date}`

Read structured JSON events directly as an MCP resource:
- `calendar://forex/today`
- `calendar://crypto/2026-05-20`

### Configurable Namespace

Set `PYTORY_MCP_NAMESPACE` to prefix the tool name and avoid collisions when running multiple MCP servers:

```bash
PYTORY_MCP_NAMESPACE=ffcal forex-mcp
```

---

## Agent & Automation Templates

### 1. Claude Desktop (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "forex-pytory": {
      "command": "uvx",
      "args": ["forex-pytory", "forex-mcp"],
      "env": {
        "PYTORY_MCP_NAMESPACE": "ffcal"
      }
    }
  }
}
```

### 2. LangChain (`langchain-mcp-adapters`)

```python
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools


async def main():
    server_params = StdioServerParameters(
        command="forex-mcp",
        args=[],
        env={"PYTORY_MCP_NAMESPACE": "ffcal"},
    )
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            print(f"Loaded {len(tools)} MCP tools")


asyncio.run(main())
```

### 3. n8n Workflow (MCP Client Node)

Configure an **MCP Client** node with `stdio` transport:
- **Command**: `forex-mcp`
- **Environment**: `PYTORY_MCP_NAMESPACE=ffcal`
- **Tool**: `ffcal_fetch_economic_events`
- **Arguments**: `{"source": "forex", "impact": "high", "timezone": "UTC"}`
