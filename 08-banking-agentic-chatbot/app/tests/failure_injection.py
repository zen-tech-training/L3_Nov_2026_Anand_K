
import asyncio
import os


async def mock_mcp_call():

    failure_mode = os.getenv(
        "FAILURE_MODE", "NONE"
    )

    if failure_mode == "TIMEOUT":
        await asyncio.sleep(20)

    elif failure_mode == "SERVER_ERROR":
        raise RuntimeError("MOCK_SERVER_ERROR")

    elif failure_mode == "INVALID_RESPONSE":
        return None

    elif failure_mode == "UNAVAILABLE":
        raise ConnectionError("MOCK_MCP_UNAVAILABLE")

    return {
        "status": "SUCCESS",
        "balance": 50000
    }
