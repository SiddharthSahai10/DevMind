from dotenv import load_dotenv
load_dotenv()

from mcp.server.mcpserver import MCPServer
from app import memory

mcp = MCPServer("devmind-memory")
mcp.tool(description="Recall past debugging episodes semantically similar to this error.")(memory.recall)
mcp.tool(description="Store a solved debugging episode in both the vector and structured stores.")(memory.store_episode)

if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8002)
