from fastmcp import Client
import asyncio
from langchain.mcp import MCPAdapter

client = Client("http://localhost:8001/mcp")

async def get_all_mcp_tools():
    mcp_adapter = MCPAdapter(client)
    async with mcp_adapter:
        all_tools = await mcp_adapter.list_tools()
        return all_tools


async def call_search_info(query: str = ""):
    async with client:
        print(f'misc: call_search_info called {query}')
        response = await client.call_tool("search_info", 
            { "query": query })
        print(f'Search response {response.content[0].text}')
        return response.content[0].text

if __name__ == "__main__":
    asyncio.run(get_all_mcp_tools())
