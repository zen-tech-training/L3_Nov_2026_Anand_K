
from langgraph.types import interrupt


async def service_agent(state, mcp_client):

    customer_id = state["customer_id"]

    user_query = state["messages"][-1]['content'].content.lower()

    if "chequebook" in user_query:

        # Pause before the operation.
        approval = interrupt({
            "type": "CUSTOMER_CONFIRMATION",
            "message": "Confirm your chequebook request?"
        })

        if approval != "CONFIRM":
            return {
                "response": "Request cancelled.",
                "execution_status": "CANCELLED"
            }

        result = await mcp_client.call_tool(
            "services",
            "request_chequebook",
            {
                "customer_id": customer_id,
                "account_id": "ACC1001",
                "idempotency_key": state["session_id"]
            }
        )

        return {
            "tool_result": result,
            "execution_status": "COMPLETED"
        }

    return {
        "response": "Please specify the banking service you need.",
        "execution_status": "COMPLETED"
    }
