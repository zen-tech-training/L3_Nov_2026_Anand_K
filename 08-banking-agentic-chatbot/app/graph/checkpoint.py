
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


async def create_checkpointer():

    connection_string = (
        "postgresql://bank_user:password"
        "@localhost:5432/banking"
    )

    checkpointer = AsyncPostgresSaver.from_conn_string(
        connection_string
    )

    await checkpointer.setup()

    return checkpointer
