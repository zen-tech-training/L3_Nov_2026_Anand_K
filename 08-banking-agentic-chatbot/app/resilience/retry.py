
import asyncio


async def execute_with_timeout(
    operation,
    timeout_seconds=5
):

    return await asyncio.wait_for(
        operation,
        timeout=timeout_seconds
    )
