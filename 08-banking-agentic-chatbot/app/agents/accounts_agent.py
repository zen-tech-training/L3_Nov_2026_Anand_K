
from langchain_core.messages.tool import ToolMessage
from langchain_core.messages import AIMessage
from langgraph.prebuilt import ToolNode
from app.graph.state import BankingState
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langchain.tools import tool
from langchain_ollama import ChatOllama
from app.graph.data import accounts_data

@tool
def get_account_details(customer_id: int) -> str:
    """Finds the account details by customer_id"""
    print("get_account_details() called")
    account = next((acc for acc in accounts_data if acc["customer_id"] == customer_id), None)
    if account:
        return f"customer_id: {account['customer_id']}, balance: {account['balance']}"
    return "Account not found"

ALL_TOOLS = [get_account_details]
model = ChatOllama(model="llama3.2")
model_with_tools = model.bind_tools(ALL_TOOLS)
account_graph = None

def account_operations_node(state: BankingState) -> dict:
    """"Performs all account related operations like giving account details, balance enquiry etc."""
    response = model_with_tools.invoke(state["messages"])
    return {"messages": [response], "execution_status": "COMPLETED"}

def route_after_account_node(state: BankingState) -> str:
    """Route to tools only when model produces tool calls"""
    last_message = state['messages'][-1]
    if getattr(last_message, "tool_calls", None):
        return "tools"
    return END

def build_accounts_graph():
    account_graph_builder = StateGraph(BankingState)
    account_graph_builder.add_node("account_operations", account_operations_node)
    account_graph_builder.add_node("route_after_account", route_after_account_node)
    account_graph_builder.add_node("tools", ToolNode(ALL_TOOLS))
    
    account_graph_builder.add_edge(START, "account_operations")
    account_graph_builder.add_conditional_edges(
        "account_operations",
        route_after_account_node,
        {
            "tools": "tools",
            END: END
        }
    )
    account_graph_builder.add_edge("tools", "account_operations")
    
    global account_graph
    account_graph = account_graph_builder.compile()
    return account_graph

