# MCP server

`forex-mcp` lets an AI assistant query the calendars through the [Model Context Protocol](https://modelcontextprotocol.io). It communicates over standard input and output, so the assistant starts it for you.

## Connect Claude Desktop

Add this to `claude_desktop_config.json`, then restart Claude Desktop. It needs [uv](https://docs.astral.sh/uv/).

```json
{
  "mcpServers": {
    "forex-pytory": {
      "command": "uvx",
      "args": ["--python", "3.12", "--from", "forex-pytory[mcp]", "forex-mcp"]
    }
  }
}
```

If you installed the package with Homebrew or pip, use the full path to `forex-mcp` as `command`, with empty `args`. Find it with `which forex-mcp`.

Then ask something like "Which high-impact USD releases are due today?"

![Sequence: the assistant calls forex-mcp, which fetches the calendar and returns validated JSON](../images/mcp-sequence.svg)

## Tool: `fetch_economic_events`

| Parameter | Required | Description |
| :--- | :--- | :--- |
| `source` | Yes | `forex`, `crypto`, `energy` or `metals`. |
| `date` | No | One day, as `YYYY-MM-DD`. Defaults to today. |
| `start_date`, `end_date` | No | An inclusive range. Use both together, without `date`. |
| `delay` | No | Seconds between days in a range. Defaults to `1.0`. |
| `timezone` | No | `UTC`, `local` or an IANA name. See [how timestamps behave](../data-model.md#how-timestamps-behave). |
| `currency` | No | Comma-separated codes, such as `USD,EUR`. |
| `impact` | No | Comma-separated levels: `high`, `medium`, `low`. |
| `keyword` | No | Comma-separated words to find in the event name. |

The tool returns a JSON array of [events](../data-model.md). If a fetch fails, it returns a message that starts with `Error scraping data`.

## Resource: `calendar://{source}/{date}`

Reads one day as JSON, for example `calendar://forex/today` or `calendar://crypto/2026-05-20`. Some clients list only the tool, because the server does not yet advertise its resources during the handshake.

## Avoid name clashes

Set `PYTORY_MCP_NAMESPACE` to prefix the tool name when you run several servers. With `ffcal`, the tool becomes `ffcal_fetch_economic_events`.

## Use it from LangChain

Install `langchain-mcp-adapters` alongside the `mcp` extra.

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

## Use it from n8n

Add an MCP Client node that supports standard input and output, and set:

| Setting | Value |
| :--- | :--- |
| Command | `forex-mcp` |
| Environment | `PYTORY_MCP_NAMESPACE=ffcal` |
| Tool | `ffcal_fetch_economic_events` |
| Arguments | `{"source": "forex", "impact": "high"}` |

## Test the server by hand

`forex-mcp` has no `--help` output. Started in a terminal, it waits silently for a client. To explore it, use the MCP Inspector:

```bash
npx @modelcontextprotocol/inspector forex-mcp
```
