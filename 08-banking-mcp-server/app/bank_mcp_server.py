
import sqlite3
import json
from datetime import date
from pathlib import Path
from fastmcp import FastMCP
from dotenv import load_dotenv, find_dotenv
import os
from langchain_community.tools import DuckDuckGoSearchResults

duckDuckGoTool = DuckDuckGoSearchResults()

# -----------------------------------
# 1. Initialize MCP Server
# -----------------------------------

mcp = FastMCP("Bank Management Server")


# -----------------------------------
# 3. MCP TOOL: Add Expense
# -----------------------------------

@mcp.tool()
def search_info(
    query: str = ""
) -> str:
    """
    Searches the information about a query over internet.

    Args:
        query: The query to be searched over internet.
    """
    print(f'MCP server - search_info {query}')
    result = duckDuckGoTool.invoke(query)
    #print(f'search result {result}')
    print(type(result))
    return f"{result[:500]}"



# -----------------------------------
# 11. Run MCP Server
# -----------------------------------

if __name__ == "__main__":
    mcp.run(transport="http", port=8001)
