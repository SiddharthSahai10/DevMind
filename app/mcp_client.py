import asyncio
import os

from mcp.client import Client

SERVERS = {
    "search": os.getenv("SEARCH_MCP_URL", "http://127.0.0.1:8001/mcp"),
    "memory": os.getenv("MEMORY_MCP_URL", "http://127.0.0.1:8002/mcp"),
    "sandbox": os.getenv("SANDBOX_MCP_URL", "http://127.0.0.1:8003/mcp"),
}


async def _call(url: str, tool: str, args: dict):
    async with Client(url) as client:
        result = await client.call_tool(tool, args)
    if result.is_error:
        raise RuntimeError(result.content[0].text)
    # MCP structured content must be a JSON object, so non-dict returns arrive wrapped as {"result": ...}
    content = result.structured_content
    return content.get("result", content) if isinstance(content, dict) else content


def call_tool(server: str, tool: str, args: dict, fallback=None):
    try:
        return asyncio.run(_call(SERVERS[server], tool, args))
    except Exception as e:
        print(f"[mcp] {server}.{tool} failed ({type(e).__name__}) -> degrading")
        return fallback
